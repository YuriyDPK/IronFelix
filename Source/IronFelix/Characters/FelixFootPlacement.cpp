#include "FelixAnimProxy.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "TwoBoneIK.h"

void FFelixAnimProxy::CacheBones()
{
	const bool bRebuild = bBoneCachesInvalidated || !bRigValid;
	FAnimInstanceProxy::CacheBones();
	if (!bActive || !bRebuild) return;
	const FBoneContainer& Bones = GetRequiredBones();
	const auto Index = [&Bones](FName Name)
	{
		return Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Bones.GetPoseBoneIndexForBoneName(Name)));
	};
	Spine = Index(TEXT("Spine"));
	const FCompactPoseBoneIndex Hips(0);
	bRigValid = Index(TEXT("Hips")) == Hips && Spine.IsValid() && Bones.GetParentBoneIndex(Spine) == Hips;
	for (int32 I = 0; I < 2; ++I)
	{
		GripBones[I][0]=Index(I?TEXT("RightArm"):TEXT("LeftArm"));
		GripBones[I][1]=Index(I?TEXT("RightForeArm"):TEXT("LeftForeArm"));
		GripBones[I][2]=Index(I?TEXT("RightHand"):TEXT("LeftHand"));
		auto& Leg = Legs[I];
		Leg.Thigh = Index(I ? TEXT("RightUpLeg") : TEXT("LeftUpLeg"));
		Leg.Knee = Index(I ? TEXT("RightLeg") : TEXT("LeftLeg"));
		Leg.Foot = Index(I ? TEXT("RightFoot") : TEXT("LeftFoot"));
		Leg.Toe = Index(I ? TEXT("RightToeBase") : TEXT("LeftToeBase"));
		bRigValid &= Leg.Thigh.IsValid() && Leg.Knee.IsValid() && Leg.Foot.IsValid() && Leg.Toe.IsValid()
			&& Bones.GetParentBoneIndex(Leg.Thigh) == Hips && Bones.GetParentBoneIndex(Leg.Knee) == Leg.Thigh
			&& Bones.GetParentBoneIndex(Leg.Foot) == Leg.Knee && Bones.GetParentBoneIndex(Leg.Toe) == Leg.Foot;
	}
}

void FFelixAnimProxy::TraceFeet(ACharacter& Character, float Dt, bool bReset)
{
	const auto* Movement = Character.GetCharacterMovement();
	const auto* Capsule = Character.GetCapsuleComponent();
	const float Bottom = Capsule->GetComponentLocation().Z - Capsule->GetScaledCapsuleHalfHeight();
	const float Alpha = bReset ? 1.f : 1.f - FMath::Exp(-24.f * Dt);
	const bool bTrace = Movement->IsMovingOnGround() && !Character.IsHidden() && !Character.GetAttachParentActor();
	FCollisionQueryParams Query(SCENE_QUERY_STAT(FelixSupport), false, &Character);
	const float Step = FMath::Min(38.f, Movement->MaxStepHeight);
	for (int32 I = 0; I < 2; ++I)
	{
		auto& Leg = Legs[I];
		FVector Normal = FVector::UpVector;
		float Height = 0.f;
		const bool bContinuous = Leg.bSupported && !bReset;
		Leg.bSupported = false;
		if (bTrace)
		{
			// A stair edge can lie between the ankle and toe. Probe the actual plant, or
			// predict one frame of toe travel in the mesh frame during the swing.
			FVector Probe = Character.GetMesh()->GetSocketLocation(I ? TEXT("RightToeBase") : TEXT("LeftToeBase"));
			const FVector Local = MeshWorld.InverseTransformPosition(Probe);
			if (bContinuous)
			{
				if (Leg.bLocked)
				{
					Probe = Leg.Plant;
				}
				else if (Speed > 25.f)
				{
					const FVector ToeTravel = MeshWorld.TransformVectorNoScale(Local - Leg.LastToeLocal);
					// When braking on a riser, blending to Idle rapidly brings the
					// trailing foot forward. Look ahead an extra frame for this swing.
					const bool bCatchUp = Leg.SupportZ < Bottom - 5. && Local.Y > Leg.LastToeLocal.Y
						&& Movement->GetCurrentAcceleration().IsNearlyZero();
					Probe += ToeTravel.GetClampedToMaxSize2D(18.) * (bCatchUp ? 2. : 1.);
				}
			}
			Leg.LastToeLocal = Local;
			const FVector Forward = MeshWorld.TransformVectorNoScale(FVector::YAxisVector);
			// Toe_End extends another 10 cm beyond ToeBase in the reference pose.
			if (Speed < 65.f && !Leg.bLocked) Probe += Forward * 4.;
			else if (!Leg.bLocked && bContinuous && Leg.SupportZ < Bottom - 3. && Movement->Velocity.Z >= 0.)
			{
				// On the last riser the boot tip can cross the edge before its pivot.
				Probe += Forward * 6.;
			}
			Probe.Z = Bottom;
			const FVector Range(0, 0, Step + 4.f);
			FHitResult Hit;
			if (Character.GetWorld()->LineTraceSingleByChannel(Hit, Probe + Range, Probe - Range,
				Capsule->GetCollisionObjectType(), Query) && !Hit.bStartPenetrating && Movement->IsWalkable(Hit))
			{
				// A predicted toe can be over the next tread while the heel still
				// rests on the upper one. Only spend a second trace at such a drop.
				if (bContinuous && !Leg.bLocked && Leg.SupportZ - Hit.ImpactPoint.Z > 4.)
				{
					const FVector Heel = Probe - Forward * 12.;
					FHitResult Rear;
					if (Character.GetWorld()->LineTraceSingleByChannel(Rear, Heel + Range, Heel - Range,
						Capsule->GetCollisionObjectType(), Query) && !Rear.bStartPenetrating && Movement->IsWalkable(Rear)
						&& Rear.ImpactPoint.Z > Hit.ImpactPoint.Z + 4.)
					{
						Hit = Rear;
					}
				}
				Leg.bSupported = true;
				Normal = MeshWorld.InverseTransformVectorNoScale(Hit.ImpactNormal);
				// Filter in world space so the capsule rising cannot lift a planted toe.
				// Follow an upward lip immediately, ease down on the trailing edge.
				Leg.SupportZ = bContinuous && Leg.SupportZ > Hit.ImpactPoint.Z
					? FMath::Lerp(Leg.SupportZ, Hit.ImpactPoint.Z, Alpha) : Hit.ImpactPoint.Z;
				Height = Leg.SupportZ - MeshWorld.GetLocation().Z;
			}
		}
		Leg.Height = FMath::Clamp(Height, -26.f, 24.f);
		Leg.Normal = FMath::Lerp(Leg.Normal, Normal, Alpha).GetSafeNormal();
		if (bReset || !Leg.bSupported)
		{
			Leg.bLocked = false;
			Leg.SlipOffset = FVector::ZeroVector;
		}
	}
}

