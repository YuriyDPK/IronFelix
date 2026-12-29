#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "FelixTraversal.h"
#include "../Combat/FelixWounds.h"
#include "../Combat/WeaponInventory.h"
#include "../World/StreetTraffic.h"
#include "../World/RidingHorse.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/DamageType.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "UnrealClient.h"

namespace FelixField
{
struct FRoute
{
	int32 Step=0;
	double LandedAt=-1,Since=0,Deadline=FPlatformTime::Seconds()+180;
	float OriginalSpeed=0;
	FVector Origin{},Saved{},Start{};
	FRotator Yaw{};
	TWeakObjectPtr<AStreetTraffic> Cab,Dray;
	float Heading=0,Simulated=0;
	int32 StreetFrames=0;
	bool bDray=false;
	TWeakObjectPtr<ARidingHorse> Horse;
	TWeakObjectPtr<AActor> Rail,Roof;
	TArray<TWeakObjectPtr<AActor>> Fixtures;
	TArray<double> Frames;
	TSet<FString> Captured;
	double Frame=0;
	bool VaultPose=false, Jump=false;

	AActor* Block(UWorld* World,FVector At,FVector Size)
	{
		auto* A=World->SpawnActor<AStaticMeshActor>(At,FRotator::ZeroRotator);
		auto* Cube=A->GetStaticMeshComponent();
		Cube->SetMobility(EComponentMobility::Movable);
		Cube->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
		Cube->SetCollisionProfileName(TEXT("BlockAllDynamic"));
		Cube->SetCollisionObjectType(ECC_WorldStatic);
		Cube->SetCanEverAffectNavigation(false);
		Cube->SetWorldScale3D(Size/100.);
		Fixtures.Add(A);
		return A;
	}
	void Capture(FString Name)
	{
		FString Dir;
		if(Captured.Contains(Name) || !FParse::Value(FCommandLine::Get(),TEXT("FelixRideShots="),Dir))return;
		Captured.Add(Name);
		FScreenshotRequest::RequestScreenshot(Dir/(Name+TEXT(".png")),true,false);
	}
};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFelixFieldTest,"IronFelix.Gameplay.FieldActions",
	EAutomationTestFlags::ClientContext | EAutomationTestFlags::EngineFilter)

