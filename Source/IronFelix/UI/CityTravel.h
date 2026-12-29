#pragma once

#include "CoreMinimal.h"
#include "WorldPartition/WorldPartitionStreamingSource.h"

struct FCityMap;
class ADriveableCar;

// One request lives only while the plan is open. No synchronous streaming or permanent tick.
class FCityTravel final : public IWorldPartitionStreamingSourceProvider
{
public:
	FCityTravel(APawn& Traveller, const FCityMap& Map, FVector2D Target);
	virtual ~FCityTravel();
	static constexpr double SearchRadius(bool bDriving) { return bDriving ? 250. : 150.; }
	virtual bool GetStreamingSource(FWorldPartitionStreamingSource& Source) const override;
	virtual const UObject* GetStreamingSourceOwner() const override;
	enum class EResult { Waiting, Moved, Failed };
	EResult Poll(FString& Message);
	bool UpdateStreaming() const;

private:
	struct FSite { FVector2D Point; FRotator Rotation; double Distance; };
	TWeakObjectPtr<APawn> Pawn;
	TWeakObjectPtr<class UWorldPartitionSubsystem> Partition;
	const FCityMap& Plan;
	FVector2D Focus;
	TArray<FSite> Sites;
	int32 Next=0, ReadyFrames=0;
	double Started=0;
	double VisibleAt=0;
	bool Ground(const FVector& XY, FHitResult& Hit) const;
	bool TrySite(const FSite& Candidate);
	bool PlaceCar(ADriveableCar& Car, FVector Floor, FRotator Facing) const;
};
