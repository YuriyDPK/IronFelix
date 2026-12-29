#include "CityInterface.h"
#include "CityLoading.h"
#include "../Combat/WeaponInventory.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "CityTravel.h"
#include "Containers/Ticker.h"
#include "GameFramework/Character.h"
#include "IronScreen.h"
#include "../Vehicles/DriveableCar.h"
#include "../Vehicles/VehicleSuspension.h"
#include "../Interaction/InteractionComponent.h"
#include "../Interaction/Interactable.h"
#include "EnhancedPlayerInput.h"
#include "InputModifiers.h"
#include "Components/InputComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "TimerManager.h"

void UCityInterface::OnWorldBeginPlay(UWorld& World)
{
	Super::OnWorldBeginPlay(World);
	bTitle=World.GetMapName().EndsWith(TEXT("IronFelix_Menu"));
	if ((!bTitle && !World.GetMapName().EndsWith(TEXT("Petrograd_Blockout"))) ||
		World.GetNetMode()==NM_DedicatedServer || FParse::Param(FCommandLine::Get(),TEXT("NoCityUI"))) return;
	if (auto* Loading=UGameInstance::GetSubsystem<UCityLoading>(World.GetGameInstance()))
	{
		if (bTitle) Loading->Prepare();
		else Loading->OnCityBeginPlay(World);
	}
	World.GetTimerManager().SetTimerForNextTick(this,&UCityInterface::Start);
}

void UCityInterface::Start()
{
	auto* PC=GetWorld()->GetFirstPlayerController();
	if (!PC || !PC->IsLocalController()) return;
	Player=PC;
	Settings.Load();
	if (!bTitle) Map.Load();
	auto* Class=LoadClass<UIronScreen>(nullptr,TEXT("/Game/Interface/WBP_IronScreen.WBP_IronScreen_C"));
	Screen=CreateWidget<UIronScreen>(PC,Class?Class:UIronScreen::StaticClass());
	if (!Screen) return;
	Screen->UI=this;
	Screen->Prepare();
	Screen->AddToViewport(15);
	Keys=NewObject<UInputComponent>(PC);
	Keys->RegisterComponent();
	Keys->Priority=100;
	Keys->BindKey(EKeys::Escape,IE_Pressed,this,&UCityInterface::TogglePause);
	Keys->BindKey(EKeys::P,IE_Pressed,this,&UCityInterface::TogglePause);
	Keys->BindKey(EKeys::M,IE_Pressed,this,&UCityInterface::ToggleMap);
	Keys->BindKey(EKeys::F10,IE_Pressed,this,&UCityInterface::Hide);
	PC->PushInputComponent(Keys);
	PC->OnPossessedPawnChanged.AddDynamic(this,&UCityInterface::OnPawn);
	OnPawn(nullptr,PC->GetPawn());
	Change(bTitle?ECityPage::Title:ECityPage::HUD);
	if (!bTitle)
	{
		Refresh();
		GetWorld()->GetTimerManager().SetTimer(RefreshTimer,this,&UCityInterface::Refresh,1.f/30,true);
	}
#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
	extern void StartCityReview(UCityInterface*);
	StartCityReview(this);
#endif
	UE_LOG(LogTemp,Display,TEXT("CITY_UI %s %s points=%d"),*GetWorld()->GetMapName(),*Screen->GetClass()->GetName(),Map.Points.Num());
}

void UCityInterface::Deinitialize()
{
	SetOpaqueOverlay(false);
	CancelTravel();
	if (GetWorld()) GetWorld()->GetTimerManager().ClearTimer(RefreshTimer);
	if (Player.IsValid())
	{
		Player->OnPossessedPawnChanged.RemoveDynamic(this,&UCityInterface::OnPawn);
		if (Keys) Player->PopInputComponent(Keys);
	}
	if (Interaction.IsValid()) Interaction->OnInteractionTargetChanged.RemoveDynamic(this,&UCityInterface::OnTarget);
	if (Settings.Deadline) Settings.Cancel();
	if (Screen) Screen->RemoveFromParent();
	Super::Deinitialize();
}

