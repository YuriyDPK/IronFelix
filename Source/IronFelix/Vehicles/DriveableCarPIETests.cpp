#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "DriveableCar.h"
#include "VehicleSetup.h"
#include "VehicleSuspension.h"
#include "../Characters/CharacterLocomotionComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "../Interaction/InteractionComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Editor.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/SpringArmComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "Tests/AutomationEditorCommon.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCarPIETest, "IronFelix.Vehicles.EnterDriveExitPIE",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FCarPIETest::RunTest(const FString& Parameters)
{
	FAutomationEditorCommonUtils::LoadMap(TEXT("/Game/Maps/Petrograd/Main/Petrograd_Blockout"));
	ADD_LATENT_AUTOMATION_COMMAND(FStartPIECommand(false));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(2.f));
	const auto Player = []() -> APlayerController*
	{
		return GEditor && GEditor->PlayWorld ? GEditor->PlayWorld->GetFirstPlayerController() : nullptr;
	};
	const auto Key = [Player](FKey K, bool Down)
	{
		if (auto* PC = Player())
		{
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(K, Down ? IE_Pressed : IE_Released, Down ? 1.f : 0.f));
		}
	};
	const auto Start = MakeShared<FVector>(FVector::ZeroVector);
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, Player, Start]()
	{
		auto* PC = Player();
		if (!PC || !PC->GetCharacter()) { AddError(TEXT("Missing character")); return true; }
		TActorIterator<ADriveableCar> It(PC->GetWorld());
		if (!It) { AddError(TEXT("Missing car")); return true; }
		TestNull(TEXT("Parked car has no controller"), It->GetController());
		TInlineComponentArray<UStaticMeshComponent*> Parts(*It);
		int32 LoadedParts = 0;
		for (auto* Part : Parts)
		{
			if (Part->GetStaticMesh() && Part->GetStaticMesh()->GetName() == TEXT("SM_C24_") + Part->GetName())
			{
				++LoadedParts;
			}
		}
		TestEqual(TEXT("All car parts survive reload"), LoadedParts, 10);
		*Start = It->GetActorLocation();
		auto* Locomotion = PC->GetCharacter()->FindComponentByClass<UCharacterLocomotionComponent>();
		TestTrue(TEXT("Run before entry"), Locomotion && PC->GetCharacter()->GetCharacterMovement()->MaxWalkSpeed == Locomotion->RunSpeed);
		PC->GetCharacter()->TeleportTo(*Start + It->GetActorRightVector() * -204, It->GetActorRotation());
		PC->SetControlRotation(It->GetActorRightVector().Rotation());
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(1.f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, Player, Key]()
	{
		auto* PC = Player();
		auto* Component = PC && PC->GetCharacter() ? PC->GetCharacter()->FindComponentByClass<UInteractionComponent>() : nullptr;
		if (Component && !Component->GetInteractionTarget())
		{
			FVector Eye;
			FRotator View;
			PC->GetPlayerViewPoint(Eye, View);
			FHitResult Hit;
			PC->GetWorld()->LineTraceSingleByChannel(Hit, Eye, Eye+View.Vector()*1000, ECC_Visibility,
				FCollisionQueryParams(SCENE_QUERY_STAT(EntryTest),false,PC->GetPawn()));
			AddError(FString::Printf(TEXT("Aim %s from %s hit %s at %s. Pawn %s"), *View.ToString(), *Eye.ToString(),
				*GetNameSafe(Hit.GetActor()), *Hit.ImpactPoint.ToString(), *PC->GetPawn()->GetActorLocation().ToString()));
		}
		TestTrue(TEXT("Car targeted"), Component && IsValid(Cast<ADriveableCar>(Component->GetInteractionTarget())));
		Key(EKeys::E,true);
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(10.2f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, Player, Key]()
	{
		Key(EKeys::E,false);
		TestTrue(TEXT("E possesses car"), Player() && IsValid(Cast<ADriveableCar>(Player()->GetPawn())));
		if (auto* Car = Player() ? Cast<ADriveableCar>(Player()->GetPawn()) : nullptr)
		{
			TestTrue(TEXT("Door sequence complete"),Car->Phase()==ECarPhase::Driving);
			auto* Display = Car->FindComponentByClass<UPoseableMeshComponent>();
			if (!TestTrue(TEXT("Driver visible"),Display && Display->IsVisible() && Display->GetSkinnedAsset())) { return true; }
			TestTrue(TEXT("Configured data asset"), Car->VehicleSetup && Car->VehicleSetup->IsAsset());
			auto* Arm = Car->FindComponentByClass<USpringArmComponent>();
			const FRotator Heading = Car->GetActorRotation();
			FVehicleOrbit Orbit;
			const UVehicleSetup& Config = *Car->VehicleSetup;
			TestTrue(TEXT("C24 brake and orbit tuning"), Config.Braking > 860.f && Config.BrakingGrip > Config.Grip &&
				Config.Sensitivity > .22f && Config.bInvertMouseY);
			Orbit.Update(*Arm,FVector2D(0,10),Config,.016f);
			TestTrue(TEXT("Vehicle pitch reversed"), Orbit.Pitch > -14.f);
			Orbit.Update(*Arm,FVector2D(0,-800),Config,.016f);
			TestTrue(TEXT("Orbit clamps down"), Orbit.Pitch == Config.PitchMin);
			Orbit.Update(*Arm,FVector2D(2100,800),Config,.016f);
			TestTrue(TEXT("Orbit wraps and clamps"),FMath::IsNearlyEqual(Orbit.Yaw,FRotator::NormalizeAxis(2100.f * Config.Sensitivity),.1f) && Orbit.Pitch == Config.PitchMax);
			for (int32 N=0; N<140; ++N) { Orbit.Update(*Arm,FVector2D::ZeroVector,*Car->VehicleSetup,.05f); }
			TestTrue(TEXT("Auto return keeps vehicle heading"),FMath::Abs(Orbit.Yaw)<.1f && Heading.Equals(Car->GetActorRotation()));
			AddInfo(FString::Printf(TEXT("V8 seat %s head %s"),*Car->GetActorLocation().ToString(),
				*Car->GetActorTransform().InverseTransformPosition(Display->GetSocketLocation(TEXT("Head"))).ToString()));
		}
		Key(EKeys::D,true);
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(.55f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, Player, Key]()
	{
		auto* Car = Player() ? Cast<ADriveableCar>(Player()->GetPawn()) : nullptr;
		if (Car)
		{
			auto* Display = Car->FindComponentByClass<UPoseableMeshComponent>();
			TInlineComponentArray<UStaticMeshComponent*> Parts(Car);
			for (auto* Part : Parts)
			{
				if (Part->GetName()!=TEXT("Steering")) { continue; }
				TestTrue(TEXT("Rim responds to steering"),Part->GetRelativeRotation().Quaternion().GetAngle()>.4);
				for (int I=0; I<2; ++I)
				{
					const FVector Grip = Part->GetComponentTransform().TransformPosition(FVector(0, (I ? 1 : -1)*Car->VehicleSetup->GripRadius,0));
					const FVector Knuckle = Display->GetSocketLocation(I ? TEXT("RightHandMiddle1") : TEXT("LeftHandMiddle1"));
					const double Error = FVector::Distance(Knuckle,Grip);
					AddInfo(FString::Printf(TEXT("V8 hand %d rim offset %.2f cm"),I,Error));
					TestTrue(TEXT("IK follows moving rim"),Error<6);
				}
			}
		}
		Key(EKeys::D,false);
		Key(EKeys::W,true);
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(.85f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, Player, Key, Start]()
	{
		auto* Car = Player() ? Cast<ADriveableCar>(Player()->GetPawn()) : nullptr;
		if (Car)
		{
			AddInfo(FString::Printf(TEXT("V8 drive %s velocity %s"), *Car->GetActorLocation().ToString(),*Car->GetVelocity().ToString()));
			TestTrue(TEXT("Four supports"),Car->FindComponentByClass<UVehicleSuspension>()->Contacts==4);
		}
		TestTrue(TEXT("W drives"), Car && FVector::Dist2D(Car->GetActorLocation(), *Start) > 40);
		Key(EKeys::W,false);
		Key(EKeys::SpaceBar,true);
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(1.6f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([Key]()
	{
		Key(EKeys::SpaceBar,false);
		Key(EKeys::E,true);
		return true;
	}));
	// Both door swings now include reaching for and letting go of the handle.
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(4.2f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, Player, Key]()
	{
		Key(EKeys::E,false);
		auto* Character = Player() ? Player()->GetCharacter() : nullptr;
		TestTrue(TEXT("Back on foot"), Character && Character->GetActorEnableCollision() && !Character->IsHidden());
		Key(EKeys::LeftShift,true);
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(.25f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, Player, Key]()
	{
		auto* Character = Player() ? Player()->GetCharacter() : nullptr;
		auto* Locomotion = Character ? Character->FindComponentByClass<UCharacterLocomotionComponent>() : nullptr;
		TestTrue(TEXT("Sprint rebound"), Locomotion && Character->GetCharacterMovement()->MaxWalkSpeed == Locomotion->SprintSpeed);
		Key(EKeys::LeftShift,false);
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}
#endif
