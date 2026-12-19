#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS

#include "../Vehicles/DriveableCar.h"
#include "../Vehicles/VehicleSuspension.h"
#include "../Interaction/InteractionComponent.h"
#include "Editor.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "Tests/AutomationEditorCommon.h"

// Optional Metal benchmark. No edits to the level or production controls.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FIsaacMovementTest, "IronFelix.World.IsaacMovementPIE",
                                 EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FIsaacMovementTest::RunTest(const FString &Parameters)
{
	if (!FParse::Param(FCommandLine::Get(), TEXT("IsaacBenchmark")))
	{
		AddInfo(TEXT("Opt-in Metal route requires -IsaacBenchmark"));
		return true;
	}
	const bool bCanal = FParse::Param(FCommandLine::Get(), TEXT("MikhailCanal"));
	const bool bSector = bCanal || FParse::Param(FCommandLine::Get(), TEXT("IsaacStreet"));
	struct FSample
	{
		TWeakObjectPtr<ADriveableCar> Car;
		FVector Start, Direction;
		float Time = 0;
		int32 Phase = 0;
	};
	const auto Run = MakeShared<FSample>();
	FAutomationEditorCommonUtils::LoadMap(TEXT("/Game/Maps/Petrograd/Main/Petrograd_Blockout"));
	ADD_LATENT_AUTOMATION_COMMAND(FStartPIECommand(false));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(3.f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, Run, bSector, bCanal]() {
		UWorld *World = GEditor->PlayWorld;
		auto *PC = World ? World->GetFirstPlayerController() : nullptr;
		if (!PC || !PC->GetPawn())
		{
			AddError(TEXT("Missing PIE player"));
			return true;
		}
		auto *Character = PC->GetCharacter();
		auto *Car = Run->Car.Get();
		auto Key = [PC](FKey K, bool Down) {
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(K, Down ? IE_Pressed : IE_Released, Down ? 1.f : 0.f));
		};
		auto Next = [&]() {
			Run->Time = 0;
			++Run->Phase;
		};
		Run->Time += World->GetDeltaSeconds();
		switch (Run->Phase)
		{
		case 0: {
			TActorIterator<ADriveableCar> It(World);
			if (!It || !Character)
			{
				AddError(TEXT("Missing fixtures"));
				return true;
			}
			Run->Car = Car = *It;
			PC->ConsoleCommand(TEXT("r.ScreenPercentage 75"));
			PC->ConsoleCommand(TEXT("t.IdleWhenNotForeground 0"));
			PC->ConsoleCommand(TEXT("Slate.bAllowThrottling 0"));
			// Set the parked test fixture before entering. Never move a driven vehicle.
			if (bSector)
			{
				const double A = FMath::DegreesToRadians(13.3);
				// Approved road axes on the benchmark road and along the Catherine Canal.
				const double X = (bCanal ? 820. : 222.) - 200.;
				const double Y = (bCanal ? -230. : 384.) - 26.;
				const FVector P(-100 * (sin(A) * X + cos(A) * Y), 100 * (cos(A) * X - sin(A) * Y), 100);
				if (!Car->SetActorLocationAndRotation(P, FRotator(0, bCanal ? 11.6 : 143.5, 0)))
				{
					AddError(TEXT("Unable to place parked car on the benchmark road"));
					return true;
				}
			}
			Run->Direction = Car->GetActorForwardVector();
			Run->Start = Car->GetActorLocation() + Car->GetActorRightVector() * 270;
			Character->TeleportTo(Run->Start, Car->GetActorRotation());
			PC->SetControlRotation(Car->GetActorRotation());
			int32 W, H;
			PC->GetViewportSize(W, H);
			UE_LOG(LogTemp, Display, TEXT("ISAAC_PROFILE %d viewport=%dx%d start=%s"), bCanal ? 2 : int32(bSector), W, H,
			       *Run->Start.ToString());
			Next();
			break;
		}
		case 1:
			if (Run->Time > 30)
			{
				PC->ConsoleCommand(TEXT("csvprofile start"));
				Next();
			}
			break;
		case 2:
			if (!Character)
			{
				AddError(TEXT("Lost pedestrian"));
				return true;
			}
			Character->AddMovementInput(Run->Direction, 1.f);
			if (Run->Time > 20 || FVector::Dist2D(Run->Start, Character->GetActorLocation()) >= 3600.)
			{
				PC->ConsoleCommand(TEXT("csvprofile stop"));
				const double Travel = FVector::Dist2D(Run->Start, Character->GetActorLocation());
				UE_LOG(LogTemp, Display, TEXT("ISAAC_WALK cm=%.1f"), Travel);
				TestTrue(TEXT("Walked along the road"), Travel >= 3600.);
				Next();
			}
			break;
		case 3:
			if (!Character || !Car)
			{
				AddError(TEXT("Lost entry fixtures"));
				return true;
			}
			if (Run->Time > 3)
			{
				Character->TeleportTo(Car->GetActorLocation() + Car->GetActorRightVector() * 204,
				                      Car->GetActorRotation());
				// Do not let physical mouse movement divert the automated entry trace.
				PC->SetIgnoreLookInput(true);
				PC->SetControlRotation((-Car->GetActorRightVector()).Rotation());
				Next();
			}
			break;
		case 4:
			if (!Character)
			{
				AddError(TEXT("Lost interaction pawn"));
				return true;
			}
			if (Run->Time > 1.5f)
			{
				auto *Interaction = Character->FindComponentByClass<UInteractionComponent>();
				if (!Interaction || Interaction->GetInteractionTarget() != Car)
				{
					AddError(FString::Printf(TEXT("No interaction target. Pawn %s, car %s, view %s"),
						*Character->GetActorLocation().ToString(),*Car->GetActorLocation().ToString(),
						*PC->GetControlRotation().ToString()));
					return true;
				}
				Key(EKeys::E, true);
				Next();
			}
			break;
		case 5:
			Key(EKeys::E, false);
			if (Run->Time > 9)
			{
				if (!Car || PC->GetPawn() != Car)
				{
					AddError(TEXT("Entry failed"));
					return true;
				}
				PC->SetIgnoreLookInput(false);
				Run->Start = Car->GetActorLocation();
				PC->ConsoleCommand(TEXT("csvprofile start"));
				Key(EKeys::W, true);
				Next();
			}
			break;
		case 6:
			if (!Car)
			{
				AddError(TEXT("Missing vehicle"));
				return true;
			}
			Key(EKeys::W, true);
			if (Run->Time > 65 || FVector::Dist2D(Run->Start, Car->GetActorLocation()) >= 10000.)
			{
				Key(EKeys::W, false);
				Key(EKeys::SpaceBar, true);
				PC->ConsoleCommand(TEXT("csvprofile stop"));
				const double Travel = FVector::Dist2D(Run->Start, Car->GetActorLocation());
				UE_LOG(LogTemp, Display, TEXT("ISAAC_DRIVE cm=%.1f end=%s"), Travel,
				       *Car->GetActorLocation().ToString());
				TestTrue(TEXT("Car moving along unobstructed road"),
				         Travel >= 10000. && Car->GetActorUpVector().Z > .95);
				Next();
			}
			break;
		case 7:
			if (!Car || !Car->FindComponentByClass<UVehicleSuspension>())
			{
				AddError(TEXT("Missing vehicle or suspension"));
				return true;
			}
			if ((Run->Time > 2 && Car->FindComponentByClass<UVehicleSuspension>()->Speed() < 10) || Run->Time > 24)
			{
				Key(EKeys::SpaceBar, false);
				Key(EKeys::E, true);
				Next();
			}
			break;
		case 8:
			Key(EKeys::E, false);
			if ((Run->Time > 4 && Character) || Run->Time > 10)
			{
				TestNotNull(TEXT("Exited after braking"), Character);
				return true;
			}
		}
		return false;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FEndPlayMapCommand());
	return true;
}
#endif