void UCityInterface::TuneLook()
{
	auto* PC=Player.Get();
	if (!PC || !PC->GetCharacter()) return;
	auto* Input=Cast<UEnhancedPlayerInput>(PC->PlayerInput);
	auto* Look=FindObject<UInputAction>(nullptr,TEXT("/Game/Input/Actions/IA_MouseLook.IA_MouseLook"));
	const auto* Instance=(Input && Look)?Input->FindActionInstanceData(Look):nullptr;
	if (!Instance) return;
	for (const auto& Mod: Instance->GetModifiers())
	{
		if (auto* Scalar=Cast<UInputModifierScalar>(Mod))
		{
			const float Gain=Settings.Current.FootGain;
			const FVector Desired(Gain,Settings.Current.bFlipFoot?-Gain:Gain,1);
			if (Scalar->Scalar!=Desired)
			{
				Scalar->Scalar=Desired;
				UE_LOG(LogTemp,Display,TEXT("CITY_LOOK gain %.2f"),Gain);
			}
		}
	}
}

void UCityInterface::OnPawn(APawn* Previous,APawn* Next)
{
	if(Inventory.IsValid())Inventory->OnChanged.RemoveAll(this);
	Inventory.Reset();
	if (Interaction.IsValid()) Interaction->OnInteractionTargetChanged.RemoveDynamic(this,&UCityInterface::OnTarget);
	Interaction=Next?Next->FindComponentByClass<UInteractionComponent>():nullptr;
	if (Interaction.IsValid()) Interaction->OnInteractionTargetChanged.AddDynamic(this,&UCityInterface::OnTarget);
	OnTarget(Interaction.IsValid()?Interaction->GetInteractionTarget():nullptr);
	bInVehicle=IsValid(Cast<ADriveableCar>(Next));
	if (Next && !bInVehicle)
	{
		if (auto* Arm=Next->FindComponentByClass<USpringArmComponent>()) Arm->CameraRotationLagSpeed=24.f;
		GetWorld()->GetTimerManager().SetTimerForNextTick(this,&UCityInterface::TuneLook);
	}
}

void UCityInterface::OnTarget(AActor* Target)
{
	bDirtyHUD=true;
	Prompt.Reset(); ObjectName.Reset();
	if (!IsValid(Target) || !Interaction.IsValid()) return;
	Prompt=IInteractable::Execute_GetInteractionPrompt(Target,Interaction->GetOwner()).ToString();
	if (Prompt==TEXT("Press E to rotate the object")) Prompt=TEXT("Повернуть");
	Prompt.RemoveFromStart(TEXT("E — "));
	ObjectName=IInteractable::Execute_GetInteractionName(Target).ToString();
}

void UCityInterface::Refresh()
{
	if (!Player.IsValid() || Page!=ECityPage::HUD) return;
	APawn* Pawn=Player->GetPawn();
	if (!Pawn) return;
	if(!Inventory.IsValid() && !bInVehicle)
	{
		Inventory=Pawn->FindComponentByClass<UWeaponInventory>();
		if(Inventory.IsValid())Inventory->OnChanged.AddUObject(this,&UCityInterface::EquipmentChanged);
	}
	const double Now=FPlatformTime::Seconds();
	if (Now-LastUpdate<.01) return;
	const float Dt=FMath::Min(.2,Now-LastUpdate);
	LastUpdate=Now;
	Position=FCityMap::ToMap(Pawn->GetActorLocation());
	const float Angle=Player->PlayerCameraManager?Player->PlayerCameraManager->GetCameraRotation().Yaw:Pawn->GetActorRotation().Yaw;
	Heading=FRotator::NormalizeAxis(Heading+FMath::FindDeltaAngleDegrees(Heading,Angle)*(1.f-FMath::Exp(-24.f*Dt)));
	MiniRange=FMath::FInterpTo(MiniRange,(bInVehicle?210.f:116.f)/Settings.Current.Zoom,Dt,5.f);
	if (auto* Car=Cast<ADriveableCar>(Pawn)) Speed=Car->GetVelocity().Size2D()*.036f;
	if (Now-LastPlace>.35)
	{
		TuneLook();
		const auto Name=Map.Place(Position);
		if (Place!=Name) { Place=Name; PlaceAt=Now; }
		LastPlace=Now;
	}
	if (!Screen || bHidden) return;
	const auto& Options=Settings.Current;
	bool bRepaint=false;
	if (Options.bShowFPS && (!SampleAt || Now-SampleAt>=.5))
	{
		if (SampleAt)
		{
			const int32 FPS=FMath::RoundToInt(double(GFrameCounter-SampleFrame)/(Now-SampleAt));
			const FString Label=FString::Printf(TEXT("%d FPS"),FPS);
			bRepaint=FPSLabel!=Label;
			FPSLabel=Label;
		}
		SampleAt=Now;
		SampleFrame=GFrameCounter;
	}
	if (Options.bHUD)
	{
		const double Age=Now-PlaceAt;
		const bool bFade=Age<.35 || (Age>4.3 && Age<5.);
		const bool bMapMoved=Options.bMap && (!PaintedPosition.Equals(Position,.02)
			|| FMath::Abs(FMath::FindDeltaAngleDegrees(PaintedHeading,Heading))>.1f
			|| !FMath::IsNearlyEqual(PaintedRange,MiniRange,.05f));
		if (bDirtyHUD || bMapMoved || bFading || bFade || (bInVehicle && PaintedSpeed!=FMath::RoundToInt(Speed)))
		{
			PaintedPosition=Position;
			PaintedHeading=Heading;
			PaintedRange=MiniRange;
			PaintedSpeed=FMath::RoundToInt(Speed);
			bDirtyHUD=false;
			bRepaint=true;
		}
		bFading=bFade;
	}
	else if(bDirtyHUD)
	{
		bDirtyHUD=false;
		bRepaint=true;
	}
	if (bRepaint) Screen->GetCachedWidget()->Invalidate(EInvalidateWidgetReason::Paint);
}