void FFelixAnimProxy::PlaceFeet(FCompactPose& Pose)
{
	const FCompactPoseBoneIndex Root(0);
	// Street takes use the toe plane as their common ground datum.
	float ToeFloor = 0.f;
	const bool bLanding = !bAir && SinceLanding < (Speed < 65.f ? .2f : .11f);
	if (bLanding)
	{
		const auto ToeZ = [&](const FFelixLeg& Leg)
		{
			const FTransform Foot = Pose[Leg.Foot] * Pose[Leg.Knee] * Pose[Leg.Thigh] * Pose[Root];
			return Foot.TransformPosition(Pose[Leg.Toe].GetLocation()).Z;
		};
		ToeFloor = FMath::Clamp(FMath::Min(ToeZ(Legs[0]), ToeZ(Legs[1])), -5., 18.);
	}
	const float Floor = FMath::Min(Legs[0].Height, Legs[1].Height);
	const float Target = (Legs[0].bSupported || Legs[1].bSupported) ? FMath::Clamp(Floor - ToeFloor, -18.f, 10.f) : 0.f;
	Pelvis = FMath::Lerp(Pelvis, Target, 1.f - FMath::Exp(-23.f * Delta));
	const float Compression = SinceLanding < .32f ? Impact * 2.f * FMath::Sin(PI * SinceLanding / .32f) : 0.f;
	const float Offset = Pelvis - Compression;
	const FTransform Base = Pose[Root];
	Pose[Root].AddToTranslation(FVector(0, 0, Offset));
	for (auto& Leg : Legs)
	{
		FTransform Thigh = Pose[Leg.Thigh] * Base;
		FTransform Knee = Pose[Leg.Knee] * Thigh;
		FTransform Foot = Pose[Leg.Foot] * Knee;
		const FVector Toe = Foot.TransformPosition(Pose[Leg.Toe].GetLocation());
		const float Lift = Toe.Z - ToeFloor;
		// Near a riser, preserve enough clearance even before the normal stance phase.
		const float Clearance = FMath::Min(Lift, float(Toe.Z + Offset - Leg.Height));
		const float Contact = Leg.bSupported ? 1.f - FMath::SmoothStep(2.f, 10.f, Clearance) : 0.f;
		if (Contact <= .001f)
		{
			Leg.bLocked = false;
			Leg.SlipOffset = FVector::ZeroVector;
			continue;
		}
		const FVector ToeWorld = MeshWorld.TransformPosition(Toe);
		if (!Leg.bLocked && Lift < 2.f && Speed > 10.f)
		{
			Leg.Plant = ToeWorld;
			Leg.bLocked = true;
		}
		if (Leg.bLocked)
		{
			const FVector Error = MeshWorld.InverseTransformVectorNoScale(Leg.Plant - ToeWorld);
			Leg.SlipOffset = Error.GetClampedToMaxSize2D(8.f);
			Leg.SlipOffset.Z = 0.f;
			if (Error.SizeSquared2D() > 225.f || Lift > 4.f || Speed < 3.f)
			{
				Leg.bLocked = false;
			}
		}
		else
		{
			Leg.SlipOffset *= FMath::Exp(-22.f * Delta);
		}

		const FQuat Tilt = FQuat::Slerp(FQuat::Identity, FQuat::FindBetweenNormals(FVector::UpVector, Leg.Normal), Contact);
		const FVector Lever = Toe - Foot.GetLocation();
		FVector Goal = Foot.GetLocation() + Lever - Tilt.RotateVector(Lever) + Contact * Leg.SlipOffset;
		Goal.Z += FMath::Lerp(Offset, Leg.Height - ToeFloor - FMath::Clamp(Lift, -3.f, 2.f), Contact);
		// Even a deep intermediate blend must keep the actual toe above its tread.
		Goal.Z = FMath::Max(Goal.Z, Leg.Height - Tilt.RotateVector(Lever).Z);
		Thigh.AddToTranslation(FVector(0, 0, Offset));
		Knee.AddToTranslation(FVector(0, 0, Offset));
		Foot.AddToTranslation(FVector(0, 0, Offset));
		const FVector Forward = FRotator(0, Steering, 0).RotateVector(FVector::YAxisVector);
		const FVector Pole = Knee.GetLocation() + Forward * 35.f;
		AnimationCore::SolveTwoBoneIK(Thigh, Knee, Foot, Pole, Goal, false, 1., 1.);
		Foot.SetRotation(Tilt * Foot.GetRotation());
		Pose[Leg.Thigh] = Thigh.GetRelativeTransform(Pose[Root]);
		Pose[Leg.Knee] = Knee.GetRelativeTransform(Thigh);
		Pose[Leg.Foot] = Foot.GetRelativeTransform(Knee);
	}
}

