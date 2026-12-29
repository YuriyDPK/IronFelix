#include "FelixTraversal.h"
#include "../Combat/WeaponInventory.h"
#include "../Combat/FelixWounds.h"
#include "../World/RidingHorse.h"
#include "../World/StreetTraffic.h"
#include "Components/BoxComponent.h"
#include "Components/InputComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "TimerManager.h"

UFelixTraversal::UFelixTraversal()
{
	PrimaryComponentTick.bCanEverTick=true;
	PrimaryComponentTick.bStartWithTickEnabled=false;
}

void UFelixTraversal::BeginPlay()
{
	Super::BeginPlay();
	Player=CastChecked<ACharacter>(GetOwner());
	Bag=Player->FindComponentByClass<UWeaponInventory>();
	Wounds=Player->FindComponentByClass<UFelixWounds>();
	Player->GetMesh()->AddTickPrerequisiteComponent(this);
	AddTickPrerequisiteComponent(Player->GetCharacterMovement());
}

void UFelixTraversal::EndPlay(const EEndPlayReason::Type Reason)
{
	if(Active()) Finish();
	if(Horse.IsValid()) Horse->Destroy();
	Super::EndPlay(Reason);
}

void UFelixTraversal::Connect(UInputComponent* Input)
{
	if(!Input || Input==Bound.Get()) return;
	Bound=Input;
	Input->BindKey(EKeys::H,IE_Pressed,this,&UFelixTraversal::CallHorse);
	Input->BindKey(EKeys::F,IE_Pressed,this,&UFelixTraversal::RideOrLeave);
	if(Wounds) Input->BindKey(EKeys::B,IE_Pressed,Wounds.Get(),&UFelixWounds::Bandage);
}

void UFelixTraversal::Notify(const TCHAR* Text)
{
	Message=Text;
	GetWorld()->GetTimerManager().SetTimer(MessageTimer,this,&UFelixTraversal::ClearMessage,2.4f);
	if(Bag) Bag->OnChanged.Broadcast();
}

void UFelixTraversal::ClearMessage()
{
	Message.Reset();
	if(Bag) Bag->OnChanged.Broadcast();
}

FString UFelixTraversal::Hint() const
{
	if(!Message.IsEmpty()) return Message;
	if(State==EState::Stop) return TEXT("Остановка…");
	if(State!=EState::Ride) return {};
	return Pose.bCab ? TEXT("W S   Ход     A D   Поворот     Пробел   Тормоз     F   Сойти") :
		TEXT("W S   Ход     A D   Поворот     Shift   Галоп     F   Спешиться");
}

bool UFelixTraversal::CanStart() const
{
	const auto* PC=Cast<APlayerController>(Player->GetController());
	return !Active() && PC && PC->IsLocalController() && !PC->IsMoveInputIgnored() &&
		Player->GetActorEnableCollision() && !Player->IsHidden() && !Player->GetAttachParentActor() &&
		Player->GetCharacterMovement()->IsMovingOnGround() && !Player->bIsCrouched &&
		(!Bag || !Bag->IsOpen()) && (!Wounds || !Wounds->Busy());
}

void UFelixTraversal::BeginAction(EState Next)
{
	if(Bag) Bag->Suspend();
	Player->StopJumping();
	Player->GetCharacterMovement()->StopMovementImmediately();
	Player->GetCharacterMovement()->DisableMovement();
	Start=Last=Player->GetActorLocation();
	PrevYaw=Player->GetActorRotation().Yaw;
	Time=0;
	State=Next;
	ClearMessage();
	SetComponentTickEnabled(true);
}

bool UFelixTraversal::FreeFloor(FVector Near,FVector& Result) const
{
	float Radius,Half;
	Player->GetCapsuleComponent()->GetScaledCapsuleSize(Radius,Half);
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(FelixLanding),false,Player);
	double Highest=-DBL_MAX,Lowest=DBL_MAX;
	for(FVector Offset:{FVector::ZeroVector,FVector(Radius*.76,0,0),FVector(-Radius*.76,0,0),
		FVector(0,Radius*.76,0),FVector(0,-Radius*.76,0)})
	{
		FHitResult Hit;
		if(!GetWorld()->LineTraceSingleByChannel(Hit,Near+Offset+FVector(0,0,49),Near+Offset-FVector(0,0,55),ECC_Pawn,Query)
			|| !Hit.IsValidBlockingHit() || !Player->GetCharacterMovement()->IsWalkable(Hit) ||
			!Hit.GetComponent() || Hit.GetComponent()->GetCollisionObjectType()!=ECC_WorldStatic) return false;
		Highest=FMath::Max(Highest,Hit.ImpactPoint.Z);
		Lowest=FMath::Min(Lowest,Hit.ImpactPoint.Z);
	}
	if(Highest-Lowest>15) return false;
	// A centre trace alone puts part of the capsule inside a raised paving edge.
	// Sweep down to the actual capsule contact, keeping the normal floor gap.
	FHitResult Base;
	const FVector High(Near.X,Near.Y,Highest+Half+18);
	if(!GetWorld()->SweepSingleByChannel(Base,High,FVector(Near.X,Near.Y,Lowest+Half-6),
		FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(Radius,Half),Query) ||
		!Base.IsValidBlockingHit() || !Player->GetCharacterMovement()->IsWalkable(Base) ||
		Base.Location.Z>Highest+Half+3) return false;
	Result=Base.Location+FVector(0,0,3);
	return !GetWorld()->OverlapBlockingTestByChannel(Result,FQuat::Identity,ECC_Pawn,
		FCollisionShape::MakeCapsule(Radius,Half),Query);
}

