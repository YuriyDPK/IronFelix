#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "FelixTraversal.generated.h"

class ACharacter;
class ARidingHorse;
class UFelixWounds;
class UWeaponInventory;

struct FTraversalPose
{
	float Vault=-1, Seat=0, Gallop=0, Swing=0, Side=0, Turn=0;
	bool bCab=false;
};

UCLASS()
class IRONFELIX_API UFelixTraversal final : public UActorComponent
{
	GENERATED_BODY()
public:
	UFelixTraversal();
	void BeginPlay() override;
	void EndPlay(const EEndPlayReason::Type Reason) override;
	void TickComponent(float Delta,ELevelTick Type,FActorComponentTickFunction* Tick) override;
	void Connect(UInputComponent* Input);
	void Cancel();
	void TryVault();
	void CallHorse();
	void RideOrLeave();
	const FTraversalPose& Sample() const {return Pose;}
	FString Hint() const;
	bool Active() const {return State!=EState::Free;}

private:
	enum class EState : uint8 {Free,Vault,Board,Ride,Stop,Leave};
	EState State=EState::Free;
	UPROPERTY(Transient) TObjectPtr<ACharacter> Player;
	UPROPERTY(Transient) TObjectPtr<UWeaponInventory> Bag;
	UPROPERTY(Transient) TObjectPtr<UFelixWounds> Wounds;
	TWeakObjectPtr<UInputComponent> Bound;
	TWeakObjectPtr<AActor> Mount;
	TWeakObjectPtr<ARidingHorse> Horse;
	FTraversalPose Pose;
	FVector Start{},End{},Last{},Dir{};
	float Peak=0, Time=0, Duration=0, Speed=0, PrevYaw=0;
	FString Message;
	FTimerHandle MessageTimer;
	ECollisionResponse PreviousCamera=ECR_Block;
	void Notify(const TCHAR* Text);
	void ClearMessage();
	bool CanStart() const;
	bool FreeFloor(FVector Near,FVector& Result) const;
	FVector VaultAt(float T) const;
	void BeginAction(EState Next);
	void UpdateRide(float Dt);
	bool ExitPoint(FVector& Out);
	void Finish();
};
