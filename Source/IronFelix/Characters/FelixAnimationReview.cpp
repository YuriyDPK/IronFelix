#if WITH_EDITOR
#include "CharacterLocomotionAnimInstance.h"
#include "FelixAnimProxy.h"
#include "NewHermitageTestRoute.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "HAL/IConsoleManager.h"
#include "InputKeyEventArgs.h"
#include "Misc/FileHelper.h"
#include "UnrealClient.h"

namespace FelixReview
{
	// Standalone only. The normal player spawn and CharacterMovement drive both runs.
	static void Start()
	{
		if (!IsRunningGame()) return;
		FString Dir = FPaths::ProjectSavedDir() / TEXT("Animation");
		FParse::Value(FCommandLine::Get(), TEXT("FelixOutput="), Dir);
		IFileManager::Get().MakeDirectory(*Dir, true);
		const bool bStairs = FParse::Param(FCommandLine::Get(), TEXT("FelixStairs"));
		const bool bChecks = FParse::Param(FCommandLine::Get(), TEXT("FelixChecks"));
		const bool bKeyPoses = FParse::Param(FCommandLine::Get(), TEXT("FelixKeyPoses"));
		const bool bFrames = FParse::Param(FCommandLine::Get(), TEXT("FelixCapture"));
		FWorldDelegates::OnWorldPostActorTick.AddLambda([Dir, bStairs, bChecks, bFrames, bKeyPoses, Frame = -120, Last = 0.,
			Rows = FString(TEXT("frame,ms,x,y,z,yaw,speed,axis,air,leftX,leftY,leftZ,rightX,rightY,rightZ,hips,heading,handZ,leftGround,rightGround\n"))]
			(UWorld* World, ELevelTick, float) mutable
		{
			if (!World->IsGameWorld() || !World->GetMapName().EndsWith(TEXT("Petrograd_Blockout"))) return;
			APlayerController* PC = World->GetFirstPlayerController();
			ACharacter* Player = PC ? PC->GetCharacter() : nullptr;
			if (!Player || Frame > 390) return;
			auto* Mesh = Player->GetMesh();
			auto* Anim = Cast<UCharacterLocomotionAnimInstance>(Mesh->GetAnimInstance());
			if (!Anim) return;
			const auto Key = [PC](FKey K, bool bDown)
			{
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(K, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
			};
			const double Now = FPlatformTime::Seconds();
			const int32 N = Frame++;
			if (N == -100)
			{
				if (auto* Arm = Player->FindComponentByClass<USpringArmComponent>())
				{
					Arm->TargetArmLength = 275.f;
					Arm->SocketOffset = FVector(0, 0, 5);
				}
				UE_LOG(LogTemp, Display, TEXT("FELIX_REVIEW %s %s speed=%.1f"), *World->GetName(),
					*Anim->GetClass()->GetName(), Player->GetCharacterMovement()->MaxWalkSpeed);
			}
			if (bStairs && N == -100)
			{
				// PQuay is permanent. The NH17 pavement may already have streamed in.
				const FVector Start = NewHermitageTestRoute::Foot;
				FHitResult Hit;
				if (!World->LineTraceSingleByChannel(Hit, Start, Start - FVector(0,0,120), ECC_Pawn)
					|| !Player->GetCharacterMovement()->IsWalkable(Hit)
					|| (FMath::Abs(Hit.ImpactPoint.Z) > 2. && FMath::Abs(Hit.ImpactPoint.Z - 14.1) > 2.)
					|| !Player->TeleportTo(Start, FRotator(0, NewHermitageTestRoute::Yaw, 0)))
				{
					UE_LOG(LogTemp, Error, TEXT("FELIX_STAIRS quay unavailable"));
					FPlatformMisc::RequestExit(false);
					return;
				}
				Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
			}
			if (bChecks && N == -80)
			{
				auto* Clip = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Characters/Dzerzhinsky/Animations/Meshy_AI_The_Iron_Commissar_20261218_animated_mixamo_All_animationRegular_Jump.Meshy_AI_The_Iron_Commissar_20261218_animated_mixamo_All_animationRegular_Jump"));
				if (Clip) Anim->PlaySlotAnimationAsDynamicMontage(Clip, TEXT("UpperBody"), .08f, .08f);
			}
			if (bChecks && N == -57)
			{
				const float Hand = Mesh->GetSocketLocation(TEXT("LeftHand")).Z;
				const float Toe = Mesh->GetSocketLocation(TEXT("LeftToeBase")).Z;
				UE_LOG(LogTemp, Display, TEXT("FELIX_SLOT hand=%.2f toe=%.2f"), Hand, Toe);
			}
			if (N < 0)
			{
				Last = Now;
				PC->SetControlRotation(FRotator(-6, bStairs ? NewHermitageTestRoute::Yaw : 62., 0));
				return;
			}
			if (N == 390)
			{
				FFileHelper::SaveStringToFile(Rows, *(Dir / TEXT("route.csv")));
				UE_LOG(LogTemp, Display, TEXT("FELIX_REVIEW_DONE %d"), N);
				FPlatformMisc::RequestExit(false);
				return;
			}
			const FVector Origin = Player->GetActorLocation();
			const auto Point = [Mesh](FName Name) { return Mesh->GetSocketLocation(Name); };
			const FVector L = Point(TEXT("LeftToeBase")), R = Point(TEXT("RightToeBase"));
			const FVector Across = Point(TEXT("LeftUpLeg")) - Point(TEXT("RightUpLeg"));
			const auto Ground = [&](FVector Position)
			{
				if (!bStairs) return 0.;
				Position.Z = Origin.Z - 45.;
				FHitResult Hit;
				const FCollisionQueryParams Query(SCENE_QUERY_STAT(FelixCheck), false, Player);
				return World->LineTraceSingleByChannel(Hit, Position, Position - FVector(0,0,100), ECC_Pawn, Query)
					? Hit.ImpactPoint.Z : -999.;
			};
			Rows += FString::Printf(TEXT("%d,%.4f,%.3f,%.3f,%.3f,%.2f,%.3f,%.3f,%d,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.2f,%.2f,%.3f,%.3f\n"),
				N, (Now - Last) * 1000., Origin.X, Origin.Y, Origin.Z, Player->GetActorRotation().Yaw,
				Anim->SpeedCmPerSecond, Anim->GroundSpeed, int(Anim->bIsInAir), L.X, L.Y, L.Z, R.X, R.Y, R.Z,
				Point(TEXT("Hips")).Z, FRotator::NormalizeAxis(Across.Rotation().Yaw + 90.), Point(TEXT("LeftHand")).Z, Ground(L), Ground(R));
			Last = Now;
			if (bFrames || (bKeyPoses && (N == 140 || N == 199 || N == 270 || N == 309)))
			{
				FScreenshotRequest::RequestScreenshot(Dir / FString::Printf(TEXT("%04d.png"), N), false, false);
			}
			if (bStairs)
			{
				const FVector Up = FRotator(0, NewHermitageTestRoute::Yaw, 0).Vector();
				// End each leg on the same landing at the faster run speed.
				const double Travel = FVector::DotProduct(Origin - NewHermitageTestRoute::Foot, Up);
				if (N < 110 && Travel < 910.) Player->AddMovementInput(Up);
				if (N >= 150 && N < 260 && Travel > 30.) Player->AddMovementInput(-Up);
				if (N == 290 && Player->GetCharacterMovement()->IsMovingOnGround())
				{
					if (Player->TeleportTo(Origin + FVector(0,0,260), Player->GetActorRotation()))
					{
						Player->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
					}
				}
				return;
			}
			if (N == 15 || N == 293) Player->Jump();
			if (N == 20 || N == 298) Player->StopJumping();
			if (N == 101 || N == 174) Key(EKeys::CapsLock, true);
			if (N == 103 || N == 176) Key(EKeys::CapsLock, false);
			if (N == 237) Key(EKeys::LeftShift, true);
			if (N == 335) Key(EKeys::LeftShift, false);
			const float View = N < 55 ? 62.f : N < 110 ? 157.f : 32.f;
			PC->SetControlRotation(FRotator(-6, View, 0));
			if (N >= 110 && N < 355)
			{
				const float Travel = N < 330 ? 103.3f : 51.f;
				Player->AddMovementInput(FRotator(0, Travel, 0).Vector());
			}
		});
	}
	static FAutoConsoleCommand Command(TEXT("IronFelix.ReviewAnimation"), TEXT("Profile a fixed 390-frame locomotion route, then quit."),
		FConsoleCommandDelegate::CreateStatic(&Start));
}

// Feed synthetic trace results to an isolated copy of the real idle pose. No world geometry required.
void FFelixAnimProxy::CheckSupport(FPoseContext& Output)
{
	const float OldPelvis = Pelvis;
	const FFelixLeg OldLeft = Legs[0], OldRight = Legs[1];
	FPoseContext Probe(Output);
	Probe.Pose.CopyBonesFrom(Output.Pose);
	Legs[0].Height = 12.f;
	Legs[1].Height = -3.f;
	Legs[0].Normal = FRotator(12.f, 0.f, 0.f).RotateVector(FVector::UpVector);
	// Initialise the settled offset using the Street sole datum (0 cm).
	Pelvis = FMath::Min(Legs[0].Height, Legs[1].Height);
	PlaceFeet(Probe.Pose);
	const auto Foot = [](const FCompactPose& Pose, const FFelixLeg& Leg)
	{
		return Pose[Leg.Foot] * Pose[Leg.Knee] * Pose[Leg.Thigh] * Pose[FCompactPoseBoneIndex(0)];
	};
	const FTransform L = Foot(Probe.Pose, Legs[0]), R = Foot(Probe.Pose, Legs[1]);
	const float Step = (Probe.Pose[Legs[0].Toe] * L).GetLocation().Z - (Probe.Pose[Legs[1].Toe] * R).GetLocation().Z;
	const float Tilt = FMath::RadiansToDegrees(L.GetRotation().AngularDistance(Foot(Output.Pose, Legs[0]).GetRotation()));
	UE_LOG(LogTemp, Display, TEXT("FELIX_SUPPORT step=%.2f tilt=%.2f finite=%d"), Step, Tilt, !Probe.ContainsNaN());
	Legs[0] = OldLeft;
	Legs[1] = OldRight;
	Pelvis = OldPelvis;
}
#endif
