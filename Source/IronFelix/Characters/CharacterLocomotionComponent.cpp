#include "CharacterLocomotionComponent.h"
#include "../Combat/WeaponInventory.h"
#include "../Combat/FelixWounds.h"
#include "FelixTraversal.h"

#include "Components/CapsuleComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputAction.h"
#include "InputMappingContext.h"

UCharacterLocomotionComponent::UCharacterLocomotionComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

void UCharacterLocomotionComponent::BeginPlay()
{
	Super::BeginPlay();
	if (ACharacter* Character = Cast<ACharacter>(GetOwner()))
	{
		Character->ReceiveControllerChangedDelegate.AddDynamic(this, &UCharacterLocomotionComponent::OnControllerChanged);
		if (UCharacterMovementComponent* Movement = Character->GetCharacterMovement())
		{
			Movement->AddTickPrerequisiteComponent(this);
			Movement->MaxAcceleration = Acceleration;
			Movement->BrakingDecelerationWalking = BrakingDeceleration;
			Movement->bOrientRotationToMovement = true;
			Movement->RotationRate = FRotator(0.0f, RotationRateYaw, 0.0f);
			Character->bUseControllerRotationYaw = false;
			ApplyMovementMode();
		}
	}
	TryBindInput();
	if (!BoundInput.IsValid() && GetWorld())
	{
		GetWorld()->GetTimerManager().SetTimer(BindInputTimer, this, &UCharacterLocomotionComponent::TryBindInput, 0.1f, true);
	}
}

void UCharacterLocomotionComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (GetWorld()) { GetWorld()->GetTimerManager().ClearTimer(BindInputTimer); }
	if (bFlight) { RestoreMovement(); }
	CleanupInput();
	if (ACharacter* Character = Cast<ACharacter>(GetOwner()))
	{
		Character->ReceiveControllerChangedDelegate.RemoveDynamic(this, &UCharacterLocomotionComponent::OnControllerChanged);
	}
	Super::EndPlay(EndPlayReason);
}

void UCharacterLocomotionComponent::OnControllerChanged(APawn* Pawn, AController* OldController, AController* NewController)
{
	if(auto* Travel=Pawn->FindComponentByClass<UFelixTraversal>()) Travel->Cancel();
	if(auto* Wounds=Pawn->FindComponentByClass<UFelixWounds>()) Wounds->Interrupt();
	if(auto* Equipment=Pawn->FindComponentByClass<UWeaponInventory>()) Equipment->Suspend();
	GetWorld()->GetTimerManager().ClearTimer(BindInputTimer);
	if (bFlight) { RestoreMovement(); }
	CleanupInput();
	StopSprint();
	if (NewController && NewController->IsLocalPlayerController())
	{
		// On possession the new input component is created after this notification.
		GetWorld()->GetTimerManager().SetTimer(BindInputTimer, this, &UCharacterLocomotionComponent::TryBindInput, 0.05f, true);
	}
}

