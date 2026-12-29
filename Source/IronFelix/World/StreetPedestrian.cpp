#include "StreetPedestrian.h"
#include "StreetMeshCache.h"
#include "../Combat/WeaponInventory.h"
#include "GameFramework/Controller.h"
#include "Algo/BinarySearch.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Camera/PlayerCameraManager.h"
#include "Kismet/GameplayStatics.h"

AStreetPedestrian::AStreetPedestrian()
{
    PrimaryActorTick.bCanEverTick = true;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Anchor")));
    Body = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Body"));
    Body->SetupAttachment(RootComponent);
    Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Body->SetGenerateOverlapEvents(false);
    Body->SetCanEverAffectNavigation(false);
    Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
    Body->SetCullDistance(14000.f);
    PersonalSpace = CreateDefaultSubobject<UCapsuleComponent>(TEXT("PedestrianCapsule"));
    PersonalSpace->SetupAttachment(RootComponent);
    PersonalSpace->InitCapsuleSize(32.f, 87.f);
    PersonalSpace->SetRelativeLocation(FVector(0,0,87));
    PersonalSpace->SetCollisionObjectType(ECC_Pawn);
    PersonalSpace->SetCollisionResponseToAllChannels(ECR_Ignore);
    PersonalSpace->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
    PersonalSpace->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
    PersonalSpace->SetCollisionResponseToChannel(ECC_Vehicle, ECR_Block);
    PersonalSpace->CanCharacterStepUpOn = ECB_No;
    PersonalSpace->SetGenerateOverlapEvents(false);
    PersonalSpace->SetCanEverAffectNavigation(false);
    Sling = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Equipment"));
    Sling->SetupAttachment(Body);
    Sling->SetCollisionProfileName(TEXT("NoCollision"));
    Sling->SetGenerateOverlapEvents(false);
    Sling->SetCanEverAffectNavigation(false);
    Sling->SetCullDistance(14000.f);
}

void AStreetPedestrian::BeginPlay()
{
    Super::BeginPlay();
    if (!WalkAndRest || !Body->GetSkeletalMeshAsset() || Pavement.IsEmpty())
    {
        UE_LOG(LogTemp, Warning, TEXT("Street: incomplete placement %s"), *GetName());
        SetActorHiddenInGame(true);
        SetActorTickEnabled(false);
        return;
    }
    Body->SetComponentTickEnabled(true);
    Body->SetAnimationMode(EAnimationMode::AnimationSingleNode);
    Body->PlayAnimation(WalkAndRest, false);
    Body->SetPlayRate(0.f);
    Body->AddTickPrerequisiteActor(this);
    // WP can call BeginPlay again on the same actor after the cell becomes visible.
    // Always replace the previous distances, even when the actor was not collected.
    Chainage.SetNumUninitialized(Pavement.Num());
    Chainage[0] = 0.f;
    for (int32 I = 1; I < Pavement.Num(); ++I)
    {
        Chainage[I] = Chainage[I - 1] + FVector::Dist(Pavement[I - 1], Pavement[I]);
    }
    // Complete a whole number of steps before planting both feet.
    Strides = FMath::Max(1, FMath::RoundToInt(Chainage.Last() / FMath::Max(StrideLength, 50.f)));
    Travel = Chainage.Last() / FMath::Max(Pace, 1.f);
    Dwell = FMath::Max(Dwell, 1.6f);
    Pose(StartSeconds + Elapsed);
    PersonalSpace->SetCollisionEnabled(Health>0?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);
    if(Health<=0)return;
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(), TEXT("StreetAudit")))
    {
        const FVector C = PersonalSpace->GetComponentLocation();
        // Avoid counting an adjacent facade or a second pedestrian as a hit on this capsule.
        int32 ClearApproaches = 0;
        int32 Contacts = 0;
        const FCollisionShape Shape = FCollisionShape::MakeCapsule(35.f, 80.f);
        for (const FVector& Offset : {FVector(100,0,0), FVector(-100,0,0), FVector(0,100,0), FVector(0,-100,0)})
        {
            const FVector Start = C + Offset;
            if (!GetWorld()->OverlapBlockingTestByChannel(Start, FQuat::Identity, ECC_Pawn, Shape))
            {
                ++ClearApproaches;
                FHitResult Hit;
                GetWorld()->SweepSingleByChannel(Hit, Start, C, FQuat::Identity, ECC_Pawn, Shape);
                Contacts += int32(Hit.IsValidBlockingHit() && Hit.GetComponent() == PersonalSpace);
            }
        }
        UE_LOG(LogTemp, Display, TEXT("StreetAudit %s pawnBlock=%d contacts=%d/%d stride=%.1f clip=%s"), *GetName(),
            int32(Contacts > 0), Contacts, ClearApproaches, StrideLength, *WalkAndRest->GetName());
    }