void UCityInterface::SetObjective(FText Title,FText Detail){bDirtyHUD=true;Objective=Title.ToString();Context=Detail.ToString();}
void UCityInterface::SetMapMarker(FName Id,FVector Location,FText Name)
{
	bDirtyHUD=true;
	if (Name.IsEmpty()) Markers.Remove(Id);
	else Markers.Add(Id,FCityPoint{FCityMap::ToMap(Location),Name.ToString(),{},false});
}
void UCityInterface::TogglePause(){Action(ECityAction::Pause);}
void UCityInterface::ToggleMap(){Action(ECityAction::Map);}
void UCityInterface::Hide(){Action(ECityAction::Hide);}

void UCityInterface::SetOpaqueOverlay(bool bCovered)
{
	// A paused renderer still processes all the shadows and the scene under a full-screen plan.
	// Change only our game viewport, leaving PIE and any pre-existing owner alone.
	UWorld* World=GetWorld();
	if (!World || World->WorldType!=EWorldType::Game) return;
	UGameViewportClient* Viewport=World->GetGameViewport();
	if (!Viewport) return;
	if (bCovered && !Viewport->bDisableWorldRendering)
	{
		Viewport->bDisableWorldRendering=true;
		bSkipHiddenWorld=true;
	}
	else if (!bCovered && bSkipHiddenWorld)
	{
		Viewport->bDisableWorldRendering=false;
		bSkipHiddenWorld=false;
	}
}

void UCityInterface::Change(ECityPage Next)
{
	auto* PC=Player.Get();
	if (!PC || !Screen) return;
	SampleAt=0; FPSLabel.Reset(); bDirtyHUD=true;
	const bool Game=Next==ECityPage::HUD;
	if(!Game && Inventory.IsValid()) Inventory->Suspend();
	if (Next!=ECityPage::Map) CancelTravel();
	Page=Next;
	Screen->ResetMenuInput();
	SetOpaqueOverlay(bTitle || Next==ECityPage::Settings || Next==ECityPage::Map);
	ChangedAt=FPlatformTime::Seconds();
	if (!Game)
	{
		const double StartTime=ChangedAt;
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(this,[this,StartTime](float)
		{
			if(!Player.IsValid() || !Screen || StartTime!=ChangedAt) return false;
			CheckVideo();
			Screen->InvalidateLayoutAndVolatility();
			return Page==ECityPage::Confirm || FPlatformTime::Seconds()-StartTime<.22;
		}),Next==ECityPage::Confirm?.2f:.033f);
	}
	if (!bTitle) UGameplayStatics::SetGamePaused(GetWorld(),!Game);
	PC->FlushPressedKeys();
	PC->bShowMouseCursor=!Game;
	Screen->SetVisibility(Game?ESlateVisibility::HitTestInvisible:ESlateVisibility::Visible);
	if (Game)
	{
		// Discard the cursor warp generated by Slate when recapturing a window.
		if (!bTitle && !PC->IsLookInputIgnored())
		{
			PC->SetIgnoreLookInput(true);
			FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(PC,[PC](float)
			{
				PC->SetIgnoreLookInput(false);
				return false;
			}),.095f);
		}
		if (!bTitle && !GetWorld()->IsPlayInEditor())
		{
			int32 Width=0,Height=0;
			PC->GetViewportSize(Width,Height);
			if (Width && Height) PC->SetMouseLocation(Width/2,Height/2);
		}
		PC->SetInputMode(FInputModeGameOnly());
		Refresh();
	}
	else
	{
		PC->SetInputMode(FInputModeUIOnly().SetWidgetToFocus(Screen->TakeWidget()).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
		Screen->SetKeyboardFocus();
	}
	Screen->InvalidateLayoutAndVolatility();
}
void UCityInterface::CheckVideo()
{
	if (Page==ECityPage::Confirm && FPlatformTime::Seconds()>=Settings.Deadline) Action(ECityAction::Back);
}

