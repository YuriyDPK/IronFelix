#include "InteractionComponent.h"

#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "Interactable.h"
#include "InteractionPromptWidget.h"
#include "../UI/CityInterface.h"
#include "InteractionTrace.h"

UInteractionComponent::UInteractionComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UInteractionComponent::BeginPlay()
{
	Super::BeginPlay();
	if (GetWorld())
	{
		GetWorld()->GetTimerManager().SetTimer(DetectionTimer, this, &UInteractionComponent::UpdateInteraction,
			FMath::Max(DetectionInterval, 0.05f), true, 0.0f);
	}
}

void UInteractionComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (GetWorld())
	{
		GetWorld()->GetTimerManager().ClearTimer(DetectionTimer);
	}
	CleanupLocalPlayer();
	Super::EndPlay(EndPlayReason);
}

AActor* UInteractionComponent::GetInteractionTarget() const
{
	return InteractionTarget.Get();
}

void UInteractionComponent::UpdateInteraction()
{
	APawn* Pawn = Cast<APawn>(GetOwner());
	APlayerController* PlayerController = Pawn ? Cast<APlayerController>(Pawn->GetController()) : nullptr;
	UEnhancedInputComponent* InputComponent = Pawn ? Cast<UEnhancedInputComponent>(Pawn->InputComponent) : nullptr;
	if (!IsValid(PlayerController) || !PlayerController->IsLocalController() || !IsValid(InputComponent))
	{
		CleanupLocalPlayer();
		return;
	}

	if (BoundController.Get() != PlayerController || BoundInputComponent.Get() != InputComponent || !BoundInputSubsystem.IsValid())
	{
		CleanupLocalPlayer();
		SetupLocalPlayer(PlayerController, InputComponent);
	}

	if (!BoundInputSubsystem.IsValid() || !GetWorld())
	{
		return;
	}

	FVector ViewLocation;
	FRotator ViewRotation;
	PlayerController->GetPlayerViewPoint(ViewLocation, ViewRotation);
	SetInteractionTarget(IronFelix::Interaction::FindTarget(GetWorld(), Pawn, ViewLocation,
		ViewRotation.Vector(), InteractionDistance, TraceChannel));
}

void UInteractionComponent::SetupLocalPlayer(APlayerController* PlayerController, UEnhancedInputComponent* InputComponent)
{
	ULocalPlayer* LocalPlayer = PlayerController->GetLocalPlayer();
	UEnhancedInputLocalPlayerSubsystem* Subsystem = LocalPlayer
		? LocalPlayer->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>() : nullptr;
	if (!Subsystem || !InteractionKey.IsValid())
	{
		return;
	}

	InteractionAction = NewObject<UInputAction>(this);
	InteractionAction->ValueType = EInputActionValueType::Boolean;
	InteractionMappingContext = NewObject<UInputMappingContext>(this);
	InteractionMappingContext->MapKey(InteractionAction, InteractionKey);
	Subsystem->AddMappingContext(InteractionMappingContext, InputMappingPriority);
	InputBindingHandle = InputComponent->BindAction(InteractionAction, ETriggerEvent::Started, this,
		&UInteractionComponent::TryInteract).GetHandle();
	BoundController = PlayerController;
	BoundInputComponent = InputComponent;
	BoundInputSubsystem = Subsystem;

	if (!GetWorld()->GetSubsystem<UCityInterface>()->Screen)
	{
		PromptWidget = CreateWidget<UInteractionPromptWidget>(PlayerController);
	}
	if (PromptWidget)
	{
		PromptWidget->AddToPlayerScreen();
	}
}

void UInteractionComponent::CleanupLocalPlayer()
{
	SetInteractionTarget(nullptr);
	if (UEnhancedInputComponent* InputComponent = BoundInputComponent.Get())
	{
		InputComponent->RemoveBindingByHandle(InputBindingHandle);
	}
	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = BoundInputSubsystem.Get())
	{
		if (InteractionMappingContext)
		{
			Subsystem->RemoveMappingContext(InteractionMappingContext);
		}
	}
	if (PromptWidget)
	{
		PromptWidget->RemoveFromParent();
		PromptWidget = nullptr;
	}
	InputBindingHandle = 0;
	BoundController.Reset();
	BoundInputComponent.Reset();
	BoundInputSubsystem.Reset();
	InteractionMappingContext = nullptr;
	InteractionAction = nullptr;
}

void UInteractionComponent::SetInteractionTarget(AActor* NewTarget)
{
	const bool bHasTarget = IsValid(NewTarget);
	const bool bTargetChanged = bHadInteractionTarget != bHasTarget
		|| (bHasTarget && InteractionTarget.Get() != NewTarget);
	InteractionTarget = bHasTarget ? NewTarget : nullptr;
	bHadInteractionTarget = bHasTarget;

	FText Prompt;
	if (bHasTarget)
	{
		Prompt = IInteractable::Execute_GetInteractionPrompt(NewTarget, GetOwner());
	}
	if (PromptWidget)
	{
		if (GetWorld()->GetSubsystem<UCityInterface>()->Screen) { PromptWidget->RemoveFromParent(); PromptWidget=nullptr; }
		else PromptWidget->SetPrompt(Prompt);
	}
	if (bTargetChanged)
	{
		OnInteractionTargetChanged.Broadcast(InteractionTarget.Get());
	}
}

void UInteractionComponent::TryInteract()
{
	UpdateInteraction();
	if (AActor* Target = InteractionTarget.Get())
	{
		IInteractable::Execute_Interact(Target, GetOwner());
		UpdateInteraction();
	}
}
