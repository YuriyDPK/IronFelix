#include "InteractionTestActor.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "UObject/ConstructorHelpers.h"

AInteractionTestActor::AInteractionTestActor()
{
	PrimaryActorTick.bCanEverTick = false;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	SetRootComponent(Mesh);
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetCollisionProfileName(TEXT("BlockAll"));
	Mesh->SetRelativeScale3D(FVector(1.0, 0.5, 0.8));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (CubeMesh.Succeeded())
	{
		Mesh->SetStaticMesh(CubeMesh.Object);
	}
	InteractionPrompt = NSLOCTEXT("Interaction", "TestActorPrompt", "Press E to rotate the object");
}

bool AInteractionTestActor::CanInteract_Implementation(AActor* Interactor) const
{
	return bInteractionEnabled && IsValid(Interactor);
}

FText AInteractionTestActor::GetInteractionPrompt_Implementation(AActor* Interactor) const
{
	return InteractionPrompt;
}

void AInteractionTestActor::Interact_Implementation(AActor* Interactor)
{
	if (IInteractable::Execute_CanInteract(this, Interactor))
	{
		AddActorLocalRotation(FRotator(0.0, 90.0, 0.0));
	}
}
