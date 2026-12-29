#include "CharacterLocomotionAnimInstance.h"
#include "CharacterLocomotionComponent.h"
#include "FelixAnimProxy.h"
#include "Animation/AnimSequence.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "UObject/ConstructorHelpers.h"

UCharacterLocomotionAnimInstance::UCharacterLocomotionAnimInstance()
{
	ConstructorHelpers::FObjectFinder<UAnimSequence> Land(TEXT("/Game/Characters/Dzerzhinsky/Animation/Street/A_Street_Land"));
	ConstructorHelpers::FObjectFinder<UAnimSequence> Fall(TEXT("/Game/Characters/Dzerzhinsky/Animation/Street/A_Street_Fall"));
	Landing = Land.Object;
	Falling = Fall.Object;
	static ConstructorHelpers::FObjectFinder<UAnimSequence> Obstacle(TEXT("/Game/Characters/Dzerzhinsky/Animations/Meshy_AI_The_Iron_Commissar_20261218_animated_mixamo_All_animationJump_Over_Obstacle_2"));
	Vault = Obstacle.Object;
}

FAnimInstanceProxy* UCharacterLocomotionAnimInstance::CreateAnimInstanceProxy()
{
	return new FFelixAnimProxy(this);
}

void UCharacterLocomotionAnimInstance::DestroyAnimInstanceProxy(FAnimInstanceProxy* Proxy)
{
	delete static_cast<FFelixAnimProxy*>(Proxy);
}

void UCharacterLocomotionAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();
	Modes.Reset();
	GetProxyOnGameThread<FFelixAnimProxy>().Bind(*this);
}

void UCharacterLocomotionAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
	APawn* Pawn = TryGetPawnOwner();
	const UPawnMovementComponent* Movement = IsValid(Pawn) ? Pawn->GetMovementComponent() : nullptr;
	SpeedCmPerSecond = Movement && !Movement->IsFlying() ? Pawn->GetVelocity().Size2D() : 0.f;
	bIsInAir = Movement && Movement->IsFalling();
	bIsGrounded = !bIsInAir;
	GroundSpeed = SpeedCmPerSecond;
	LocomotionState = bIsInAir ? 3 : (GroundSpeed < 3.f ? 0 : (GroundSpeed < 300.f ? 1 : 2));
	if (ACharacter* Character = Cast<ACharacter>(Pawn))
	{
		// Blueprint components may not exist when the skeletal mesh first initializes.
		if (!Modes.IsValid())
		{
			Modes = Character->FindComponentByClass<UCharacterLocomotionComponent>();
		}
		GetProxyOnGameThread<FFelixAnimProxy>().Gather(*this, *Character, DeltaSeconds);
	}
}
