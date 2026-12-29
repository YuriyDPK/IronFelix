#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "StreetTraffic.generated.h"

class UBoxComponent;
class UStaticMeshComponent;
class USkeletalMeshComponent;
class UAnimSequence;
class USoundWave;

/** One carriage or car on a closed, surveyed lane in city space. No physics substepping. */
UCLASS()
class IRONFELIX_API AStreetTraffic final : public AActor
{
	GENERATED_BODY()
public:
	AStreetTraffic();
	void BeginPlay() override;
	void Tick(float DeltaSeconds) override;

	UPROPERTY(VisibleAnywhere) TObjectPtr<UBoxComponent> Hull;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Chassis;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> FrontPair;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> RearPair;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> FrontRight;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> RearRight;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Driver;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USkeletalMeshComponent> Horse;
	UPROPERTY(EditInstanceOnly,Category="Street") TObjectPtr<UAnimSequence> Stride;
	UPROPERTY(EditInstanceOnly,Category="Street") TArray<FVector> Lane;
	UPROPERTY(EditInstanceOnly,Category="Street",meta=(Units="cm/s")) float Cruise=196.f;
	UPROPERTY(EditInstanceOnly,Category="Street") float StartAt=0.f;
	UPROPERTY(EditInstanceOnly,Category="Street") float FrontRadius=36.f;
	UPROPERTY(EditInstanceOnly,Category="Street") float RearRadius=48.f;
	UPROPERTY(EditInstanceOnly,Category="Street") float FrontOffset=-70.f;
	UPROPERTY(EditInstanceOnly,Category="Street") float RearOffset=-222.f;

	// Keep swept substeps bounded during World Partition stalls.
	static constexpr float MaxDriveDelta=.30f;
	bool HasCoachSeat() const;
	FVector Bench() const;
	void TakeReins();
	void Drive(float Delta,float Throttle,float Turn,bool Fast,bool Brake);
	void Park();
	bool Stopped() const { return FMath::Abs(Speed)<1.f; }

private:
	bool bControlled=false;
	float Steering=0;
	void Roll(float Steer);
	bool Advance(float Step,float Yaw);
	UPROPERTY() TObjectPtr<USoundWave> Hoof;
	TArray<double> Mark;
	FVector Sample(double S) const;
	void Place();
	float Clearance(float Range) const;
	double Distance=0,Travelled=0;
	float Speed=0,HalfLength=0,NextReport=0;
	bool bReport=false;
};
