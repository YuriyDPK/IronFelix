#include "DriveableCar.h"

#include "Camera/CameraComponent.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InputComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"

ADriveableCar::ADriveableCar()
{
	AutoPossessAI = EAutoPossessAI::Disabled;
	bUseControllerRotationYaw = false;
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	Hull = CreateDefaultSubobject<UBoxComponent>(TEXT("Hull"));
	SetRootComponent(Hull);
	Hull->InitBoxExtent(FVector(193, 74, 91));
	Hull->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Hull->SetCanEverAffectNavigation(false);

	auto AddPart = [this](const TCHAR* Name)
	{
		auto* Part = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Part->SetupAttachment(Hull);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetGenerateOverlapEvents(false);
		Part->SetCanEverAffectNavigation(false);
		return Part;
	};
	Body = AddPart(TEXT("Body"));
	Steering = AddPart(TEXT("Steering"));
	for (const TCHAR* Suffix : { TEXT("FL"), TEXT("FR"), TEXT("RL"), TEXT("RR") })
	{
		Wheels.Add(AddPart(*(FString(TEXT("Wheel")) + Suffix)));
		Doors.Add(AddPart(*(FString(TEXT("Door")) + Suffix)));
	}

	Boom = CreateDefaultSubobject<USpringArmComponent>(TEXT("ChaseArm"));
	Boom->SetupAttachment(Hull);
	Boom->SetRelativeLocation(FVector(0, 0, 95));
	Boom->SetRelativeRotation(FRotator(-14, 0, 0));
	Boom->TargetArmLength = 610.f;
	Boom->bEnableCameraRotationLag = true;
	Boom->CameraRotationLagSpeed = 7.f;
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("ChaseCamera"));
	Camera->SetupAttachment(Boom, USpringArmComponent::SocketName);
	Camera->FieldOfView = 80.f;
}

bool ADriveableCar::CanInteract_Implementation(AActor* Interactor) const
{
	const auto* Character = Cast<ACharacter>(Interactor);
	return !Driver && !Controller && IsValid(Character) && Character->IsPlayerControlled()
		&& Character->GetCharacterMovement()->IsMovingOnGround();
}

FText ADriveableCar::GetInteractionPrompt_Implementation(AActor* Interactor) const
{
	return NSLOCTEXT("Vehicles", "Enter", "E — сесть в Руссо-Балт");
}

void ADriveableCar::Interact_Implementation(AActor* Interactor)
{
	if (!IInteractable::Execute_CanInteract(this, Interactor)) { return; }
	auto* Character = CastChecked<ACharacter>(Interactor);
	auto* PC = Cast<APlayerController>(Character->GetController());
	if (!PC || !HasAuthority()) { return; }
	const FRotator Heading = GetActorRotation();
	PC->Possess(this);
	if (PC->GetPawn() != this) { return; }

	Driver = Character;
	Driver->GetCharacterMovement()->StopMovementImmediately();
	Driver->GetCharacterMovement()->DisableMovement();
	Driver->SetActorEnableCollision(false);
	Driver->SetActorHiddenInGame(true);
	Driver->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
	SetActorRotation(Heading);
	bExitReady = false;
	SetActorTickEnabled(true);
}

void ADriveableCar::SetupPlayerInputComponent(UInputComponent* Input)
{
	Super::SetupPlayerInputComponent(Input);
	Input->BindKey(EKeys::E, IE_Pressed, this, &ADriveableCar::RequestExit);
}

bool ADriveableCar::FindExit(FVector& Result) const
{
	float Radius, Half;
	Driver->GetCapsuleComponent()->GetScaledCapsuleSize(Radius, Half);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(CarExit), false, this);
	Params.AddIgnoredActor(Driver);
	const FVector Centre = GetActorLocation();
	const auto Shape = FCollisionShape::MakeCapsule(Radius, Half);
	for (float Side : {1.f, -1.f})
	{
		const FVector Point = Centre + Side * GetActorRightVector() * (90.f + Radius);
		FHitResult Floor;
		if (!GetWorld()->LineTraceSingleByChannel(Floor, Point, Point - FVector(0, 0, 145), ECC_Pawn, Params)
			|| !Driver->GetCharacterMovement()->IsWalkable(Floor)) { continue; }
		Result = Floor.ImpactPoint + FVector(0, 0, Half + 2);
		if (!GetWorld()->SweepTestByChannel(Centre, Result, FQuat::Identity, ECC_Pawn, Shape, Params)
			&& !GetWorld()->OverlapBlockingTestByChannel(Result, FQuat::Identity, ECC_Pawn, Shape, Params))
		{
			return true;
		}
	}
	return false;
}