#endif
}

void AStreetPedestrian::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    if (EndPlayReason == EEndPlayReason::RemovedFromWorld && Body)
    {
        if (UStreetMeshCache* Cache = GetWorld()->GetSubsystem<UStreetMeshCache>())
        {
            Cache->Remember(Body->GetSkeletalMeshAsset());
        }
    }
    Super::EndPlay(EndPlayReason);
}

float AStreetPedestrian::TakeDamage(float Amount,const FDamageEvent& Event,AController* Shooter,AActor* Source)
{
    if(Health<=0 || Amount<=0)return 0;
    const float Loss=Super::TakeDamage(Amount,Event,Shooter,Source);
    if(Loss<=0)return 0;
    Health=FMath::Max(0.f,Health-Loss);
    Stagger=.38f;
    if(Health<=0) PersonalSpace->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    return Loss;
}

void AStreetPedestrian::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if(Health<=0)
    {
        FallTime+=DeltaSeconds;
        const float T=FMath::SmoothStep(0.f,.67f,FallTime);
        const FVector Floor=PersonalSpace->GetComponentLocation()-FVector(0,0,PersonalSpace->GetScaledCapsuleHalfHeight());
        FRotator Rotation=Body->GetComponentRotation();
        Rotation.Pitch=86*T;
        Body->SetWorldLocationAndRotation(Floor+FVector(0,0,18*T),Rotation);
        if(T>=1)
        {
            Body->SetComponentTickEnabled(false);
            if(!Sling->GetStaticMesh() || bDropped){SetActorTickEnabled(false);return;}
            SetActorTickInterval(.25f);
            APawn* P=UGameplayStatics::GetPlayerPawn(this,0);
            if(P && FVector::DistSquared(P->GetActorLocation(),Floor)<FMath::Square(165.))
            {
                if(auto* Gear=P->FindComponentByClass<UWeaponInventory>())
                {
                    bDropped=Gear->AddAmmo(2,5)>0;
                }
            }
        }
        return;
    }
    if(Stagger>0)
    {
        Stagger=FMath::Max(0.f,Stagger-DeltaSeconds);
        FRotator Rotation=Body->GetComponentRotation();
        Rotation.Pitch=-16*FMath::Sin(PI*Stagger/.38f);
        Body->SetWorldRotation(Rotation);
        return;
    }
    const bool bWasSleeping = GetActorTickInterval() >= .25f;
    if (const APlayerCameraManager* View = UGameplayStatics::GetPlayerCameraManager(this, 0))
    {
        // The entire route must be outside the draw radius before sleeping.
        // Keep time running and sample the current pose immediately on return.
        const FVector Eye = View->GetCameraLocation();
        const bool bOutside = FVector::DistSquared(Eye, GetActorLocation()) >
            FMath::Square(14800. + Chainage.Last());
        const double Range = FVector::DistSquared(Eye, Body->GetComponentLocation());
        const float Step = bOutside ? .25f : Range > FMath::Square(6000.) ? .05f : 0.f;
        if (Body->IsComponentTickEnabled() == bOutside)
        {
            Body->SetComponentTickEnabled(!bOutside);
        }
        if (GetActorTickInterval() != Step)
        {
            SetActorTickInterval(Step);
            Body->SetComponentTickInterval(Step);
        }
        if (bOutside)
        {
            Elapsed += DeltaSeconds;
            return;
        }
    }
    // Keep the query shape registered for the whole WP lifetime. Reposition it
    // without sweeping across the entire skipped portion of a sleeping lane.
    if (Pose(StartSeconds + Elapsed + DeltaSeconds, bWasSleeping ? 0.f : DeltaSeconds))
    {
        Elapsed += DeltaSeconds;
    }
}