void FFelixAnimProxy::PlaceHands(FCompactPose& Pose)
{
	FCSPose<FCompactPose> Space;
	Space.InitPose(Pose);
	for (int32 I=0;I<2;++I)
	{
		const auto* Chain=GripBones[I];
		if (!Chain[0].IsValid() || !Chain[1].IsValid() || !Chain[2].IsValid())continue;
		const FTransform Shoulder=Space.GetComponentSpaceTransform(Pose.GetParentBoneIndex(Chain[0]));
		FTransform Upper=Space.GetComponentSpaceTransform(Chain[0]);
		FTransform Elbow=Space.GetComponentSpaceTransform(Chain[1]);
		FTransform Wrist=Space.GetComponentSpaceTransform(Chain[2]);
		const FQuat Before=Elbow.GetRotation();
		const FVector Pole=Upper.GetLocation()+FVector(I?-35:35,-15,-85);
		AnimationCore::SolveTwoBoneIK(Upper,Elbow,Wrist,Pole,Grip[I],false,1.,1.);
		Wrist.SetRotation(Elbow.GetRotation()*Before.Inverse()*Wrist.GetRotation());
		const FTransform Goals[]={Upper.GetRelativeTransform(Shoulder),Elbow.GetRelativeTransform(Upper),Wrist.GetRelativeTransform(Elbow)};
		for(int32 J=0;J<3;++J)
		{
			Pose[Chain[J]].SetRotation(FQuat::Slerp(Pose[Chain[J]].GetRotation(),Goals[J].GetRotation(),GripBlend).GetNormalized());
		}
	}
}

void FFelixAnimProxy::SeatLegs(FCompactPose& Pose)
{
	const FCompactPoseBoneIndex Root(0);
	const float Seat=Travel.Seat;
	const FVector Hips=FMath::Lerp(Pose[Root].GetLocation(),FVector(0,0,90),Seat);
	Pose[Root].SetLocation(Hips);
	for(int I=0;I<2;++I)
	{
		const auto& L=Legs[I];
		FTransform Thigh=Pose[L.Thigh]*Pose[Root];
		FTransform Knee=Pose[L.Knee]*Thigh;
		FTransform Foot=Pose[L.Foot]*Knee;
		const float Side=I?-1:1;
		const float Swing=Travel.Side*Side<0 && !Travel.bCab?Travel.Swing:0.f;
		const FVector Rest=Foot.GetLocation();
		const FQuat Original=Foot.GetRotation();
		const FVector Target=Travel.bCab ? FVector(Side*14,54,-42) :
			FVector(Side*(39+Swing*10),5-38*Swing,-55+Swing*62);
		const FVector Pole=Hips+FVector(Side*(Travel.bCab?14:52),82,0);
		const FVector Goal=FMath::Lerp(Rest,Hips+Target,FMath::Max(Seat,Swing));
		AnimationCore::SolveTwoBoneIK(Thigh,Knee,Foot,Pole,Goal,false,1.,1.);
		Foot.SetRotation(Original);
		Pose[L.Thigh]=Thigh.GetRelativeTransform(Pose[Root]);
		Pose[L.Knee]=Knee.GetRelativeTransform(Thigh);
		Pose[L.Foot]=Foot.GetRelativeTransform(Knee);
	}
}