void UCityInterface::Action(ECityAction Cmd,int Param,int Direction)
{
	using A=ECityAction; using P=ECityPage;
	if (!Player.IsValid()) return;
	switch (Cmd)
	{
	case A::Pause: if (Page==P::HUD) Change(P::Pause); else if (Page==P::Pause) Change(P::HUD); break;
	case A::Resume: Change(P::HUD); break;
	case A::Map:
		if (Page==P::Map){Change(Parent); break;}
		if (Page!=P::HUD && Page!=P::Pause) break;
		TravelMessage.Reset(); Parent=Page; Map.Center=Position; Map.Zoom=1.65; Change(P::Map); break;
	case A::Center: Map.Center=Position; break;
	case A::Teleport: BeginTravel();break;
	case A::Layer:
		Settings.ToggleLayer(Param);
		if (!Settings.Layers.Has(EPlanLayer::Icons)) Map.Selection=INDEX_NONE;
		break;
	case A::Clear: if(TravelPending()) break; TravelMessage.Reset(); Map.Destination.Reset(); Map.Selection=INDEX_NONE; break;
	case A::Target:
		if(!TravelPending() && Map.Points.IsValidIndex(Map.Selection))
		{
			Map.Destination=Map.Points[Map.Selection].Pos;
			Map.Selection=INDEX_NONE;
			TravelMessage.Reset();
		}
		break;
	case A::Zoom: Map.Magnify(Direction>0?1.32:1./1.32,Map.Center);break;
	case A::Hide:
		bHidden=!bHidden; SampleAt=0; FPSLabel.Reset(); bDirtyHUD=true;
		if (Screen) Screen->InvalidateLayoutAndVolatility();
		break;
	case A::Settings: Parent=Page; Settings.Draft=Settings.Current; Settings.Tab=0; Change(P::Settings); break;
	case A::Tab:
		if (Page==P::Settings && Param>=0 && Param<4)
		{
			Settings.Tab=Param;
			Screen->ResetMenuInput();
			Screen->InvalidateLayoutAndVolatility();
		}
		break;
	case A::Adjust:
		if (Page==P::Settings && Param>=0 && Param<Settings.Count() && Settings.Active(Param,GetWorld()->IsPlayInEditor()))
			Settings.Adjust(Param,Direction);
		break;
	case A::Apply:
		Settings.Apply(GetWorld()->IsPlayInEditor());
		if (Settings.Deadline) Change(P::Confirm);
		else {TuneLook();Change(Parent);}
		break;
	case A::Accept: Settings.Confirm();TuneLook();Change(Parent);break;
	case A::Defaults: Settings.Defaults(); break;
	case A::About: Parent=Page;Change(P::About);break;
	case A::Controls: Parent=Page;Change(P::Controls);break;
	case A::Quit: Parent=Page; Change(P::Quit);break;
	case A::Exit: UKismetSystemLibrary::QuitGame(GetWorld(),Player.Get(),EQuitPreference::Quit,false);break;
	case A::Main: Parent=Page; Change(P::ReturnToTitle); break;
	case A::NewGame: case A::ConfirmMain:
		if (Cmd==A::NewGame)
		{
			if (auto* Loading=GetWorld()->GetGameInstance()->GetSubsystem<UCityLoading>()) Loading->BeginCityTravel();
		}
		SetOpaqueOverlay(false);
		UGameplayStatics::SetGamePaused(GetWorld(),false);
		UGameplayStatics::OpenLevel(GetWorld(),Cmd==A::ConfirmMain?TEXT("/Game/Maps/IronFelix_Menu"):TEXT("/Game/Maps/Petrograd/Main/Petrograd_Blockout"));
		break;
	case A::Back:
		if (Page==P::Confirm){Settings.Cancel();Change(P::Settings);}
		else if (Page==P::Pause) Change(P::HUD);
		else if (Page!=P::Title && Page!=P::HUD) {if(Page==P::Settings)Settings.Cancel();Change(Parent);}
		break;
	default:break;
	}
}

