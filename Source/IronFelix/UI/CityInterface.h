#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "CityMap.h"
#include "CityOptions.h"
#include "CityInterface.generated.h"

class UIronScreen;
class UInteractionComponent;
class UWeaponInventory;
enum class ECityPage : uint8 { HUD, Title, Pause, Map, Settings, Controls, About, Quit, Confirm, ReturnToTitle };
enum class ECityAction : uint8 { None, NewGame, Resume, Pause, Map, Center, Clear, Target, Settings, Tab, Adjust, Apply, Defaults, Accept, Back, About, Controls, Main, Quit, Exit, Hide, Zoom, Layer, Teleport, ConfirmMain };

UCLASS()
class IRONFELIX_API UCityInterface : public UWorldSubsystem
{
	GENERATED_BODY()
public:
	virtual void OnWorldBeginPlay(UWorld& World) override;
	virtual void Deinitialize() override;
	UFUNCTION(BlueprintCallable,Category="IronFelix|UI")
	void SetObjective(FText Title,FText Detail);
	UFUNCTION(BlueprintCallable,Category="IronFelix|UI")
	void SetMapMarker(FName Id,FVector Location,FText Name);
	void Action(ECityAction Command,int Param=0,int Direction=1);
	void Change(ECityPage Page);
	void Refresh();
	void CheckVideo();
	bool TravelPending() const { return Travel.IsValid(); }
	FString TravelMessage;
	FCitySettings Settings;
	FCityMap Map;
	ECityPage Page=ECityPage::HUD, Parent=ECityPage::HUD;
	FVector2D Position=FVector2D::ZeroVector;
	float Heading=0, Speed=0, MiniRange=116;
	double ChangedAt=0, PlaceAt=0;
	bool bHidden=false,bInVehicle=false,bTitle=false;
	FString FPSLabel;
	TWeakObjectPtr<UWeaponInventory> Inventory;
	FString Place, Prompt, ObjectName, Objective, Context;
	TMap<FName,FCityPoint> Markers;
	UPROPERTY(Transient)
	TObjectPtr<UIronScreen> Screen;
private:
	TSharedPtr<class FCityTravel> Travel;
	void BeginTravel();
	bool UpdateTravel(float DeltaSeconds);
	void CancelTravel();
	UPROPERTY(Transient)
	TObjectPtr<UInputComponent> Keys;
	TWeakObjectPtr<APlayerController> Player;
	TWeakObjectPtr<UInteractionComponent> Interaction;
	FTimerHandle RefreshTimer;
	double LastPlace=0,LastUpdate=0,SampleAt=0;
	uint64 SampleFrame=0;
	bool bDirtyHUD=true, bFading=false;
	bool bSkipHiddenWorld=false;
	double ArrivalStarted=0;
	int32 ArrivalReady=0;
	void SetOpaqueOverlay(bool bCovered);
	FVector2D PaintedPosition=FVector2D::ZeroVector;
	float PaintedHeading=0, PaintedRange=0;
	int32 PaintedSpeed=0;
	void Start();
	void TogglePause();
	void ToggleMap();
	void Hide();
	void TuneLook();
	void EquipmentChanged(){ bDirtyHUD=true; }
	UFUNCTION()
	void OnPawn(APawn* Previous,APawn* Next);
	UFUNCTION()
	void OnTarget(AActor* Target);
};
