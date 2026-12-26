#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
#include "CityInterface.h"
#include "CityTravel.h"
#include "IronScreen.h"
#include "../Vehicles/DriveableCar.h"
#include "../Vehicles/VehicleSuspension.h"
#include "Containers/Ticker.h"
#include "Engine/World.h"
#include "Engine/LevelStreaming.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/ConfigCacheIni.h"
#include "RenderTimer.h"
#include "RHI.h"
#include "UnrealClient.h"

namespace CityTravelReview
{
using A=ECityAction;
using P=ECityPage;
struct FTrip
{
	TArray<FVector2D> Sites={{-431,498},{-56,-235},{738,-378},{1110,-491},{2507,562},{1822,-266},
		{3370,-1265},{4513,-1075},{54,-1489},{390,-1990},{-549,-833},{-1130,-780},{0,0}};
	int32 Index=0, Phase=0, Failed=0;
	double Started=FPlatformTime::Seconds(), Wait=Started+4, Last=0;
	FVector Original=FVector::ZeroVector;
	double LastMemory=0;
	uint64 MemoryMiB=0;
	bool bVehicle=false,bLong=false,bCarOnly=false;

	void Shot(const TCHAR* Name)
	{
		FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Validation")/Name),true,false);
	}
	bool Step(UCityInterface* UI)
	{
		auto* World=UI->GetWorld();
		auto* PC=World?World->GetFirstPlayerController():nullptr;
		APawn* Pawn=PC?PC->GetPawn():nullptr;
		const double Now=FPlatformTime::Seconds();
		if(Now-Started>460)
		{
			UE_LOG(LogTemp,Error,TEXT("TRIP timeout phase=%d"),Phase);
			FPlatformMisc::RequestExit(false);
			return false;
		}
		if(Now<Wait || !Pawn || !UI->Screen)return true;
		auto* Car=Cast<ADriveableCar>(Pawn);
		auto Key=[&](FKey K,bool Down)
		{
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(K,Down?IE_Pressed:IE_Released,Down?1.f:0.f));
		};
		auto Next=[&](int32 Stage,double Delay=0.){Phase=Stage; Wait=Now+Delay;};
		auto Check=[&](bool Ok,const TCHAR* Label)
		{
			if(!Ok){++Failed; UE_LOG(LogTemp,Error,TEXT("TRIP fail %s vehicle=%d index=%d reason=%s"),Label,bVehicle,Index,*UI->TravelMessage);}
		};
		switch(Phase)
		{
		case 0:
			UE_LOG(LogTemp,Display,TEXT("TRIP settings mask=%d allow=%d"),UI->Settings.Layers.Flags,UI->Settings.Current.bTeleport);
			if(bLong || bCarOnly)
			{
				Check(UI->Settings.Layers.Flags==27 && !UI->Settings.Current.bTeleport,TEXT("persistence"));
				UI->Action(A::Map);
				UI->Map.Destination=Sites[1];
				UI->Action(A::Teleport);
				Check(!UI->TravelPending(),TEXT("disabled"));
				UI->Action(A::Back);
				UI->Settings.Current.bTeleport=true;
				Next(8);break;
			}
			Original=Pawn->GetActorLocation();
			UI->Action(A::Map);
			UI->Map.Magnify(2.,UI->Position);
			UI->Screen->InvalidateLayoutAndVolatility();
			Next(1,.5);break;
		case 1:
			Shot(TEXT("PlanLabels.png"));Next(2,.4);break;
		case 2:
			UI->Action(A::Layer,FPlanLayers::Count);
			Check(!UI->Settings.Layers.Flags,TEXT("hide"));
			UI->Screen->InvalidateLayoutAndVolatility();
			Next(3,.45);break;
		case 3: Shot(TEXT("PlanBare.png"));Next(4,.4);break;
		case 4:
			UI->Action(A::Layer,FPlanLayers::Count);
			UI->Action(A::Layer,2);
			UI->Map.Destination=UI->Map.Origin+FVector2D(UI->Map.Span,0);
			UI->Action(A::Teleport);Next(5,.35);break;
		case 5:
			Check(!UI->TravelPending() && !UI->TravelMessage.IsEmpty() && Pawn->GetActorLocation().Equals(Original,1.),TEXT("invalid"));
			// A click on blank paper is in bounds, but has no permanent road or terrain.
			UI->Map.Destination=UI->Map.Origin+FVector2D(-.46,.46)*UI->Map.Span;
			UI->Action(A::Teleport);
			Next(14,.25);break;
		case 14:
			if(UI->TravelPending())break;
			Check(UI->Page==P::Map && !UI->TravelMessage.IsEmpty() && Pawn->GetActorLocation().Equals(Original,1.),TEXT("empty"));
			UI->Map.Destination=Sites[7];
			UI->Action(A::Teleport);
			UI->Action(A::Back);
			Check(!UI->TravelPending() && UI->Page==P::HUD && Pawn->GetActorLocation().Equals(Original,1.),TEXT("cancel"));
			Next(6,.3);break;
		case 6:
			UI->Action(A::Map);
			UI->Map.Selection=INDEX_NONE;
			UI->Map.Destination=Sites[Index];
			UI->Action(A::Teleport);
			Check(UI->TravelPending(),TEXT("begin"));
			Next(7);break;
		case 7:
			if(UI->TravelPending())break;
			Next(10,.7);break;
		case 8:
		{
			TActorIterator<ADriveableCar> It(World);
			if(!It || !PC->GetCharacter()){Check(false,TEXT("missing car"));Next(12);break;}
			auto* Character=PC->GetCharacter();
			Check(Character->TeleportTo(It->GetActorLocation()+It->GetActorRightVector()*204,It->GetActorRotation()),TEXT("car position"));
			PC->SetControlRotation((-It->GetActorRightVector()).Rotation());
			// Let CharacterMovement settle on the floor before testing the driver's door.
			Next(15,.7);break;
		}
		case 15:
		{
			TActorIterator<ADriveableCar> It(World);
			if(!It || !PC->GetCharacter()){Check(false,TEXT("car"));Next(12);break;}
			if(!It->CanInteract_Implementation(PC->GetCharacter()) && Now-Wait<3.)break;
			IInteractable::Execute_Interact(*It,PC->GetCharacter());
			Check(It->Phase()!=ECarPhase::Parked,TEXT("approach"));
			Next(9,.5);break;
		}
		case 9:
			if(!Car || Car->Phase()!=ECarPhase::Driving)
			{
				if(Now-Wait>16.){Check(false,TEXT("entry"));Next(12);}
				break;
			}
			bVehicle=true; Index=0;
			if(bLong)
			{
				Sites={{-56,-235},{120,28},{1805,355}};
				Next(6,1.);
			}
			else
			{
				Original=Pawn->GetActorLocation();
				UI->Action(A::Map);
				UI->Map.Destination=UI->Map.Origin+FVector2D(UI->Map.Span,0);
				UI->Action(A::Teleport);
				Next(5,.35);
			}
			break;
		case 10:
		{
			auto* S=Pawn->FindComponentByClass<UVehicleSuspension>();
			const auto Pos=FCityMap::ToMap(Pawn->GetActorLocation());
			const bool Grounded=Car ? S && S->Contacts==4 && Car->Phase()==ECarPhase::Driving :
				PC->GetCharacter() && PC->GetCharacter()->GetCharacterMovement()->IsMovingOnGround();
			const bool OK=UI->Page==P::HUD && !UGameplayStatics::IsGamePaused(World) && UI->Map.Destination &&
				*UI->Map.Destination==Sites[Index] && Pos.Equals(UI->Position,2.) &&
				(Pos-Sites[Index]).Size()<=FCityTravel::SearchRadius(bVehicle)+1. &&
				Grounded && bool(Car)==bVehicle;
			Check(OK,TEXT("landing"));
			UE_LOG(LogTemp,Display,TEXT("TRIP site=%d car=%d ok=%d actual=%.1f,%.1f z=%.1f contacts=%d"),Index,bVehicle,OK,Pos.X,Pos.Y,Pawn->GetActorLocation().Z,S?S->Contacts:0);
			if(!OK && UI->Page==P::Map) UI->Action(A::Back);
			if(bLong && Sites.Num()==3)
			{
				Sites.RemoveAt(0);
				Next(6,.3);break;
			}
			if(bLong && OK)
			{
				Original=Pawn->GetActorLocation();Last=Now;Next(11);break;
			}
			if(!bLong && OK && Index==7 && !Car)Shot(TEXT("Smolny.png"));
			if(!bLong && OK && Index==10 && Car)Shot(TEXT("IslandCar.png"));
			if(!OK && Failed>=3){Next(12);break;}
			if(++Index<Sites.Num())Next(6,.25);
			else Next(bVehicle?12:8,.35);
			break;
		}
		case 11:
		{
			if(!Car){Check(false,TEXT("possession"));Next(12);break;}
			const FVector Here=Pawn->GetActorLocation();
			const double Travel=FVector::Dist2D(Original,Here)*.01;
			const double Elapsed=Now-Wait;
			const bool End=Travel>(Index?1330:930) || Elapsed>95 || (Elapsed>5 && Car->GetVelocity().Size2D()<30);
			Key(EKeys::W,!End);
			int32 Pending=0;
			for(auto* Level:World->GetStreamingLevels())
				if(Level && Level->ShouldBeVisible() && !Level->IsLevelVisible())++Pending;
			auto* S=Car->FindComponentByClass<UVehicleSuspension>();
			if(Now-LastMemory>.5)
			{
				LastMemory=Now;
				MemoryMiB=FPlatformMemory::GetStats().UsedPhysical/(1024*1024);
			}
			UE_LOG(LogTemp,Display,TEXT("TRIP_FRAME %d %.2f %.2f %.2f %.2f %.2f %llu %d %d %.2f %.2f"),Index,Elapsed,
				(Now-Last)*1000,FPlatformTime::ToMilliseconds(GGameThreadTime),FPlatformTime::ToMilliseconds(GRenderThreadTime),
				FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles(0)),(unsigned long long)MemoryMiB,
				Pending,S?S->Contacts:0,Travel,Here.Z);
			Last=Now;
			if(End)
			{
				Check(Travel>(Index?1330:930),TEXT("drive distance"));
				Key(EKeys::SpaceBar,true);
				Next(13,2.5);
			}
			break;
		}
		case 13:
			Key(EKeys::SpaceBar,false);
			if(++Index<Sites.Num())Next(6,.4);
			else Next(12,.5);
			break;
		case 12:
			if(!bLong && !bCarOnly)
			{
				UI->Action(A::Pause); UI->Action(A::Settings); UI->Action(A::Tab,3);
				UI->Settings.Draft.bTeleport=false;
				UI->Action(A::Apply);
			}
			UE_LOG(LogTemp,Display,TEXT("TRIP_DONE failed=%d long=%d"),Failed,bLong);
			FPlatformMisc::RequestExit(false);return false;
		}
		return true;
	}
};
}

void StartTravelReview(UCityInterface* UI)
{
	if(!FParse::Param(FCommandLine::Get(),TEXT("CityTravelReview")) || !IsRunningGame() || UI->bTitle)return;
	const auto Destination=FConfigCacheIni::GetDestIniFilename(TEXT("GameUserSettings"),nullptr,*FPaths::GeneratedConfigDir());
	if(!Destination.Contains(TEXT("CityValidation")) || !FPaths::IsUnderDirectory(Destination,TEXT("/private/tmp")))
	{
		UE_LOG(LogTemp,Error,TEXT("TRIP requires isolated CityValidation GameUserSettingsIni"));
		FPlatformMisc::RequestExit(false);
		return;
	}
	auto Trip=MakeShared<CityTravelReview::FTrip>();
	Trip->bLong=FParse::Param(FCommandLine::Get(),TEXT("CityLongDrive"));
	Trip->bCarOnly=FParse::Param(FCommandLine::Get(),TEXT("CityCarOnly"));
	FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(UI,[UI,Trip](float){return Trip->Step(UI);}));
}
#endif
