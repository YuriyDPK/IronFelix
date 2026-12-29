#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "FelixWounds.generated.h"

class ACharacter;
class UWeaponInventory;

struct FWoundPose
{
	float Flinch=0, Side=0, Front=0, Limp=0, Dressing=0, Stagger=0;
};

/** Single-player, non-lethal injury and first aid. No tick or automatic full regeneration. */
UCLASS()
class IRONFELIX_API UFelixWounds final : public UActorComponent
{
	GENERATED_BODY()
public:
	UFelixWounds();
	void BeginPlay() override;
	void EndPlay(const EEndPlayReason::Type Reason) override;
	void Bandage();
	void Interrupt();
	bool Busy() const { return Health<=0 || DressingStart>=0; }
	float Mobility() const;
	float HitPoints() const { return Health; }
	float Progress() const;
	FWoundPose Sample() const;

private:
	UPROPERTY(Transient) TObjectPtr<ACharacter> Player;
	UPROPERTY(Transient) TObjectPtr<UWeaponInventory> Bag;
	float Health=100, Side=0, Front=0, Force=0;
	double LastHit=-10, DressingStart=-1;
	FTimerHandle Recover, Treat;
	UFUNCTION() void Damage(AActor* Victim, float Amount, const UDamageType* Kind, AController* Instigator, AActor* Source);
	UFUNCTION() void Landed(const FHitResult& Hit);
	void Stand();
	void CheckTreatment();
	void Refresh();
};