FVector UFelixTraversal::VaultAt(float T) const
{
	// Keep the full capsule above the rail until the trailing edge clears it.
	const float Along=FMath::SmoothStep(.17f,.83f,T);
	FVector P=FMath::Lerp(Start,End,Along);
	const float Rise=FMath::SmoothStep(0.f,.30f,T)*(1-FMath::SmoothStep(.70f,1.f,T));
	P.Z=FMath::Lerp(float(P.Z),Peak+8.f*FMath::Sin(T*UE_PI),Rise);
	return P;
}

void UFelixTraversal::TryVault()
{
	if(!CanStart()) return;
	float Radius,Half;
	Player->GetCapsuleComponent()->GetScaledCapsuleSize(Radius,Half);
	Start=Player->GetActorLocation();
	Dir=Player->GetActorForwardVector().GetSafeNormal2D();
	const FVector Floor=Start-FVector(0,0,Half);
	FCollisionQueryParams Query(SCENE_QUERY_STAT(FelixVault),false,Player);
	FHitResult Front,Top;
	const FVector Probe=Floor+FVector(0,0,Player->GetCharacterMovement()->MaxStepHeight+4);
	if(!GetWorld()->LineTraceSingleByChannel(Front,Probe,Probe+Dir*(Radius+105),ECC_Pawn,Query)
		|| !Front.IsValidBlockingHit() || !Front.GetComponent() || Front.GetComponent()->GetCollisionObjectType()!=ECC_WorldStatic
		|| FVector::DotProduct(Front.ImpactNormal,Dir)>-.65) return;
	const FVector Edge=Floor+Dir*(Front.Distance+5);
	if(!GetWorld()->LineTraceSingleByChannel(Top,Edge+FVector(0,0,126),Edge+FVector(0,0,37),ECC_Pawn,Query)
		|| !Top.IsValidBlockingHit() || Top.ImpactNormal.Z<.65) return;
	const float Height=Top.ImpactPoint.Z-Floor.Z;
	if(Height<50 || Height>117) return;
	bool Found=false;
	for(float Width:{24.f,48.f,76.f,105.f,132.f})
	{
		if(FreeFloor(Floor+Dir*(Front.Distance+Width+Radius+20),End)){Found=true;break;}
	}
	if(!Found) return;
	Peak=Top.ImpactPoint.Z+Half+6;
	FVector From=Start;
	for(int I=1;I<=18;++I)
	{
		const auto To=VaultAt(I/18.f);
		if(GetWorld()->SweepTestByChannel(From,To,FQuat::Identity,ECC_Pawn,
			FCollisionShape::MakeCapsule(Radius,Half),Query)) return;
		From=To;
	}
	Speed=FMath::Max(0.f,float(FVector::DotProduct(Player->GetVelocity(),Dir)));
	Duration=FMath::Clamp(.59f+float(FVector::Dist2D(Start,End))*.00091f-Speed*.00014f,.62f,.91f);

	Pose.Vault=0;
	BeginAction(EState::Vault);
}

