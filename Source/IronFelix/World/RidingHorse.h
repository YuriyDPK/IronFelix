#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RidingHorse.generated.h"

class UBoxComponent;
class UPoseableMeshComponent;
class USoundWave;

/** A loose horse is a separate actor, never the draft animal in a traffic actor. */
UCLASS()
class IRONFELIX_API ARidingHorse final : public AActor
{
	GENERATED_BODY()
public:
	ARidingHorse();
	void BeginPlay() override;
	static bool FindStand(UWorld& World, FVector Near, float Yaw, const AActor* Ignore, FVector& Center);
	bool Ready() const { return Rest.Num()>0; }
	void Ride(float Delta,float Throttle,float Turn,bool bGallop);
	void Halt();
	float Pace() const { return Speed; }
	FVector Seat() const;

private:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UBoxComponent> Hull;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPoseableMeshComponent> Mesh;
	UPROPERTY() TObjectPtr<USoundWave> Beat;
	struct FLeg { int32 Thigh, Shin, Foot; }; FLeg Legs[4];
	int32 Body=0, Neck=0, Tail=0;
	TArray<FTransform> Rest;
	TArray<FTransform> Pose;
	TArray<int32> Parents;
	float Phase=0, Speed=0, Bob=0, Bank=0;
	void Animate(float Travel);
};
