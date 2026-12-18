#include "InteractionTrace.h"

#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Interactable.h"

AActor* IronFelix::Interaction::FindTarget(UWorld* World, AActor* Interactor, const FVector& ViewLocation,
	const FVector& ViewDirection, float MaxDistance, ECollisionChannel TraceChannel)
{
	if (!IsValid(World) || !IsValid(Interactor) || ViewDirection.IsNearlyZero())
	{
		return nullptr;
	}
	MaxDistance = FMath::Max(MaxDistance, 1.0f);
	const FVector Direction = ViewDirection.GetSafeNormal();
	const float TraceLength = FVector::Distance(ViewLocation, Interactor->GetActorLocation()) + MaxDistance;
	FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(InteractionTrace), false, Interactor);
	FHitResult Hit;
	if (!World->LineTraceSingleByChannel(Hit, ViewLocation, ViewLocation + Direction * TraceLength, TraceChannel, QueryParams)
		|| FVector::DistSquared(Interactor->GetActorLocation(), Hit.ImpactPoint) > FMath::Square(MaxDistance))
	{
		return nullptr;
	}
	AActor* Candidate = Hit.GetActor();
	return IsValid(Candidate) && Candidate->GetClass()->ImplementsInterface(UInteractable::StaticClass())
		&& IInteractable::Execute_CanInteract(Candidate, Interactor) && IsValid(Candidate) ? Candidate : nullptr;
}
