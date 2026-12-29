#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "StreetMeshCache.generated.h"

class USkeletalMesh;
class UStaticMesh;
class ULevel;

/** Reuse recently streamed street meshes on a short return trip. Never retain WP actors or components. */
UCLASS()
class UStreetMeshCache final : public UWorldSubsystem
{
    GENERATED_BODY()

public:
    virtual void OnWorldBeginPlay(UWorld& World) override;
    void Remember(USkeletalMesh* Mesh);
    virtual void Deinitialize() override;

protected:
    virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
    void Expire();
    void ScheduleExpiry();
    void OnLeavingCell(ULevel* Level, UWorld* World);
    UPROPERTY(Transient)
    TMap<TObjectPtr<UStaticMesh>, int64> Facades;
    int64 FacadeBytes = 0;
    double ReleaseFacadesAt = 0.;
    FDelegateHandle CellRemoval;


    UPROPERTY(Transient)
    TMap<TObjectPtr<USkeletalMesh>, double> ExpiryTimes;
    FTimerHandle ExpiryTimer;
};
