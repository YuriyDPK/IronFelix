#include "CityTravel.h"
#include "CityMap.h"
#include "CityLoading.h"
#include "../Vehicles/DriveableCar.h"
#include "../Vehicles/VehicleSetup.h"
#include "../Vehicles/VehicleSuspension.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "NavigationSystem.h"
#include "PhysicsEngine/BodyInstance.h"
#include "WorldPartition/WorldPartitionSubsystem.h"
#include "LevelInstance/LevelInstanceSubsystem.h"

FCityTravel::FCityTravel(APawn& Traveller, const FCityMap& Map, FVector2D Goal)
	: Pawn(&Traveller), Plan(Map), Focus(Goal), Started(FPlatformTime::Seconds())
{
	if (Goal.ContainsNaN() || (Goal-Map.Origin).GetAbsMax()>=Map.Span*.5) return;
	const bool Driving=Traveller.IsA<ADriveableCar>();
	const double Range=SearchRadius(Driving);
	auto Add=[&](FVector2D P, FRotator R)
	{
		const double D=(P-Goal).Size();
		if (D<=Range && Plan.IsOpen(P)) Sites.Add({P,R,D});
	};
	if (!Driving)
	{
		Add(Goal,Traveller.GetActorRotation());
		// A recessed entrance (e.g. Smolny) can leave a narrow landing between
		// the portico and the street. Sample it before expanding past 15 m.
		for(double R:{1.,2.,4.,7.,11.,13.,14.,14.9,16.,22.,30.,40.,55.,75.,100.})
			for(int I=0;I<32;++I) Add(Goal+FVector2D(R,0).GetRotated(I*11.25),Traveller.GetActorRotation());
	}
	for (const auto& Road:Plan.Streets)
	{
		const auto Axis=Road.B-Road.A;
		const double Length=Axis.Size();
		if (Length<.1) continue;
		const auto Dir=Axis/Length;
		const double T=FMath::Clamp((Goal-Road.A)|Dir,0.,Length);
		if ((Road.A+T*Dir-Goal).Size()>Range)continue;
		const FRotator R=Driving?FCityMap::ToWorld(Dir).Rotation():Traveller.GetActorRotation();
		for (double Offset:{0.,-4.,4.,-10.,10.,-20.,20.})
			if (T+Offset>=0 && T+Offset<=Length)Add(Road.A+(T+Offset)*Dir,R);
	}
	if (Sites.IsEmpty())return;
	Sites.Sort([](const FSite& A,const FSite& B){return A.Distance<B.Distance;});
	if(Driving)Focus=Sites[0].Point;
	Partition=Traveller.GetWorld()->GetSubsystem<UWorldPartitionSubsystem>();
	if (Partition.IsValid())Partition->RegisterStreamingSourceProvider(this);
}

FCityTravel::~FCityTravel()
{
	if (Partition.IsValid()) Partition->UnregisterStreamingSourceProvider(this);
}

const UObject* FCityTravel::GetStreamingSourceOwner() const {return Pawn.Get();}

bool FCityTravel::GetStreamingSource(FWorldPartitionStreamingSource& Source) const
{
	if(!Pawn.IsValid()) return false;
	Source=FWorldPartitionStreamingSource(TEXT("IronMapTravel"),FCityMap::ToWorld(Focus),FRotator::ZeroRotator,
		EStreamingSourceTargetState::Activated,false,EStreamingSourcePriority::High,false);
	Source.bUseVelocityContributionToCellsSorting=false;
	return true;
}

