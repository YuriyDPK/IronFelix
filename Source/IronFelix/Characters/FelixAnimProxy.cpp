#include "FelixAnimProxy.h"
#include "CharacterLocomotionAnimInstance.h"
#include "CharacterLocomotionComponent.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AnimNode_AssetPlayerBase.h"
#include "Animation/AnimSequence.h"
#include "Animation/BlendSpace.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"

namespace
{
	const FName UpperSlot(TEXT("UpperBody"));

	float Smooth(float Current, float Target, float Rate, float Dt)
	{
		return FMath::Lerp(Current, Target, 1.f - FMath::Exp(-Rate * Dt));
	}
}

void FFelixAnimProxy::Bind(UCharacterLocomotionAnimInstance& Anim)
{
	bActive = bHasHistory = bRigValid = false;
	GroundPlayer = AirPlayer = nullptr;
#if WITH_EDITOR
	if (FParse::Param(FCommandLine::Get(), TEXT("FelixLegacy"))) return;
#endif
	const auto Player = [this](const FName State)
	{
		const int32 Index = GetInstanceAssetPlayerIndex(TEXT("LocomotionStateMachine"), State);
		return Index == INDEX_NONE ? nullptr : GetMutableNodeFromIndex<FAnimNode_AssetPlayerBase>(Index);
	};
	GroundPlayer = Player(TEXT("Grounded"));
	AirPlayer = Player(TEXT("Airborne"));
	const UBlendSpace* Space = GroundPlayer ? Cast<UBlendSpace>(GroundPlayer->GetAnimAsset()) : nullptr;
	if (!Space || !AirPlayer || Space->GetFName() != TEXT("BS_Dzerzhinsky_Locomotion")) return;
	const auto Compatible = [Space](UAnimSequence* Asset)
	{
		return Asset && Asset->GetSkeleton() == Space->GetSkeleton() ? Asset : nullptr;
	};
	Land = Compatible(Anim.Landing);
	Fall = Compatible(Anim.Falling);
	bActive = true;
#if WITH_EDITOR
	bCheckSupport = FParse::Param(FCommandLine::Get(), TEXT("FelixChecks"));
#endif
}

void FFelixAnimProxy::Gather(UCharacterLocomotionAnimInstance& Anim, ACharacter& Character, float Dt)
{
	const auto* Movement = Character.GetCharacterMovement();
	if (!bActive || !Movement) return;
	const auto* Modes = Anim.Modes.IsValid() ? Anim.Modes.Get() : GetDefault<UCharacterLocomotionComponent>();
	const float Walk = FMath::Max(1.f, Modes->WalkSpeed);
	const float Run = FMath::Max(Walk + 1.f, Modes->RunSpeed);
	const float Sprint = FMath::Max(Run + 1.f, Modes->SprintSpeed);
	const FTransform Current = Character.GetMesh()->GetComponentTransform();
	const bool bReset = !bHasHistory || Dt > .25f || FVector::DistSquared(Current.GetLocation(),
		MeshWorld.GetLocation()) > FMath::Square(150.f);
	MeshWorld = Current;
	bHasHistory = true;
	Delta = FMath::Clamp(Dt, 0.f, .1f);
	const float PreviousSpeed = Speed;
	Speed = Anim.SpeedCmPerSecond;
	const float Target = Speed < Walk ? Speed * 175.f / Walk :
		Speed < Run ? 175.f + (Speed - Walk) * 137.5f / (Run - Walk) :
		312.5f + FMath::Min(1.f, (Speed - Run) / (Sprint - Run)) * 218.75f;
	if (bReset)
	{
		Axis = Target;
		Lean = Steering = Pelvis = Impact = FallWeight = 0.f;
		SinceLanding = 1.f;
		bAir = false;
	}
	Axis = Smooth(Axis, Target, Target > Axis ? 23.f : 18.f, Delta);
	if (FMath::Abs(Axis - Target) < .5f) Axis = Target;
	Anim.GroundSpeed = Axis;

	const FVector Velocity = Character.GetVelocity();
	const float Yaw = Character.GetActorRotation().Yaw;
	const float Direction = FMath::FindDeltaAngleDegrees(Yaw, float(Velocity.Rotation().Yaw));
	Steering = Smooth(Steering, Speed > 35.f ? FMath::Clamp(Direction, -35.f, 35.f) : 0.f, 12.f, Delta);
	const float Accel = (Speed - PreviousSpeed) / FMath::Max(Delta, .001f);
	Lean = Smooth(Lean, bReset || Anim.bIsInAir ? 0.f : FMath::Clamp(Accel * .004f, -5.f, 5.f), 12.f, Delta);

	if (Anim.bIsInAir)
	{
		if (!bAir)
		{
			AirTime = 0.f;
			bDropped = Velocity.Z < 80.f;
			Impact = 0.f;
		}
		AirTime += Delta;
		const float Takeoff = FMath::Max(Movement->JumpZVelocity, 1.f);
		FlightPhase = FMath::Clamp(.5f - .5f * float(Velocity.Z) / Takeoff, 0.f, .98f);
	}
	else if (bAir)
	{
		SinceLanding = 0.f;
		Impact = FMath::Clamp(-LastVertical / 500.f, 0.f, 1.3f);
	}
	bAir = Anim.bIsInAir;
	LastVertical = Velocity.Z;
	if (!bAir) SinceLanding += Delta;
	// Do not flash the tucked fall pose in the last frame of an ordinary jump.
	const bool bLongDrop = Velocity.Z < -1.05f * Movement->JumpZVelocity;
	FallWeight = Smooth(FallWeight, bAir && (bDropped || bLongDrop) ? 1.f : 0.f, 16.f, Delta);
	TraceFeet(Character, Delta, bReset);
}

