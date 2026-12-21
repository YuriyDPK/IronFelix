#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "../Interaction/Interactable.h"
#include "VehicleOrbit.h"
#include "DriverPose.h"
#include "WorldPartition/WorldPartitionStreamingSource.h"
#include "DriveableCar.generated.h"

class UBoxComponent;
class UCameraComponent;
class USpringArmComponent;

class UVehicleDoorComponent;
class UVehicleSuspension;
class UVehicleSetup;
class UPoseableMeshComponent;

enum class ECarPhase : uint8
{
	Parked, Approach, OpenIn, Sit, CloseIn, Driving, OpenOut, Stand, CloseOut, Reopen
};

/** Single-player touring car. Visual parts are authored in vehicle space, +X forward. */
UCLASS()
class IRONFELIX_API ADriveableCar : public APawn, public IInteractable, public IWorldPartitionStreamingSourceProvider
{
	GENERATED_BODY()

public:
	ADriveableCar();
	virtual void Tick(float DeltaSeconds) override;
	virtual FText GetInteractionName_Implementation() const override { return FText::FromString(TEXT("Руссо-Балт С24")); }
	virtual bool CanInteract_Implementation(AActor* Interactor) const override;
	virtual FText GetInteractionPrompt_Implementation(AActor* Interactor) const override;
	virtual void Interact_Implementation(AActor* Interactor) override;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Driving")
	TObjectPtr<UVehicleSetup> VehicleSetup;

	ECarPhase Phase() const { return State; }
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual bool GetStreamingSource(FWorldPartitionStreamingSource& Source) const override;
	virtual const UObject* GetStreamingSourceOwner() const override { return this; }

protected:
	virtual void SetupPlayerInputComponent(UInputComponent* Input) override;

private:
	void RequestExit();
	bool FindExit(ACharacter* Character, FVector& Result) const;
	bool MakeRoute(ACharacter* Character);
	void Advance(ECarPhase Next);
	void Approach(float Dt);
	void CancelEntry();
	void Transfer(float Alpha, float Reach = 0);
	bool SwingDoor(bool bOpening, bool bSeated);
	void FinishExit();
	void Drive(float Dt, APlayerController* PC);
	void PlayTransition(float Dt);

	UPROPERTY(VisibleAnywhere, Category="Driving")
	TObjectPtr<UVehicleSuspension> Suspension;
	UPROPERTY(VisibleAnywhere, Category="Driving")
	TObjectPtr<UVehicleDoorComponent> DriverDoor;
	UPROPERTY(VisibleAnywhere, Category="Driving")
	TObjectPtr<UPoseableMeshComponent> Occupant;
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

	ECarPhase State = ECarPhase::Parked;
	FVehicleOrbit Orbit;
	FDriverPose Pose;
	TArray<FVector> Waypoints;
	FVector Outside;
	float Elapsed = 0;
	bool bExitReady = false;
};
