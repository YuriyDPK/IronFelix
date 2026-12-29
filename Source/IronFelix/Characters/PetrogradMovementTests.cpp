#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "../UI/CityInterface.h"
#include "NewHermitageTestRoute.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedPlayerInput.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "GameFramework/WorldSettings.h"
#include "InputKeyEventArgs.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "WorldPartition/WorldPartitionSubsystem.h"

namespace PetrogradMovement
{
enum class ERoute { GhostRecovery, Smolny, Island, Nevsky, Passage, Stairs, Incline };
enum class EStep { Start, Reject, Request, Travel, Settle, Walk, Run, Sprint, Jump, Approach, Turn, Out, Back, Stop };

struct FRoute
{
	ERoute Kind;
	const TCHAR* Name;
	FVector2D Destination;
	float Yaw;
	double Distance;
	double Rise;
};

// Metres on the plan. Distances and heights in the level are centimetres.
static const FRoute Routes[] = {
	{ERoute::GhostRecovery, TEXT("GhostRecovery"), {-56,-235}, 0, 0, 0},
	{ERoute::Smolny, TEXT("Smolny"), {4513,-1075}, 0, 150, 0},
	{ERoute::Island, TEXT("Island"), {-549,-833}, 0, 150, 0},
	{ERoute::Nevsky, TEXT("Nevsky"), {-19.464,-4.601}, -76.7f, 1600, 0},
	{ERoute::Passage, TEXT("Passage"), {-44.0506,-338.3013}, -36.08055f, 5200, 0},
	{ERoute::Stairs, TEXT("Stairs"), FCityMap::ToMap(NewHermitageTestRoute::Street), NewHermitageTestRoute::Yaw, 870, 190},
	{ERoute::Incline, TEXT("Incline"), {-56,-235}, 0, 590, 75}
};

static void Key(APlayerController* PC, FKey K, bool Down)
{
	PC->InputKey(FInputKeyEventArgs::CreateSimulated(K, Down ? IE_Pressed : IE_Released, Down ? 1.f : 0.f));
}

static bool Supported(ACharacter* Person)
{
	const auto* Movement = Person->GetCharacterMovement();
	const auto* Capsule = Person->GetCapsuleComponent();
	const auto& Floor = Movement->CurrentFloor;
	const auto* Base = Floor.HitResult.GetComponent();
	return Person->GetActorEnableCollision() && Capsule->IsQueryCollisionEnabled() && !Movement->bCheatFlying &&
		Movement->MovementMode == MOVE_Walking && Floor.IsWalkableFloor() && Base && Floor.HitResult.GetActor() &&
		Person->GetMovementBaseObject() == Base && Base->GetCollisionResponseToChannel(ECC_Pawn) == ECR_Block &&
		Capsule->GetCollisionResponseToChannel(Base->GetCollisionObjectType()) == ECR_Block;
}

struct FRun
{
	EStep Step = EStep::Start;
	const FRoute* Route = nullptr;
	double Since = 0, Started = FPlatformTime::Seconds(), Peak = 0;
	FVector Origin = FVector::ZeroVector;
	TWeakObjectPtr<ACharacter> Player;
	TWeakObjectPtr<UBoxComponent> Ramp;
	bool bAirborne = false;

	void Cleanup()
	{
		if (Ramp.IsValid()) Ramp->DestroyComponent();
		if (auto* PC = Player.IsValid() ? Cast<APlayerController>(Player->GetController()) : nullptr)
		{
			for (FKey K : {EKeys::W,EKeys::A,EKeys::S,EKeys::LeftShift,EKeys::CapsLock,EKeys::SpaceBar}) Key(PC,K,false);
		}
	}
};
}

IMPLEMENT_COMPLEX_AUTOMATION_TEST(FPetrogradMovementTest, "IronFelix.Locomotion.PetrogradTravel",
	EAutomationTestFlags::ClientContext | EAutomationTestFlags::EngineFilter)