void UCityInterface::BeginTravel()
{
#if !UE_BUILD_SHIPPING
	if (Page!=ECityPage::Map || TravelPending() || !Settings.Current.bTeleport || !Player.IsValid())return;
	APawn* Pawn=Player->GetPawn();
	if(!Pawn || !GetWorld()->GetWorldPartition())return;
	const bool Site=Map.Points.IsValidIndex(Map.Selection);
	if(!Site && !Map.Destination)return;
	for(TActorIterator<ADriveableCar> It(GetWorld());It;++It)
	{
		if(It->Phase()!=ECarPhase::Parked && (It->Phase()!=ECarPhase::Driving || *It!=Pawn))
		{
			TravelMessage=TEXT("Дождитесь окончания посадки или выхода.");
			return;
		}
	}
	TravelMessage.Reset();
	Travel=MakeShared<FCityTravel>(*Pawn,Map,Site?Map.Points[Map.Selection].Pos:*Map.Destination);
	TWeakPtr<FCityTravel> Request=Travel;
	FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(this,[this,Request](float Dt)
	{
		return Request.IsValid() && UpdateTravel(Dt);
	}),.035f);
	Screen->InvalidateLayoutAndVolatility();
#endif
}

void UCityInterface::CancelTravel()
{
	Travel.Reset();
	ArrivalStarted=0;
	ArrivalReady=0;
}

bool UCityInterface::UpdateTravel(float DeltaSeconds)
{
	if (!Travel || Page!=ECityPage::Map || !Screen || !Player.IsValid())
	{
		CancelTravel();
		return false;
	}
	if (ArrivalStarted>0.)
	{
		// First-person visibility / material requests start only after the actual camera cut.
		// Keep the plan on screen for a few rendered frames. No blocking flush or repeated teleport.
		const double Elapsed=FPlatformTime::Seconds()-ArrivalStarted;
		const bool Ready=Travel->UpdateStreaming() && DeltaSeconds<.10f
			&& !UCityLoading::IsCompilingCityAssets();
		ArrivalReady=Ready?ArrivalReady+1:0;
		if (ArrivalReady<4 && Elapsed<1.6) return true;
		UE_LOG(LogTemp,Display,TEXT("CITY_ARRIVAL render=%.3fs ready=%d"),Elapsed,ArrivalReady);
		if(APlayerCameraManager* Camera=Player->PlayerCameraManager) Camera->SetGameCameraCutThisFrame();
		LastPlace=LastUpdate=0;
		Change(ECityPage::HUD);
		return false;
	}
	const auto Result=Travel->Poll(TravelMessage);
	if(Result==FCityTravel::EResult::Waiting)return true;
	if(Result==FCityTravel::EResult::Moved)
	{
		if(APawn* Current=Player->GetPawn())
		{
			if(auto* Arm=Current->FindComponentByClass<USpringArmComponent>())
			{
				Arm->PreviousDesiredLoc=Arm->PreviousArmOrigin=Arm->GetComponentLocation()+Arm->TargetOffset;
				Arm->PreviousDesiredRot=Arm->GetTargetRotation();
			}
		}
		SetOpaqueOverlay(false);
		if(APlayerCameraManager* Camera=Player->PlayerCameraManager)
		{
			Camera->SetGameCameraCutThisFrame();
			Camera->UpdateCamera(0.f);
		}
		ArrivalStarted=FPlatformTime::Seconds();
		return true;
	}
	CancelTravel();
	Screen->InvalidateLayoutAndVolatility();
	return false;
}
