#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "DriveableCar.h"
#include "VehicleDoorComponent.h"
#include "VehicleSuspension.h"
#include "Components/BoxComponent.h"
#include "Editor.h"
#include "EngineUtils.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "Tests/AutomationEditorCommon.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehicleRoadTest, "IronFelix.Vehicles.RoadContactPIE",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FVehicleRoadTest::RunTest(const FString& Parameters)
{
	struct FRun
	{
		TWeakObjectPtr<UVehicleSuspension> Suspension;
		FTransform Origin;
		float Time = 0;
		double Furthest = 0;
		double Highest = 0;
		double Pitch = 0;
	};
	const auto Run = MakeShared<FRun>();
	FAutomationEditorCommonUtils::LoadMap(TEXT("/Game/Maps/Petrograd/Main/Petrograd_Blockout"));
	ADD_LATENT_AUTOMATION_COMMAND(FStartPIECommand(false));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(1.f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, Run]()
	{
		UWorld* World = GEditor->PlayWorld;
		if (!World) { AddError(TEXT("PIE missing")); return true; }
		TActorIterator<ADriveableCar> It(World);
		if (!It) { AddError(TEXT("Missing vehicle")); return true; }
		Run->Origin = It->GetActorTransform();
		Run->Suspension = It->FindComponentByClass<UVehicleSuspension>();
		const auto Obstacle = [&](double X, double Y, double Z, FVector Half, float Tilt)
		{
			AActor* Actor = World->SpawnActor<AActor>();
			auto* Box = NewObject<UBoxComponent>(Actor);
			Actor->SetRootComponent(Box);
			Box->SetCanEverAffectNavigation(false);
			Box->InitBoxExtent(Half);
			Box->SetCollisionProfileName(TEXT("BlockAll"));
			Box->SetWorldLocationAndRotation(Run->Origin.TransformPosition(FVector(X,Y,Z-100)),
				Run->Origin.GetRotation()*FRotator(Tilt,0,0).Quaternion());
			Box->RegisterComponent();
			return Actor;
		};
		auto* Door = It->FindComponentByClass<UVehicleDoorComponent>();
		TestTrue(TEXT("Clear door arc"), Door->IsClear(nullptr));
		AActor* Block = Obstacle(0,95,96,FVector(10,12,30),0);
		TestFalse(TEXT("Blocked door arc"), Door->IsClear(nullptr));
		Block->Destroy();
		// 12 cm curb and platform, then a 6 degree ramp, landing and wall. PIE only.
		Obstacle(495,0,5,FVector(255,230,7),0);
		Obstacle(950,0,22.9,FVector(202,230,10),6);
		Obstacle(1450,0,44,FVector(305,230,10),0);
		Obstacle(1600,0,190,FVector(20,240,190),0);
		Run->Suspension->SetDriving(true);
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, Run]()
	{
		auto* S = Run->Suspension.Get();
		if (!S) { AddError(TEXT("Missing suspension")); return true; }
		auto* Car = S->GetOwner();
		const float Dt = Car->GetWorld()->GetDeltaSeconds();
		Run->Time += Dt;
		const FVector Travel = Run->Origin.InverseTransformPosition(Car->GetActorLocation());
		Run->Furthest = FMath::Max(Run->Furthest,Travel.X);
		Run->Highest = FMath::Max(Run->Highest,Travel.Z);
		Run->Pitch = FMath::Max(Run->Pitch,Car->GetActorRotation().Pitch);
		S->Simulate(Dt,Run->Time<5.4f ? 1.f : -1.f,0,false);
		if (Run->Time<7.6f) { return false; }
		AddInfo(FString::Printf(TEXT("V8 road max=%.1f height=%.1f pitch=%.2f end=%s"),Run->Furthest,Run->Highest,Run->Pitch,*Travel.ToString()));
		TestTrue(TEXT("Climbed curb and ramp"),Run->Furthest>1310 && Run->Highest>47 && Run->Pitch>2);
		TestTrue(TEXT("Stopped at wall"),Run->Furthest<1400);
		TestTrue(TEXT("Reverse leaves wall"),Travel.X<Run->Furthest-80);
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FVehicleStabilityTest, "IronFelix.Vehicles.StabilityPIE",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FVehicleStabilityTest::RunTest(const FString& Parameters)
{
	struct FRun
	{
		TWeakObjectPtr<UVehicleSuspension> Suspension;
		double StartYaw = 0;
		double MaxRoll = 0;
		double MaxTurn = 0;
		double PeakKmh = 0;
		double MinUp = 1;
		double ImpactMinUp = 1;
		FTransform RestPose;
		bool bFlankTest = false;
		double FlankTime = 0;
		double PeakRebound = 0;
		bool bImpulseApplied = false;
		float Time = 0;
		int32 Frames = 0;
	};
	const auto Run = MakeShared<FRun>();
	FAutomationEditorCommonUtils::LoadMap(TEXT("/Game/Maps/Petrograd/Main/Petrograd_Blockout"));
	ADD_LATENT_AUTOMATION_COMMAND(FStartPIECommand(false));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(1.f));
	// Begin the acceleration measurement after the world is running. An editor
	// wait alone also counts duplication of the map and the first streaming flush.
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, Run, StartFrame = uint64(0)]() mutable
	{
		if (!GEditor->PlayWorld) { AddError(TEXT("PIE missing")); return true; }
		if (!StartFrame) { StartFrame = GFrameCounter; }
		if (GFrameCounter - StartFrame < 20) { return false; }
		TActorIterator<ADriveableCar> It(GEditor->PlayWorld);
		if (!It) { AddError(TEXT("Missing vehicle")); return true; }
		Run->Suspension = It->FindComponentByClass<UVehicleSuspension>();
		if (!Run->Suspension.IsValid()) { AddError(TEXT("Missing suspension")); return true; }
		Run->StartYaw = It->GetActorRotation().Yaw;
		Run->Suspension->SetDriving(true);
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, Run]()
	{
		auto* S = Run->Suspension.Get();
		if (!S) { AddError(TEXT("Missing suspension")); return true; }
		const AActor* Car = S->GetOwner();
		const float Dt = Car->GetWorld()->GetDeltaSeconds();
		const float T = Run->Time;
		if (Run->bFlankTest)
		{
			// A fixed side landing exercises recovery even when the impact was absorbed.
			if (Run->FlankTime == 0)
			{
				TestTrue(TEXT("Side landing starts at a significant tilt"), Car->GetActorUpVector().Z < .35);
			}
			S->Simulate(Dt,0,0,true);
			Run->FlankTime += Dt;
			if (Run->FlankTime < 4.5) { return false; }
			AddInfo(FString::Printf(TEXT("V8 flank endUp=%.3f contacts=%d"),Car->GetActorUpVector().Z,S->Contacts));
			TestTrue(TEXT("Recovered wheel support from the flank"), Car->GetActorUpVector().Z > .98 && S->Contacts >= 3);
			return true;
		}
		if (Run->bImpulseApplied)
		{
			Run->ImpactMinUp = FMath::Min(Run->ImpactMinUp,Car->GetActorUpVector().Z);
			S->Simulate(Dt,0,0,true);
			Run->PeakRebound = FMath::Max(Run->PeakRebound, Car->GetActorLocation().Z - Run->RestPose.GetLocation().Z);
			Run->Time += Dt;
			if (Run->Time<13.f) { return false; }
			AddInfo(FString::Printf(TEXT("V8 impact minUp=%.3f endUp=%.3f contacts=%d rebound=%.1fcm"),
				Run->ImpactMinUp,Car->GetActorUpVector().Z,S->Contacts,Run->PeakRebound));
			TestTrue(TEXT("Impact rebound stays below four metres"), Run->PeakRebound < 400.);
			// Resisting a rollover is valid. Exercise the severe starting angle independently.
			TestTrue(TEXT("Impact tilted the chassis"), Run->ImpactMinUp < Run->MinUp);
			TestTrue(TEXT("Recovered wheel support after impact"),Car->GetActorUpVector().Z>.98 && S->Contacts>=3);

			// Reset only the test fixture, after sampling the complete free impact response.
			auto* Hull = CastChecked<UBoxComponent>(Car->GetRootComponent());
			const FQuat Side = Run->RestPose.GetRotation() * FQuat(FVector::ForwardVector, FMath::DegreesToRadians(100.));
			Hull->SetWorldLocationAndRotation(Run->RestPose.GetLocation(), Side, false, nullptr, ETeleportType::ResetPhysics);
			Hull->WakeAllRigidBodies();
			Run->bFlankTest = true;
			return false;
		}
		const FRotator Rotation = Car->GetActorRotation();
		Run->MaxRoll = FMath::Max(Run->MaxRoll,FMath::Abs(Rotation.Roll));
		Run->MinUp = FMath::Min(Run->MinUp,Car->GetActorUpVector().Z);
		Run->MaxTurn = FMath::Max(Run->MaxTurn,FMath::Abs(FMath::FindDeltaAngleDegrees(Run->StartYaw,Rotation.Yaw)));
		if (T <= 3.21f) { Run->PeakKmh = FMath::Max(Run->PeakKmh, S->Speed()*.036); }
		// Full steering reversals on Nevsky, then brake. No artificial velocity or transform changes.
		const float Steer = T<3.2f ? 0.f : T<3.65f ? 1.f : T<4.55f ? -1.f : T<5.f ? 1.f : 0.f;
		S->Simulate(Dt,T<5.f ? 1.f : 0.f,Steer,T>=5.f);
		Run->Time += Dt;
		++Run->Frames;
		if (Run->Time<8.5f) { return false; }
		AddInfo(FString::Printf(TEXT("V8 stability kmh3.2=%.2f roll=%.2f yaw=%.2f minUp=%.3f stop=%.1f FPS=%.1f"),
			Run->PeakKmh,Run->MaxRoll,Run->MaxTurn,Run->MinUp,S->Speed(),Run->Frames/Run->Time));
		TestTrue(TEXT("Accelerated above 36 km/h in 3.2 s"),Run->PeakKmh>36);
		TestTrue(TEXT("Changed heading"),Run->MaxTurn>5);
		TestTrue(TEXT("Remained upright"),Run->MaxRoll<15 && Run->MinUp>.94);
		TestTrue(TEXT("Braked on road"),S->Contacts>=3 && S->Speed()<15);
		// Stress the anti-roll response separately from the measured steering manoeuvre.
		auto* Hull = CastChecked<UBoxComponent>(Car->GetRootComponent());
		Run->RestPose = Car->GetActorTransform();
		Hull->AddAngularImpulseInRadians(Car->GetActorForwardVector()*45.,NAME_None,true);
		Run->bImpulseApplied = true;
		return false;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}
#endif
