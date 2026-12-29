#include "StreetTraffic.h"
#include "Animation/AnimSequence.h"
#include "Components/BoxComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Algo/BinarySearch.h"
#include "Camera/PlayerCameraManager.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"
#include "UObject/ConstructorHelpers.h"

AStreetTraffic::AStreetTraffic()
{
	PrimaryActorTick.bCanEverTick=true;
	static ConstructorHelpers::FObjectFinder<USoundWave> Beat(TEXT("/Game/Environment/Street1917/Transport/Motion/S_Hoof"));
	Hoof=Beat.Object;
	Hull=CreateDefaultSubobject<UBoxComponent>(TEXT("Hull"));
	SetRootComponent(Hull);
	Hull->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Hull->SetGenerateOverlapEvents(false);
	Hull->SetCanEverAffectNavigation(false);
	Hull->CanCharacterStepUpOn=ECB_No;
	Chassis=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Chassis"));
	Driver=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Driver"));
	FrontPair=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("FrontPair"));
	RearPair=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("RearPair"));
	FrontRight=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("FrontRight"));
	RearRight=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("RearRight"));
	Horse=CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Horse"));
	for (UMeshComponent* M:TArray<UMeshComponent*>{Chassis.Get(),Driver.Get(),FrontPair.Get(),RearPair.Get(),FrontRight.Get(),RearRight.Get(),Horse.Get()})
	{
		M->SetupAttachment(Hull);
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetCanEverAffectNavigation(false);
		M->SetGenerateOverlapEvents(false);
	}
	Horse->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
}

void AStreetTraffic::BeginPlay()
{
	Super::BeginPlay();
	Mark.Reset();
	Mark.Add(0.);
	for(int32 I=0;I<Lane.Num();++I)
	{
		Mark.Add(Mark.Last()+FVector::Dist2D(Lane[I],Lane[(I+1)%Lane.Num()]));
	}
	if(Lane.Num()<8 || Mark.Last()<1500 || !Chassis->GetStaticMesh())
	{
		SetActorEnableCollision(false);
		SetActorHiddenInGame(true);
		SetActorTickEnabled(false);
		UE_LOG(LogTemp,Error,TEXT("Street route is incomplete %s"),*GetName());
		return;
	}
	HalfLength=Hull->GetScaledBoxExtent().X;
	Distance=StartAt;
	if(Stride)
	{
		Horse->PlayAnimation(Stride,true);
		Horse->SetPlayRate(0.f);
		Horse->AddTickPrerequisiteActor(this);
	}
	bReport=FParse::Param(FCommandLine::Get(),TEXT("StreetAudit"));
	Place();
}
FVector AStreetTraffic::Sample(double S) const
{
	const double Size=Mark.Last();
	S=FMath::Fmod(S,Size);
	if(S<0) S+=Size;
	const int32 I=FMath::Clamp(Algo::UpperBound(Mark,S)-1,0,Lane.Num()-1);
	return FMath::Lerp(Lane[I],Lane[(I+1)%Lane.Num()],(S-Mark[I])/FMath::Max(.01,Mark[I+1]-Mark[I]));
}
void AStreetTraffic::Place()
{
	const FVector Aim=Sample(Distance+HalfLength)-Sample(Distance-HalfLength);
	const float Pitch=FMath::Clamp(float(Aim.Rotation().Pitch),-5.f,5.f);
	const FRotator Heading(Pitch,Aim.Rotation().Yaw,0);
	const FVector Center=Sample(Distance)+Heading.RotateVector(FVector(0,0,Hull->GetScaledBoxExtent().Z+4.));
	SetActorLocationAndRotation(Center,Heading,false,nullptr,ETeleportType::None);
	// Steer along the curvature at the axle, using each vehicle's actual wheelbase.
	const auto Tangent=[this](double Axle)
	{
		return (Sample(Distance+Axle+80.)-Sample(Distance+Axle-80.)).Rotation().Yaw;
	};
	const float Steer=FMath::Clamp(float(FMath::FindDeltaAngleDegrees(Tangent(RearOffset),Tangent(FrontOffset))),-28.f,28.f);
	Roll(Steer);
}

