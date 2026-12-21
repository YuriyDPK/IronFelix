#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "VehicleSetup.generated.h"

/** Distances in cm, axes +X forward, +Y right. Suspension coefficients in SI. */
UCLASS(BlueprintType)
class IRONFELIX_API UVehicleSetup : public UDataAsset
{
	GENERATED_BODY()
public:
	UPROPERTY(EditAnywhere, Category="Chassis", meta=(ClampMin="300"))
	float MassKg = 1900.f;
	UPROPERTY(EditAnywhere, Category="Chassis", meta=(ClampMin="1"))
	float TopSpeedKmh = 80.f;
	UPROPERTY(EditAnywhere, Category="Chassis")
	float ReverseKmh = 22.f;
	UPROPERTY(EditAnywhere, Category="Chassis")
	float EngineKW = 36.8f;
	/** Gameplay boost to wheel power, independent of the historical speed limit. */
	UPROPERTY(EditAnywhere, Category="Chassis", meta=(ClampMin="0"))
	float PowerMultiplier = 3.5f;
	UPROPERTY(EditAnywhere, Category="Chassis", meta=(ClampMin="0.1"))
	float PedalRate = 8.f;
	UPROPERTY(EditAnywhere, Category="Chassis")
	float CenterOfMassZ = -52.f;
	UPROPERTY(EditAnywhere, Category="Chassis")
	float Acceleration = 540.f;
	UPROPERTY(EditAnywhere, Category="Chassis")
	float Braking = 1220.f;
	/** Longitudinal tire grip during active braking. Lateral grip stays unchanged. */
	UPROPERTY(EditAnywhere, Category="Chassis", meta=(ClampMin="0.1"))
	float BrakingGrip = 1.32f;
	UPROPERTY(EditAnywhere, Category="Chassis")
	FVector HalfExtents = FVector(193,74,73);
	UPROPERTY(EditAnywhere, Category="Suspension")
	float Radius = 38.f;
	UPROPERTY(EditAnywhere, Category="Suspension")
	float Travel = 20.f;
	UPROPERTY(EditAnywhere, Category="Suspension")
	float SpringRate = 46000.f;
	UPROPERTY(EditAnywhere, Category="Suspension")
	float Damping = 6300.f;
	UPROPERTY(EditAnywhere, Category="Suspension")
	float Grip = 0.98f;
	UPROPERTY(EditAnywhere, Category="Steering")
	float LowSpeedAngle = 36.f;
	UPROPERTY(EditAnywhere, Category="Steering")
	float HighSpeedAngle = 7.f;
	UPROPERTY(EditAnywhere, Category="Steering", meta=(ClampMin="0.1"))
	float SteeringRate = 6.5f;
	/** Bound requested cornering acceleration in cm/s². */
	UPROPERTY(EditAnywhere, Category="Steering", meta=(ClampMin="1"))
	float LateralLimit = 690.f;
	UPROPERTY(EditAnywhere, Category="Steering", meta=(ClampMin="0"))
	float YawAssist = 5.f;
	UPROPERTY(EditAnywhere, Category="Suspension", meta=(ClampMin="0"))
	float RollStiffness = 75.f;
	UPROPERTY(EditAnywhere, Category="Steering")
	float RimDegrees = 52.f;
	UPROPERTY(EditAnywhere, Category="Steering")
	FVector RimAxis = FVector(-1,0,1);
	UPROPERTY(EditAnywhere, Category="Steering")
	float GripRadius = 19.5f;
	UPROPERTY(EditAnywhere, Category="Driver")
	FVector Hip = FVector(-16,15,-14);
	UPROPERTY(EditAnywhere, Category="Driver")
	FVector Pedals = FVector(37,13,-24);
	UPROPERTY(EditAnywhere, Category="Driver", meta=(ClampMin="0", ClampMax="3"))
	int32 DoorIndex = 1;
	UPROPERTY(EditAnywhere, Category="Driver")
	float OpenAngle = 68.f;
	UPROPERTY(EditAnywhere, Category="Driver", meta=(ClampMin="0.1"))
	float DoorSeconds = .58f;
	/** Time for the hand to take or release the latch at either end of the swing. */
	UPROPERTY(EditAnywhere, Category="Driver", meta=(ClampMin="0.08", ClampMax="0.6"))
	float HandleSeconds = .23f;
	UPROPERTY(EditAnywhere, Category="Driver")
	FVector RunningBoard = FVector(-9,66,-50);
	UPROPERTY(EditAnywhere, Category="Driver", meta=(ClampMin="0.3"))
	float TransferSeconds = 1.32f;
	UPROPERTY(EditAnywhere, Category="Camera")
	float Sensitivity = .72f;
	UPROPERTY(EditAnywhere, Category="Camera")
	bool bInvertMouseY = true;
	UPROPERTY(EditAnywhere, Category="Camera")
	float PitchMin = -62.f;
	UPROPERTY(EditAnywhere, Category="Camera")
	float PitchMax = 18.f;
	UPROPERTY(EditAnywhere, Category="Camera")
	float ReturnDelay = 2.4f;
	UPROPERTY(EditAnywhere, Category="Camera")
	float ReturnSpeed = 2.3f;
	UPROPERTY(EditAnywhere, Category="Camera")
	bool bAutoReturn = true;
};
