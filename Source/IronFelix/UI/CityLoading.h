#pragma once

#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "CityLoading.generated.h"

struct FSlateDynamicImageBrush;
class UGameViewportClient;

/** Carries the loading sheet across the menu -> city world change. */
UCLASS()
class UCityLoading final : public UGameInstanceSubsystem
{
	GENERATED_BODY()
public:
	void Prepare();
	void BeginCityTravel();
	void OnCityBeginPlay(UWorld& World);
	void Deinitialize() override;
private:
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
