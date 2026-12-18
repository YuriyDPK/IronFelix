#include "CharacterLocomotionAnimInstance.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PawnMovementComponent.h"

void UCharacterLocomotionAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
	const APawn* Pawn = TryGetPawnOwner();
	const UPawnMovementComponent* Movement = IsValid(Pawn) ? Pawn->GetMovementComponent() : nullptr;
	GroundSpeed = IsValid(Pawn) ? Pawn->GetVelocity().Size2D() : 0.0f;
	bIsInAir = Movement && Movement->IsFalling();
	bIsGrounded = !bIsInAir;
	LocomotionState = bIsInAir ? 3 : (GroundSpeed < 3.0f ? 0 : (GroundSpeed < 300.0f ? 1 : 2));
}
