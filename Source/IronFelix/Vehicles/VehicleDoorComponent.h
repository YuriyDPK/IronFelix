#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "VehicleDoorComponent.generated.h"

UCLASS(ClassGroup=(Vehicles), meta=(BlueprintSpawnableComponent))
class IRONFELIX_API UVehicleDoorComponent : public UActorComponent
{
	GENERATED_BODY()
public:
	void Bind(UStaticMeshComponent* Panel, float Degrees);
	bool IsClear(const AActor* Occupant) const;
	void SetFraction(float Fraction);
	FVector GripPoint(bool bInside) const;
	FVector StandingPoint() const;
	float Side() const { return Angle < 0 ? 1.f : -1.f; }

private:
	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Mesh;
	FQuat Closed;
	float Angle = 0;
	float Width = 0;
};
