#include "DriverPose.h"
#include "VehicleSetup.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"

bool FDriverPose::Capture(USkeletalMeshComponent& Source, UPoseableMeshComponent& Display)
{
	USkeletalMesh* Asset = Source.GetSkeletalMeshAsset();
	if (!Asset || Source.GetBoneIndex(TEXT("Hips")) != 0) { return false; }
	for (int I=0; I<2; ++I)
	{
		const FString Side = I ? TEXT("Right") : TEXT("Left");
		auto Index = [&](const TCHAR* Name){ return Source.GetBoneIndex(FName(*(Side+Name))); };
		Arms[I] = {Index(TEXT("Arm")),Index(TEXT("ForeArm")),Index(TEXT("Hand")),Index(TEXT("HandMiddle1"))};
		Fingers[I].Reset();
		for (const TCHAR* Name : {TEXT("HandIndex1"),TEXT("HandMiddle1"),TEXT("HandRing1"),TEXT("HandPinky1")})
		{
			const int32 Bone = Index(Name);
			if (Bone!=INDEX_NONE) { Fingers[I].Add(Bone); }
		}
		Legs[I] = {Index(TEXT("UpLeg")),Index(TEXT("Leg")),Index(TEXT("Foot")),Index(TEXT("ToeBase"))};
		for (const FLimb& Chain : {Arms[I],Legs[I]})
		{
			if (Chain.A<0 || Chain.B<0 || Chain.End<0 || Chain.Tip<0) { return false; }
		}
	}
	Display.SetSkinnedAssetAndUpdate(Asset);
	Display.CopyPoseFromSkeletalComponent(&Source);
	Rest = Display.BoneSpaceTransforms;
	Parents.SetNum(Rest.Num());
	if (Rest.Num()!=Asset->GetRefSkeleton().GetNum()) { return false; }
	for (int32 I=0; I<Rest.Num(); ++I)
	{
		Parents[I] = Asset->GetRefSkeleton().GetParentIndex(I);
	}
	// Capture the live idle stance including the mesh's authored forward-axis correction.
	Rest[0] *= Source.GetRelativeTransform();
	for (int32 I=0; I<Source.GetNumMaterials(); ++I) { Display.SetMaterial(I,Source.GetMaterial(I)); }
	return true;
}

void FDriverPose::Solve(const FLimb& L, const FVector& Goal, const FVector& Pole, const FVector& TipDirection, float Weight)
{
	auto& Upper = Pose[L.A];
	auto& Lower = Pose[L.B];
	auto& End = Pose[L.End];
	const FVector A = Upper.GetLocation();
	const FVector OldB = Lower.GetLocation();
	const FVector OldC = End.GetLocation();
	const FVector Offset = Goal-A;
	const FVector Axis = Offset.GetSafeNormal();
	if (Axis.IsNearlyZero() || Weight<=0) return;
	const double U = FVector::Distance(A,OldB);
	const double V = FVector::Distance(OldB,OldC);
	const double Reach = FMath::Clamp(Offset.Size(),FMath::Abs(U-V)+.01,U+V-.01);
	const double Along = (Reach*Reach+U*U-V*V)/(2*Reach);
	const FVector Bend = FVector::VectorPlaneProject(Pole,Axis).GetSafeNormal();
	const FVector B = A+Axis*Along+Bend*FMath::Sqrt(FMath::Max(0.,U*U-Along*Along));
	const FVector C = A+Axis*Reach;
	auto Aim = [Weight](FTransform& Bone, const FVector& Old, const FVector& Target)
	{
		const FQuat Delta = FQuat::FindBetweenNormals(Old.GetSafeNormal(),Target.GetSafeNormal());
		Bone.SetRotation((FQuat::Slerp(FQuat::Identity,Delta,Weight)*Bone.GetRotation()).GetNormalized());
	};
	Aim(Upper,OldB-A,B-A);
	Aim(Lower,OldC-OldB,C-B);
	Aim(End,Pose[L.Tip].GetLocation()-OldC,TipDirection);
	Lower.SetLocation(Upper.TransformPosition(Rest[L.B].GetLocation()));
	End.SetLocation(Lower.TransformPosition(Rest[L.End].GetLocation()));
}

