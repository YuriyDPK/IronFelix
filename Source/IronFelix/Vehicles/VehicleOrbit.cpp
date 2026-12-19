#include "VehicleOrbit.h"
#include "VehicleSetup.h"
#include "GameFramework/SpringArmComponent.h"

void FVehicleOrbit::Update(USpringArmComponent& Arm, FVector2D Mouse, const UVehicleSetup& Config, float Dt, float Gain, bool bFlipY, bool bAllowReturn)
{
	const float X = Mouse.X * Gain, Y = Mouse.Y * Gain;
	if (FMath::Abs(X)+FMath::Abs(Y) > .001f)
	{
		Idle = 0;
		Yaw = FRotator::NormalizeAxis(Yaw+X*Config.Sensitivity);
		Pitch += (Config.bInvertMouseY != bFlipY ? Y : -Y) * Config.Sensitivity;
	}
	else if (bAllowReturn && (Idle += Dt) > Config.ReturnDelay && Config.bAutoReturn)
	{
		Yaw = FMath::FInterpTo(Yaw,0.f,Dt,Config.ReturnSpeed);
		Pitch = FMath::FInterpTo(Pitch,-14.f,Dt,Config.ReturnSpeed);
	}
	Pitch = FMath::Clamp(Pitch,Config.PitchMin,Config.PitchMax);
	Arm.SetWorldRotation(FRotator(Pitch, Arm.GetOwner()->GetActorRotation().Yaw+Yaw, 0));
}
