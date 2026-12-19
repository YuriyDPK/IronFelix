// Development-only, opt-in. Run against cooked Petrograd, never an editor viewport.
#if UE_BUILD_DEVELOPMENT && !WITH_EDITOR
#include "Engine/World.h"
#include "Engine/LevelStreaming.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Components/PrimitiveComponent.h"
#include "WorldPartition/WorldPartition.h"
#include "WorldPartition/WorldPartitionRuntimeCell.h"
#include "WorldPartition/WorldPartitionSubsystem.h"
#include "UnrealClient.h"
#include "RHI.h"
#include "RenderTimer.h"
#include "HAL/PlatformMemory.h"
#include "InputKeyEventArgs.h"
#include "../Vehicles/DriveableCar.h"
#include "../Vehicles/VehicleSuspension.h"
#include "../UI/CityInterface.h"
#include "../UI/IronScreen.h"

namespace CityBenchmark
{
struct FStep
{
	FString Name;
	float Seconds;
	int Pass;
	FString Command;
};
struct FRun
{
	TArray<FStep> Steps;
	int Index=-1, Radius=0;
	double Started=0, Last=0, LastCount=0;
	int32 Actors=0, City=0, Proxies=0;
	ADriveableCar* Car=nullptr;
	FTransform Parking;
	FVector Origin, Axis;
	TMap<ULevelStreaming*,double> Requested;
	FName Grid;
	bool bReady=false, bShot=false;
	FString Restore, Shots;
	void Add(const TCHAR* Name,float Seconds,int Pass=0,FString Cmd={})
	{
		Steps.Add({Name,Seconds,Pass,MoveTemp(Cmd)});
	}
	void Init(UWorld* W,APlayerController* PC)
	{
		if(TActorIterator<ADriveableCar> It(W);It)Car=*It;
		if(!Car)return;
		bReady=true;
		Parking=Car->GetActorTransform();
		Axis=Car->GetActorForwardVector();
		Origin=Car->GetActorLocation()+Car->GetActorRightVector()*270;
		PC->SetIgnoreLookInput(true);
		PC->ConsoleCommand(TEXT("t.IdleWhenNotForeground 0"));
		PC->ConsoleCommand(TEXT("r.ScreenPercentage 75"));
		PC->ConsoleCommand(TEXT("r.VSync"));
		int X,Y; PC->GetViewportSize(X,Y);
		FParse::Value(FCommandLine::Get(),TEXT("CityRadius="),Radius);
		UE_LOG(LogTemp,Display,TEXT("CITY_START %dx%d cells=%d radius=%d"),X,Y,W->GetStreamingLevels().Num(),Radius);
		const bool GridTest=FParse::Param(FCommandLine::Get(),TEXT("GridTest"));
		const bool Diagnosis=FParse::Param(FCommandLine::Get(),TEXT("CityDiagnosis"));
		for(const TCHAR* C:{TEXT("r.ScreenPercentage"),TEXT("r.AntiAliasingMethod"),TEXT("r.Lumen.DiffuseIndirect.Allow"),
			TEXT("r.Lumen.Reflections.Allow"),TEXT("r.Shadow.Virtual.Enable"),TEXT("r.Shadow.Virtual.MaxPhysicalPages"),
			TEXT("r.Shadow.Virtual.Cache"),TEXT("r.Nanite"),TEXT("r.AllowOcclusionQueries"),TEXT("s.ForceGCAfterLevelStreamedOut"),
			TEXT("r.Shadow.DistanceScale"),TEXT("r.LumenScene.ViewDistance"),TEXT("r.SSR.Quality"),TEXT("r.Streaming.PoolSize")})
		{
			if(auto* V=IConsoleManager::Get().FindConsoleVariable(C))
				UE_LOG(LogTemp,Display,TEXT("CITY_SETTING %s %s"),C,*V->GetString());
		}
		Add(TEXT("warm"),GridTest?6:15);
		if(FParse::Value(FCommandLine::Get(),TEXT("CityShots="),Shots))
		{
			Add(TEXT("unit"),3,0,TEXT("stat unit|stat gpu"));
			Add(TEXT("rhi"),3,0,TEXT("stat gpu|stat RHI"));
			Add(TEXT("streaming"),3,0,TEXT("stat RHI|stat streaming"));
			Add(TEXT("levels"),3,0,TEXT("stat streaming|stat levels|wp.Runtime.ToggleDrawRuntimeHash2D"));
			Add(TEXT("virtual"),3,0,TEXT("stat levels|wp.Runtime.ToggleDrawRuntimeHash2D|r.Shadow.Virtual.Stats.Visible 1|r.Shadow.Virtual.AccumulateStats 1"));
			Add(TEXT("nanite"),3,0,TEXT("r.Shadow.Virtual.AccumulateStats 0|r.Shadow.Virtual.Stats.Visible 0|NaniteStats Primary"));
			Add(TEXT("near"),2,0,TEXT("NaniteStats Off|stat unit"));
			Add(TEXT("sectors"),9);
			Add(TEXT("stream"),7);
			Add(TEXT("profile"),4,0,TEXT("ProfileGPU"));
			Add(TEXT("memory"),3,0,TEXT("MemReport -full"));
			return;
		}
		if(GridTest)
		{
			for(int R:{440,300,200})
			{
				Add(TEXT("range"),2,R);
				Add(TEXT("sectors"),7,R);
				Add(TEXT("stream"),6,R);
			}
			return;
		}
		if(Diagnosis)
		{
			const TCHAR* Names[]={TEXT("control"),TEXT("nohud"),TEXT("nomini"),TEXT("map"),TEXT("nohero"),TEXT("nocar"),TEXT("shadows"),TEXT("tsr"),TEXT("gi"),TEXT("reflections"),TEXT("nanite"),TEXT("materials"),TEXT("occlusion"),TEXT("vsm"),TEXT("endcontrol")};
			const TCHAR* Commands[]={TEXT(""),TEXT(""),TEXT(""),TEXT(""),TEXT(""),TEXT(""),TEXT("ShowFlag.DynamicShadows 0"),TEXT("r.AntiAliasingMethod 0"),TEXT("r.Lumen.DiffuseIndirect.Allow 0"),TEXT("r.Lumen.Reflections.Allow 0"),TEXT("r.Nanite 0"),TEXT("ShowFlag.Materials 0"),TEXT("r.AllowOcclusionQueries 0"),TEXT("r.Shadow.Virtual.Enable 0"),TEXT("")};
			for(int i=0;i<UE_ARRAY_COUNT(Names);i++)
			{
				Add(TEXT("settle"),1.5,i,Commands[i]);
				Add(Names[i],3,i);
			}
			return;
		}
		for(int I=1;I<=3;I++)
		{
			Add(TEXT("reset"),1.6,I);
			Add(TEXT("idle"),4,I); Add(TEXT("walk"),5,I); Add(TEXT("spin"),4,I);
			Add(TEXT("sectors"),9,I); Add(TEXT("stream"),7,I);
		}
		Add(TEXT("return"),3);
		Add(TEXT("entry"),10);
		for(int I=1;I<=3;I++)
		{
			Add(TEXT("park"),1.5,I);
			Add(TEXT("drive"),8,I);
			Add(TEXT("brake"),3,I);
		}
	}
	static FVector Path(double T)
	{
		// Coordinates in the survey drawing, Nevsky to the Catherine Canal and Mikhailovsky Square.
		static const FVector2D P[]={{200,26},{470,26},{820,26},{820,-230},{820,-402},{1054,-246},{1054,26},{675,26},{200,26}};
		const double V=FMath::Clamp(T,0.,.999999)*8.;
		const FVector2D A=(FMath::Lerp(P[int(V)],P[int(V)+1],V-int(V))-P[0]).GetRotated(13.3);
		return FVector(-A.Y*100,A.X*100,340);
	}
	void Diagnose(APlayerController* PC,int N)
	{
		auto* UI=PC->GetWorld()->GetSubsystem<UCityInterface>();
		if(!UI || !UI->Screen)return;
		UI->bHidden=N==1;
		UI->Settings.Current.bMap=N!=2;
		UI->Screen->InvalidateLayoutAndVolatility();
		if(N==3){UI->Map.Center=UI->Position; UI->Map.Zoom=1.65;UI->Page=ECityPage::Map;}
		if(N==4)UI->Page=ECityPage::HUD;
		PC->GetPawn()->SetActorHiddenInGame(N==4);
		Car->SetActorHiddenInGame(N==5);
	}
	void Sample(UWorld* W,APlayerController* PC,double Now,const FStep& S)
	{
		int Loaded=0,Visible=0,Pending=0;
		double Wait=0.;
		for(auto* Level:W->GetStreamingLevels())
		{
			if(!Level || !Level->GetWorldPartitionCell())continue;
			Loaded+=Level->IsLevelLoaded();Visible+=Level->IsLevelVisible();
			if(Level->ShouldBeVisible() && !Level->IsLevelVisible())
			{
				++Pending;
				if(!Requested.Contains(Level))Requested.Add(Level,Now);
			}
			else if(double Begin=0;Requested.RemoveAndCopyValue(Level,Begin) && Level->IsLevelVisible())
				Wait=FMath::Max(Wait,1000.*(Now-Begin));
		}
		if(Now-LastCount>.25)
		{
			LastCount=Now;
			Actors=City=Proxies=0;
			for(TActorIterator<AActor> It(W);It;++It)
			{
				++Actors;
				for(FName Tag:It->Tags)if(Tag.ToString().StartsWith(TEXT("NEV_ID_"))){++City;break;}
				if(It->GetClass()->GetName().Contains(TEXT("WorldPartitionHLOD")))++Proxies;
			}
		}
		const FVector Here=PC->GetPawn()->GetActorLocation();
		auto* Wheels=Car->FindComponentByClass<UVehicleSuspension>();
		const auto MB=FPlatformMemory::GetStats().UsedPhysical/(1024*1024);
		UE_LOG(LogTemp,Display,TEXT("CITY_ROW %s,%d,%.3f,%.3f,%.3f,%.3f,%llu,%d,%d,%d,%d,%d,%d,%.2f,%.1f,%.1f,%.1f,%.1f,%d,%d"),
			*S.Name,S.Pass,(Now-Last)*1000,FPlatformTime::ToMilliseconds(GGameThreadTime),FPlatformTime::ToMilliseconds(GRenderThreadTime),
			FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles(0)),(unsigned long long)MB,Loaded,Visible,Actors,City,Proxies,Pending,Wait,
			Here.X*.01,Here.Y*.01,Here.Z,PC->GetPawn()->GetVelocity().Size2D()*.036,Wheels?Wheels->Contacts:0,W->GetWorldPartition()->GetStreamingSources().Num());
	}
	void Tick(UWorld* W)
	{
		auto* PC=W->GetFirstPlayerController();
		if(!PC||!PC->GetPawn())return;
		if(!bReady){Init(W,PC);return;}
		double Now=FPlatformTime::Seconds();
		auto* Walker=PC->GetCharacter();
		if(Grid.IsNone())
		{
			for(auto* L:W->GetStreamingLevels())if(L && L->GetWorldPartitionCell())
			{
				const auto* Cell=static_cast<const UWorldPartitionRuntimeCell*>(L->GetWorldPartitionCell());
				if(Cell->GetIsHLOD() || !Cell->RuntimeCellData)continue;
				Grid=Cell->RuntimeCellData->GridName;
				if(!Grid.IsNone())break;
			}
			if(!Grid.IsNone())
			{
				UE_LOG(LogTemp,Display,TEXT("CITY_GRIDNAME %s"),*Grid.ToString());
				if(Radius)UWorldPartitionSubsystem::SetOverrideLoadingRange(Grid,Radius*100);
			}
		}
		auto Key=[PC](FKey K,bool Down){PC->InputKey(FInputKeyEventArgs::CreateSimulated(K,Down?IE_Pressed:IE_Released,Down?1.f:0.f));};
		if(Index<0 || Now-Started>=Steps[Index].Seconds)
		{
			if(++Index>=Steps.Num())
			{
				UE_LOG(LogTemp,Display,TEXT("CITY_FINISH"));
				FPlatformMisc::RequestExit(false);
				--Index; Started=Now+1.e5;
				return;
			}
			Started=Now; bShot=false;
			auto& S=Steps[Index];
			UE_LOG(LogTemp,Display,TEXT("CITY_PHASE %s %d"),*S.Name,S.Pass);
			if(!Shots.IsEmpty() && !S.Command.IsEmpty())
			{
				TArray<FString> Commands;
				S.Command.ParseIntoArray(Commands,TEXT("|"),true);
				for(const FString& Cmd:Commands)PC->ConsoleCommand(Cmd);
			}
			if(S.Name==TEXT("range"))UWorldPartitionSubsystem::SetOverrideLoadingRange(Grid,S.Pass*100);
			if(S.Name==TEXT("settle"))
			{
				if(!Restore.IsEmpty())PC->ConsoleCommand(Restore);
				Restore.Reset();
				Diagnose(PC,S.Pass);
				if(!S.Command.IsEmpty())
				{
					const FString KeyName=S.Command.Left(S.Command.Find(TEXT(" ")));
					if(auto* CVar=IConsoleManager::Get().FindConsoleVariable(*KeyName))
					{
						Restore=KeyName+TEXT(" ")+CVar->GetString();
						PC->ConsoleCommand(S.Command);
						UE_LOG(LogTemp,Display,TEXT("CITY_ABLATE %s -> %s"),*Restore,*CVar->GetString());
					}
				}
			}
			if(Walker && (S.Name==TEXT("reset")||S.Name==TEXT("warm")||S.Name==TEXT("return")||S.Name==TEXT("range")))
			{
				Walker->SetActorEnableCollision(true);
				Walker->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
				Walker->GetCharacterMovement()->StopMovementImmediately();
				Walker->TeleportTo(Origin,Axis.Rotation());
				PC->SetControlRotation(Axis.Rotation());
			}
			if(S.Name==TEXT("sectors")&&Walker)
			{
				Walker->GetCharacterMovement()->DisableMovement();
				Walker->SetActorEnableCollision(false);
			}
			if(S.Name==TEXT("entry")&&Walker)
			{
				Walker->TeleportTo(Parking.GetLocation()+Car->GetActorRightVector()*204,Car->GetActorRotation());
				PC->SetControlRotation((-Car->GetActorRightVector()).Rotation());
			}
			if(S.Name==TEXT("park"))
			{
				if(PC->GetPawn()!=Car || Car->Phase()!=ECarPhase::Driving)
				{
					UE_LOG(LogTemp,Error,TEXT("CITY_ENTRY_FAILED"));
					FPlatformMisc::RequestExit(false);return;
				}
				Key(EKeys::SpaceBar,false);
				auto* Suspension=Car->FindComponentByClass<UVehicleSuspension>();
				Suspension->SetDriving(false);
				Car->SetActorTransform(Parking,false,nullptr,ETeleportType::ResetPhysics);
				Suspension->SetDriving(true);
			}
		}
		const auto& S=Steps[Index];
		const double T=(Now-Started)/S.Seconds;
		if(!Shots.IsEmpty() && !bShot && T>.65)
		{
			FScreenshotRequest::RequestScreenshot(Shots/TEXT("IF_")+S.Name+TEXT(".png"),true,false);
			bShot=true;
		}
		if(S.Name==TEXT("walk")&&Walker)Walker->AddMovementInput(Axis,1.f);
		if(S.Name==TEXT("spin"))PC->SetControlRotation(FRotator(-7,Axis.Rotation().Yaw+720*T,0));
		if((S.Name==TEXT("sectors")||S.Name==TEXT("stream"))&&Walker)
		{
			const double P=S.Name==TEXT("sectors")?T*.625:.625+T*.375;
			Walker->SetActorLocation(Path(P),false,nullptr,ETeleportType::TeleportPhysics);
			PC->SetControlRotation(FRotator(-9,103.3,0));
		}
		if(S.Name==TEXT("entry") && Walker && T>.15 && T<.21)Key(EKeys::E,true);
		if(S.Name==TEXT("entry") && T>.21)Key(EKeys::E,false);
		if(S.Name==TEXT("drive"))Key(EKeys::W,true);
		if(S.Name==TEXT("brake")){Key(EKeys::W,false);Key(EKeys::SpaceBar,true);}
		if(Last>0 && Started<=Now)Sample(W,PC,Now,S);
		Last=Now;
	}
};
static void Measure(UWorld* World,ELevelTick TickType,float Delta)
{
	static const bool Enabled=FParse::Param(FCommandLine::Get(),TEXT("CityMeasure"));
	if(!Enabled || !World || !World->IsGameWorld() || !World->GetMapName().EndsWith(TEXT("Petrograd_Blockout")))return;
	static FRun Run;
	Run.Tick(World);
}
static const FDelegateHandle Handle=FWorldDelegates::OnWorldPostActorTick.AddStatic(&Measure);
}
#endif