void ADriveableCar::RequestExit()
{
	auto* PC = Cast<APlayerController>(Controller);
	if (!PC || !IsValid(Driver) || !bExitReady) { return; }
	FVector Point;
	if (FMath::Abs(Speed) > 10.f || !FindExit(Point))
	{
		PC->ClientMessage(TEXT("Остановитесь и оставьте свободное место сбоку для выхода."));
		return;
	}
	ACharacter* Character = Driver;
	Character->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
	Character->SetActorLocationAndRotation(Point, GetActorRotation(), false, nullptr, ETeleportType::TeleportPhysics);
	Character->SetActorEnableCollision(true);
	Character->SetActorHiddenInGame(false);
	Character->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	Driver = nullptr;
	PC->Possess(Character);
	PC->SetControlRotation(FRotator(-8, GetActorRotation().Yaw, 0));
}

void ADriveableCar::UnPossessed()
{
	Speed = TurnInput = 0.f;
	UpdateParts(0);
	SetActorTickEnabled(false);
	Super::UnPossessed();
}

bool ADriveableCar::Step(float Distance, float Turn)
{
	// Bicycle model. Limit each substep, including rotation-only corner intrusion.
	const double Base = FMath::Max(1., Wheels[0]->GetRelativeLocation().X - Wheels[2]->GetRelativeLocation().X);
	const double Yaw = FMath::RadiansToDegrees(Distance * FMath::Tan(FMath::DegreesToRadians(Turn)) / Base);
	const FRotator Rotation(0, GetActorRotation().Yaw + Yaw, 0);
	FVector Next = GetActorLocation() + Rotation.Vector() * Distance;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(CarRoad), false, this);
	Params.AddIgnoredActor(Driver);
	double Height = 0;
	for (const auto& Wheel : Wheels)
	{
		const FVector Hub = Next + Rotation.RotateVector(Wheel->GetRelativeLocation());
		FHitResult Ground;
		if (!GetWorld()->LineTraceSingleByChannel(Ground, Hub, Hub - FVector(0, 0, 65), ECC_Vehicle, Params)
			|| Ground.ImpactNormal.Z < 0.85 || FMath::Abs(Ground.ImpactPoint.Z - (Next.Z - 100)) > 19)
		{
			return false;
		}
		Height += Ground.ImpactPoint.Z;
	}
	Next.Z = Height * 0.25 + 100;
	const auto Box = FCollisionShape::MakeBox(Hull->GetScaledBoxExtent());
	if (GetWorld()->OverlapBlockingTestByChannel(Next, Rotation.Quaternion(), ECC_Vehicle, Box, Params)
		|| GetWorld()->SweepTestByChannel(GetActorLocation(), Next, Rotation.Quaternion(), ECC_Vehicle, Box, Params))
	{
		return false;
	}
	SetActorLocationAndRotation(Next, Rotation);
	return true;
}

void ADriveableCar::UpdateParts(float Distance)
{
	WheelRoll = FMath::UnwindDegrees(WheelRoll - FMath::RadiansToDegrees(Distance / 38.f));
	const float Angle = TurnInput * SteeringAngle;
	for (int32 Index = 0; Index < Wheels.Num(); ++Index)
	{
		Wheels[Index]->SetRelativeRotation(FRotator(WheelRoll, Index < 2 ? Angle : 0.f, 0.f));
	}
	Steering->SetRelativeRotation(FQuat(FVector(-1, 0, 1).GetSafeNormal(), FMath::DegreesToRadians(Angle * 4)));
}

void ADriveableCar::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	auto* PC = Cast<APlayerController>(Controller);
	if (!PC || !IsValid(Driver)) { return; }
	bExitReady |= !PC->IsInputKeyDown(EKeys::E);
	const float Throttle = float(PC->IsInputKeyDown(EKeys::W)) - float(PC->IsInputKeyDown(EKeys::S));
	const float Input = float(PC->IsInputKeyDown(EKeys::D)) - float(PC->IsInputKeyDown(EKeys::A));
	const bool bBrake = PC->IsInputKeyDown(EKeys::SpaceBar) || Throttle * Speed < 0;
	const float Target = bBrake ? 0.f : Throttle * (Throttle < 0 ? ReverseSpeed : MaxSpeed);
	const float Dt = FMath::Min(DeltaSeconds, 0.15f);
	Speed = FMath::FInterpConstantTo(Speed, Target, Dt, bBrake ? Brake : (Throttle == 0 ? 175.f : Acceleration));
	TurnInput = FMath::FInterpConstantTo(TurnInput, Input, Dt, 3.5f);
	const int32 Steps = FMath::CeilToInt(FMath::Abs(Speed) * Dt / 15.f);
	float Travel = 0;
	for (int32 I = 0; I < Steps; ++I)
	{
		const float Distance = Speed * Dt / Steps;
		if (!Step(Distance, TurnInput * SteeringAngle)) { Speed = 0; break; }
		Travel += Distance;
	}
	UpdateParts(Travel);
}
