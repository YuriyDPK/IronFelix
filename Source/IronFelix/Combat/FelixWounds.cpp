#include "FelixWounds.h"
#include "WeaponInventory.h"
#include "../Characters/CharacterLocomotionComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/DamageType.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/World.h"
#include "TimerManager.h"

UFelixWounds::UFelixWounds()
{
	PrimaryComponentTick.bCanEverTick=false;
}

void UFelixWounds::BeginPlay()
{
	Super::BeginPlay();
	Player=CastChecked<ACharacter>(GetOwner());
	Bag=Player->FindComponentByClass<UWeaponInventory>();
	Player->OnTakeAnyDamage.AddDynamic(this,&UFelixWounds::Damage);
	Player->LandedDelegate.AddDynamic(this,&UFelixWounds::Landed);
}

void UFelixWounds::EndPlay(const EEndPlayReason::Type Reason)
{
	if(Player)
	{
		Player->OnTakeAnyDamage.RemoveDynamic(this,&UFelixWounds::Damage);
		Player->LandedDelegate.RemoveDynamic(this,&UFelixWounds::Landed);
	}
	GetWorld()->GetTimerManager().ClearAllTimersForObject(this);
	Super::EndPlay(Reason);
}

float UFelixWounds::Mobility() const
{
	if(Health<=0) return 0.f;
	return 1.f-.52f*FMath::SmoothStep(0.f,65.f,75.f-Health);
}

void UFelixWounds::Refresh()
{
	if(auto* Locomotion=Player->FindComponentByClass<UCharacterLocomotionComponent>())
		Locomotion->ApplyMovementMode();
	if(Bag) Bag->OnChanged.Broadcast();
}

void UFelixWounds::Landed(const FHitResult& Hit)
{
	// Landed is dispatched before CharacterMovement zeroes the falling velocity.
	const auto* Move=Player->GetCharacterMovement();
	const float Excess=-Player->GetVelocity().Z-FMath::Max(820.f,1.35f*Move->JumpZVelocity);
	if(Excess>0 && Player->GetActorEnableCollision())
		UGameplayStatics::ApplyDamage(Player,FMath::Min(100.f,Excess*.15f),nullptr,nullptr,UDamageType::StaticClass());
}

void UFelixWounds::Damage(AActor*,float Amount,const UDamageType*,AController* Instigator,AActor* Source)
{
	if(!FMath::IsFinite(Amount) || Amount<=0 || Health<=0 || !Player->IsLocallyControlled()) return;
	Interrupt();
	if(!Source && Instigator) Source=Instigator->GetPawn();
	const FVector Toward=Source ? (Source->GetActorLocation()-Player->GetActorLocation()).GetSafeNormal2D() : FVector::ZeroVector;
	Side=FVector::DotProduct(Toward,Player->GetActorRightVector());
	Front=Toward.IsNearlyZero() ? -1.f : float(FVector::DotProduct(Toward,Player->GetActorForwardVector()));
	Force=FMath::Clamp(.34f+Amount/72.f,.34f,1.f);
	LastHit=GetWorld()->GetTimeSeconds();
	Health=FMath::Max(0.f,Health-Amount);
	if(Bag) Bag->Suspend();
	if(Health<=0)
	{
		Player->GetCharacterMovement()->StopMovementImmediately();
		GetWorld()->GetTimerManager().SetTimer(Recover,this,&UFelixWounds::Stand,3.f);
	}
	Refresh();
}

void UFelixWounds::Stand()
{
	Health=20;
	Refresh();
}

void UFelixWounds::Bandage()
{
	if(Busy()){ Interrupt(); return; }
	if(Health>=100 || !Player->IsLocallyControlled() || !Player->GetActorEnableCollision() ||
		!Player->GetCharacterMovement()->IsMovingOnGround() || Player->GetVelocity().SizeSquared2D()>100 ||
		(Bag && Bag->IsOpen()) || GetWorld()->GetTimeSeconds()-LastHit<.55) return;
	if(Bag) Bag->Suspend();
	DressingStart=GetWorld()->GetTimeSeconds();
	GetWorld()->GetTimerManager().SetTimer(Treat,this,&UFelixWounds::CheckTreatment,.05f,true);
	Refresh();
}

float UFelixWounds::Progress() const
{
	return DressingStart<0 ? -1.f : FMath::Clamp(float((GetWorld()->GetTimeSeconds()-DressingStart)/2.5),0.f,1.f);
}

void UFelixWounds::Interrupt()
{
	if(DressingStart<0) return;
	GetWorld()->GetTimerManager().ClearTimer(Treat);
	DressingStart=-1;
	Refresh();
}

void UFelixWounds::CheckTreatment()
{
	if(!Player->IsLocallyControlled() || !Player->GetCharacterMovement()->IsMovingOnGround() ||
		Player->GetVelocity().SizeSquared2D()>100 || !Player->GetActorEnableCollision()) Interrupt();
	else if(Progress()>=1)
	{
		Health=FMath::Min(100.f,Health+45.f);
		Interrupt();
	}
	else if(Bag) Bag->OnChanged.Broadcast();
}

FWoundPose UFelixWounds::Sample() const
{
	FWoundPose Pose;
	if(Health>=100) return Pose;
	const float Age=GetWorld()->GetTimeSeconds()-LastHit;
	Pose.Flinch=Force*FMath::SmoothStep(0.f,.075f,Age)*(1-FMath::SmoothStep(.075f,.57f,Age));
	Pose.Side=Side;
	Pose.Front=Front;
	Pose.Limp=1-Mobility();
	Pose.Stagger=Health<=0 ? FMath::SmoothStep(0.f,.27f,Age)*(1-FMath::SmoothStep(2.42f,3.f,Age)) : 0;
	const float T=Progress();
	Pose.Dressing=FMath::SmoothStep(0.f,.14f,T)*(1-FMath::SmoothStep(.86f,1.f,T));
	return Pose;
}
