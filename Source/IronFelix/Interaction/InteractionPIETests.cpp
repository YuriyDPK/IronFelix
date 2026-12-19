#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "InteractionComponent.h"
#include "InteractionPromptWidget.h"
#include "../UI/IronScreen.h"
#include "InteractionTestActor.h"
#include "Editor.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "InputKeyEventArgs.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "Tests/AutomationEditorCommon.h"
#include "UObject/UnrealType.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FInteractionPIETest, "IronFelix.Interaction.BlueprintPIE",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FInteractionPIETest::RunTest(const FString& Parameters)
{
	const TSharedRef<FVector> MoveStart = MakeShared<FVector>(FVector::ZeroVector);
	const TSharedRef<FVector> JumpStart = MakeShared<FVector>(FVector::ZeroVector);
	FAutomationEditorCommonUtils::LoadMap(TEXT("/Game/Maps/Petrograd/Main/Petrograd_Blockout"));
	ADD_LATENT_AUTOMATION_COMMAND(FStartPIECommand(false));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(2.0f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this]()
	{
		UWorld* World = GEditor ? GEditor->PlayWorld : nullptr;
		APlayerController* Controller = World ? World->GetFirstPlayerController() : nullptr;
		ACharacter* Character = Controller ? Cast<ACharacter>(Controller->GetPawn()) : nullptr;
		AInteractionTestActor* Target = nullptr;
		if (World)
		{
			for (TActorIterator<AInteractionTestActor> It(World); It; ++It) { Target = *It; break; }
		}
		if (TestNotNull(TEXT("PIE player controller"), Controller)
			&& TestNotNull(TEXT("Blueprint character"), Character)
			&& TestNotNull(TEXT("Placed interaction actor"), Target))
		{
			TestNotNull(TEXT("Character owns InteractionComponent"), Character->FindComponentByClass<UInteractionComponent>());
			// Start within the interaction radius regardless of the camera's offset.
			const FVector TowardTarget = (Target->GetActorLocation() - Character->GetActorLocation()).GetSafeNormal2D();
			Character->SetActorLocation(Character->GetActorLocation() + TowardTarget * 40.0f, true);
			FVector Location;
			FRotator Rotation;
			Controller->GetPlayerViewPoint(Location, Rotation);
			Controller->SetControlRotation((Target->GetActorLocation() - Location).Rotation());
		}
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(0.5f));
	// The offset spring arm moves the camera while it rotates. Refine the aim
	// from the new view position after lag has settled, as a player would.
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([]()
	{
		UWorld* World = GEditor ? GEditor->PlayWorld : nullptr;
		APlayerController* Controller = World ? World->GetFirstPlayerController() : nullptr;
		AInteractionTestActor* Target = nullptr;
		if (World) { for (TActorIterator<AInteractionTestActor> It(World); It; ++It) { Target = *It; break; } }
		if (Controller && Target)
		{
			FVector Location; FRotator Rotation;
			Controller->GetPlayerViewPoint(Location, Rotation);
			Controller->SetControlRotation((Target->GetActorLocation() - Location).Rotation());
		}
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(0.5f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this]()
	{
		UWorld* World = GEditor ? GEditor->PlayWorld : nullptr;
		APlayerController* Controller = World ? World->GetFirstPlayerController() : nullptr;
		ACharacter* Character = Controller ? Cast<ACharacter>(Controller->GetPawn()) : nullptr;
		UInteractionComponent* Component = Character ? Character->FindComponentByClass<UInteractionComponent>() : nullptr;
		if (!TestNotNull(TEXT("Interaction component after start"), Component)) { return true; }
		AActor* Target = Component->GetInteractionTarget();
		TestNotNull(TEXT("Trace detects the placed actor in PIE"), Target);
		const FObjectPropertyBase* WidgetProperty = FindFProperty<FObjectPropertyBase>(UInteractionComponent::StaticClass(), TEXT("PromptWidget"));
		UInteractionPromptWidget* Widget = WidgetProperty ? Cast<UInteractionPromptWidget>(WidgetProperty->GetObjectPropertyValue_InContainer(Component)) : nullptr;
		auto* UI = Component->GetWorld()->GetSubsystem<UCityInterface>();
		if (UI && UI->Screen)
		{
			TestTrue(TEXT("HUD receives the prompt"), UI->Screen->IsInViewport() && !UI->Prompt.IsEmpty() && !Widget);
		}
		else if (TestNotNull(TEXT("Prompt widget is created"), Widget))
		{
			TestEqual(TEXT("Prompt is visible for the detected target"), Widget->GetVisibility(), ESlateVisibility::HitTestInvisible);
		}
		if (Target && Controller)
		{
			Controller->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::E, IE_Pressed, 1.0f));
		}
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(0.5f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this]()
	{
		UWorld* World = GEditor ? GEditor->PlayWorld : nullptr;
		APlayerController* Controller = World ? World->GetFirstPlayerController() : nullptr;
		AInteractionTestActor* Target = nullptr;
		if (World) { for (TActorIterator<AInteractionTestActor> It(World); It; ++It) { Target = *It; break; } }
		if (Controller) { Controller->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::E, IE_Released, 0.0f)); }
		if (TestNotNull(TEXT("Placed actor after pressing E"), Target))
		{
			TestTrue(TEXT("Enhanced Input E rotates the placed actor"), FMath::IsNearlyEqual(Target->GetActorRotation().Yaw, 90.0, 0.1));
		}
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, MoveStart]()
	{
		UWorld* World = GEditor ? GEditor->PlayWorld : nullptr;
		APlayerController* Controller = World ? World->GetFirstPlayerController() : nullptr;
		ACharacter* Character = Controller ? Cast<ACharacter>(Controller->GetPawn()) : nullptr;
		if (TestNotNull(TEXT("Character for movement test"), Character))
		{
			*MoveStart = Character->GetActorLocation();
			Controller->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::W, IE_Pressed, 1.0f));
		}
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(0.35f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, MoveStart, JumpStart]()
	{
		UWorld* World = GEditor ? GEditor->PlayWorld : nullptr;
		APlayerController* Controller = World ? World->GetFirstPlayerController() : nullptr;
		ACharacter* Character = Controller ? Cast<ACharacter>(Controller->GetPawn()) : nullptr;
		if (TestNotNull(TEXT("Character after movement input"), Character))
		{
			Controller->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::W, IE_Released, 0.0f));
			TestTrue(TEXT("Existing movement responds to W"), FVector::Dist2D(*MoveStart, Character->GetActorLocation()) > 1.0);
			*JumpStart = Character->GetActorLocation();
			Controller->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::SpaceBar, IE_Pressed, 1.0f));
		}
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(0.15f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, JumpStart]()
	{
		UWorld* World = GEditor ? GEditor->PlayWorld : nullptr;
		APlayerController* Controller = World ? World->GetFirstPlayerController() : nullptr;
		ACharacter* Character = Controller ? Cast<ACharacter>(Controller->GetPawn()) : nullptr;
		if (TestNotNull(TEXT("Character after jump input"), Character))
		{
			Controller->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::SpaceBar, IE_Released, 0.0f));
			TestTrue(TEXT("Existing jump responds to Space"), Character->GetActorLocation().Z > JumpStart->Z + 1.0);
		}
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}

#endif
