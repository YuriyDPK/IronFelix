#include "CharacterLocomotionComponent.h"

#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputAction.h"
#include "InputMappingContext.h"

UCharacterLocomotionComponent::UCharacterLocomotionComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UCharacterLocomotionComponent::BeginPlay()
{
	Super::BeginPlay();
	if (ACharacter* Character = Cast<ACharacter>(GetOwner()))
	{
		Character->ReceiveControllerChangedDelegate.AddDynamic(this, &UCharacterLocomotionComponent::OnControllerChanged);
		if (UCharacterMovementComponent* Movement = Character->GetCharacterMovement())
		{
			Movement->MaxAcceleration = Acceleration;
			Movement->BrakingDecelerationWalking = BrakingDeceleration;
			Movement->bOrientRotationToMovement = true;
			Movement->RotationRate = FRotator(0.0f, RotationRateYaw, 0.0f);
			Character->bUseControllerRotationYaw = false;
			ApplyMovementMode();
		}
	}
	TryBindInput();
	if (!BoundInput.IsValid() && GetWorld())
	{
		GetWorld()->GetTimerManager().SetTimer(BindInputTimer, this, &UCharacterLocomotionComponent::TryBindInput, 0.1f, true);
	}
}

void UCharacterLocomotionComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (GetWorld()) { GetWorld()->GetTimerManager().ClearTimer(BindInputTimer); }
	CleanupInput();
	if (ACharacter* Character = Cast<ACharacter>(GetOwner()))
	{
		Character->ReceiveControllerChangedDelegate.RemoveDynamic(this, &UCharacterLocomotionComponent::OnControllerChanged);
	}
	Super::EndPlay(EndPlayReason);
}

void UCharacterLocomotionComponent::OnControllerChanged(APawn* Pawn, AController* OldController, AController* NewController)
{
	GetWorld()->GetTimerManager().ClearTimer(BindInputTimer);
	CleanupInput();
	StopSprint();
	if (NewController && NewController->IsLocalPlayerController())
	{
		// On possession the new input component is created after this notification.
		GetWorld()->GetTimerManager().SetTimer(BindInputTimer, this, &UCharacterLocomotionComponent::TryBindInput, 0.05f, true);
	}
}

void UCharacterLocomotionComponent::TryBindInput()
{
	ACharacter* Character = Cast<ACharacter>(GetOwner());
	APlayerController* Controller = Character ? Cast<APlayerController>(Character->GetController()) : nullptr;
	UEnhancedInputComponent* Input = Character ? Cast<UEnhancedInputComponent>(Character->InputComponent) : nullptr;
	ULocalPlayer* LocalPlayer = Controller && Controller->IsLocalController() ? Controller->GetLocalPlayer() : nullptr;
	UEnhancedInputLocalPlayerSubsystem* Subsystem = LocalPlayer ? LocalPlayer->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>() : nullptr;
	if (!Input || !Subsystem || !WalkToggleKey.IsValid() || !SprintKey.IsValid()) { return; }

	ToggleAction = NewObject<UInputAction>(this);
	ToggleAction->ValueType = EInputActionValueType::Boolean;
	SprintAction = NewObject<UInputAction>(this);
	SprintAction->ValueType = EInputActionValueType::Boolean;
	MappingContext = NewObject<UInputMappingContext>(this);
	MappingContext->MapKey(ToggleAction, WalkToggleKey);
	MappingContext->MapKey(SprintAction, SprintKey);
	if (AlternateSprintKey.IsValid() && AlternateSprintKey != SprintKey) { MappingContext->MapKey(SprintAction, AlternateSprintKey); }
	Subsystem->AddMappingContext(MappingContext, InputMappingPriority);
	ToggleBinding = Input->BindAction(ToggleAction, ETriggerEvent::Started, this, &UCharacterLocomotionComponent::ToggleWalk).GetHandle();
	SprintStartBinding = Input->BindAction(SprintAction, ETriggerEvent::Started, this, &UCharacterLocomotionComponent::StartSprint).GetHandle();
	SprintEndBinding = Input->BindAction(SprintAction, ETriggerEvent::Completed, this, &UCharacterLocomotionComponent::StopSprint).GetHandle();
	SprintCanceledBinding = Input->BindAction(SprintAction, ETriggerEvent::Canceled, this, &UCharacterLocomotionComponent::StopSprint).GetHandle();
	BoundInput = Input;
	BoundSubsystem = Subsystem;
	if (GetWorld()) { GetWorld()->GetTimerManager().ClearTimer(BindInputTimer); }
}

void UCharacterLocomotionComponent::CleanupInput()
{
	if (UEnhancedInputComponent* Input = BoundInput.Get())
	{
		Input->RemoveBindingByHandle(ToggleBinding);
		Input->RemoveBindingByHandle(SprintStartBinding);
		Input->RemoveBindingByHandle(SprintEndBinding);
		Input->RemoveBindingByHandle(SprintCanceledBinding);
	}
	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = BoundSubsystem.Get())
	{
		if (MappingContext) { Subsystem->RemoveMappingContext(MappingContext); }
	}
	BoundInput.Reset(); BoundSubsystem.Reset();
	ToggleAction = nullptr; SprintAction = nullptr; MappingContext = nullptr;
}

void UCharacterLocomotionComponent::ToggleWalk() { bWalkingMode = !bWalkingMode; ApplyMovementMode(); }
void UCharacterLocomotionComponent::StartSprint() { bSprinting = true; ApplyMovementMode(); }
void UCharacterLocomotionComponent::StopSprint() { bSprinting = false; ApplyMovementMode(); }

void UCharacterLocomotionComponent::ApplyMovementMode()
{
	if (ACharacter* Character = Cast<ACharacter>(GetOwner()))
	{
		if (UCharacterMovementComponent* Movement = Character->GetCharacterMovement())
		{
			Movement->MaxWalkSpeed = FMath::Max(1.0f, bSprinting ? SprintSpeed : (bWalkingMode ? WalkSpeed : RunSpeed));
		}
	}
}
