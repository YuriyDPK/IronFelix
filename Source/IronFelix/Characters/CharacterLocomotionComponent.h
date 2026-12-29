#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "InputCoreTypes.h"
#include "TimerManager.h"
#include "CharacterLocomotionComponent.generated.h"

class UEnhancedInputComponent;
class UEnhancedInputLocalPlayerSubsystem;
class UInputAction;
class UInputMappingContext;

/** Local movement modes layered on the existing character and its input. */
UCLASS(ClassGroup=(Characters), meta=(BlueprintSpawnableComponent))
class IRONFELIX_API UCharacterLocomotionComponent : public UActorComponent
{
	GENERATED_BODY()
public:
	UCharacterLocomotionComponent();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Locomotion|Speed", meta=(ClampMin="1.0", Units="cm/s"))
	float WalkSpeed = 195.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Locomotion|Speed", meta=(ClampMin="1.0", Units="cm/s"))
	float RunSpeed = 440.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Locomotion|Speed", meta=(ClampMin="1.0", Units="cm/s"))
	float SprintSpeed = 675.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Locomotion|Movement", meta=(ClampMin="1.0"))
	float Acceleration = 2350.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Locomotion|Movement", meta=(ClampMin="1.0"))
	float BrakingDeceleration = 2600.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Locomotion|Movement", meta=(ClampMin="0.0"))
	float RotationRateYaw = 670.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Locomotion|Input")
	FKey WalkToggleKey = EKeys::CapsLock;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Locomotion|Input")
	FKey SprintKey = EKeys::LeftShift;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Locomotion|Input")
	FKey AlternateSprintKey = EKeys::RightShift;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Locomotion|Input")
	int32 InputMappingPriority = 1;

	UFUNCTION(BlueprintPure, Category="Locomotion")
	bool IsWalkingMode() const { return bWalkingMode; }

	UFUNCTION(BlueprintPure, Category="Locomotion")
	bool IsSprinting() const { return bSprinting; }

	UPROPERTY(EditAnywhere, Category="Locomotion|Flight")
	FKey FlightKey = EKeys::V;

	UPROPERTY(EditAnywhere, Category="Locomotion|Flight", meta=(ClampMin="1", Units="cm/s"))
	float FlightSpeed = 5500.f;

	void ApplyMovementMode();
	bool IsInFlight() const { return bFlight; }

protected:
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* TickFunction) override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	UFUNCTION()
	void OnControllerChanged(APawn* Pawn, AController* OldController, AController* NewController);

	void TryBindInput();
	void ToggleWalk();
	void StartSprint();
	void StopSprint();
	void CleanupInput();
	void ToggleFlight();
	void RestoreMovement();

	bool bFlight = false;
	bool bArmCollision = true;
	float SavedFlySpeed = 0.f;
	float SavedAcceleration = 0.f;
	uint32 FlightBinding = 0, VaultBinding = 0;
	UPROPERTY(Transient) TObjectPtr<UInputAction> VaultAction;
	UPROPERTY(Transient)
	TObjectPtr<UInputAction> FlightAction;

	bool bWalkingMode = false;
	bool bSprinting = false;
	FTimerHandle BindInputTimer;
	TWeakObjectPtr<UEnhancedInputComponent> BoundInput;
	TWeakObjectPtr<UEnhancedInputLocalPlayerSubsystem> BoundSubsystem;
	uint32 ToggleBinding = 0;
	uint32 SprintStartBinding = 0;
	uint32 SprintEndBinding = 0;
	uint32 SprintCanceledBinding = 0;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> ToggleAction;
	UPROPERTY(Transient)
	TObjectPtr<UInputAction> SprintAction;
	UPROPERTY(Transient)
	TObjectPtr<UInputMappingContext> MappingContext;
};
