#pragma once

#include "CoreMinimal.h"

class UPoseableMeshComponent;
class UVehicleSetup;
class USkeletalMeshComponent;

/** Local-space full-body transfer and analytic two-link IK, driven by the actual steering rim. */
struct FDriverPose
{
	bool Capture(USkeletalMeshComponent& Source, UPoseableMeshComponent& Display);
	void Evaluate(UPoseableMeshComponent& Display, const UVehicleSetup& Config,
		const FTransform& Rim, const FVector& Outside, float Seated,
		const FVector& Handle, float Reach);
private:
	struct FLimb
	{
		int32 A, B, End, Tip;
	};
	FLimb Arms[2], Legs[2];
	TArray<FTransform> Rest;
	TArray<FTransform> Pose;
	TArray<int32> Parents;
	TArray<int32> Fingers[2];
	void Solve(const FLimb& Limb, const FVector& Goal, const FVector& Pole, const FVector& TipDirection, float Weight);
};
