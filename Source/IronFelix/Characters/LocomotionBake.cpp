#if WITH_EDITOR
#include "Animation/AnimBlueprint.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimData/IAnimationDataController.h"
#include "Animation/AnimData/IAnimationDataModel.h"
#include "AnimGraphNode_SequencePlayer.h"
#include "Kismet2/BlueprintEditorUtils.h"
#include "Kismet2/KismetEditorUtilities.h"
#include "HAL/IConsoleManager.h"

namespace LocomotionBake
{
	enum class EClip { Run, Sprint, Air };

	// Time measured from the right-foot contact. The jog takes longer over
	// each planted foot, without slowing the entire leg recovery.
	static double Phase(EClip Clip, double T)
	{
		switch (Clip)
		{
		case EClip::Run:
			return T-.32*FMath::Sin(4*UE_DOUBLE_PI*(T-.11))/(4*UE_DOUBLE_PI);
		case EClip::Sprint:
			return T-.24;
		default:
			// From takeoff through the first landing, before the next running stride.
			return T<=.5 ? T*.8 : .4+(T-.5)*.68;
		}
	}

	static bool Bake(UAnimSequence* Input, UAnimSequence* Output, EClip Clip)
	{
		if (!Input || !Output || Input==Output || Input->GetSkeleton()!=Output->GetSkeleton()) return false;
		const IAnimationDataModel* Source=Input->GetDataModel();
		TArray<FName> Names;
		Source->GetBoneTrackNames(Names);
		if (!Names.Contains(TEXT("Hips")) || Source->GetNumberOfFrames()<2) return false;
		const bool bAir=Clip==EClip::Air;
		const int32 N=bAir ? FMath::RoundToInt(Source->GetFrameRate().AsDecimal()*1.02) : Source->GetNumberOfFrames();
		auto& Edit=Output->GetController();
		IAnimationDataController::FScopedBracket Scope(Edit,NSLOCTEXT("Locomotion","Bake","Bake movement"),false);
		if (bAir) Edit.SetNumberOfFrames(FFrameNumber(N),false);
		for (const FName Bone:Names)
		{
			TArray<FTransform> Keys;
			Source->GetBoneTrackTransforms(Bone,Keys);
			if (Keys.IsEmpty()) return false;
			TArray<FVector3f> Positions,Scales;
			TArray<FQuat4f> Rotations;
			for (int32 I=0; I<=N; ++I)
			{
				const double T=double(I)/N;
				double U=Phase(Clip,T);
				if (!bAir) U-=FMath::FloorToDouble(U);
				const double Frame=U*(Keys.Num()-1);
				const int32 J=FMath::FloorToInt(Frame);
				FTransform Key;
				Key.Blend(Keys[J],Keys[FMath::Min(J+1,Keys.Num()-1)],Frame-J);
				if (bAir && Bone==TEXT("Hips"))
				{
					// Capsule motion owns the entire ballistic arc. Keep hip roll and leg tuck.
					const FVector P=Key.GetLocation();
					Key.SetLocation(FVector(P.X,0,86.+3.*FMath::Sin(UE_DOUBLE_PI*T)));
				}
				if (Key.ContainsNaN()) return false;
				Positions.Emplace(Key.GetLocation());
				Scales.Emplace(Key.GetScale3D());
				Rotations.Emplace(Key.GetRotation().GetNormalized());
			}
			if (!Edit.SetBoneTrackKeys(Bone,Positions,Rotations,Scales,false)) return false;
		}
		return true;
	}

	static void Prepare()
	{
		const bool bStreet=FParse::Param(FCommandLine::Get(),TEXT("StreetMotion"));
		if (!bStreet && !FParse::Param(FCommandLine::Get(),TEXT("BakeFelixMotion"))) return;
		const FString Root=TEXT("/Game/Characters/Dzerzhinsky/");
		const FString Prefix=Root+TEXT("Animations/Meshy_AI_The_Iron_Commissar_20261218_animated_mixamo_All_animation");
		const FString Folder=Root+TEXT("Animation/");
		auto* BP=LoadObject<UAnimBlueprint>(nullptr,*(Folder+TEXT("ABP_Dzerzhinsky_Locomotion.ABP_Dzerzhinsky_Locomotion")));
		if (!BP) return;
		auto Sequence=[](const FString& Path)
		{
			return LoadObject<UAnimSequence>(nullptr,*(Path+TEXT(".")+FPaths::GetCleanFilename(Path)));
		};
		UAnimSequence* Jump=Sequence(Folder+TEXT("A_FelixJump"));
		UAnimSequence* Previous=Sequence(Prefix+TEXT("Regular_Jump"));
		if (bStreet)
		{
			Previous=Jump;
			Jump=Sequence(Folder+TEXT("Street/A_Street_Jump"));
		}
		UAnimGraphNode_SequencePlayer* Player=nullptr;
		TArray<UEdGraph*> Graphs;
		BP->GetAllGraphs(Graphs);
		for (auto* Graph:Graphs)
		{
			for (auto& Node:Graph->Nodes)
			{
				if (auto* P=Cast<UAnimGraphNode_SequencePlayer>(Node))
				{
					auto* Asset=P->Node.GetSequence();
					if (Asset && (Asset==Previous || Asset==Jump))
					{
						if (Player) return;
						Player=P;
					}
				}
			}
		}
		if (!Player || !Jump || !Previous) return;
		if (!bStreet && (!Bake(Sequence(Prefix+TEXT("Run_03")),Sequence(Folder+TEXT("A_FelixRun")),EClip::Run)
			|| !Bake(Sequence(Prefix+TEXT("Running")),Sequence(Folder+TEXT("A_FelixSprint")),EClip::Sprint)
			|| !Bake(Sequence(Prefix+TEXT("Jump_Over_Obstacle_2")),Jump,EClip::Air))) return;

		Player->Modify();
		Player->Node.SetSequence(Jump);
		Player->Node.SetLoopAnimation(false);
		FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(BP);
		FKismetEditorUtilities::CompileBlueprint(BP);
		if (BP->Status==BS_Error || Player->Node.GetSequence()!=Jump) return;
		UE_LOG(LogTemp,Display,TEXT("FELIX_MOTION_BAKED air=%.3fs"),Jump->GetPlayLength());
	}
	static FAutoConsoleCommand Command(TEXT("IronFelix.BakeLocomotion"),TEXT("Prepare selected Mixamo takes on copies for this character"),
		FConsoleCommandDelegate::CreateStatic(&Prepare));
}
#endif