void UFelixTraversal::CallHorse()
{
	if(!CanStart()) return;
	const float Yaw=Player->GetActorRotation().Yaw;
	const FVector Feet=Player->GetActorLocation()-FVector(0,0,Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	FVector Center;
	for(float Offset:{125.f,-125.f,165.f,-165.f})
	{
		const auto Point=Feet+Player->GetActorRightVector()*Offset;
		if(!ARidingHorse::FindStand(*GetWorld(),Point,Yaw,Horse.Get(),Center)) continue;
		FCollisionQueryParams Query(SCENE_QUERY_STAT(HorseCall),false,Player);
		Query.AddIgnoredActor(Horse.Get());
		if(GetWorld()->LineTraceTestByChannel(Player->GetActorLocation(),Center,ECC_Pawn,Query)) continue;
		if(Horse.IsValid()) Horse->SetActorLocationAndRotation(Center,FRotator(0,Yaw,0),false,nullptr,ETeleportType::TeleportPhysics);
		else
		{
			FActorSpawnParameters Params;
			Params.Owner=Player;
			Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::DontSpawnIfColliding;
			Horse=GetWorld()->SpawnActor<ARidingHorse>(Center,FRotator(0,Yaw,0),Params);
		}
		if(Horse.IsValid() && Horse->Ready()){Notify(TEXT("F   Сесть верхом")); return;}
		if(Horse.IsValid()) Horse->Destroy();
	}
	Notify(TEXT("Для лошади нужна свободная площадка"));
}

void UFelixTraversal::RideOrLeave()
{
	if(State==EState::Ride)
	{
		State=EState::Stop;
		ClearMessage();
		return;
	}
	if(!CanStart()) return;
	const FVector Here=Player->GetActorLocation();
	TArray<FOverlapResult> Nearby;
	FCollisionQueryParams Query(SCENE_QUERY_STAT(FindMount),false,Player);
	GetWorld()->OverlapMultiByObjectType(Nearby,Here,FQuat::Identity,FCollisionObjectQueryParams(ECC_WorldDynamic),
		FCollisionShape::MakeSphere(197),Query);
	AActor* Best=nullptr;
	double Range=207;
	for(const auto& Entry:Nearby)
	{
		AActor* Candidate=Entry.GetActor();
		const auto* Pony=Cast<ARidingHorse>(Candidate);
		const auto* Cab=Cast<AStreetTraffic>(Candidate);
		if(!(Pony && Pony->Ready()) && !(Cab && Cab->HasCoachSeat())) continue;
		const FVector Target=Pony?Pony->Seat():Cab->Bench();
		const FVector Offset=Candidate->GetActorTransform().InverseTransformVectorNoScale(Here-Target);
		const double Dist=Offset.Size2D();
		if(Dist>=Range || FMath::Abs(Offset.X)>(Cab?85:110) || FMath::Abs(Offset.Z)>114) continue;
		auto Approach=Query;
		Approach.AddIgnoredActor(Candidate);
		if(GetWorld()->SweepTestByChannel(Here,Target,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeSphere(27),Approach)) continue;
		Range=Dist;
		Best=Candidate;
		Pose.Side=Offset.Y<0?-1:1;
	}
	if(!Best){Notify(TEXT("Подойдите сбоку к лошади или месту кучера"));return;}
	Mount=Best;
	if(auto* Cab=Cast<AStreetTraffic>(Best))
	{
		Pose.bCab=true;
		Cab->TakeReins();
		Cab->Horse->AddTickPrerequisiteComponent(this);
		PreviousCamera=Cab->Hull->GetCollisionResponseToChannel(ECC_Camera);
		Cab->Hull->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);
	}
	BeginAction(EState::Board);
	Player->SetActorEnableCollision(false);
}

bool UFelixTraversal::ExitPoint(FVector& Out)
{
	auto* Base=Mount.Get();
	if(!Base) return false;
	const auto* Cab=Cast<AStreetTraffic>(Base);
	const float Side=Cab?143:112;
	const FVector Floor=Base->GetActorLocation()-FVector(0,0,Cab?97:131);
	for(float S:{Pose.Side,-Pose.Side})
	{
		for(float X:{0.f,53.f,-53.f})
		{
			const auto Pos=Floor+Base->GetActorForwardVector()*(X-(Cab?71:0))+Base->GetActorRightVector()*(Side*S);
			if(!FreeFloor(Pos,Out)) continue;
			FCollisionQueryParams Query(SCENE_QUERY_STAT(ExitMount),false,Player);
			Query.AddIgnoredActor(Base);
			if(GetWorld()->SweepTestByChannel(Player->GetActorLocation(),Out,FQuat::Identity,ECC_Pawn,
				FCollisionShape::MakeSphere(36),Query)) continue;
			Pose.Side=S;
			return true;
		}
	}
	return false;
}

