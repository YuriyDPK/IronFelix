#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "WeaponInventory.generated.h"

class ACharacter;
class UFelixWounds;
class UFelixTraversal;
class UCameraComponent;
class USpringArmComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UPointLightComponent;
class USoundBase;

USTRUCT(BlueprintType)
struct FWeaponSlot
{
	GENERATED_BODY()
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly) FText Title;
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly) int32 Capacity=0;
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly) int32 Loaded=0;
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly) int32 Reserve=0;
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly) int32 MaxReserve=0;
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly) float Interval=0.f;
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly) float ReloadSeconds=0.f;
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly) float Damage=0.f;
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly) float Range=0.f;
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly) TObjectPtr<UStaticMesh> Model;
	int32 Transfer();
	int32 Add(int32 Count);
};

DECLARE_MULTICAST_DELEGATE(FInventoryChanged);

UCLASS(ClassGroup=(IronFelix),meta=(BlueprintSpawnableComponent))
class IRONFELIX_API UWeaponInventory final : public UActorComponent
{
	GENERATED_BODY()
public:
	UWeaponInventory();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void TickComponent(float Delta,ELevelTick Type,FActorComponentTickFunction* Tick) override;
	void Connect(UInputComponent* Input);
	void Suspend();
	FInventoryChanged OnChanged;
	UFUNCTION(BlueprintCallable,Category="Inventory") int32 AddAmmo(int32 Slot,int32 Count);
	const TArray<FWeaponSlot>& Items() const { return Slots; }
	int32 Selected() const {return Current;}
	int32 Highlight() const {return Cursor;}
	bool IsOpen() const {return bOpen;}
	const UFelixWounds* Injuries() const;
	const UFelixTraversal* Traversal() const;
	bool IsAiming() const {return bAim;}
	float ReloadProgress() const;
	bool RecentHit() const;
	bool IsEmpty() const;
	float Recoil() const {return Kick;}
	bool GripTargets(FVector& Right,FVector& Left) const;
private:
	UPROPERTY(EditDefaultsOnly,Category="Equipment") TArray<FWeaponSlot> Slots;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Prop;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Flash;
	UPROPERTY() TObjectPtr<USoundBase> Report;
	UPROPERTY() TObjectPtr<USoundBase> Action;
	UPROPERTY(Transient) TObjectPtr<ACharacter> Player;
	TWeakObjectPtr<UInputComponent> Bound;
	TWeakObjectPtr<UFelixWounds> Wounds;
	TWeakObjectPtr<UFelixTraversal> Travel;
	TWeakObjectPtr<UCameraComponent> ViewCamera;
	TWeakObjectPtr<USpringArmComponent> ViewArm;
	float Lift=0, Draw=0, CycleBolt=0;
	double Fired=-10;
	TWeakObjectPtr<APlayerController> WheelController;
	int32 Current=0,Cursor=0;
	bool bOpen=false,bAim=false,bTurning=false,bRestoreOrient=false,bCaptureCamera=false;
	bool bAudit=false,bPendingShot=false;
	float Zoom=0,Kick=0,OldFov=90,OldLength=0;
	FVector OldSocket=FVector::ZeroVector;
	FVector2D Axis=FVector2D::ZeroVector;
	double NextShot=0,HitUntil=0,EmptyUntil=0,ReadyUntil=0;
	FTimerHandle Loading,Extinguish;
	bool CanAct() const;
	void Select(int32 Index);
	void Hands(){Select(0);}
	void Revolver(){Select(1);}
	void LongArm(){Select(2);}
	void Next(){Cycle(1);}
	void Previous(){Cycle(-1);}
	void Cycle(int32 Dir);
	void Open();
	void Close();
	void Toggle();
	void Aim();
	void Lower();
	void Shoot();
	void Reload();
	void FinishReload();
	void UpdatePose(float Dt);
	void ResetView();
	void LightOff();
	void Sound(USoundBase* Cue,float Volume,float Pitch);
};
