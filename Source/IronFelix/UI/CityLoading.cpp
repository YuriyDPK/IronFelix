#include "CityLoading.h"
#if WITH_EDITOR
#include "AssetCompilingManager.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"
#include "Engine/Texture.h"
#include "ShaderCompiler.h"
#include "TextureCompiler.h"
#endif
#include "Brushes/SlateDynamicImageBrush.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LevelStreaming.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "MoviePlayer.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"
#include "Widgets/SLeafWidget.h"
#include "WorldPartition/WorldPartitionSubsystem.h"

namespace
{
	// MoviePlayer paints this on its loading thread. No world, widget blueprint or timer access here.
	class SPetrogradSheet final : public SLeafWidget
	{
	public:
		SLATE_BEGIN_ARGS(SPetrogradSheet) {}
		SLATE_END_ARGS()

		void Construct(const FArguments&, const TSharedRef<FSlateDynamicImageBrush>& InImage)
		{
			Image = InImage;
			SetCanTick(false);
			ForceVolatile(true);
		}
		FVector2D ComputeDesiredSize(float) const override { return FVector2D::ZeroVector; }

		int32 OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&,
			FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const override
		{
			const FVector2f Size = G.GetLocalSize();
			const FVector2f Art(1672,941);
			const float Scale = FMath::Min(Size.X/Art.X,Size.Y/Art.Y);
			const FVector2f Offset = (Size-Art*Scale)*.5f;
			FSlateDrawElement::MakeBox(Out,Layer,G.ToPaintGeometry(),FCoreStyle::Get().GetBrush("WhiteBrush"),
				ESlateDrawEffect::None,FLinearColor::Black);
			FSlateDrawElement::MakeBox(Out,Layer+1,G.ToPaintGeometry(Art*Scale,FSlateLayoutTransform(Offset)),Image.Get());

			// Highlight successive segments on the supplied ring, independently of Game Thread stalls.
			const FVector2f Center = Offset+FVector2f(132.5f,758.5f)*Scale;
			const int32 Phase = int32(FMath::Fmod(FPlatformTime::Seconds(),1.2)*10);
			for (int32 Segment=0; Segment<12; ++Segment)
			{
				TArray<FVector2f> Line;
				for (int32 I=0; I<=6; ++I)
				{
					const float A = (Segment+.05f+.9f*I/6)*UE_TWO_PI/12;
					Line.Add(Center+FVector2f(FMath::Cos(A),FMath::Sin(A))*32.5f*Scale);
				}
				const int32 Age = (12+Phase-Segment)%12;
				const FLinearColor Ink = Age<3 ? FLinearColor(.85f,.035f,.022f) :
					FLinearColor(.9f,.76f,.53f)*(1.f-.085f*Age);
				FSlateDrawElement::MakeLines(Out,Layer+2,G.ToPaintGeometry(),Line,ESlateDrawEffect::None,
					FLinearColor(Ink.R,Ink.G,Ink.B,1),true,7.f*Scale);
			}
			return Layer+2;
		}
	private:
		TSharedPtr<FSlateDynamicImageBrush> Image;
	};
}

void UCityLoading::Prepare()
{
	if (Sheet || !FSlateApplication::IsInitialized() || !FApp::CanEverRender()) return;
	const FName File(*(FPaths::ProjectContentDir()/TEXT("Slate/IronFelix/Petrograd.png")));
	const FIntPoint Size = FSlateApplication::Get().GetRenderer()->GenerateDynamicImageResource(File);
	if (Size.X>0 && Size.Y>0)
	{
		Sheet=MakeShared<FSlateDynamicImageBrush>(File,FVector2f(Size.X,Size.Y));
		UE_LOG(LogTemp,Display,TEXT("CITY_SHEET ready %dx%d"),Size.X,Size.Y);
	}
	else UE_LOG(LogTemp,Warning,TEXT("CITY_SHEET missing %s"),*File.ToString());
}

void UCityLoading::BeginCityTravel()
{
	if (!Sheet || bPending) return;
	bPending=true;
	if (IsMoviePlayerEnabled() && !GetMoviePlayer()->IsMovieCurrentlyPlaying())
	{
		FLoadingScreenAttributes Loading;
		Loading.bMoviesAreSkippable=false;
		Loading.bAutoCompleteWhenLoadingCompletes=true;
		Loading.WidgetLoadingScreen=SNew(SPetrogradSheet,Sheet.ToSharedRef());
		GetMoviePlayer()->SetupLoadingScreen(Loading);
		GetMoviePlayer()->OnMoviePlaybackStarted().AddUObject(this,&UCityLoading::OnSheetStarted);
	}
	UE_LOG(LogTemp,Display,TEXT("CITY_SHEET prepared movie=%d"),IsMoviePlayerEnabled());
}

void UCityLoading::OnSheetStarted()
{
	UE_LOG(LogTemp,Display,TEXT("CITY_SHEET movie thread started"));
	GetMoviePlayer()->OnMoviePlaybackStarted().RemoveAll(this);
}