bool FCityTravel::Ground(const FVector& XY, FHitResult& Hit) const
{
	if (!Plan.IsOpen(FCityMap::ToMap(XY))) return false;
	const ECollisionChannel Channel=Pawn->IsA<ADriveableCar>()?ECC_Vehicle:ECC_Pawn;
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(PlanSurface),false,Pawn.Get());
	const FVector Base(XY.X,XY.Y,0);
	if(!Pawn->GetWorld()->LineTraceSingleByChannel(Hit,Base+FVector(0,0,18000),Base-FVector(0,0,150),
		Channel,Query) || !Hit.IsValidBlockingHit() || !Hit.GetActor() || Hit.ImpactNormal.Z<.94) return false;
	// A thin pedestrian finish may sit on top of a permanent deck. At Smolny the
	// portico path is 20 cm above the pad. Validate the substrate independently,
	// without replacing the actual walking surface in Hit. Never land on a tree.
	const AActor* Foundation=Hit.GetActor();
	if (Channel==ECC_Pawn && Foundation->ActorHasTag(TEXT("SMI17")) &&
		Foundation->ActorHasTag(TEXT("WinterPaths_Shell")))
	{
		FCollisionQueryParams Below=Query;
		Below.AddIgnoredActor(Foundation);
		FHitResult Pad;
		if (!Pawn->GetWorld()->LineTraceSingleByChannel(Pad,Hit.ImpactPoint+FVector(0,0,1),
			Hit.ImpactPoint-FVector(0,0,24),Channel,Below) || !Pad.IsValidBlockingHit() ||
			!Pad.GetActor() || Pad.ImpactNormal.Z<.94 || Pad.ImpactPoint.Z>Hit.ImpactPoint.Z) return false;
		Foundation=Pad.GetActor();
	}
	// Only the permanently loaded land and decks in Scripts/Streaming/infill_policy.py.
	// A roof, distant proxy, prop or water surface cannot serve as a floor.
	static const TSet<FString> Decks={TEXT("Shore"),TEXT("IRoad"),TEXT("EEast"),TEXT("EWest"),TEXT("CEast"),
		TEXT("CWest"),TEXT("PQuay"),TEXT("FVolynGround"),TEXT("Bridge"),TEXT("I04"),TEXT("I12"),
		TEXT("C12"),TEXT("C13"),TEXT("C14"),TEXT("D15"),TEXT("D16"),TEXT("D17"),TEXT("D18"),
		TEXT("D19"),TEXT("D20"),TEXT("FExtBBridge"),TEXT("FExtCBridge")};
	for (FName Tag:Foundation->Tags)
	{
		FString Key=Tag.ToString();
		if(!Key.RemoveFromStart(TEXT("NEV_ID_"))) continue;
		if(Decks.Contains(Key) || Key.StartsWith(TEXT("FPad")) || Key.StartsWith(TEXT("DGround")) ||
			Key.StartsWith(TEXT("DApproach")) || Key.StartsWith(TEXT("FExtPBridge")) || Key.StartsWith(TEXT("FExtVBridge")))return true;
	}
	return false;
}

bool FCityTravel::PlaceCar(ADriveableCar& Car,FVector Floor,FRotator Facing) const
{
	auto* Box=Cast<UBoxComponent>(Car.GetRootComponent());
	auto* Suspension=Car.FindComponentByClass<UVehicleSuspension>();
	if(!Box || !Box->IsSimulatingPhysics() || !Suspension || Suspension->RestMounts().Num()!=4 || !Car.VehicleSetup)return false;
	const auto& Setup=*Car.VehicleSetup;
	float Low=BIG_NUMBER,High=-BIG_NUMBER;
	for(const auto& Mount:Suspension->RestMounts())
	{
		FHitResult Hit;
		if (!Ground(Floor+Facing.RotateVector(Mount),Hit)) return false;
		const float Z=Hit.ImpactPoint.Z+Setup.Radius-Mount.Z;
		Low=FMath::Min(Low,Z);High=FMath::Max(High,Z);
	}
	if(High-Low>Setup.Travel*.65f) return false;
	Floor.Z=High+2;
	const FVector Size=Box->GetScaledBoxExtent()+FVector(12,12,0);
	if(Car.GetWorld()->OverlapBlockingTestByChannel(Floor,Facing.Quaternion(),ECC_Vehicle,
		FCollisionShape::MakeBox(Size),FCollisionQueryParams(SCENE_QUERY_STAT(PlanCar),false,&Car)))return false;
	if(!Car.SetActorLocationAndRotation(Floor,Facing,false,nullptr,ETeleportType::TeleportPhysics)) return false;
	Box->SetPhysicsLinearVelocity(FVector::ZeroVector);
	Box->SetPhysicsAngularVelocityInRadians(FVector::ZeroVector);
	Box->WakeAllRigidBodies();
	return true;
}

