#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interactable.h"
#include "InteractionTestActor.generated.h"

class UStaticMeshComponent;

/** A simple visible target for validating the interaction flow in the editor. */
UCLASS(Blueprintable)
class IRONFELIX_API AInteractionTestActor : public AActor, public IInteractable
{
	GENERATED_BODY()

public:
	AInteractionTestActor();

	virtual FText GetInteractionName_Implementation() const override { return FText::FromString(TEXT("Поворотный блок")); }
	virtual bool CanInteract_Implementation(AActor* Interactor) const override;
	virtual FText GetInteractionPrompt_Implementation(AActor* Interactor) const override;
	virtual void Interact_Implementation(AActor* Interactor) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Interaction")
	bool bInteractionEnabled = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Interaction")
	FText InteractionPrompt;

private:
	UPROPERTY(VisibleAnywhere, Category = "Interaction")
	TObjectPtr<UStaticMeshComponent> Mesh;
};
