#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "InputCoreTypes.h"
#include "TimerManager.h"
#include "InteractionComponent.generated.h"

class APlayerController;
class UEnhancedInputComponent;
class UEnhancedInputLocalPlayerSubsystem;
class UInputAction;
class UInputMappingContext;
class UInteractionPromptWidget;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FInteractionTargetChanged, AActor*, NewTarget);

/** Local-player interaction with actors implementing Interactable. */
UCLASS(ClassGroup = (Interaction), meta = (BlueprintSpawnableComponent))
class IRONFELIX_API UInteractionComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UInteractionComponent();

	/** Maximum distance from the character to the hit point, in centimetres. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Interaction", meta = (ClampMin = "1.0", Units = "cm"))
	float InteractionDistance = 250.0f;

	/** How often to update the focused object and prompt. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Interaction", meta = (ClampMin = "0.05", Units = "s"))
	float DetectionInterval = 0.1f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Interaction")
	TEnumAsByte<ECollisionChannel> TraceChannel = ECC_Visibility;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Interaction|Input")
	FKey InteractionKey = EKeys::E;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Interaction|Input")
	int32 InputMappingPriority = 0;

	UPROPERTY(BlueprintAssignable, Category = "Interaction")
	FInteractionTargetChanged OnInteractionTargetChanged;

	UFUNCTION(BlueprintPure, Category = "Interaction")
	AActor* GetInteractionTarget() const;

	/** Performs a fresh trace and checks availability before invoking the target. */
	UFUNCTION(BlueprintCallable, Category = "Interaction")
	void TryInteract();

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void UpdateInteraction();
	void SetupLocalPlayer(APlayerController* PlayerController, UEnhancedInputComponent* InputComponent);
	void CleanupLocalPlayer();
	void SetInteractionTarget(AActor* NewTarget);

	FTimerHandle DetectionTimer;
	TWeakObjectPtr<AActor> InteractionTarget;
	TWeakObjectPtr<APlayerController> BoundController;
	TWeakObjectPtr<UEnhancedInputComponent> BoundInputComponent;
	TWeakObjectPtr<UEnhancedInputLocalPlayerSubsystem> BoundInputSubsystem;
	uint32 InputBindingHandle = 0;
	bool bHadInteractionTarget = false;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> InteractionAction;

	UPROPERTY(Transient)
	TObjectPtr<UInputMappingContext> InteractionMappingContext;

	UPROPERTY(Transient)
	TObjectPtr<UInteractionPromptWidget> PromptWidget;
};
