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
	const FTransform& Rim, const FVector& Outside, float Seated)
{
	const float Blend = FMath::SmoothStep(0.f,1.f,Seated);
	const float Rise = 4*Blend*(1-Blend);
	Pose = Rest;
	FTransform& Root = Pose[0];
	const FVector Start = Outside+Root.GetLocation();
	const float Side = FMath::Sign(Outside.Y);
	Root.SetLocation(FMath::Lerp(Start,Config.Hip,Blend)+FVector(15,0,-12)*Rise);
	Root.SetRotation(FRotator(-17*Rise-4*Blend,Side*(-65*(1-Blend)),0).Quaternion()*Root.GetRotation());
	for (int32 I=1; I<Pose.Num(); ++I) { Pose[I] *= Pose[Parents[I]]; }
	for (int32 I=0; I<2; ++I)
	{
		const float Sign = I ? 1.f : -1.f;
		const FVector Grip = Rim.TransformPosition(FVector(0,Sign*Config.GripRadius,0));
		const FVector HandDir = Rim.TransformVectorNoScale(FVector(1,-Sign*.15,.22)).GetSafeNormal();
		Solve(Arms[I],Grip-HandDir*10,FVector(-.5,Sign*.5,-1),HandDir,FMath::SmoothStep(.1f,.88f,Seated));
		const float Delay = Sign==Side ? .24f : 0.f;
		const float T = FMath::SmoothStep(Delay,.76f+Delay,Seated);
		const FVector Foot = FMath::Lerp(Outside+FVector(0,Sign*11,-80),Config.Pedals+FVector(0,Sign*8,0),T)
			+FVector(14,0,38)*(4*T*(1-T));
		Solve(Legs[I],Foot,FVector(1,-Sign*.07,1),FVector(1,0,-.55),FMath::SmoothStep(0.f,.2f,Seated));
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
	const float Curl = FMath::SmoothStep(.65f,1.f,Seated);
	for (int32 I=0; I<2; ++I)
	{
		const auto& Hand = Pose[Arms[I].End];
		const FVector Direction = Hand.TransformVector(Rest[Arms[I].Tip].GetLocation()).GetSafeNormal();
		const FVector Inward = Rim.TransformVectorNoScale(FVector(0,I ? -1 : 1,0));
		const FVector Axis = Direction.Cross(Inward).GetSafeNormal();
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