void FPetrogradMovementTest::GetTests(TArray<FString>& Names, TArray<FString>& Commands) const
{
	for (const auto& Route : PetrogradMovement::Routes)
	{
		Names.Add(Route.Name);
		Commands.Add(Route.Name);
	}
}

bool FPetrogradMovementTest::RunTest(const FString& Parameters)
{
	using namespace PetrogradMovement;
	auto Run = MakeShared<FRun>();
	for (const FRoute& Route : Routes)
		if (Parameters == Route.Name) Run->Route = &Route;
	if (!Run->Route) return false;
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, Run]()
	{
		auto* World = GEngine->GetCurrentPlayWorld();
		auto* PC = World ? World->GetFirstPlayerController() : nullptr;
		auto* Person = PC ? PC->GetCharacter() : nullptr;
		auto* UI = World ? World->GetSubsystem<UCityInterface>() : nullptr;
		const FRoute& Route = *Run->Route;
		auto Fail = [&](const TCHAR* Reason)
		{
			AddError(FString::Printf(TEXT("%s / step %d: %s (%s)"),Route.Name,int32(Run->Step),Reason,
				Person ? *Person->GetActorLocation().ToString() : TEXT("no pawn")));
			// A refused transfer leaves the map paused. Do not pass it on to the next test.
			if (UI && UI->Page == ECityPage::Map && Run->Player.IsValid()) UI->Action(ECityAction::Back);
			const auto* FailedMovement = Run->Player.IsValid() ? Run->Player->GetCharacterMovement() : nullptr;
			if (Route.Kind == ERoute::GhostRecovery && FailedMovement && FailedMovement->bCheatFlying)
				Run->Player->ClientCheatWalk();
			Run->Cleanup();
			return true;
		};
		if (!Person || !UI || !World->GetMapName().EndsWith(TEXT("Petrograd_Blockout")) ||
			(Run->Step != EStep::Start && Run->Player.Get() != Person))
			return Fail(TEXT("Expected the same possessed character in Petrograd_Blockout -game"));
		if (FPlatformTime::Seconds() - Run->Started > 240) return Fail(TEXT("Route timed out"));

		auto* Movement = Person->GetCharacterMovement();
		auto* Capsule = Person->GetCapsuleComponent();
		if (!Movement || !Capsule) return Fail(TEXT("Missing character movement or capsule"));
		const FVector Here = Person->GetActorLocation();
		const double Now = World->GetTimeSeconds();
		const double T = Now - Run->Since;
		const double Speed = Movement->Velocity.Size2D();
		const FVector Axis = FRotator(0,Route.Yaw,0).Vector();
		const double Progress = (Here - Run->Origin).Dot(Axis);
		auto Next = [&](EStep Step){ Run->Since = Now; Run->Step = Step; };
		if (Run->Step >= EStep::Walk && Here.Z < Run->Origin.Z - 15) return Fail(TEXT("Fell through floor"));
		switch (Run->Step)
		{
		case EStep::Start:
		{
			if (Now < 1. || !UI->Screen) break;
			Run->Player = Person;
			TActorIterator<APlayerStart> Start(World);
			if (!Start || !World->GetAuthGameMode() || !PC->IsLocalController() || Person->GetController() != PC || !Supported(Person))
				return Fail(TEXT("No valid spawn, possession or floor"));
			auto* Mesh = Person->GetMesh();
			TestTrue(TEXT("Enhanced input"),Cast<UEnhancedPlayerInput>(PC->PlayerInput) && Cast<UEnhancedInputComponent>(Person->InputComponent));
			TestTrue(TEXT("Pawn capsule"),Movement->UpdatedComponent == Capsule && Capsule->GetCollisionObjectType() == ECC_Pawn &&
				Capsule->GetCollisionResponseToChannel(ECC_WorldStatic) == ECR_Block && Movement->GetGravityZ() < 0);
			TestTrue(TEXT("Skeletal mesh attached at feet"),Mesh && Mesh->GetAttachParent() == Capsule &&
				Mesh->GetRelativeScale3D().Equals(FVector::OneVector) &&
				FMath::Abs(Mesh->GetRelativeLocation().Z + Capsule->GetScaledCapsuleHalfHeight()) < 4);
			UE_LOG(LogTemp,Display,TEXT("FLOOR start=%s player=%s profile=%s radius=%.1f halfHeight=%.1f gravity=%.1f base=%s"),
				*Start->GetActorLocation().ToString(),*Here.ToString(),*Capsule->GetCollisionProfileName().ToString(),
				Capsule->GetScaledCapsuleRadius(),Capsule->GetScaledCapsuleHalfHeight(),Movement->GetGravityZ(),
				*Movement->CurrentFloor.HitResult.GetActor()->GetActorNameOrLabel());
			// Reproduce the original interactive preview, including its persistent Ghost flag.
			if (Route.Kind == ERoute::GhostRecovery)
			{
				PC->ConsoleCommand(TEXT("BugItGo 32537 -3463 146 12 -36.08 0"));
				if (Person->GetActorEnableCollision() || !Movement->bCheatFlying) return Fail(TEXT("Ghost fixture inactive"));
				// Reject an out-of-bounds destination first. Only a successful transfer may exit Ghost.
				Run->Origin = Person->GetActorLocation();
				UI->Action(ECityAction::Map);
				UI->Map.Selection = INDEX_NONE;
				UI->Map.Destination = UI->Map.Origin + FVector2D(UI->Map.Span,0);
				UI->Action(ECityAction::Teleport);
				if (!UI->TravelPending()) return Fail(TEXT("Invalid destination request did not start"));
				Next(EStep::Reject);
				break;
			}
			Next(EStep::Request);
			break;
		}
		case EStep::Reject:
			if (UI->TravelPending()) break;
			if (UI->Page != ECityPage::Map || UI->TravelMessage.IsEmpty() || !Here.Equals(Run->Origin,1.) ||
				Person->GetActorEnableCollision() || !Movement->bCheatFlying)
				return Fail(TEXT("Rejected travel changed the player"));
			UI->Action(ECityAction::Back);
			Next(EStep::Request);
			break;
		case EStep::Request:
			UI->Action(ECityAction::Map);
			UI->Map.Selection = INDEX_NONE;
			UI->Map.Destination = Route.Destination;
			UI->Action(ECityAction::Teleport);
			if (!UI->TravelPending()) return Fail(TEXT("Map request did not start"));
			Next(EStep::Travel);
			break;
		case EStep::Travel:
			if (UI->TravelPending()) break;
			if (UI->Page != ECityPage::HUD || World->IsPaused()) return Fail(*UI->TravelMessage);
			if (!Capsule->IsQueryCollisionEnabled() || Movement->bCheatFlying || !Capsule->GetUpVector().Equals(FVector::UpVector,.001))
				return Fail(TEXT("Travel left Ghost active or capsule tilted"));
			Next(EStep::Settle);
			break;
		case EStep::Settle:
		{
			if (T < .3) break;
			if (!Supported(Person)) return Fail(TEXT("Missing movement base"));
			auto* Partition = World->GetSubsystem<UWorldPartitionSubsystem>();
			if (!Partition) return Fail(TEXT("Missing World Partition subsystem"));
			if (!Partition->IsStreamingCompleted(PC))
			{
				if (T > 25) return Fail(TEXT("Player streaming incomplete"));
				break;
			}
			const auto& Floor = Movement->CurrentFloor;
			if (!Floor.HitResult.GetActor()) return Fail(TEXT("Missing floor actor"));
			const double Gap = Here.Z - Capsule->GetScaledCapsuleHalfHeight() - Floor.HitResult.ImpactPoint.Z;
			const double Offset = FVector::Dist2D(Here,FCityMap::ToWorld(Route.Destination));
			UE_LOG(LogTemp,Display,TEXT("FLOOR %s at=%s gap=%.2f base=%s profile=%s"),Route.Name,*Here.ToString(),Gap,
				*Floor.HitResult.GetActor()->GetActorNameOrLabel(),*Floor.HitResult.GetComponent()->GetCollisionProfileName().ToString());
			if (Gap < 0 || Gap > 4 || Offset > (Route.Kind == ERoute::Smolny ? 1500 : 5)) return Fail(TEXT("Bad landing"));
			PC->SetControlRotation(FRotator(-10,Route.Yaw,0));
			Run->Origin = Here;
			if (Route.Kind == ERoute::GhostRecovery)
			{
				Key(PC,EKeys::CapsLock,true);
				Next(EStep::Walk);
			}
			else
			{
				if (Route.Kind == ERoute::Stairs)
				{
					const FVector Outside = Axis.RotateAngleAxis(90,FVector::UpVector);
					const FVector Landing = NewHermitageTestRoute::Foot + Axis*960;
					FHitResult Parapet;
					if (!World->LineTraceSingleByChannel(Parapet,Landing+Outside*340,Landing+Outside*100,ECC_Pawn,
						FCollisionQueryParams(SCENE_QUERY_STAT(HermitageParapet),false,Person)) ||
						!Parapet.GetActor() || !Parapet.GetActor()->ActorHasTag(TEXT("NEV_ID_PNew")))
						return Fail(TEXT("Missing New Hermitage parapet collision"));
					// Approach the narrow landing at walking speed. A streaming
					// hitch at a run can skip the entire 54 cm turn window.
					Key(PC,EKeys::CapsLock,true);
					Key(PC,EKeys::A,true);
					Next(EStep::Approach);
					break;
				}
				if (Route.Kind == ERoute::Passage)
				{
					// Adjacent wall must block the same channel as the open central arch.
					FHitResult Wall;
					const FVector Side = Here + Axis.RotateAngleAxis(90,FVector::UpVector)*1200;
					if (!World->LineTraceSingleByChannel(Wall,Side,Side+Axis*1600,ECC_Pawn,
						FCollisionQueryParams(SCENE_QUERY_STAT(PalaceWall),false,Person)) || !Wall.GetActor())
						return Fail(TEXT("Missing palace wall collision"));
					UE_LOG(LogTemp,Display,TEXT("FLOOR wall=%s hit=%s"),*Wall.GetActor()->GetActorNameOrLabel(),*Wall.ImpactPoint.ToString());
					Key(PC,EKeys::LeftShift,true);
				}
				if (Route.Kind == ERoute::Incline)
				{
					// Authored decks are level. Use a disposable 12 degree grade on the real map.
					auto* Ramp = NewObject<UBoxComponent>(World->GetWorldSettings(),NAME_None,RF_Transient);
					Run->Ramp = Ramp;
					Ramp->SetCanEverAffectNavigation(false);
					Ramp->SetCollisionProfileName(TEXT("BlockAll"));
					Ramp->InitBoxExtent({400,160,20});
					Ramp->SetWorldLocationAndRotation(Floor.HitResult.ImpactPoint + FVector(530,0,60), FRotator(12,0,0));
					Ramp->RegisterComponent();
				}
				Next(EStep::Out);
			}
			Key(PC,EKeys::W,true);
			break;
		}
		case EStep::Walk:
		case EStep::Run:
		case EStep::Sprint:
		{
			if (!Supported(Person)) return Fail(TEXT("Lost floor during locomotion"));
			if (T < .1) break;
			if (PC->IsInputKeyDown(EKeys::CapsLock)) Key(PC,EKeys::CapsLock,false);
			if (T < .85) break;
			const float Expected = Run->Step == EStep::Walk ? 195.f : (Run->Step == EStep::Run ? 440.f : 675.f);
			UE_LOG(LogTemp,Display,TEXT("FLOOR gait=%.0f measured=%.2f along=%.1f"),Expected,Speed,Progress);
			if (!FMath::IsNearlyEqual(Speed,double(Expected),1.) || Movement->MaxWalkSpeed != Expected || Progress < Expected*.5)
				return Fail(TEXT("Unexpected speed or displacement"));
			Run->Origin = Here;
			if (Run->Step == EStep::Walk)
			{
				Key(PC,EKeys::CapsLock,true);
				Next(EStep::Run);
			}
			else if (Run->Step == EStep::Run)
			{
				Key(PC,EKeys::LeftShift,true);
				Next(EStep::Sprint);
			}
			else
			{
				Key(PC,EKeys::LeftShift,false);
				Key(PC,EKeys::SpaceBar,true);
				Next(EStep::Jump);
			}
			break;
		}
		case EStep::Jump:
			if (T > .08 && PC->IsInputKeyDown(EKeys::SpaceBar)) Key(PC,EKeys::SpaceBar,false);
			Run->bAirborne |= Movement->IsFalling();
			Run->Peak = FMath::Max(Run->Peak,Here.Z - Run->Origin.Z);
			if (T > 2.5) return Fail(TEXT("Jump or landing failed"));
			if (!Run->bAirborne || !Supported(Person)) break;
			UE_LOG(LogTemp,Display,TEXT("FLOOR jump=%.1f elapsed=%.2f travel=%.1f"),Run->Peak,T,Progress);
			if (Run->Peak < 90 || Progress < 100 || Movement->MaxWalkSpeed != 440.f) return Fail(TEXT("Bad moving jump"));
			Key(PC,EKeys::W,false);
			Next(EStep::Stop);
			break;
		case EStep::Approach:
			if (T > .1 && PC->IsInputKeyDown(EKeys::CapsLock)) Key(PC,EKeys::CapsLock,false);
			if (T > 5) return Fail(TEXT("Unable to reach the side stairs from the street"));
			if (FVector::Dist2D(Here,NewHermitageTestRoute::Foot) > 27.) break;
			Key(PC,EKeys::A,false);
			Key(PC,EKeys::CapsLock,true);
			Next(EStep::Turn);
			break;
		case EStep::Turn:
			if (T > .1 && PC->IsInputKeyDown(EKeys::CapsLock)) Key(PC,EKeys::CapsLock,false);
			if (T < .45) break;
			if (!Supported(Person) || FVector::Dist(Here,NewHermitageTestRoute::Foot) > 45.)
				return Fail(TEXT("Missed the pavement below the flight"));
			Run->Origin = Here;
			Key(PC,EKeys::W,true);
			Next(EStep::Out);
			break;
		case EStep::Out:
		case EStep::Back:
		{
			const bool Out = Run->Step == EStep::Out;
			if (T > Route.Distance/150. + 2.) return Fail(TEXT("Blocked traverse"));
			if (Out ? Progress < Route.Distance : Progress > 40) break;
			UE_LOG(LogTemp,Display,TEXT("FLOOR %s out=%d along=%.1f rise=%.1f speed=%.1f"),Route.Name,Out,Progress,Here.Z-Run->Origin.Z,Speed);
			Key(PC,Out ? EKeys::W : EKeys::S,false);
			if (Route.Kind == ERoute::Passage) Key(PC,EKeys::LeftShift,false);
			if (Out && Route.Rise > 0)
			{
				if (Here.Z - Run->Origin.Z < Route.Rise || !Supported(Person)) return Fail(TEXT("Did not climb"));
				if (Run->Ramp.IsValid() && Movement->CurrentFloor.HitResult.GetComponent() != Run->Ramp.Get())
					return Fail(TEXT("Wrong incline base"));
				Key(PC,EKeys::S,true);
				Next(EStep::Back);
			}
			else Next(EStep::Stop);
			break;
		}
		case EStep::Stop:
			if (T < .55) break;
			if (!Supported(Person) || Speed > 1 || FMath::Abs(Here.Z-Run->Origin.Z) > 12)
				return Fail(TEXT("Unstable floor after stopping"));
			Run->Cleanup();
			return true;
		}
		return false;
	}));
	return true;
}
#endif