void FFelixAnimProxy::UpdateAnimationNode(const FAnimationUpdateContext& Context)
{
	FAnimInstanceProxy::UpdateAnimationNode(Context);
	if (!bActive || !bHasHistory) return;
	if (bAir)
	{
		AirPlayer->SetAccumulatedTime(FMath::Max(0.f, FlightPhase - Delta));
	}
	if (!SlotCounter.IsSynchronized_Counter(GetSlotNodeInitializationCounter()))
	{
		SlotCounter.SynchronizeWith(GetSlotNodeInitializationCounter());
		RegisterSlotNodeWithAnimInstance(UpperSlot);
	}
	GetSlotWeight(UpperSlot, SlotWeight, SourceWeight, TotalWeight);
	UpdateSlotNodeWeight(UpperSlot, SlotWeight, Context.GetFinalBlendWeight());
}

bool FFelixAnimProxy::Evaluate(FPoseContext& Output)
{
	if (!bActive || !bRigValid || !bHasHistory) return false;
	EvaluateAnimationNode(Output);
	ApplyClips(Output);
	ApplyUpperBody(Output);
#if WITH_EDITOR
	if (bCheckSupport && !bAir && Axis == 0.f && Legs[0].bSupported && Legs[1].bSupported)
	{
		bCheckSupport = false;
		CheckSupport(Output);
	}
#endif
	PlaceFeet(Output.Pose);
	return true;
}

void FFelixAnimProxy::ApplyClips(FPoseContext& Output)
{
	FCompactPose& Pose = Output.Pose;
	const FCompactPoseBoneIndex Hips(0);
	const auto Overlay = [&](UAnimSequence* Clip, float Time, float Weight)
	{
		if (!Clip || Weight < .001f) return;
		FPoseContext Sample(Output);
		FAnimationPoseData Data(Sample);
		Clip->GetAnimationPose(Data, FAnimExtractContext(double(Time), false));
		for (const auto Bone : Pose.ForEachBoneIndex())
		{
			Pose[Bone].BlendWith(Sample.Pose[Bone], Weight);
		}
	};
	if (!bAir && SinceLanding < .31f)
	{
		const float Weight = FMath::SmoothStep(0.f, .055f, SinceLanding)
			* (1.f - FMath::SmoothStep(.08f, .31f, SinceLanding));
		Overlay(Land, SinceLanding, Weight * FMath::Clamp(Impact, 0.f, 1.f) * (Speed < 65.f ? 1.f : .32f));
	}
	if (Fall && FallWeight > .001f)
	{
		Overlay(Fall, FMath::Fmod(AirTime, float(Fall->GetPlayLength())), FallWeight);
	}

	const FQuat Turn(FVector::UpVector, FMath::DegreesToRadians(Steering));
	Pose[Hips].SetRotation(Turn * Pose[Hips].GetRotation());
	// Bend from the spine, preserving the leg chains and pelvis roll.
	const FQuat Parent = Pose[Hips].GetRotation();
	const FQuat Bend(FVector::XAxisVector, FMath::DegreesToRadians(-Lean));
	const FQuat Counter(FVector::UpVector, FMath::DegreesToRadians(-.55f * Steering));
	Pose[Spine].SetRotation(Parent.Inverse() * Counter * Bend * Parent * Pose[Spine].GetRotation());
}

void FFelixAnimProxy::ApplyUpperBody(FPoseContext& Output)
{
	if (!FAnimWeight::IsRelevant(SlotWeight)) return;
	FPoseContext Layer(Output);
	const FAnimationPoseData Source(Output);
	FAnimationPoseData Destination(Layer);
	SlotEvaluatePose(UpperSlot, Source, SourceWeight, Destination, SlotWeight, TotalWeight);
	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
	for (const auto Bone : Output.Pose.ForEachBoneIndex())
	{
		if (Bone == Spine || Bones.BoneIsChildOf(Bone, Spine))
		{
			Output.Pose[Bone] = Layer.Pose[Bone];
		}
	}
}
