#pragma once

#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "CityLoading.generated.h"

struct FSlateDynamicImageBrush;
struct FStreamableHandle;
class UGameViewportClient;

/** Carries the loading sheet across the menu -> city world change. */
UCLASS()
class UCityLoading final : public UGameInstanceSubsystem
{
	GENERATED_BODY()
public:
	void Prepare();
	bool IsCovered() const { return Cover.IsValid(); }
	void BeginCityTravel();
	void OnCityBeginPlay(UWorld& World);
	static bool AreVisibleLevelsReady(const UWorld& World);
	static bool IsCompilingCityAssets();
	void Deinitialize() override;
private:
#if WITH_EDITOR
	// Keep the small tile set available across WP unloads in uncooked -game.
	TSharedPtr<FStreamableHandle> StationTiles;
	void PrimeStationTiles();
#endif
	void OnSheetStarted();
	void Dismiss();
	bool CheckStreaming(float DeltaSeconds);
	TSharedPtr<FSlateDynamicImageBrush> Sheet;
	TSharedPtr<SWidget> Cover;
	TWeakObjectPtr<UGameViewportClient> Viewport;
	TWeakObjectPtr<UWorld> City;
	FTSTicker::FDelegateHandle CheckHandle;
	double EnteredAt = 0;
	int32 ReadyFrames = 0;
	bool bPending = false;
};
