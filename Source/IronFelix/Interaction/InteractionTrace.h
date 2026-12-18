#pragma once

#include "CoreMinimal.h"
#include "Engine/EngineTypes.h"

class AActor;
class UWorld;

namespace IronFelix::Interaction
{
	/** Trace from the camera, limiting the hit point's distance from the interactor. */
	AActor* FindTarget(UWorld* World, AActor* Interactor, const FVector& ViewLocation,
		const FVector& ViewDirection, float MaxDistance, ECollisionChannel TraceChannel);
}