void UCharacterLocomotionComponent::TryBindInput()
{
	ACharacter* Character = Cast<ACharacter>(GetOwner());
	APlayerController* Controller = Character ? Cast<APlayerController>(Character->GetController()) : nullptr;
	UEnhancedInputComponent* Input = Character ? Cast<UEnhancedInputComponent>(Character->InputComponent) : nullptr;
	ULocalPlayer* LocalPlayer = Controller && Controller->IsLocalController() ? Controller->GetLocalPlayer() : nullptr;
	UEnhancedInputLocalPlayerSubsystem* Subsystem = LocalPlayer ? LocalPlayer->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>() : nullptr;
	if (!Input || !Subsystem || !WalkToggleKey.IsValid() || !SprintKey.IsValid()) { return; }
	auto* Equipment=Character->FindComponentByClass<UWeaponInventory>();
	if (!Equipment)
	{
		Equipment=NewObject<UWeaponInventory>(Character);
		Equipment->RegisterComponent();
	}
	if(!Character->FindComponentByClass<UFelixWounds>())
		NewObject<UFelixWounds>(Character)->RegisterComponent();
	auto* Travel=Character->FindComponentByClass<UFelixTraversal>();
	if(!Travel)
	{
		Travel=NewObject<UFelixTraversal>(Character);
		Travel->RegisterComponent();
	}
	Travel->Connect(Input);
	Equipment->Connect(Input);

	ToggleAction = NewObject<UInputAction>(this);
	ToggleAction->ValueType = EInputActionValueType::Boolean;
	SprintAction = NewObject<UInputAction>(this);
	SprintAction->ValueType = EInputActionValueType::Boolean;
	MappingContext = NewObject<UInputMappingContext>(this);
	MappingContext->MapKey(ToggleAction, WalkToggleKey);
	// The Blueprint keeps its normal jump action. Disable movement only for a verified vault.
	VaultAction=NewObject<UInputAction>(this);
	VaultAction->bConsumeInput=false;
	MappingContext->MapKey(VaultAction,EKeys::SpaceBar);
	VaultBinding=Input->BindAction(VaultAction,ETriggerEvent::Started,Travel,&UFelixTraversal::TryVault).GetHandle();
	if (FlightKey.IsValid())
	{
		FlightAction = NewObject<UInputAction>(this);
		FlightAction->ValueType = EInputActionValueType::Boolean;
		MappingContext->MapKey(FlightAction, FlightKey);
		FlightBinding = Input->BindAction(FlightAction, ETriggerEvent::Started, this, &UCharacterLocomotionComponent::ToggleFlight).GetHandle();
	}
	MappingContext->MapKey(SprintAction, SprintKey);
	if (AlternateSprintKey.IsValid() && AlternateSprintKey != SprintKey) { MappingContext->MapKey(SprintAction, AlternateSprintKey); }
	Subsystem->AddMappingContext(MappingContext, InputMappingPriority);
	ToggleBinding = Input->BindAction(ToggleAction, ETriggerEvent::Started, this, &UCharacterLocomotionComponent::ToggleWalk).GetHandle();
	SprintStartBinding = Input->BindAction(SprintAction, ETriggerEvent::Started, this, &UCharacterLocomotionComponent::StartSprint).GetHandle();
	SprintEndBinding = Input->BindAction(SprintAction, ETriggerEvent::Completed, this, &UCharacterLocomotionComponent::StopSprint).GetHandle();
	SprintCanceledBinding = Input->BindAction(SprintAction, ETriggerEvent::Canceled, this, &UCharacterLocomotionComponent::StopSprint).GetHandle();
	BoundInput = Input;
	BoundSubsystem = Subsystem;
	if (GetWorld()) { GetWorld()->GetTimerManager().ClearTimer(BindInputTimer); }
}

void UCharacterLocomotionComponent::CleanupInput()
{
	if (UEnhancedInputComponent* Input = BoundInput.Get())
	{
		if (VaultAction) { Input->RemoveBindingByHandle(VaultBinding); }
		if (FlightAction) { Input->RemoveBindingByHandle(FlightBinding); }
		Input->RemoveBindingByHandle(ToggleBinding);
		Input->RemoveBindingByHandle(SprintStartBinding);
		Input->RemoveBindingByHandle(SprintEndBinding);
		Input->RemoveBindingByHandle(SprintCanceledBinding);
	}
	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = BoundSubsystem.Get())
	{
		if (MappingContext) { Subsystem->RemoveMappingContext(MappingContext); }
	}
	BoundInput.Reset(); BoundSubsystem.Reset();
	VaultAction = nullptr; FlightAction = nullptr; ToggleAction = nullptr; SprintAction = nullptr; MappingContext = nullptr;
}

void UCharacterLocomotionComponent::ToggleWalk() { bWalkingMode = !bWalkingMode; ApplyMovementMode(); }
void UCharacterLocomotionComponent::StartSprint() { bSprinting = true; ApplyMovementMode(); }
void UCharacterLocomotionComponent::StopSprint() { bSprinting = false; ApplyMovementMode(); }

void UCharacterLocomotionComponent::ApplyMovementMode()
{
	if (ACharacter* Character = Cast<ACharacter>(GetOwner()))
	{
		if (UCharacterMovementComponent* Movement = Character->GetCharacterMovement())
		{
			const auto* Wounds=Character->FindComponentByClass<UFelixWounds>();
			Movement->MaxWalkSpeed = (Wounds ? Wounds->Mobility() : 1.f)*FMath::Max(1.0f, bSprinting ? SprintSpeed : (bWalkingMode ? WalkSpeed : RunSpeed));
		}
	}
}

