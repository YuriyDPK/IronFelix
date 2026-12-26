#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "VehicleSuspension.generated.h"

class UBoxComponent;
class UVehicleSetup;

UCLASS(ClassGroup=(Vehicles))
class IRONFELIX_API UVehicleSuspension : public UActorComponent
{
	GENERATED_BODY()
public:
	void Initialize(UBoxComponent* InHull, const TArray<TObjectPtr<UStaticMeshComponent>>& InWheels, UVehicleSetup* InSetup);
	void SetDriving(bool Driving);
	void Simulate(float Dt, float Throttle, float Steering, bool Brake);
	float Speed() const;
	float SteeringFraction() const { return Turn; }
	const TArray<FVector>& RestMounts() const { return Mounts; }
	int32 Contacts = 0;

private:
	UPROPERTY(Transient)
	TObjectPtr<UBoxComponent> Hull;
	UPROPERTY(Transient)
	TObjectPtr<UVehicleSetup> Setup;
	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Wheels;
	TArray<FVector> Mounts;
	float Turn = 0;
	float Roll = 0;
	float Pedal = 0;
};
