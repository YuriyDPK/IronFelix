#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "DriveableCar.h"
#include "../Interaction/InteractionComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Editor.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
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
		TestEqual(TEXT("Faster run"), PC->GetCharacter()->GetCharacterMovement()->MaxWalkSpeed, 312.5f);
		PC->GetCharacter()->TeleportTo(*Start + It->GetActorRightVector() * 204, It->GetActorRotation());
		PC->SetControlRotation((-It->GetActorRightVector()).Rotation());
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
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(.25f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, Player, Key]()
	{
		Key(EKeys::E,false);
		TestTrue(TEXT("E possesses car"), Player() && IsValid(Cast<ADriveableCar>(Player()->GetPawn())));
		Key(EKeys::W,true);
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(.85f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, Player, Key, Start]()
	{
		auto* Car = Player() ? Cast<ADriveableCar>(Player()->GetPawn()) : nullptr;
		TestTrue(TEXT("W drives"), Car && FVector::Dist2D(Car->GetActorLocation(), *Start) > 40);
		Key(EKeys::W,false);
		Key(EKeys::SpaceBar,true);
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(.7f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([Key]()
	{
		Key(EKeys::SpaceBar,false);
		Key(EKeys::E,true);
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(.35f));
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
		TestTrue(TEXT("Sprint rebound"), Character && Character->GetCharacterMovement()->MaxWalkSpeed == 531.25f);
		Key(EKeys::LeftShift,false);
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}
#endif