void UCharacterLocomotionComponent::ToggleFlight()
{
	ACharacter* Person = Cast<ACharacter>(GetOwner());
	if (!Person || !Person->IsLocallyControlled() || GetNetMode() != NM_Standalone) return;
	auto* Move = Person->GetCharacterMovement();
	auto* PC = Cast<APlayerController>(Person->GetController());
	if (!PC || !Move || PC->IsMoveInputIgnored()) return;

	if (!bFlight)
	{
		if ((!Move->IsMovingOnGround() && !Move->IsFalling()) || !Person->GetActorEnableCollision()) return;
		if(auto* Equipment=Person->FindComponentByClass<UWeaponInventory>()) Equipment->Suspend();
		SavedAcceleration = Move->MaxAcceleration;
		SavedFlySpeed = Move->MaxFlySpeed;
		if (auto* Arm = Person->FindComponentByClass<USpringArmComponent>())
		{
			bArmCollision = Arm->bDoCollisionTest;
			Arm->bDoCollisionTest = false;
		}
		Person->StopJumping();
		Move->StopMovementImmediately();
		Person->SetActorEnableCollision(false);
		Move->bCheatFlying = true;
		Move->SetMovementMode(MOVE_Flying);
		Move->MaxAcceleration = FlightSpeed * 32.f;
		bFlight = true;
		SetComponentTickEnabled(true);
		PC->ClientMessage(TEXT("Полёт   •   V — приземлиться   •   Shift — быстрее   •   Пробел / Ctrl — высота"));
		return;
	}

	// Never restore collision in a facade or over a missing streaming cell.
	float Radius, Half;
	Person->GetCapsuleComponent()->GetScaledCapsuleSize(Radius, Half);
	const auto Shape = FCollisionShape::MakeCapsule(Radius, Half);
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(FlightLanding), false, Person);
	const FVector Origin = Person->GetActorLocation();
	for (int32 Index = 0; Index < 17; ++Index)
	{
		const FVector Point = Origin + FVector(Index == 0 ? 0 : (Index <= 8 ? 110 : 240), 0, 0)
			.RotateAngleAxis(Index * 45.f, FVector::UpVector);
		FHitResult Hit;
		if (!GetWorld()->LineTraceSingleByChannel(Hit, Point + FVector(0,0,Half),
			Point - FVector(0,0,200000), ECC_Pawn, Query) || !Move->IsWalkable(Hit) || Hit.bStartPenetrating) continue;
		const FVector Target = Hit.ImpactPoint + FVector(0,0,Half + 4.f);
		if (GetWorld()->OverlapBlockingTestByChannel(Target, FQuat::Identity, ECC_Pawn, Shape, Query)) continue;
		if (!Person->SetActorLocation(Target, false, nullptr, ETeleportType::TeleportPhysics)) continue;
		RestoreMovement();
		PC->ClientMessage(TEXT("Полёт выключен"));
		return;
	}
	PC->ClientMessage(TEXT("Нет свободной опоры. Переместитесь над улицей и нажмите V."));
}

void UCharacterLocomotionComponent::RestoreMovement()
{
	bFlight = false;
	SetComponentTickEnabled(false);
	ACharacter* Person = CastChecked<ACharacter>(GetOwner());
	if (auto* Arm = Person->FindComponentByClass<USpringArmComponent>())
	{
		Arm->bDoCollisionTest = bArmCollision;
	}
	auto* Move = Person->GetCharacterMovement();
	Move->MaxAcceleration = SavedAcceleration;
	Move->MaxFlySpeed = SavedFlySpeed;
	if (Move->bCheatFlying)
	{
		Move->StopMovementImmediately();
		Person->SetActorEnableCollision(true);
		Move->bCheatFlying = false;
		Move->SetMovementMode(MOVE_Falling);
	}
	ApplyMovementMode();
}

void UCharacterLocomotionComponent::TickComponent(float Dt, ELevelTick TickType, FActorComponentTickFunction* TickFunction)
{
	Super::TickComponent(Dt, TickType, TickFunction);
	if (!bFlight) return;
	auto* Person = CastChecked<ACharacter>(GetOwner());
	auto* Move = Person->GetCharacterMovement();
	auto* PC = Cast<APlayerController>(Person->GetController());
	if (!PC || !Move->bCheatFlying || !Move->IsFlying())
	{
		RestoreMovement();
		return;
	}
	// Preserve the character's existing move bindings, adding camera pitch to forward only.
	const FRotator View = PC->GetControlRotation();
	const FVector Input = Person->ConsumeMovementInputVector();
	const FVector Horizontal = FRotator(0, View.Yaw, 0).Vector();
	const double Vertical = int(PC->IsInputKeyDown(EKeys::SpaceBar)) - int(PC->IsInputKeyDown(EKeys::LeftControl)
		|| PC->IsInputKeyDown(EKeys::RightControl));
	const FVector Direction = Input + (View.Vector() - Horizontal) * FVector::DotProduct(Input, Horizontal)
		+ FVector::UpVector * Vertical;
	Move->MaxFlySpeed = FlightSpeed * (bSprinting ? 2.5f : 1.f);
	if (!PC->IsMoveInputIgnored()) Person->AddMovementInput(Direction.GetClampedToMaxSize(1.));
}
