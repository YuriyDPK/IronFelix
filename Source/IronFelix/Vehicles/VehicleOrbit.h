#pragma once

#include "CoreMinimal.h"

class USpringArmComponent;
class UVehicleSetup;

struct FVehicleOrbit
{
	void Update(USpringArmComponent& Arm, FVector2D Mouse, const UVehicleSetup& Config, float Dt, float Gain = 1.f, bool bFlipY = false, bool bAllowReturn = true);
	float Yaw = 0.f;
	float Pitch = -14.f;
	float Idle = 0.f;
};