bool AStreetPedestrian::Pose(float Time, float DeltaSeconds)
{
    if (Pavement.IsEmpty() || Chainage.Num() != Pavement.Num())
    {
        return false;
    }
    // One clip per rig, baked at 30 Hz. Closed stride 0..31, settle 31..43, idle 43..133.
    constexpr float StepEnd = 31.f / 30.f;
    constexpr float Settle = .4f;
    const float Period = Travel + Dwell;
    const float T = FMath::Fmod(Time, Period);
    const bool bReturn = FMath::Fmod(Time, 2 * Period) >= Period;
    FVector Foot = Pavement[0];
    float Yaw = LookYaw;
    float Weight = 1.f;
    float Clip = StepEnd + Settle + FMath::Fmod(Time, 3.f);
    if (Travel > .01f)
    {
        const float Fraction = FMath::Min(T / Travel, 1.f);
        const float Distance = Chainage.Last() * (bReturn ? 1.f-Fraction : Fraction);
        const int32 I = FMath::Clamp(Algo::LowerBound(Chainage, Distance), 1, Chainage.Num()-1);
        const FVector Delta = Pavement[I] - Pavement[I-1];
        Foot = Pavement[I-1] + Delta * ((Distance-Chainage[I-1]) / FMath::Max(.01f, Chainage[I]-Chainage[I-1]));
        Yaw = Delta.Rotation().Yaw + (bReturn ? 180.f : 0.f);
        if (T < Travel)
        {
            Weight = 0.f;
            Clip = StepEnd * FMath::Frac(Fraction * Strides);
        }
        else
        {
            const float Rest = T - Travel;
            const float Blend = FMath::Min(Rest, Dwell - Rest);
            Weight = FMath::SmoothStep(0.f, Settle, Blend);
            Clip = StepEnd + FMath::Min(Blend, Settle);
            if (Blend >= Settle)
            {
                Clip += FMath::Fmod(Rest - Settle, 3.f);
            }
            // Turn toward the frontage before coming back along the same cleared lane.
            const float Turn = FMath::SmoothStep(0.f, .75f, Rest) + FMath::SmoothStep(Dwell-.75f, Dwell, Rest);
            Yaw += (bReturn ? -LookYaw : LookYaw) * Turn;
        }
    }
    // Stop at contact instead of pushing the player or walking through them.
    // Only the capsule moves, the WP origin stays on its original cell.
    const FVector Centre = Foot + FVector(0,0,PersonalSpace->GetScaledCapsuleHalfHeight());
    if (!Centre.Equals(PersonalSpace->GetComponentLocation(), .01))
    {
        FHitResult Hit;
        PersonalSpace->SetWorldLocation(Centre, DeltaSeconds > 0.f, &Hit);
        if (Hit.bBlockingHit)
        {
            FVector Planted = PersonalSpace->GetComponentLocation();
            Planted.Z += SoleOffset + StanceLift - PersonalSpace->GetScaledCapsuleHalfHeight();
            Body->SetWorldLocation(Planted);
            Body->SetPosition(StepEnd + Settle + FMath::Fmod(GetWorld()->GetTimeSeconds(), 3.0), false);
            return false;
        }
    }
    Foot.Z += SoleOffset + StanceLift * Weight;
    Body->SetWorldLocationAndRotation(Foot, FRotator(0.f, Yaw + FacingOffset, 0.f));
    Body->SetPosition(Clip, false);
    return true;
}
