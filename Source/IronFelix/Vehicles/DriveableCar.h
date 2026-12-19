#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "../Interaction/Interactable.h"
#include "DriveableCar.generated.h"

class UBoxComponent;
class UCameraComponent;
class USpringArmComponent;

/** Single-player touring car. Visual parts are authored in vehicle space, +X forward. */
UCLASS()
class IRONFELIX_API ADriveableCar : public APawn, public IInteractable
{
	GENERATED_BODY()

public:
	ADriveableCar();
	virtual void Tick(float DeltaSeconds) override;
	virtual bool CanInteract_Implementation(AActor* Interactor) const override;
	virtual FText GetInteractionPrompt_Implementation(AActor* Interactor) const override;
	virtual void Interact_Implementation(AActor* Interactor) override;

	UPROPERTY(EditAnywhere, Category="Driving", meta=(ClampMin="1", Units="cm/s"))
	float MaxSpeed = 1450.f;
	UPROPERTY(EditAnywhere, Category="Driving", meta=(ClampMin="1", Units="cm/s"))
	float ReverseSpeed = 450.f;
	UPROPERTY(EditAnywhere, Category="Driving", meta=(ClampMin="1"))
	float Acceleration = 350.f;
	UPROPERTY(EditAnywhere, Category="Driving", meta=(ClampMin="1"))
	float Brake = 900.f;
	UPROPERTY(EditAnywhere, Category="Driving", meta=(ClampMin="0", ClampMax="40"))
	float SteeringAngle = 26.f;

protected:
	virtual void UnPossessed() override;
	virtual void SetupPlayerInputComponent(UInputComponent* Input) override;

private:
	void RequestExit();
	bool FindExit(FVector& Result) const;
	bool Step(float Distance, float Turn);
	void UpdateParts(float Distance);

	UPROPERTY(VisibleAnywhere, Category="Driving")
	TObjectPtr<UBoxComponent> Hull;
	UPROPERTY(VisibleAnywhere, Category="Driving")
	TObjectPtr<USpringArmComponent> Boom;
	UPROPERTY(VisibleAnywhere, Category="Driving")
	TObjectPtr<UCameraComponent> Camera;
	UPROPERTY(VisibleAnywhere, Category="Driving")
	TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY(VisibleAnywhere, Category="Driving")
	TObjectPtr<UStaticMeshComponent> Steering;
	UPROPERTY(VisibleAnywhere, Category="Driving")
	TArray<TObjectPtr<UStaticMeshComponent>> Wheels;
	UPROPERTY(VisibleAnywhere, Category="Driving")
	TArray<TObjectPtr<UStaticMeshComponent>> Doors;
	UPROPERTY(VisibleInstanceOnly, Category="Driving")
	TObjectPtr<ACharacter> Driver;

	float Speed = 0.f;
	float TurnInput = 0.f;
	float WheelRoll = 0.f;
	bool bExitReady = false;
};