void AStreetTraffic::Roll(float Steer)
{
	const FRotator Front(-FMath::RadiansToDegrees(FMath::Fmod(Travelled/FrontRadius,2.*PI)),Steer,0);
	const FRotator Rear(-FMath::RadiansToDegrees(FMath::Fmod(Travelled/RearRadius,2.*PI)),0,0);
	FrontPair->SetRelativeRotation(Front);
	RearPair->SetRelativeRotation(Rear);
	if(FrontRight->GetStaticMesh())
	{
		FrontRight->SetRelativeRotation(Front);
		RearRight->SetRelativeRotation(Rear);
	}
	if(Stride) Horse->SetPosition(Stride->GetPlayLength()*(Travelled/126.-FMath::FloorToDouble(Travelled/126.)),false);
}

float AStreetTraffic::Clearance(float Range) const
{
	// Look along the next chord. Only moving obstacles can enter an already surveyed road.
	const FVector Ext=Hull->GetScaledBoxExtent();
	const FVector Start=GetActorLocation()+GetActorForwardVector()*(HalfLength-24.f);
	const FVector End=Sample(Distance+HalfLength+Range)+FVector(0,0,Ext.Z+4.);
	FCollisionObjectQueryParams Types;
	for(ECollisionChannel Channel:{ECC_Pawn,ECC_Vehicle,ECC_PhysicsBody,ECC_WorldDynamic}) Types.AddObjectTypesToQuery(Channel);
	FHitResult Hit;
	FCollisionQueryParams Query(SCENE_QUERY_STAT(StreetClearance),false,this);
	if(GetWorld()->SweepSingleByObjectType(Hit,Start,End,GetActorQuat(),Types,FCollisionShape::MakeBox(FVector(24,Ext.Y+13,Ext.Z-12)),Query))
		return FMath::Max(0.f,Hit.Distance-22.f);
	return Range;
}
bool AStreetTraffic::HasCoachSeat() const
{
	return Stride && !IsHidden() && !bControlled && (ActorHasTag(TEXT("Victoria")) || ActorHasTag(TEXT("Dray")));
}

FVector AStreetTraffic::Bench() const
{
	return Driver->GetComponentLocation();
}

void AStreetTraffic::TakeReins()
{
	if(!HasCoachSeat()) return;
	SetActorTickEnabled(false);
	bControlled=true;
	Driver->SetHiddenInGame(true);
	Speed=Steering=0;
	Roll(0);
}

void AStreetTraffic::Park()
{
	// An off-route wagon must never jump back to its old spline distance.
	SetActorTickEnabled(false);
	bControlled=false;
	Speed=Steering=0;
	Roll(0);
}

bool AStreetTraffic::Advance(float Step,float Yaw)
{
	const FRotator Facing(0,Yaw,0);
	const FVector Old=GetActorLocation();
	const FVector Rear=Old+GetActorForwardVector()*RearOffset;
	const FVector Center=Rear+Facing.Vector()*(Step-RearOffset);
	const FVector Ext=Hull->GetScaledBoxExtent();
	FCollisionQueryParams Query(SCENE_QUERY_STAT(CoachGround),false,this);
	double Low=DBL_MAX,High=-DBL_MAX;
	// Both wheel tracks and the draft horse need support before moving the hull.
	for(float X:{RearOffset,FrontOffset,170.f})
	{
		for(float Side:{-1.f,1.f})
		{
			const auto Pos=Center+Facing.RotateVector(FVector(X,Side*(X>0?24:72),-Ext.Z-4));
			FHitResult Hit;
			if(!GetWorld()->LineTraceSingleByChannel(Hit,Pos+FVector(0,0,23),Pos-FVector(0,0,25),ECC_Pawn,Query)
				|| !Hit.IsValidBlockingHit() || Hit.ImpactNormal.Z<.89 || !Hit.GetComponent()
				|| Hit.GetComponent()->GetCollisionObjectType()!=ECC_WorldStatic) return false;
			Low=FMath::Min(Low,Hit.ImpactPoint.Z);
			High=FMath::Max(High,Hit.ImpactPoint.Z);
		}
	}
	if(High-Low>17) return false;
	const FVector Next(Center.X,Center.Y,High+Ext.Z+4);
	if(GetWorld()->OverlapBlockingTestByChannel(Next+FVector(0,0,16),Facing.Quaternion(),ECC_Pawn,
		FCollisionShape::MakeBox(Ext+FVector(0,0,15)),Query)) return false;
	FHitResult Hit;
	SetActorLocationAndRotation(Next,Facing,true,&Hit);
	const double Moved=FVector::Dist2D(Rear,GetActorLocation()+GetActorForwardVector()*RearOffset);
	const double Before=Travelled;
	Travelled+=FMath::Sign(Step)*Moved;
	if(Hoof && FMath::FloorToInt(Before/31.5)!=FMath::FloorToInt(Travelled/31.5))
		UGameplayStatics::PlaySoundAtLocation(this,Hoof,Horse->GetComponentLocation(),.49f,.95f);
	return !Hit.bBlockingHit;
}