bool FFelixFieldTest::RunTest(const FString& Parameters)
{
	auto R=MakeShared<FelixField::FRoute>();
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this,R]()
	{
		UWorld* World=GEngine->GetCurrentPlayWorld();
		auto* PC=World?World->GetFirstPlayerController():nullptr;
		auto* P=PC?PC->GetCharacter():nullptr;
		if(!P || !World->GetMapName().EndsWith(TEXT("Petrograd_Blockout")))
		{
			AddError(TEXT("Requires Petrograd_Blockout -game and a possessed character"));
			return true;
		}
		auto* Move=P->GetCharacterMovement();
		auto* Travel=P->FindComponentByClass<UFelixTraversal>();
		auto* Bag=P->FindComponentByClass<UWeaponInventory>();
		auto* Wounds=P->FindComponentByClass<UFelixWounds>();
		if(!Travel || !Bag || !Wounds){AddError(TEXT("Missing field components")); return true;}
		const double Now=World->GetTimeSeconds(), T=Now-R->Since;
		const FVector Here=P->GetActorLocation();
		const double Clock=FPlatformTime::Seconds();
		if(R->Step>0 && R->Frame>0) R->Frames.Add((Clock-R->Frame)*1000);
		R->Frame=Clock;
		auto Key=[&](FKey K,bool Down){PC->InputKey(FInputKeyEventArgs::CreateSimulated(K,Down?IE_Pressed:IE_Released,Down?1.f:0.f));};
		auto Tap=[&](FKey K){Key(K,true);Key(K,false);};
		auto Next=[&](){
			UE_LOG(LogTemp,Display,TEXT("FieldActions step=%d dt=%.2f hp=%.1f pos=%s %s"),R->Step,T,Wounds->HitPoints(),*Here.ToString(),*Travel->Hint());
			R->Since=Now;++R->Step;
		};
		auto End=[&](const TCHAR* Error)
		{
			if(Error) AddError(FString::Printf(TEXT("FieldActions step=%d %s at %s (%s)"),R->Step,Error,*Here.ToString(),*Travel->Hint()));
			for(auto K:{EKeys::W,EKeys::D,EKeys::LeftShift,EKeys::SpaceBar,EKeys::RightMouseButton})Key(K,false);
			Travel->Cancel();
			if(R->Cab.IsValid()) R->Cab->Park();
			Bag->Suspend();
			for(auto A:R->Fixtures) if(A.IsValid()) A->Destroy();
			if(R->Horse.IsValid()) R->Horse->Destroy();
			if(R->Step>0) P->TeleportTo(R->Saved,R->Yaw);
			if(R->Frames.Num())
			{
				R->Frames.Sort();
				UE_LOG(LogTemp,Display,TEXT("FieldActions frames=%d median=%.2fms p95=%.2fms"),R->Frames.Num(),
					R->Frames[R->Frames.Num()/2],R->Frames[R->Frames.Num()*95/100]);
			}
			return true;
		};
		if(Clock>R->Deadline || (R->Step>0 && T>18)) return End(TEXT("timeout"));
		switch(R->Step)
		{
		case 0:
			if(Now<1 || !Move->IsMovingOnGround()) break;
			R->Saved=Here; R->Yaw=P->GetActorRotation(); R->OriginalSpeed=Move->MaxWalkSpeed;
			for(TActorIterator<AStreetTraffic> It(World);It;++It)
			{
				if(!It->HasCoachSeat()) continue;
				if(It->ActorHasTag(TEXT("Victoria"))) R->Cab=*It;
				if(It->ActorHasTag(TEXT("Dray"))) R->Dray=*It;
			}
			Tap(EKeys::Two); Key(EKeys::RightMouseButton,true); Next();break;
		case 1:
			if(T<.55) break;
			if(Bag->Selected()!=1 || !Bag->IsAiming())return End(TEXT("revolver aim"));
			R->Capture(TEXT("Aim")); Tap(EKeys::LeftMouseButton); Next();break;
		case 2:
			if(T<.34)break;
			if(Bag->Items()[1].Loaded!=6)return End(TEXT("single shot"));
			Key(EKeys::RightMouseButton,false);Tap(EKeys::R);Next();break;
		case 3:
			if(T>.08 && T<.68)PC->SetControlRotation(FRotator(-7,76,0));
			if(T<.72)break;
			if(Bag->ReloadProgress()<=0)return End(TEXT("reload not started"));
			R->Capture(TEXT("Reload"));
			UGameplayStatics::ApplyDamage(P,44,nullptr,R->Cab.Get(),UDamageType::StaticClass());
			if(Wounds->HitPoints()!=56 || Move->MaxWalkSpeed>=R->OriginalSpeed || Bag->ReloadProgress()>=0)
				return End(TEXT("injury or interrupted load"));
			Next();break;
		case 4:
			if(T>.1) R->Capture(TEXT("Injury"));
			if(T<.7) break;
			Tap(EKeys::B);Next();break;
		case 5:
			if(T>.84) R->Capture(TEXT("Aid"));
			if(T<2.8) break;
			if(Wounds->HitPoints()!=100 || Move->MaxWalkSpeed!=R->OriginalSpeed || Bag->Items()[1].Loaded!=6)
				return End(TEXT("bandage, speed or ammunition conservation"));
			PC->SetControlRotation(FRotator(0,0,0));
			Tap(EKeys::Three);Next();break;
		case 6:
			if(T<.25) break;
			Tap(EKeys::LeftMouseButton);Next();break;
		case 7:
			if(T<.57)break;
			if(Bag->Items()[2].Loaded!=4)return End(TEXT("rifle shot"));
			R->Capture(TEXT("Bolt"));
			Tap(EKeys::R);Next();break;
		case 8:
			if(T<3.12) break;
			if(Bag->Items()[2].Loaded!=5 || Bag->Items()[2].Reserve!=19)return End(TEXT("rifle reload"));
			Bag->Suspend();
			// A temporary rail and ceiling at spawn. Never save a level or change a city actor package.
			// Leave the permanent InteractionTestActor at X=215 outside the landing footprint.
			R->Origin=Here-FVector(0,330,0);
			if(!P->TeleportTo(R->Origin,FRotator::ZeroRotator)) return End(TEXT("fixture placement"));
			PC->SetControlRotation(FRotator(-12,64,0));
			{
				const FVector Foot=R->Origin-FVector(0,0,P->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+2);
				R->Rail=R->Block(World,Foot+FVector(105,0,41),FVector(42,255,82));
				R->Roof=R->Block(World,Foot+FVector(110,0,240),FVector(120,250,10));
			}
			Next();break;
		case 9:
			if(T<.18)break;
			Travel->TryVault();
			if(Travel->Active())return End(TEXT("unsafe vault through roof"));
			R->Roof->Destroy();
			Next();break;
		case 10:
			if(T<.2)break;
			Key(EKeys::SpaceBar,true);Next();break;
		case 11:
			if(T>.08 && PC->IsInputKeyDown(EKeys::SpaceBar)) Key(EKeys::SpaceBar,false);
			if(!R->VaultPose && Travel->Sample().Vault>.25 && Travel->Sample().Vault<.8)
			{
				const FVector Pelvis=P->GetMesh()->GetSocketLocation(TEXT("Hips"));
				UE_LOG(LogTemp,Display,TEXT("FieldActions vault phase=%.2f rise=%.2f hipOffset=%.2f"),Travel->Sample().Vault,
					Here.Z-R->Origin.Z,FVector::Dist2D(Pelvis,Here));
				if(Here.Z-R->Origin.Z<70 || FVector::Dist2D(Pelvis,Here)>42)return End(TEXT("vault capsule or hip drift"));
				R->VaultPose=true;
				R->Capture(TEXT("Vault"));
			}
			if(T<1.34)break;
			if(!R->VaultPose || Here.X-R->Origin.X<160 || !Move->IsMovingOnGround() || Travel->Active())
				AddError(TEXT("vault or landing"));
			R->Rail->Destroy();
			Key(EKeys::SpaceBar,true);Next();break;
		case 12:
			if(T>.1 && PC->IsInputKeyDown(EKeys::SpaceBar)) Key(EKeys::SpaceBar,false);
			R->Jump|=Move->IsFalling() && Move->Velocity.Z>0;
			if(T<1.4)break;
			if(!R->Jump || !Move->IsMovingOnGround() || Wounds->HitPoints()!=100)AddError(TEXT("ordinary jump"));
			if(!P->TeleportTo(R->Saved,FRotator::ZeroRotator)) return End(TEXT("horse approach"));
			PC->SetControlRotation(FRotator(-8,77,0));
			Tap(EKeys::H);Next();break;
		case 13:
			if(T<.3) break;
			for(TActorIterator<ARidingHorse> It(World);It;++It)
			{
				if(R->Horse.IsValid()) return End(TEXT("duplicate horse"));
				R->Horse=*It;
			}
			if(!R->Horse.IsValid() || !R->Horse->Ready())
			{
				AddError(TEXT("loose horse spawn"));
				R->Step=16;break;
			}
			R->Start=R->Horse->GetActorLocation();
			Tap(EKeys::F);Next();break;
		case 14:
			if(T<1.12)break;
			if(Travel->Sample().Seat<.99 || Travel->Sample().bCab || P->GetActorEnableCollision())
			{
				AddError(TEXT("mount"));
				R->Step=16;break;
			}
			R->Capture(TEXT("Ride"));
			Key(EKeys::W,true);Key(EKeys::LeftShift,true);Next();break;
		case 15:
			if(T>1.3) R->Capture(TEXT("Gallop"));
			if(T<2.05 || (T<3.1 && R->Horse->Pace()<920)) break;
			UE_LOG(LogTemp,Display,TEXT("FieldActions horse speed=%.1f travel=%.1f"),R->Horse->Pace(),FVector::Dist2D(R->Horse->GetActorLocation(),R->Start));
			if(R->Horse->Pace()<750 || Travel->Sample().Gallop<.8) AddError(TEXT("gallop"));
			Key(EKeys::W,false); Key(EKeys::LeftShift,false); Tap(EKeys::F);Next();break;
		case 16:
			if(T<2.7) break;
			if(Travel->Active() || !P->GetActorEnableCollision() || !Move->IsMovingOnGround())
				return End(TEXT("dismount"));
			if(!R->Cab.IsValid()) return End(TEXT("missing Victoria"));
			R->Cab->SetActorTickEnabled(false); Next();break;
		case 17:
			P->SetActorLocationAndRotation(R->Cab->Bench()+R->Cab->GetActorRightVector()*148+FVector(0,0,65),
				R->Cab->GetActorRotation(),false,nullptr,ETeleportType::TeleportPhysics);
			PC->SetControlRotation(FRotator(-9,R->Cab->GetActorRotation().Yaw+85,0));
			R->StreetFrames=0;
			Next();break;
		case 18:
			// Do not measure the driver input during the transfer into a new WP sector.
			if(!Move->IsMovingOnGround()) break;
			++R->StreetFrames;
			if(T<1.2 || R->StreetFrames<30) break;
			R->Start=R->Cab->GetActorLocation();
			R->Heading=R->Cab->GetActorRotation().Yaw;
			Tap(EKeys::F);Next();break;
		case 19:
			if(T<1) break;
			if(!Travel->Sample().bCab || Travel->Sample().Seat<.99 || FVector::Dist(Here,R->Cab->Bench())>12 ||
				FVector::Dist2D(R->Start,R->Cab->GetActorLocation())>1 || !R->Cab->Driver->bHiddenInGame)
				return End(TEXT("driver seat"));
			R->Simulated=0; Key(EKeys::W,true);Key(EKeys::D,true);Next();break;
		case 20:
			// Compare the same amount of drive time on Metal and on a headless client.
			R->Simulated+=FMath::Min(World->GetDeltaSeconds(),AStreetTraffic::MaxDriveDelta);
			if(R->Simulated<.49f && T<3)break;
			R->Simulated=0; Key(EKeys::D,false); Next();break;
		case 21:
			R->Simulated+=FMath::Min(World->GetDeltaSeconds(),AStreetTraffic::MaxDriveDelta);
			if(R->Simulated<1.17f && T<4) break;
			UE_LOG(LogTemp,Display,TEXT("FieldActions dray=%d driven=%.1f turn=%.2f"),R->bDray,FVector::Dist2D(R->Start,R->Cab->GetActorLocation()),
				FMath::FindDeltaAngleDegrees(R->Heading,float(R->Cab->GetActorRotation().Yaw)));
			if(FVector::Dist2D(R->Start,R->Cab->GetActorLocation())<70 ||
				FMath::Abs(FMath::FindDeltaAngleDegrees(R->Heading,float(R->Cab->GetActorRotation().Yaw)))<1.f)
				AddError(TEXT("coach control"));
			R->Capture(R->bDray?TEXT("Dray"):TEXT("Coach"));
			R->Start=R->Cab->GetActorLocation();
			Key(EKeys::SpaceBar,true);Next();break;
		case 22:
			// Brake against held throttle. Bound stopping distance even across a streaming hitch.
			if(T<.62 || (T<2 && !R->Cab->Stopped())) break;
			Key(EKeys::W,false);Key(EKeys::SpaceBar,false);
			UE_LOG(LogTemp,Display,TEXT("FieldActions stoppingDistance=%.1f"),FVector::Dist2D(R->Start,R->Cab->GetActorLocation()));
			if(!R->Cab->Stopped() || FVector::Dist2D(R->Start,R->Cab->GetActorLocation())>42)
				return End(TEXT("coach brake"));
			R->Start=R->Cab->GetActorLocation();
			Tap(EKeys::F);Next();break;
		case 23:
			if(T<2 || (T<3 && Travel->Active())) break;
			if(Travel->Active() || !P->GetActorEnableCollision() || !Move->IsMovingOnGround() || Travel->IsComponentTickEnabled() || FVector::Dist(R->Start,R->Cab->GetActorLocation())>1)
				return End(TEXT("cab exit or idle tick"));
			if(!R->bDray)
			{
				if(!R->Dray.IsValid()) return End(TEXT("missing dray"));
				R->bDray=true;
				R->Cab=R->Dray;
				R->Cab->SetActorTickEnabled(false);
				R->Step=17; R->Since=Now;
				break;
			}
			// A real landing reports pre-impact velocity, unlike the ordinary jump above.
			// Stay in the loaded street cell for this drop, independent of World Partition travel.
			if(!P->SetActorLocation(Here+FVector(0,0,500),false,nullptr,ETeleportType::TeleportPhysics))
				return End(TEXT("drop placement"));
			Move->SetMovementMode(MOVE_Falling);
			Move->Velocity=FVector(0,0,-300);
			Next();break;
		case 24:
			if(!Move->IsMovingOnGround())break;
			if(R->LandedAt<0)
			{
				R->LandedAt=Now;
				UE_LOG(LogTemp,Display,TEXT("FieldActions hardLanding hp=%.1f"),Wounds->HitPoints());
				if(Wounds->HitPoints()>=100 || Wounds->HitPoints()<=0)return End(TEXT("hard landing damage"));
			}
			// First aid is locked out for the hit reaction. Start the clock at contact.
			if(Now-R->LandedAt<.64)break;
			Wounds->Bandage();
			if(Wounds->Progress()<0)return End(TEXT("treatment start"));
			UGameplayStatics::ApplyDamage(P,120,nullptr,nullptr,UDamageType::StaticClass());
			if(Wounds->Progress()>=0 || Wounds->HitPoints()!=0 || Move->MaxWalkSpeed!=0)return End(TEXT("stagger"));
			Next();break;
		case 25:
			if(T<3.25) break;
			if(Wounds->HitPoints()!=20 || Wounds->Busy() || Move->MaxWalkSpeed<=0 || Move->MaxWalkSpeed>=R->OriginalSpeed)
				return End(TEXT("stagger recovery"));
			Next();return End(nullptr);
		}
		return false;
	}));
	return true;
}

#endif
