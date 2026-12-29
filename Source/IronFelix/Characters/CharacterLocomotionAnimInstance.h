#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "CharacterLocomotionAnimInstance.generated.h"

class UAnimSequence;
class UCharacterLocomotionComponent;
struct FFelixAnimProxy;

/** Input to the existing locomotion graph. Physics remains owned by CharacterMovement. */
UCLASS(Blueprintable, Transient)
class IRONFELIX_API UCharacterLocomotionAnimInstance : public UAnimInstance
{
	GENERATED_BODY()
public:
	UCharacterLocomotionAnimInstance();
	virtual void NativeInitializeAnimation() override;
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* Proxy) override;

	/** Compatibility with the iteration 3 Animation Blueprint. */
	UPROPERTY(BlueprintReadOnly, Category="Animation|Locomotion")
	int32 LocomotionState = 0;

	/** Speed axis of the authored Blend Space, including transition smoothing. */
	UPROPERTY(BlueprintReadOnly, Category="Animation|Locomotion")
	float GroundSpeed = 0.f;

	UPROPERTY(BlueprintReadOnly, Category="Animation|Locomotion")
	float SpeedCmPerSecond = 0.f;

	UPROPERTY(BlueprintReadOnly, Category="Animation|Locomotion")
	bool bIsInAir = false;

	UPROPERTY(BlueprintReadOnly, Category="Animation|Locomotion")
	bool bIsGrounded = true;

private:
	friend struct FFelixAnimProxy;

	UPROPERTY(Transient)
	TWeakObjectPtr<UCharacterLocomotionComponent> Modes;

	UPROPERTY(EditDefaultsOnly, Category="Animation|Clips")
	TObjectPtr<UAnimSequence> Landing;

	UPROPERTY(EditDefaultsOnly, Category="Animation|Clips")
	TObjectPtr<UAnimSequence> Falling;

	UPROPERTY(EditDefaultsOnly, Category="Animation|Clips")
	TObjectPtr<UAnimSequence> Vault;
};
