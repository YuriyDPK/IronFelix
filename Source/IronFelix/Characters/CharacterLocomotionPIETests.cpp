#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "CharacterLocomotionAnimInstance.h"
#include "CharacterLocomotionComponent.h"
#include "Camera/CameraComponent.h"
#include "Editor.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputKeyEventArgs.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "Tests/AutomationEditorCommon.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCharacterLocomotionPIETest, "IronFelix.Locomotion.ModesAndCameraPIE",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FCharacterLocomotionPIETest::RunTest(const FString& Parameters)
{
	auto CharacterInPIE=[]() -> ACharacter*
	{
		UWorld* World=GEditor ? GEditor->PlayWorld : nullptr;
		APlayerController* Controller=World ? World->GetFirstPlayerController() : nullptr;
		return Controller ? Cast<ACharacter>(Controller->GetPawn()) : nullptr;
	};
	auto InputKey=[CharacterInPIE](FKey Key, EInputEvent Event)
	{
		ACharacter* Character=CharacterInPIE();
		APlayerController* Controller=Character ? Cast<APlayerController>(Character->GetController()) : nullptr;
		if (Controller) Controller->InputKey(FInputKeyEventArgs::CreateSimulated(Key,Event,Event==IE_Pressed ? 1.0f : 0.0f));
	};
	FAutomationEditorCommonUtils::LoadMap(TEXT("/Game/Maps/Petrograd/Main/Petrograd_Blockout"));
	ADD_LATENT_AUTOMATION_COMMAND(FStartPIECommand(false));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(2.0f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this,CharacterInPIE,InputKey]()
	{
		ACharacter* Character=CharacterInPIE();
		if (!TestNotNull(TEXT("Character spawned"),Character)) return true;
		auto* Locomotion=Character->FindComponentByClass<UCharacterLocomotionComponent>();
		auto* Arm=Character->FindComponentByClass<USpringArmComponent>();
		auto* Camera=Character->FindComponentByClass<UCameraComponent>();
		TestNotNull(TEXT("Locomotion component"),Locomotion);
		TestNotNull(TEXT("Locomotion animation instance"),Cast<UCharacterLocomotionAnimInstance>(Character->GetMesh()->GetAnimInstance()));
		if (Locomotion) TestEqual(TEXT("Starts at run speed"),Character->GetCharacterMovement()->MaxWalkSpeed,Locomotion->RunSpeed);
		if (TestNotNull(TEXT("Spring Arm"),Arm))
		{
			TestTrue(TEXT("Camera collision enabled"),Arm->bDoCollisionTest);
			TestTrue(TEXT("Camera lag enabled"),Arm->bEnableCameraLag && Arm->bEnableCameraRotationLag);
		}
		if (TestNotNull(TEXT("Camera"),Camera)) TestEqual(TEXT("Camera FOV"),Camera->FieldOfView,80.0f);
		InputKey(EKeys::CapsLock,IE_Pressed); return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(0.2f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this,CharacterInPIE,InputKey]()
	{
		InputKey(EKeys::CapsLock,IE_Released); ACharacter* Character=CharacterInPIE();
		auto* Locomotion=Character ? Character->FindComponentByClass<UCharacterLocomotionComponent>() : nullptr;
		if (TestNotNull(TEXT("Component after toggle"),Locomotion))
		{
			TestTrue(TEXT("Caps Lock selects walk"),Locomotion->IsWalkingMode());
			TestEqual(TEXT("Walk speed applied"),Character->GetCharacterMovement()->MaxWalkSpeed,Locomotion->WalkSpeed);
		}
		InputKey(EKeys::LeftShift,IE_Pressed); return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(0.2f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this,CharacterInPIE,InputKey]()
	{
		ACharacter* Character=CharacterInPIE(); auto* Locomotion=Character ? Character->FindComponentByClass<UCharacterLocomotionComponent>() : nullptr;
		if (TestNotNull(TEXT("Component while sprinting"),Locomotion))
		{
			TestTrue(TEXT("Shift activates sprint"),Locomotion->IsSprinting());
			TestEqual(TEXT("Sprint speed applied"),Character->GetCharacterMovement()->MaxWalkSpeed,Locomotion->SprintSpeed);
		}
		InputKey(EKeys::LeftShift,IE_Released); return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(0.2f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this,CharacterInPIE,InputKey]()
	{
		ACharacter* Character=CharacterInPIE(); auto* Locomotion=Character ? Character->FindComponentByClass<UCharacterLocomotionComponent>() : nullptr;
		if (TestNotNull(TEXT("Component after sprint"),Locomotion))
		{
			TestFalse(TEXT("Sprint ended"),Locomotion->IsSprinting());
			TestEqual(TEXT("Release Shift restores walk"),Character->GetCharacterMovement()->MaxWalkSpeed,Locomotion->WalkSpeed);
		}
		InputKey(EKeys::CapsLock,IE_Pressed); return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(0.2f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this,CharacterInPIE,InputKey]()
	{
		InputKey(EKeys::CapsLock,IE_Released); ACharacter* Character=CharacterInPIE();
		auto* Locomotion=Character ? Character->FindComponentByClass<UCharacterLocomotionComponent>() : nullptr;
		if (TestNotNull(TEXT("Component after second toggle"),Locomotion))
		{
			TestFalse(TEXT("Caps Lock restores run"),Locomotion->IsWalkingMode());
			TestEqual(TEXT("Run speed restored"),Character->GetCharacterMovement()->MaxWalkSpeed,Locomotion->RunSpeed);
		}
		InputKey(EKeys::W,IE_Pressed); return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(0.4f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this,CharacterInPIE,InputKey]()
	{
		InputKey(EKeys::W,IE_Released); ACharacter* Character=CharacterInPIE();
		auto* Anim=Character ? Cast<UCharacterLocomotionAnimInstance>(Character->GetMesh()->GetAnimInstance()) : nullptr;
		if (TestNotNull(TEXT("Animation instance while moving"),Anim)) TestTrue(TEXT("Animation receives horizontal speed"),Anim->GroundSpeed>1.0f);
		InputKey(EKeys::SpaceBar,IE_Pressed); return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(0.15f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this,CharacterInPIE,InputKey]()
	{
		InputKey(EKeys::SpaceBar,IE_Released); ACharacter* Character=CharacterInPIE();
		auto* Anim=Character ? Cast<UCharacterLocomotionAnimInstance>(Character->GetMesh()->GetAnimInstance()) : nullptr;
		if (TestNotNull(TEXT("Animation instance in jump"),Anim)) TestTrue(TEXT("Animation receives airborne state"),Anim->bIsInAir);
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}
#endif