#if WITH_EDITOR
void UCityLoading::PrimeStationTiles()
{
	if (StationTiles) return;
	// FS17 uses its own texture overrides on M_PA_Masonry. Let UE retrieve
	// these from DDC ahead of component registration, without pinning a level.
	TArray<FSoftObjectPath> Paths;
	for (const TCHAR* Tile : {TEXT("Grain"), TEXT("Letters"), TEXT("Minton"), TEXT("Relief"),
		TEXT("Setts"), TEXT("Sheet"), TEXT("Wood")})
	{
		for (const TCHAR* Channel : {TEXT("C"), TEXT("N"), TEXT("ORM")})
		{
			const FString Name = FString::Printf(TEXT("T_FS17_%s_%s"), Tile, Channel);
			Paths.Emplace(FString::Printf(TEXT("/Game/Environment/PalaceArt/FinlandStation/Materials/%s.%s"), *Name, *Name));
		}
	}
	StationTiles = UAssetManager::GetStreamableManager().RequestAsyncLoad(Paths,
		FStreamableDelegate::CreateWeakLambda(this, [this]()
		{
			if (!StationTiles) return;
			TArray<UObject*> Tiles;
			StationTiles->GetLoadedAssets(Tiles);
			int32 Loaded = 0;
			for (UObject* Object : Tiles)
			{
				if (UTexture* Tile = Cast<UTexture>(Object))
				{
					++Loaded;
					if (Tile->IsCompiling())
					{
						FTextureCompilingManager::Get().RequestPriorityChange(Tile, EQueuedWorkPriority::High);
					}
				}
			}
			UE_LOG(LogTemp, Display, TEXT("CITY_TILES FS17 loaded=%d"), Loaded);
		}));
}
#endif

void UCityLoading::OnCityBeginPlay(UWorld& World)
{
#if WITH_EDITOR
	if (World.WorldType == EWorldType::Game && FApp::CanEverRender()) PrimeStationTiles();
#endif
	// A direct district launch bypasses menu travel. Keep rendering underneath
	// the sheet so the renderer can actually issue the first material requests.
	if (!bPending && World.WorldType == EWorldType::Game &&
		FParse::Param(FCommandLine::Get(), TEXT("CityArrival")))
	{
		Prepare();
		bPending = Sheet.IsValid();
	}
	if (!bPending || !Sheet) return;
	bPending=false;
	Viewport=World.GetGameViewport();
	if (!Viewport.IsValid()) return;
	City=&World;
	Cover=SNew(SPetrogradSheet,Sheet.ToSharedRef());
	Viewport->AddViewportWidgetContent(Cover.ToSharedRef(),10000);
	ReadyFrames=0;
	EnteredAt=FPlatformTime::Seconds();
	CheckHandle=FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this,&UCityLoading::CheckStreaming));
}

bool UCityLoading::AreVisibleLevelsReady(const UWorld& World)
{
	// A WP cell can be ready before its standalone Level Instances have appeared.
	for (const ULevelStreaming* Level : World.GetStreamingLevels())
	{
		if (Level && Level->ShouldBeVisible() && !Level->IsLevelVisible())
		{
			return false;
		}
	}
	return true;
}

bool UCityLoading::IsCompilingCityAssets()
{
#if WITH_EDITOR
	return (GShaderCompilingManager && GShaderCompilingManager->IsCompiling())
		|| FAssetCompilingManager::Get().GetNumRemainingAssets() != 0;
#else
	return false;
#endif
}

bool UCityLoading::CheckStreaming(float DeltaSeconds)
{
	const double Elapsed=FPlatformTime::Seconds()-EnteredAt;
	if (City.IsValid() && Viewport.IsValid() && Elapsed<60.0)
	{
		auto* Partition=City->GetSubsystem<UWorldPartitionSubsystem>();
		const bool bReady = DeltaSeconds < .12f && (!Partition || Partition->IsStreamingCompleted())
			&& AreVisibleLevelsReady(*City.Get()) && !IsCompilingCityAssets();
		ReadyFrames=bReady ? ReadyFrames+1 : 0;
		if (ReadyFrames<8 || Elapsed<.5) return true;
	}
	UE_LOG(LogTemp,Display,TEXT("CITY_SHEET dismissed seconds=%.2f ready=%d"),Elapsed,ReadyFrames);
	CheckHandle.Reset();
	Dismiss();
	return false;
}

void UCityLoading::Dismiss()
{
	if (Viewport.IsValid() && Cover) Viewport->RemoveViewportWidgetContent(Cover.ToSharedRef());
	Cover.Reset();
	Viewport.Reset();
	City.Reset();
	Sheet.Reset();
}

void UCityLoading::Deinitialize()
{
#if WITH_EDITOR
	StationTiles.Reset();
#endif
	FTSTicker::RemoveTicker(CheckHandle);
	Dismiss();
	Super::Deinitialize();
}