void UFelixTraversal::UpdateRide(float Dt)
{
	auto* Base=Mount.Get();
	auto* PC=Cast<APlayerController>(Player->GetController());
	if(!Base || !PC){Cancel();return;}
	auto* Pony=Cast<ARidingHorse>(Base);
	auto* Cab=Cast<AStreetTraffic>(Base);
	const bool Drive=State==EState::Ride && !PC->IsMoveInputIgnored() && (!Wounds || !Wounds->Busy());
	const auto Held=[&](FKey Key){return Drive && PC->IsInputKeyDown(Key);};
	const float Turn=int(Held(EKeys::D))-int(Held(EKeys::A));
	const float Throttle=int(Held(EKeys::W))-int(Held(EKeys::S));
	const bool Fast=Held(EKeys::LeftShift)||Held(EKeys::RightShift);
	if(Pony)
	{
		Pony->Ride(Dt,Throttle,Turn,Fast);
		Pose.Gallop=FMath::SmoothStep(0.f,960.f,FMath::Abs(Pony->Pace()));
	}
	else Cab->Drive(Dt,Throttle,Turn,Fast,!Drive || Held(EKeys::SpaceBar));
	Pose.Turn=FMath::FInterpTo(Pose.Turn,Turn,Dt,8.f);
	const FVector Bench=(Pony?Pony->Seat():Cab->Bench())+
		FVector(0,0,Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()-90);
	if(State==EState::Stop && (Pony?FMath::Abs(Pony->Pace())<1:Cab->Stopped()))
	{
		if(ExitPoint(End))
		{
			State=EState::Leave;
			Time=0;
		}
		else
		{
			State=EState::Ride;
			Notify(TEXT("Выход перекрыт. Выберите другое место"));
		}
	}
	Time+=Dt;
	const float U=FMath::Clamp(Time/(Pony?.85f:.67f),0.f,1.f);
	const bool Leaving=State==EState::Leave;
	const float T=State==EState::Board ? U : Leaving?1-U:1.f;
	Pose.Seat=FMath::SmoothStep(0.f,1.f,T);
	Pose.Swing=FMath::Square(FMath::Sin(UE_PI*T));
	const FVector P=FMath::Lerp(Leaving?End:Start,Bench,Pose.Seat)+FVector(0,0,Pose.Swing*(Pony?43:16));
	const float Yaw=Base->GetActorRotation().Yaw;
	Player->SetActorLocationAndRotation(P,FRotator(0,Yaw+(State==EState::Board?
		FMath::FindDeltaAngleDegrees(Yaw,PrevYaw)*(1-Pose.Seat):0),0));
	if(State==EState::Board && U>=1)
	{
		State=EState::Ride;
		ClearMessage();
	}
	if(Leaving && U>=1)
	{
		FVector Safe;
		if(ExitPoint(Safe))
		{
			Player->SetActorLocation(Safe);
			Finish();
		}
		else
		{
			State=EState::Board;
			Start=P;
			PrevYaw=Yaw;
			Time=0;
		}
	}
}

void UFelixTraversal::Finish()
{
	if(auto* Cab=Cast<AStreetTraffic>(Mount.Get()))
	{
		Cab->Park();
		Cab->Hull->SetCollisionResponseToChannel(ECC_Camera,PreviousCamera);
		Cab->Horse->RemoveTickPrerequisiteComponent(this);
	}
	if(auto* Pony=Cast<ARidingHorse>(Mount.Get())) Pony->Halt();
	if(State!=EState::Vault) Player->SetActorEnableCollision(true);
	Player->StopJumping();
	Player->ConsumeMovementInputVector();
	if(Player->GetCharacterMovement()->MovementMode==MOVE_None)
		Player->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
	Mount.Reset();
	Pose={};
	State=EState::Free;
	SetComponentTickEnabled(false);
	ClearMessage();
}

void UFelixTraversal::Cancel()
{
	if(!Active()) return;
	if(Mount.IsValid())
	{
		FVector Safe;
		if(ExitPoint(Safe)) Player->SetActorLocation(Safe);
		else Player->SetActorLocation(Start);
	}
	Finish();
}

void UFelixTraversal::TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Tick)
{
	Super::TickComponent(Dt,Type,Tick);
	if(!Active()) return;
	if(!Player->IsLocallyControlled()){Cancel();return;}
	if(FVector::DistSquared(Last,Player->GetActorLocation())>FMath::Square(90.))
	{
		Finish(); // External travel owns the new transform.
		return;
	}
	if(State==EState::Vault)
	{
		Time+=Dt;
		const float Target=FMath::Min(1.f,Time/Duration);
		FHitResult Hit;
		while(Pose.Vault<Target)
		{
			Pose.Vault=FMath::Min(Target,Pose.Vault+1.f/18);
			Player->SetActorLocation(VaultAt(Pose.Vault),true,&Hit);
			if(Hit.bBlockingHit) return;
		}
		if(Target>=1)
		{
			Finish();
			if(Player->GetLastMovementInputVector().SizeSquared2D()>.1)
				Player->GetCharacterMovement()->Velocity=Dir*FMath::Min(Speed,Player->GetCharacterMovement()->MaxWalkSpeed);
		}
	}
	else UpdateRide(Dt);
	Last=Player->GetActorLocation();
}