void AStreetTraffic::Drive(float Delta,float Throttle,float Turn,bool Fast,bool Brake)
{
	if(!bControlled) return;
	const float Target=Brake?0.f:Throttle*(Throttle<0?88.f:Fast?315.f:185.f);
	if(!Speed && !Target && !Steering && !Turn) return;
	float Remaining=FMath::Min(MaxDriveDelta,Delta);
	while(Remaining>0)
	{
		const float Dt=FMath::Min(.05f,Remaining);
		Remaining-=Dt;
		Steering=FMath::FInterpConstantTo(Steering,Turn*26.f,Dt,74.f);
		Speed=FMath::FInterpConstantTo(Speed,Target,Dt,Brake?490.f:!Throttle?275.f:151.f);
		if(!Speed) continue;
		const float Step=Speed*Dt;
		const float DeltaYaw=FMath::RadiansToDegrees(Step*FMath::Tan(FMath::DegreesToRadians(Steering))/
			FMath::Max(1.f,FrontOffset-RearOffset));
		if(!Advance(Step,GetActorRotation().Yaw+DeltaYaw)){Speed=0; break;}
	}
	Roll(Steering);
}

void AStreetTraffic::Tick(float Dt)
{
	Super::Tick(Dt);
	const APlayerCameraManager* Cam=UGameplayStatics::GetPlayerCameraManager(this,0);
	const double Range2=Cam?FVector::DistSquared(Cam->GetCameraLocation(),GetActorLocation()):0;
	// Never teleport across a pedestrian after a hitch. Slow distant traffic smoothly.
	const float Rate=Range2>FMath::Square(40000.)?.20f:(Range2>FMath::Square(15000.)?.05f:0.f);
	if(Rate!=GetActorTickInterval()) SetActorTickInterval(Rate);
	Dt=FMath::Min(Dt,FMath::Max(.085f,Rate));
	const float Bend=FMath::Abs(FMath::FindDeltaAngleDegrees(float(GetActorRotation().Yaw),float((Sample(Distance+500)-Sample(Distance+220)).Rotation().Yaw)));
	const float Limit=Cruise*FMath::GetMappedRangeValueClamped(FVector2D(6,42),FVector2D(1,.52),Bend);
	const float Brake=Stride?235.f:470.f;
	const float Free=Clearance(150+Speed*.28f+FMath::Square(Speed)/(2.f*Brake));
	const float Safe=FMath::Sqrt(FMath::Max(0.f,2*Brake*(Free-28)));
	Speed=FMath::FInterpConstantTo(Speed,FMath::Min(Limit,Safe),Dt,Safe<Speed?Brake:135.f);
	const double Step=FMath::Min(Speed*Dt,Free);
	if(Step>.001)
	{
		constexpr double HoofSpacing=126./4.;
		const int32 Beat=FMath::FloorToInt((Travelled+Step)/HoofSpacing);
		if(Stride && Hoof && Range2<9000000. && Beat!=FMath::FloorToInt(Travelled/HoofSpacing))
		{
			const float Volume=FMath::Square(1.f-float(FMath::Sqrt(Range2))/3000.f);
			UGameplayStatics::PlaySoundAtLocation(this,Hoof,Horse->GetComponentLocation(),
				Volume*(Beat%2?.54f:.73f),.92f+.035f*(Beat%4));
		}
		Travelled+=Step;
		Distance=FMath::Fmod(Distance+Step,Mark.Last());
		Place();
	}
	if(bReport && (NextReport-=Dt)<=0.f)
	{
		NextReport=5.f;
		UE_LOG(LogTemp,Display,TEXT("DriveAudit %s road=%.1f travel=%.1f speed=%.1f free=%.1f"),*Chassis->GetStaticMesh()->GetName(),Distance,Travelled,Speed,Free);
	}
}
