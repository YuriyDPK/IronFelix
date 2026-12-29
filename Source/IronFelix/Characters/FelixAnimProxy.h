#pragma once

#include "Animation/AnimInstanceProxy.h"
#include "FelixTraversal.h"
#include "../Combat/FelixWounds.h"

class ACharacter;
class UCharacterLocomotionAnimInstance;

struct FFelixLeg
{
	FCompactPoseBoneIndex Thigh, Knee, Foot, Toe;
	FVector Normal = FVector::UpVector;
	FVector Plant = FVector::ZeroVector;
	FVector LastToeLocal = FVector::ZeroVector;
	double SupportZ = 0.;
	FVector SlipOffset = FVector::ZeroVector;
	float Height = 0.f;
	bool bSupported = false;
	bool bLocked = false;
};

/** Only Gather reads actors or traces the world. The worker solves the current evaluated pose. */
struct FFelixAnimProxy final : FAnimInstanceProxy
{
	explicit FFelixAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}
	void Bind(UCharacterLocomotionAnimInstance& Anim);
	void Gather(UCharacterLocomotionAnimInstance& Anim, ACharacter& Character, float Dt);
	virtual void UpdateAnimationNode(const FAnimationUpdateContext& Context) override;
	virtual bool Evaluate(FPoseContext& Output) override;
	virtual void CacheBones() override;

private:
#if WITH_EDITOR
	bool bCheckSupport = false;
	void CheckSupport(FPoseContext& Output);
#endif
	void TraceFeet(ACharacter& Character, float Dt, bool bReset);
	void PlaceFeet(FCompactPose& Pose);
	void ApplyUpperBody(FPoseContext& Output);
	void ApplyClips(FPoseContext& Output);
	void PlaceHands(FCompactPose& Pose);
	void SeatLegs(FCompactPose& Pose);
	TWeakObjectPtr<UWeaponInventory> CachedBag;
	FTraversalPose Travel;
	FWoundPose Wound;
	float StridePhase=0, Limp=0, Recoil=0;
	UAnimSequence* Vault=nullptr;
	FCompactPoseBoneIndex GripBones[2][3];
	FVector Grip[2]{};
	float GripBlend=0;

	FAnimNode_AssetPlayerBase* GroundPlayer = nullptr;
	FAnimNode_AssetPlayerBase* AirPlayer = nullptr;
	UAnimSequence* Land = nullptr;
	UAnimSequence* Fall = nullptr;

	FGraphTraversalCounter SlotCounter;
	float SlotWeight = 0.f, SourceWeight = 1.f, TotalWeight = 0.f;
	FCompactPoseBoneIndex Spine;
	FFelixLeg Legs[2];
	FTransform MeshWorld = FTransform::Identity;
	bool bActive = false, bRigValid = false, bHasHistory = false;
	bool bAir = false, bDropped = false;
	float Delta = 0.f, Speed = 0.f, Axis = 0.f;
	float AirTime = 0.f, FlightPhase = 0.f, FallWeight = 0.f;
	float Impact = 0.f, SinceLanding = 1.f, LastVertical = 0.f;
	float Pelvis = 0.f, Lean = 0.f, Steering = 0.f;
};
