#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
#include "CityInterface.h"
#include "CityLoading.h"
#include "Engine/GameInstance.h"
#include "IronScreen.h"
#include "Containers/Ticker.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "UnrealClient.h"
#include "../Vehicles/DriveableCar.h"
#include "../Vehicles/VehicleSetup.h"
#include "Misc/AutomationTest.h"
#include "Misc/ConfigCacheIni.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCityFPSTest,"IronFelix.UI.FPS",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FCityFPSTest::RunTest(const FString&)
{
	FCitySettings Options;
	Options.Tab=3;
	TestEqual(TEXT("Display rows"),Options.Count(),8);
	TestFalse(TEXT("Off by default"),Options.Current.bShowFPS);
	Options.Adjust(6,1);
	TestTrue(TEXT("Independent of frame cap and mini map"),Options.Draft.bShowFPS && Options.Draft.Limit==0 && Options.Draft.bMap);
	Options.Cancel();
	TestFalse(TEXT("Discard restores setting"),Options.Draft.bShowFPS);
	Options.Adjust(6,-1);
	Options.Adjust(6,1);
	TestFalse(TEXT("Toggle back"),Options.Draft.bShowFPS);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCityPlanTest,"IronFelix.UI.Cartography",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FCityPlanTest::RunTest(const FString&)
{
	FCityMap Map;
	Map.Load();
	TestTrue(TEXT("Historical atlas"),Map.Streets.Num()>=245 && Map.Points.Num()>=40);
	TestTrue(TEXT("North / east, centimetres"),FCityMap::ToMap({100,200,0})==FVector2D(2,-1));
	TestTrue(TEXT("Nevsky at origin"),Map.Place({0,0}).Contains(TEXT("Невск")));
	const FVector2D Focus(30,40);
	Map.Magnify(3,Focus);
	TestTrue(TEXT("Cursor anchor"),((Focus-Map.Center)*Map.Zoom).Equals(Focus,.01));
	Map.Select(Focus,1);
	TestTrue(TEXT("Marker set"),Map.Destination.IsSet() && *Map.Destination==Focus);
	if(Map.Points.Num())Map.Select(Map.Points[0].Pos,3);
	TestEqual(TEXT("Select landmark"),Map.Selection,0);
	return true;
}

// Opt-in Metal standalone review. Only run with a disposable user settings file.
void StartCityReview(UCityInterface* UI)
{
	extern void StartTravelReview(UCityInterface* UI);
	StartTravelReview(UI);
	using A=ECityAction; using P=ECityPage;
	FString Folder;
	const bool Preview=FParse::Value(FCommandLine::Get(),TEXT("MenuPreview="),Folder);
	if (!IsRunningGame() || (!Preview && !FParse::Param(FCommandLine::Get(),TEXT("CityReview")))) return;
	if (Preview && (Folder.IsEmpty() || Folder.Contains(TEXT("..")) || FPaths::MakeValidFileName(Folder)!=Folder || !FParse::Param(FCommandLine::Get(),TEXT("RenderOffScreen")))) return;
	FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(UI,[UI,Preview,Folder,Step=0,Retries=0](float)mutable
	{
		auto* World=UI->GetWorld();
		auto* PC=World?World->GetFirstPlayerController():nullptr;
		if(!PC||!UI->Screen)return false;
		auto Key=[PC](FKey K,bool Down)
		{
			PC->InputKey(FInputKeyEventArgs::CreateSimulated(K,Down?IE_Pressed:IE_Released,Down?1.f:0.f));
		};
		auto Click=[&](A Command)
		{
			const auto& Geometry=UI->Screen->GetCachedGeometry();
			const auto Size=Geometry.GetLocalSize();
			const auto Scale=FMath::Min(Size.X/1440.,Size.Y/900.);
			for(auto Hit:UI->Screen->Hits)
			{
				if(Hit.Action!=Command)continue;
				const FVector2D Pos=Geometry.LocalToAbsolute(Hit.Rect.GetCenter()*Scale);
				const TSet<FKey> Buttons={EKeys::LeftMouseButton};
				const FPointerEvent Event(0,Pos,Pos,Buttons,EKeys::LeftMouseButton,0.f,FModifierKeysState());
				UI->Screen->NativeOnMouseButtonDown(Geometry,Event);
				UI->Screen->NativeOnMouseButtonUp(Geometry,Event);
				return;
			}
			UE_LOG(LogTemp,Error,TEXT("CITY_TEST missing hit region %d"),int(Command));
		};
		auto Capture=[&](const TCHAR* Name)
		{
			const FString Dir=Preview ? FPaths::ProjectSavedDir()/TEXT("MenuAndTravel")/Folder : FPaths::ProjectSavedDir()/TEXT("Interface");
			FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(Dir/(FString(Name)+TEXT(".png"))),true,false);
			UE_LOG(LogTemp,Display,TEXT("CITY_CAPTURE %s page=%d paused=%d car=%d speed=%.1f place=%s gain=%.2f"),Name,int(UI->Page),UGameplayStatics::IsGamePaused(World),UI->bInVehicle,UI->Speed,*UI->Place,UI->Settings.Current.FootGain);
		};
		if (Preview)
		{
			if (UI->bTitle)
			{
				switch(Step++)
				{
				case 1:Capture(TEXT("Title"));break;
				case 2:Click(A::Quit);break;
				case 3:Capture(TEXT("Quit"));break;
				case 4:Click(A::Back);break;
				case 5:Click(A::Settings);break;
				case 6:Capture(TEXT("Video"));break;
				case 7:UI->Action(A::Tab,1);break;
				case 8:Capture(TEXT("Input"));break;
				case 9:Click(A::Back);break;
				case 10:Click(A::NewGame);break;
				case 13:UI->Action(A::Exit);return false;
				}
				return true;
			}
			auto* Loading=World->GetGameInstance()->GetSubsystem<UCityLoading>();
			if (Loading && Loading->IsCovered() && Retries++<90) return true;
			switch(Step++)
			{
			case 1:UI->Action(A::Pause);break;
			case 2:Capture(TEXT("Pause"));break;
			case 4:UI->Action(A::Exit);return false;
			}
			return true;
		}
		auto Count=[&]()
		{
			int32 Loaded=0;
			for(TActorIterator<AActor> It(World);It;++It)
				for(FName Tag:It->Tags)if(Tag.ToString().StartsWith(TEXT("NEV_ID_")))++Loaded;
			UE_LOG(LogTemp,Display,TEXT("CITY_ACTORS %d"),Loaded);
		};
		const auto Destination=FConfigCacheIni::GetDestIniFilename(TEXT("GameUserSettings"),nullptr,*FPaths::GeneratedConfigDir());
		const bool Isolated=Destination.Contains(TEXT("CityReview"));
		if(UI->bTitle)
		{
			switch(Step++)
			{
			case 1:
				UE_LOG(LogTemp,Display,TEXT("CITY_TEST isolated=%d"),Isolated);
				Capture(TEXT("Title"));break;
			case 2:Click(A::About);break;
			case 3:Capture(TEXT("About"));break;
			case 4:Click(A::Back);break;
			case 5:Click(A::NewGame);break;
			case 10:UI->Action(A::Exit);return false;
			}
			return true;
		}
		switch(Step++)
		{
		case 3:Count();Capture(TEXT("HUD"));break;
		case 4:Key(EKeys::M,true);break;
		case 5:Key(EKeys::M,false);Capture(TEXT("Plan"));break;
		case 6:
			if(UI->Map.Points.Num())UI->Map.Select(UI->Map.Points[0].Pos,4.);
			UI->Action(A::Target);UI->Action(A::Zoom);break;
		case 7:Capture(TEXT("Landmark"));break;
		case 8:UI->Action(A::Back);break;
		case 9:Key(EKeys::Escape,true);break;
		case 10:Key(EKeys::Escape,false);Capture(TEXT("Pause"));break;
		case 11:Click(A::Controls);break;
		case 12:Capture(TEXT("Keys"));break;
		case 13:UI->Action(A::Back);UI->Action(A::Settings);break;
		case 14:Capture(TEXT("Video"));break;
		case 15:UI->Action(A::Tab,1);UI->Action(A::Adjust,0);break;
		case 16:Capture(TEXT("Input"));break;
		case 17:UI->Action(A::Tab,2);break;
		case 18:Capture(TEXT("Audio"));break;
		case 19:UI->Action(A::Tab,3);break;
		case 20:Capture(TEXT("Options"));break;
		case 21:
			if(Isolated) UI->Action(A::Apply);
			else UI->Action(A::Back);
			UI->Action(A::Quit);break;
		case 22:Capture(TEXT("Quit"));break;
		case 23:UI->Action(A::Back);UI->Action(A::Resume);break;
		case 24:Key(EKeys::F10,true);break;
		case 25:Key(EKeys::F10,false);Capture(TEXT("Hidden"));break;
		case 26:{
			if(UI->bHidden)Key(EKeys::F10,true);
			// A mouse move outside the test must not turn the interaction trace away.
			if(!PC->IsLookInputIgnored())PC->SetIgnoreLookInput(true);
			TActorIterator<ADriveableCar> It(World);
			if(It && PC->GetCharacter())
			{
				PC->GetCharacter()->TeleportTo(It->GetActorLocation()+It->GetActorRightVector()*204,It->GetActorRotation());
				PC->SetControlRotation((-It->GetActorRightVector()).Rotation());
			}
			break;}
		case 28:Capture(TEXT("Interact"));break;
		case 29:Key(EKeys::E,true);break;
		case 30:Key(EKeys::E,false); PC->SetIgnoreLookInput(false);break;
		case 33:{
			TActorIterator<ADriveableCar> It(World);
			if(It && It->Phase()!=ECarPhase::Driving && ++Retries<18)
			{
				Step=It->Phase()==ECarPhase::Parked?26:33;
			}
			break;}
		case 34:
			if(auto* Car=Cast<ADriveableCar>(PC->GetPawn()))
				UE_LOG(LogTemp,Display,TEXT("CITY_ORBIT sensitivity=%.2f"),Car->VehicleSetup->Sensitivity);
			FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(PC,[PC,End=FPlatformTime::Seconds()+2.9](float)
			{
				PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::W,IE_Pressed,1.f));
				return FPlatformTime::Seconds()<End;
			}));
			break;
		case 37:Capture(TEXT("Drive"));break;
		case 38:Key(EKeys::Escape,true);break;
		case 39:Key(EKeys::W,false);Key(EKeys::Escape,false);Capture(TEXT("CarPause"));break;
		case 40:UI->Action(A::Resume);break;
		case 41:UE_LOG(LogTemp,Display,TEXT("CITY_RETURN throttle=%d"),PC->IsInputKeyDown(EKeys::W));break;
		case 42:
			if(Isolated)
			{
				UI->Action(A::Pause);UI->Action(A::Settings);
				UI->Settings.Draft.Mode=2;
				UI->Settings.Draft.Size=FIntPoint(1024,768);
				UI->Action(A::Apply);
			}
			break;
		case 44:Capture(TEXT("Confirm"));break;
		case 65:Capture(TEXT("Restored"));break;
		case 67:UI->Action(A::Exit);return false;
		}
		return true;
	}),.8f);
}
#endif

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCityLayerTest,"IronFelix.UI.PlanLayers",EAutomationTestFlags::EditorContext|EAutomationTestFlags::EngineFilter)
bool FCityLayerTest::RunTest(const FString&)
{
	FPlanLayers Layers;
	for(int I=0;I<FPlanLayers::Count;++I)
	{
		Layers.Toggle(I);
		TestEqual(TEXT("Only one bit changes"),Layers.Flags,FPlanLayers::All^(1<<I));
		Layers.Toggle(I);
	}
	Layers.Toggle(FPlanLayers::Count);
	TestEqual(TEXT("Bare plan"),Layers.Flags,0);
	Layers.Toggle(FPlanLayers::Count);
	TestEqual(TEXT("Show all"),Layers.Flags,FPlanLayers::All);
	FCityMap Map;
	Map.Load();
	TestTrue(TEXT("District anchors"),Map.Districts.Num()>=6);
	for(const auto& Point:Map.Points)
		TestTrue(TEXT("Projection round trip"),Map.ToMap(Map.ToWorld(Point.Pos)).Equals(Point.Pos,.0001));
	TestTrue(TEXT("Nevsky open"),Map.IsOpen({0,0}));
	TestFalse(TEXT("Outside atlas"),Map.IsOpen(Map.Origin+FVector2D(Map.Span,0)));
	if(!Map.Points.IsEmpty())
	{
		const auto Place=Map.Points[0].Pos;
		Map.Select(Place,12,false);
		TestTrue(TEXT("Hidden icons ignore hit"),Map.Selection==INDEX_NONE && Map.Destination && Map.Destination.GetValue()==Place);
	}
	FCitySettings Options;
	Options.Tab=3;
	Options.Adjust(7,1);
	TestTrue(TEXT("Teleport draft disabled"),!Options.Draft.bTeleport && Options.Current.bTeleport);
	Options.Cancel();
	TestTrue(TEXT("Restore travel"),Options.Draft.bTeleport);
	return true;
}
#endif