bool FCityTravel::TrySite(const FSite& Site)
{
	FHitResult Hit;
	if (!Ground(FCityMap::ToWorld(Site.Point),Hit))return false;
	if (auto* Car=Cast<ADriveableCar>(Pawn.Get()))return PlaceCar(*Car,Hit.ImpactPoint,Site.Rotation);
	auto* Person=Cast<ACharacter>(Pawn.Get());
	auto* Movement=Person ? Person->GetCharacterMovement() : nullptr;
	auto* Capsule=Person ? Person->GetCapsuleComponent() : nullptr;
	if(!Movement || !Capsule || Movement->UpdatedComponent!=Capsule || !Movement->IsWalkable(Hit))return false;
	// Ghost disables collision at actor level. Only that debug state is reversible here.
	// Never override a disabled capsule or a gameplay-specific collision profile.
	const FBodyInstance* Body=Capsule->GetBodyInstance();
	if(!Body || !CollisionEnabledHasQuery(Body->GetCollisionEnabled(false)) ||
		(!Person->GetActorEnableCollision() && !Movement->bCheatFlying) ||
		!Hit.GetComponent() || Capsule->GetCollisionResponseToChannel(Hit.GetComponent()->GetCollisionObjectType())!=ECR_Block)
		return false;
	FVector NavPoint;
	if(!UNavigationSystemV1::K2_ProjectPointToNavigation(Person,Hit.ImpactPoint,NavPoint,nullptr,nullptr,FVector(38,38,70))
		|| FVector::Dist2D(NavPoint,Hit.ImpactPoint)>45.)return false;
	float Radius,Height;
	Capsule->GetScaledCapsuleSize(Radius,Height);
	const FVector Position=Hit.ImpactPoint+FVector(0,0,Height+3);
	if(Person->GetWorld()->OverlapBlockingTestByChannel(Position,FQuat::Identity,ECC_Pawn,
		FCollisionShape::MakeCapsule(Radius+2,Height+1),FCollisionQueryParams(SCENE_QUERY_STAT(PlanPawn),false,Person)))return false;
	for (FVector Edge:{FVector(Radius,0,0),FVector(0,Radius,0),FVector(-Radius,0,0),FVector(0,-Radius,0)})
	{
		FHitResult Support;
		if (!Ground(Position+Edge,Support) || FMath::Abs(Support.ImpactPoint.Z-Hit.ImpactPoint.Z)>12.)return false;
	}
	// Keep camera pitch out of the capsule, including after a BugItGo preview.
	if(!Person->TeleportTo(Position,FRotator(0,Site.Rotation.Yaw,0)))return false;
	Movement->StopMovementImmediately();
	// Exit Ghost/Fly only after accepting the destination. Walk restores actor
	// collision and lets CharacterMovement land naturally on the new base.
	if(Movement->bCheatFlying) Person->ClientCheatWalk();
	return true;
}

bool FCityTravel::UpdateStreaming() const
{
	if (!Pawn.IsValid() || !Partition.IsValid()) return false;
	UWorld* World=Pawn->GetWorld();
	if (!World) return false;
	// Paused World Partition can finish the container before the Level Instance
	// subsystem has even submitted its nested levels. Pump both queues in order.
	if (World->IsPaused())
	{
		Partition->OnUpdateStreamingState();
		if (auto* Instances=World->GetSubsystem<ULevelInstanceSubsystem>())
			Instances->OnUpdateStreamingState();
	}
	return Partition->IsStreamingCompleted(this) && UCityLoading::AreVisibleLevelsReady(*World);
}

FCityTravel::EResult FCityTravel::Poll(FString& Message)
{
	if (!Pawn.IsValid() || !Partition.IsValid() || !Pawn->IsPlayerControlled())
	{
		Message=TEXT("В этой части плана нет доступной точки.");
		return EResult::Failed;
	}
	if(FPlatformTime::Seconds()-Started>30.)
	{
		Message=TEXT("Район не загрузился. Повторите попытку.");
		return EResult::Failed;
	}
	if(!UpdateStreaming())
	{
		ReadyFrames=0;
		VisibleAt=0.;
		return EResult::Waiting;
	}
	// Shader compilation can also include unrelated distant assets. Give it a
	// bounded grace period, while keeping the collision checks mandatory.
	const double Now = FPlatformTime::Seconds();
	if (VisibleAt == 0.) VisibleAt = Now;
	if (Now - VisibleAt < 2.5 && Now - Started < 27. && UCityLoading::IsCompilingCityAssets())
		return EResult::Waiting;
	if(++ReadyFrames<3)return EResult::Waiting;
	// Spread collision queries over frames, including when the game clock is paused.
	const double End=FPlatformTime::Seconds()+.0015;
	while(Next<Sites.Num() && FPlatformTime::Seconds()<End)
	{
		const FSite& Site=Sites[Next];
		// MainPartition loads original collision in a 200 m radius. On opposite
		// sides of a large square even two nearby streets may lie in different cells.
		if ((Site.Point-Focus).Size()>150.)
		{
			Focus=Site.Point;
			VisibleAt=0.;
			ReadyFrames=0;
			return EResult::Waiting;
		}
		++Next;
		if(TrySite(Site))
		{
			UE_LOG(LogTemp,Display,TEXT("CITY_TRAVEL ready=%.2fs offset=%.1fm checks=%d"),FPlatformTime::Seconds()-Started,Site.Distance,Next);
			return EResult::Moved;
		}
	}
	if(Next<Sites.Num())return EResult::Waiting;
	Message=Pawn->IsA<ADriveableCar>()?TEXT("Рядом нет свободной дороги для машины."):TEXT("Рядом нет безопасного места. Выберите улицу.");
	return EResult::Failed;
}
