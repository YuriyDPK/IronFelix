#include "StreetMeshCache.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Engine/Level.h"
#include "Engine/StaticMesh.h"
#include "Components/StaticMeshComponent.h"
#include "TimerManager.h"

bool UStreetMeshCache::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
    return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UStreetMeshCache::Remember(USkeletalMesh* Mesh)
{
    if (!IsValid(Mesh) || GetWorld()->bIsTearingDown)
    {
        return;
    }

    constexpr int32 MaxResidents = 24;
    constexpr double HoldSeconds = 90.;
    ExpiryTimes.Add(Mesh, GetWorld()->GetTimeSeconds() + HoldSeconds);
    if (ExpiryTimes.Num() > MaxResidents)
    {
        USkeletalMesh* Oldest = Mesh;
        double FirstExpiry = ExpiryTimes.FindChecked(Mesh);
        for (const auto& Entry : ExpiryTimes)
        {
            if (Entry.Value < FirstExpiry)
            {
                FirstExpiry = Entry.Value;
                Oldest = Entry.Key.Get();
            }
        }
        ExpiryTimes.Remove(Oldest);
    }
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(), TEXT("StreetAudit")))
    {
        UE_LOG(LogTemp, Display, TEXT("StreetMeshCache hold=%d mesh=%s"), ExpiryTimes.Num(), *GetNameSafe(Mesh));
    }
#endif
    ScheduleExpiry();
}

void UStreetMeshCache::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
#if WITH_EDITOR
    // Uncooked -game recompiles collision meshes on re-entry. Never retain WP actors or level packages.
    if (World.WorldType == EWorldType::Game && World.GetMapName().EndsWith(TEXT("Petrograd_Blockout")))
    {
        CellRemoval = FWorldDelegates::PreLevelRemovedFromWorld.AddUObject(this, &UStreetMeshCache::OnLeavingCell);
    }
#endif
}

void UStreetMeshCache::OnLeavingCell(ULevel* Level, UWorld* World)
{
#if WITH_EDITOR
    if (!Level || World != GetWorld() || World->bIsTearingDown || !World->HasBegunPlay()) return;
    constexpr int64 Budget = 80LL * 1024 * 1024;
    constexpr int32 MaxFacades = 160;
    const int32 InitialCount = Facades.Num();
    // Only the repeatedly compiled approach to Nevsky. The origin is at the head of the avenue.
    for (AActor* Actor : Level->Actors)
    {
        if (Facades.Num() >= MaxFacades) break;
        if (!IsValid(Actor) || Actor->GetActorLocation().SizeSquared2D() > FMath::Square(45000.)) continue;
        TInlineComponentArray<UStaticMeshComponent*> Components(Actor);
        for (const UStaticMeshComponent* Component : Components)
        {
            if (Facades.Num() >= MaxFacades) break;
            if (!Component || !Component->IsCollisionEnabled()) continue;
            UStaticMesh* Mesh = Component->GetStaticMesh();
            if (!IsValid(Mesh) || Facades.Contains(Mesh) || !Mesh->IsAsset() || Mesh->IsCompiling()) continue;
            const FString Path = Mesh->GetOutermost()->GetName();
            if (!Path.StartsWith(TEXT("/Game/Environment/"))) continue;
            const int64 Bytes = Mesh->GetResourceSizeBytes(EResourceSizeMode::Exclusive);
            if (Bytes <= 0 || Bytes > Budget / 8 || FacadeBytes + Bytes > Budget) continue;
            FacadeBytes += Bytes;
            Facades.Add(Mesh, Bytes);
        }
    }
    if (Facades.Num() != InitialCount)
    {
        if (!InitialCount)
        {
            // Fixed deadline even when a player repeatedly crosses a cell boundary.
            ReleaseFacadesAt = World->GetTimeSeconds() + 90.;
            ScheduleExpiry();
        }
        UE_LOG(LogTemp, Log, TEXT("CITY_FACADES kept=%d bytes=%lld"), Facades.Num(), FacadeBytes);
    }
#endif
}

void UStreetMeshCache::ScheduleExpiry()
{
    FTimerManager& Timers = GetWorld()->GetTimerManager();
    if (!Timers.IsTimerActive(ExpiryTimer))
    {
        Timers.SetTimer(ExpiryTimer, this, &UStreetMeshCache::Expire, 5.f, true);
    }
}

void UStreetMeshCache::Expire()
{
    const double Now = GetWorld()->GetTimeSeconds();
    for (auto It = ExpiryTimes.CreateIterator(); It; ++It)
    {
        if (It.Value() <= Now)
        {
            It.RemoveCurrent();
        }
    }
    if (Now >= ReleaseFacadesAt && !Facades.IsEmpty())
    {
        Facades.Reset();
        FacadeBytes = 0;
    }
    if (ExpiryTimes.IsEmpty() && Facades.IsEmpty())
    {
        GetWorld()->GetTimerManager().ClearTimer(ExpiryTimer);
    }
}

void UStreetMeshCache::Deinitialize()
{
    GetWorld()->GetTimerManager().ClearTimer(ExpiryTimer);
    FWorldDelegates::PreLevelRemovedFromWorld.Remove(CellRemoval);
    Facades.Empty();
    ExpiryTimes.Empty();
    Super::Deinitialize();
}
