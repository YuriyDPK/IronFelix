#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "StreetPedestrian.generated.h"

class UAnimSequence;
class USkeletalMeshComponent;
class UCapsuleComponent;
class UStaticMeshComponent;

/** Local ambient pedestrian. Its WP anchor never moves out of the authored block. */
UCLASS()
class IRONFELIX_API AStreetPedestrian : public AActor
{
    GENERATED_BODY()

public:
    AStreetPedestrian();
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
    virtual void Tick(float DeltaSeconds) override;
    virtual float TakeDamage(float Amount,const FDamageEvent& Event,AController* Shooter,AActor* Source) override;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Street")
    TObjectPtr<USkeletalMeshComponent> Body;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Street")
    TObjectPtr<UCapsuleComponent> PersonalSpace;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Street")
    TObjectPtr<UStaticMeshComponent> Sling;

    UPROPERTY(EditInstanceOnly, Category="Street")
    TObjectPtr<UAnimSequence> WalkAndRest;

    /** World-space foot contacts sampled in the game level. One point for a sentry. */
    UPROPERTY(EditInstanceOnly, Category="Street")
    TArray<FVector> Pavement;

    UPROPERTY(EditInstanceOnly, Category="Street", meta=(ClampMin="1"))
    float Pace = 135.f;

    /** Full left-to-left cycle, at the authored scale. */
    UPROPERTY(EditInstanceOnly, Category="Street", meta=(ClampMin="50"))
    float StrideLength = 163.f;

    UPROPERTY(EditInstanceOnly, Category="Street")
    float Dwell = 3.f;

    UPROPERTY(EditInstanceOnly, Category="Street")
    float StartSeconds = 0.f;

    UPROPERTY(EditInstanceOnly, Category="Street")
    float LookYaw = 0.f;

    UPROPERTY(EditInstanceOnly, Category="Street")
    float StanceLift = 0.f;

    UPROPERTY(EditInstanceOnly, Category="Street")
    float SoleOffset = 0.f;

    UPROPERTY(EditInstanceOnly, Category="Street")
    float FacingOffset = -90.f;

private:
    bool Pose(float Time, float Delta = 0.f);
    TArray<float> Chainage;
    float Elapsed = 0.f;
    float Travel = 0.f;
    int32 Strides = 0;
    float Health=100.f;
    float Stagger=0.f;
    float FallTime=0.f;
    bool bDropped=false;
};