void FDriverPose::Evaluate(UPoseableMeshComponent& Display, const UVehicleSetup& Config,
	const FTransform& Rim, const FVector& Outside, float Seated, const FVector& Handle, float Reach)
{
	const float Side = FMath::Sign(Outside.Y);
	const float Seat = FMath::SmoothStep(.13f,.87f,Seated);
	const float Duck = FMath::Square(FMath::Sin(UE_PI*Seated));
	const float Turn = FMath::SmoothStep(.20f,.80f,Seated);
	const FRotator Facing(0,-65*Side,0);
	const FTransform Standing = Rest[0]*FTransform(Facing,Outside);
	const FVector Lean = FMath::Lerp(FVector(8,-12*Side,-4),FVector(6,10*Side,-2),Seat);
	Pose = Rest;
	FTransform& Root = Pose[0];
	Root.SetLocation(FMath::Lerp(Standing.GetLocation(),Config.Hip,Seat)
		+ FVector(11,0,-13)*Duck + Lean*Reach);
	const FRotator Bend(-4*Seat-23*Duck-16*Reach, Facing.Yaw*(1-Turn)+22*Side*Reach*Seat,-6*Side*Duck);
	Root.SetRotation((Bend.Quaternion()*Rest[0].GetRotation()).GetNormalized());
	for (int32 I=1; I<Pose.Num(); ++I) { Pose[I] *= Pose[Parents[I]]; }

	for (int32 I=0; I<2; ++I)
	{
		const float Sign = I ? 1.f : -1.f;
		const bool bDoorSide = Sign==Side;
		const FVector Grip = Rim.TransformPosition(FVector(0,Sign*Config.GripRadius,0));
		const FVector WheelDir = Rim.TransformVectorNoScale(FVector(1,-Sign*.15,.22)).GetSafeNormal();
		const float OnWheel = bDoorSide ? FMath::SmoothStep(.62f,.96f,Seated) : FMath::SmoothStep(.16f,.60f,Seated);
		const float Latch = bDoorSide ? Reach : 0.f;
		const FVector DoorDir = (Handle-Pose[Arms[I].A].GetLocation()).GetSafeNormal();
		const FVector HandDir = FMath::Lerp(WheelDir,DoorDir,Latch).GetSafeNormal();
		const FVector Hand = FMath::Lerp(Grip,Handle,Latch);
		Solve(Arms[I],Hand-HandDir*9,FVector(-.5,Sign*.5,-1),HandDir,FMath::Max(OnWheel,Latch));

		// Inward foot steps first. The other remains planted until the hips cross
		// the sill. Reversing the same path plants the outside foot first on exit.
		FTransform Planted = Rest[Legs[I].End];
		for (int32 Bone=Parents[Legs[I].End]; Bone>0; Bone=Parents[Bone]) Planted *= Rest[Bone];
		Planted *= Standing;
		const FVector Start = Planted.GetLocation();
		const FVector Board(Config.RunningBoard.X+(bDoorSide ? -9 : 9),Side*Config.RunningBoard.Y,Config.RunningBoard.Z);
		const FVector Pedal = Config.Pedals+FVector(0,Sign*8,0);
		const float Step = FMath::SmoothStep(bDoorSide ? .46f : .03f,bDoorSide ? .72f : .25f,Seated);
		const float In = FMath::SmoothStep(bDoorSide ? .73f : .28f,bDoorSide ? .99f : .61f,Seated);
		FVector Foot = FMath::Lerp(FMath::Lerp(Start,Board,Step),Pedal,In);
		Foot.Z += 4*(15*Step*(1-Step)+17*In*(1-In));
		const FVector Toe = Planted.TransformVector(Rest[Legs[I].Tip].GetLocation()).GetSafeNormal();
		const FVector Forward = FMath::Lerp(Toe,FVector(1,0,-.55),Step);
		Solve(Legs[I],Foot,FMath::Lerp(Facing.Vector(),FVector(1,0,0),Step)+FVector(0,Sign*.15,.8),
			Forward,FMath::Max(Reach,FMath::SmoothStep(0.f,.14f,Seated)));
	}
	auto& Local = Display.BoneSpaceTransforms;
	Local = Rest;
	Local[0] = Root;
	for (int32 I=0; I<2; ++I)
	{
		for (const FLimb& Chain : {Arms[I],Legs[I]})
		{
			for (int32 Index : {Chain.A,Chain.B,Chain.End})
			{
				Local[Index].SetRotation((Pose[Parents[Index]].GetRotation().Inverse()*Pose[Index].GetRotation()).GetNormalized());
			}
		}
	}
	// Curl the four non-thumb fingers toward the palm, about their shared bend axis.
	const float WheelCurl = FMath::SmoothStep(.65f,1.f,Seated);
	for (int32 I=0; I<2; ++I)
	{
		const auto& Hand = Pose[Arms[I].End];
		const FVector Direction = Hand.TransformVector(Rest[Arms[I].Tip].GetLocation()).GetSafeNormal();
		const float Latch = (I ? 1.f : -1.f)==Side ? Reach : 0.f;
		const float Curl = FMath::Max(WheelCurl,Latch);
		const FVector Inward = FMath::Lerp(Rim.TransformVectorNoScale(FVector(0,I ? -1 : 1,0)),
			FVector(0,0,-1),Latch).GetSafeNormal();
		const FVector Axis = Direction.Cross(Inward).GetSafeNormal();
		if (Axis.IsNearlyZero()) continue;
		for (int32 Finger : Fingers[I])
		{
			const FVector LocalAxis = Hand.GetRotation().UnrotateVector(Axis);
			const FQuat Fold(LocalAxis, FMath::DegreesToRadians(32.f*Curl));
			Local[Finger].SetRotation((Fold*Rest[Finger].GetRotation()).GetNormalized());
		}
	}
	Display.MarkRefreshTransformDirty();
	Display.RefreshBoneTransforms();
}
