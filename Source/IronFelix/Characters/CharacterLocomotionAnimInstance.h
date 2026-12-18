#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "CharacterLocomotionAnimInstance.generated.h"

/** Movement data for the character Animation Blueprint. */
UCLASS(Blueprintable, Transient)
class IRONFELIX_API UCharacterLocomotionAnimInstance : public UAnimInstance
{
	GENERATED_BODY()
public:
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

	/** Compatibility with the iteration 3 Animation Blueprint. */
	UPROPERTY(BlueprintReadOnly, Category="Animation|Locomotion")
	int32 LocomotionState = 0;

	UPROPERTY(BlueprintReadOnly, Category="Animation|Locomotion")
	float GroundSpeed = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category="Animation|Locomotion")
	bool bIsInAir = false;

	UPROPERTY(BlueprintReadOnly, Category="Animation|Locomotion")
	bool bIsGrounded = true;
};
