#include "DriveableCar.h"
#include "../UI/CityInterface.h"

#include "Camera/CameraComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "VehicleDoorComponent.h"
#include "VehicleSetup.h"
#include "VehicleSuspension.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InputComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "WorldPartition/WorldPartitionSubsystem.h"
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

	Suspension = CreateDefaultSubobject<UVehicleSuspension>(TEXT("Suspension"));
	DriverDoor = CreateDefaultSubobject<UVehicleDoorComponent>(TEXT("DriverDoor"));
	Occupant = CreateDefaultSubobject<UPoseableMeshComponent>(TEXT("Occupant"));
	Occupant->SetupAttachment(Hull);
	Occupant->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Occupant->SetCanEverAffectNavigation(false);
	Occupant->SetVisibility(false);
	Boom = CreateDefaultSubobject<USpringArmComponent>(TEXT("ChaseArm"));
	Boom->SetupAttachment(Hull);
	Boom->SetRelativeLocation(FVector(0, 0, 95));
	Boom->SetRelativeRotation(FRotator(-14, 0, 0));
	Boom->TargetArmLength = 610.f;
	Boom->bEnableCameraLag = true;
	Boom->CameraLagSpeed = 11.f;
	Boom->CameraLagMaxDistance = 70.f;
	Boom->bDoCollisionTest = true;
	Boom->ProbeSize = 14.f;
	Boom->bEnableCameraRotationLag = true;
	Boom->CameraRotationLagSpeed = 18.f;
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("ChaseCamera"));
	Camera->SetupAttachment(Boom, USpringArmComponent::SocketName);
	Camera->FieldOfView = 80.f;
}

void ADriveableCar::BeginPlay()
{
	Super::BeginPlay();
	if (!VehicleSetup) { VehicleSetup = NewObject<UVehicleSetup>(this); }
	check(Doors.IsValidIndex(VehicleSetup->DoorIndex));
	DriverDoor->Bind(Doors[VehicleSetup->DoorIndex], VehicleSetup->OpenAngle);
	Suspension->Initialize(Hull,Wheels,VehicleSetup);
	if (auto* WP=GetWorld()->GetSubsystem<UWorldPartitionSubsystem>())
		WP->RegisterStreamingSourceProvider(this);
}

void ADriveableCar::EndPlay(const EEndPlayReason::Type Reason)
{
	if (auto* WP=GetWorld()->GetSubsystem<UWorldPartitionSubsystem>())
		WP->UnregisterStreamingSourceProvider(this);
	Super::EndPlay(Reason);
}

bool ADriveableCar::GetStreamingSource(FWorldPartitionStreamingSource& Source) const
{
	if (State!=ECarPhase::Driving || !IsLocallyControlled() || !VehicleSetup) return false;
	FVector Travel=Hull->GetPhysicsLinearVelocity();
	Travel.Z=0;
	if (Travel.SizeSquared()<FMath::Square(200.)) return false;

	// Supplement the player's 360 degree source. Follow actual travel, including reverse.
	const FVector Lead=Travel.GetClampedToMaxSize(VehicleSetup->TopSpeedKmh/.036f)*3.;
	Source=FWorldPartitionStreamingSource(GetFName(),GetActorLocation()+Lead,Travel.Rotation(),
		EStreamingSourceTargetState::Activated,false,EStreamingSourcePriority::High,false);
	Source.TargetGrids.Add(TEXT("MainPartition"));
	Source.bUseVelocityContributionToCellsSorting=true;
	auto& Cone=Source.Shapes.AddDefaulted_GetRef();
	Cone.bIsSector=true;
	Cone.SectorAngle=65.f;
	return true;
}

bool ADriveableCar::CanInteract_Implementation(AActor* Interactor) const
{
	const auto* Character = Cast<ACharacter>(Interactor);
	return State==ECarPhase::Parked && !Controller && IsValid(Character) && Character->IsPlayerControlled()
		&& Character->GetCharacterMovement()->IsMovingOnGround();
}

FText ADriveableCar::GetInteractionPrompt_Implementation(AActor* Interactor) const
{
	return NSLOCTEXT("Vehicles","EnterVehicle","E — сесть за руль");
}

bool ADriveableCar::FindExit(ACharacter* Character, FVector& Result) const
{
	if (!DriverDoor->IsClear(Character)) { return false; }
	float Radius, Half;
	Character->GetCapsuleComponent()->GetScaledCapsuleSize(Radius,Half);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(CarExit),false,this);
	Params.AddIgnoredActor(Character);
	const FVector Point = DriverDoor->StandingPoint();
	FHitResult Floor;
	if (!GetWorld()->LineTraceSingleByChannel(Floor,Point,Point-FVector(0,0,150),ECC_Pawn,Params)
		|| !Character->GetCharacterMovement()->IsWalkable(Floor)) { return false; }
	Result = Floor.ImpactPoint+FVector(0,0,Half+2);
	const auto Shape = FCollisionShape::MakeCapsule(Radius,Half-2);
	const FVector Start(GetActorLocation().X,GetActorLocation().Y,Result.Z);
	return !GetWorld()->SweepTestByChannel(Start,Result,FQuat::Identity,ECC_Pawn,Shape,Params)
		&& !GetWorld()->OverlapBlockingTestByChannel(Result,FQuat::Identity,ECC_Pawn,Shape,Params);
}

bool ADriveableCar::MakeRoute(ACharacter* Character)
{
	FVector End;
	if (!FindExit(Character,End)) { return false; }
	const FVector Start = Character->GetActorLocation();
	const FTransform Frame = GetActorTransform();
	const FVector Here = Frame.InverseTransformPosition(Start);
	const float Side = DriverDoor->Side();
	float Radius, Half;
	Character->GetCapsuleComponent()->GetScaledCapsuleSize(Radius,Half);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(CarApproach),false,Character);
	const auto Shape = FCollisionShape::MakeCapsule(Radius-1,Half-10);
	auto Clear = [&](const FVector& A,const FVector& B)
	{
		return !GetWorld()->SweepTestByChannel(A,B,FQuat::Identity,ECC_Pawn,Shape,Params);
	};
	Waypoints.Reset();
	if (!Clear(Start,End))
	{
		const FVector Size = Hull->GetScaledBoxExtent();
		const double Preferred = Here.X>0 ? 1 : -1;
		for (double Direction : {Preferred,-Preferred})
		{
			const double X = Direction*(Size.X+Radius+26);
			const double Y = Side*(Size.Y+Radius+24);
			FVector A = Frame.TransformPosition(FVector(X,-Y,0));
			FVector B = Frame.TransformPosition(FVector(X,Y,0));
			A.Z = B.Z = End.Z;
			if (!Clear(B,End)) { continue; }
			if (Clear(Start,B)) { Waypoints.Add(B); break; }
			if (Clear(Start,A) && Clear(A,B)) { Waypoints.Add(A); Waypoints.Add(B); break; }
		}
		if (Waypoints.IsEmpty()) { return false; }
	}
	Waypoints.Add(End);
	return true;
}

void ADriveableCar::Advance(ECarPhase Next)
{
	Elapsed = 0;
	State = Next;
	SetActorTickEnabled(State!=ECarPhase::Parked);
}

void ADriveableCar::Interact_Implementation(AActor* Interactor)
{
	if (!HasAuthority() || !IInteractable::Execute_CanInteract(this,Interactor)) { return; }
	auto* Character = CastChecked<ACharacter>(Interactor);
	auto* PC = Cast<APlayerController>(Character->GetController());
	if (!PC) { return; }
	if (!MakeRoute(Character))
	{
		PC->ClientMessage(TEXT("Нет прохода к водительской двери."));
		return;
	}
	Driver = Character;
	Driver->GetCharacterMovement()->StopMovementImmediately();
	Driver->DisableInput(PC);
	PC->SetIgnoreMoveInput(true);
	Advance(ECarPhase::Approach);
}

void ADriveableCar::CancelEntry()
{
	if (auto* PC = Cast<APlayerController>(Driver->GetController()))
	{
		PC->SetIgnoreMoveInput(false);
		Driver->EnableInput(PC);
	}
	DriverDoor->SetFraction(0);
	Occupant->SetVisibility(false);
	Driver->GetMesh()->SetVisibility(true);
	Driver->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	Driver = nullptr;
	Advance(ECarPhase::Parked);
}

void ADriveableCar::Approach(float Dt)
{
	if (Elapsed > 9.f || !Driver->GetCharacterMovement()->IsMovingOnGround()) { CancelEntry(); return; }
	const FVector Delta = Waypoints[0]-Driver->GetActorLocation();
	if (Delta.Size2D()>10)
	{
		Driver->AddMovementInput(Delta.GetSafeNormal2D(),FMath::Clamp(float(Delta.Size2D()/80),.18f,.55f),true);
		return;
	}
	Driver->GetCharacterMovement()->StopMovementImmediately();
	if (Waypoints.Num()>1) { Waypoints.RemoveAt(0); return; }
	const FRotator Facing(0,GetActorRotation().Yaw-65*DriverDoor->Side(),0);
	Driver->SetActorRotation(FMath::RInterpConstantTo(Driver->GetActorRotation(),Facing,Dt,360));
	if (!Driver->GetActorRotation().Equals(Facing,3.f)) { return; }
	FVector Point;
	if (!FindExit(Driver,Point)) { CancelEntry(); return; }
	Outside = GetActorTransform().InverseTransformPosition(Driver->GetActorLocation());
	Driver->GetCharacterMovement()->DisableMovement();
	Advance(ECarPhase::OpenIn);
}

void ADriveableCar::SetupPlayerInputComponent(UInputComponent* Input)
{
	Super::SetupPlayerInputComponent(Input);
	Input->BindKey(EKeys::E,IE_Pressed,this,&ADriveableCar::RequestExit);
}

void ADriveableCar::RequestExit()
{
	auto* PC = Cast<APlayerController>(Controller);
	if (!PC || !IsValid(Driver) || State!=ECarPhase::Driving || !bExitReady) { return; }
	FVector Point;
	if (Suspension->Speed()>15 || Suspension->Contacts<3 || !FindExit(Driver,Point))
	{
		PC->ClientMessage(TEXT("Остановитесь и освободите место у двери."));
		return;
	}
	Suspension->SetDriving(false);
	Steering->SetRelativeRotation(FRotator::ZeroRotator);
	Outside = GetActorTransform().InverseTransformPosition(Point);
	Advance(ECarPhase::OpenOut);
}

void ADriveableCar::Transfer(float Alpha, float Reach)
{
	Pose.Evaluate(*Occupant,*VehicleSetup,Steering->GetRelativeTransform(),Outside,Alpha,
		DriverDoor->GripPoint(Alpha>.5f),Reach);
}

bool ADriveableCar::SwingDoor(bool bOpening, bool bSeated)
{
	const float Hand=FMath::Max(.08f,VehicleSetup->HandleSeconds);
	const float Travel=FMath::Max(.1f,VehicleSetup->DoorSeconds);
	const float Duration=Hand*2+Travel;
	const float Fraction=FMath::Clamp((Elapsed-Hand)/Travel,0.f,1.f);
	DriverDoor->SetFraction(bOpening ? Fraction : 1-Fraction);
	const float Reach=FMath::SmoothStep(0.f,Hand,FMath::Min(Elapsed,Duration-Elapsed));
	Transfer(bSeated ? 1.f : 0.f,Reach);
	return Elapsed>=Duration;
}

void ADriveableCar::FinishExit()
{
	auto* PC = CastChecked<APlayerController>(Controller);
	FVector Point;
	if (!FindExit(Driver,Point))
	{
		// The landing was blocked while closing. Reopen before returning to the seat.
		Advance(ECarPhase::Reopen);
		return;
	}
	ACharacter* Character = Driver;
	Character->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
	Character->SetActorLocationAndRotation(Point,FRotator(0,GetActorRotation().Yaw-65*DriverDoor->Side(),0));
	Character->SetActorEnableCollision(true);
	Character->SetActorHiddenInGame(false);
	Occupant->SetVisibility(false);
	Character->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	Driver = nullptr;
	PC->Possess(Character);
	PC->SetControlRotation(FRotator(Orbit.Pitch, GetActorRotation().Yaw + Orbit.Yaw, 0));
	Advance(ECarPhase::Parked);
}

void ADriveableCar::PlayTransition(float Dt)
{
	const float Move = FMath::Min(1.f,Elapsed/VehicleSetup->TransferSeconds);
	switch (State)
	{
	case ECarPhase::Approach:
		Approach(Dt);
		break;
	case ECarPhase::OpenIn:
		if (!Occupant->IsVisible())
		{
			// Let the walking blend settle while the character still owns the camera.
			if (Elapsed<.16f) break;
			if (!DriverDoor->IsClear(Driver) || !Pose.Capture(*Driver->GetMesh(),*Occupant))
			{
				CancelEntry(); return;
			}
			Elapsed=0;
			Driver->GetMesh()->SetVisibility(false);
			Occupant->SetVisibility(true);
		}
		if (SwingDoor(true,false))
		{
			auto* PC = Cast<APlayerController>(Driver->GetController());
			if (!PC || !DriverDoor->IsClear(Driver))
			{
				CancelEntry(); return;
			}
			PC->SetIgnoreMoveInput(false);
			Driver->EnableInput(PC);
			Driver->SetActorEnableCollision(false);
			Driver->SetActorHiddenInGame(true);
			Driver->GetMesh()->SetVisibility(true);
			Driver->AttachToActor(this,FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			const FRotator View = PC->GetControlRotation();
			PC->Possess(this);
			Orbit = FVehicleOrbit();
			Orbit.Yaw = FRotator::NormalizeAxis(View.Yaw - GetActorRotation().Yaw);
			Orbit.Pitch = FMath::Clamp(FRotator::NormalizeAxis(View.Pitch), VehicleSetup->PitchMin, VehicleSetup->PitchMax);
			Boom->SetWorldRotation(FRotator(Orbit.Pitch, View.Yaw, 0));
			bExitReady = false;
			Advance(ECarPhase::Sit);
		}
		break;
	case ECarPhase::Sit:
		Transfer(Move);
		if (Move>=1) { Advance(ECarPhase::CloseIn); }
		break;
	case ECarPhase::CloseIn:
		if (SwingDoor(false,true)) { Suspension->SetDriving(true); Advance(ECarPhase::Driving); }
		break;
	case ECarPhase::OpenOut:
		if (SwingDoor(true,true))
		{
			FVector Landing;
			Advance(FindExit(Driver,Landing) ? ECarPhase::Stand : ECarPhase::CloseIn);
		}
		break;
	case ECarPhase::Stand:
		Transfer(1-Move);
		if (Move>=1) { Advance(ECarPhase::CloseOut); }
		break;
	case ECarPhase::CloseOut:
		if (SwingDoor(false,false)) { FinishExit(); }
		break;
	case ECarPhase::Reopen:
		if (SwingDoor(true,false)) { Advance(ECarPhase::Sit); }
		break;
	default: break;
	}
}


void ADriveableCar::Drive(float Dt, APlayerController* PC)
{
	const float Throttle = float(PC->IsInputKeyDown(EKeys::W))-float(PC->IsInputKeyDown(EKeys::S));
	const float Turn = float(PC->IsInputKeyDown(EKeys::D))-float(PC->IsInputKeyDown(EKeys::A));
	const float PreviousTurn = Suspension->SteeringFraction();
	Suspension->Simulate(Dt,Throttle,Turn,PC->IsInputKeyDown(EKeys::SpaceBar));
	// The seated pose is local to the chassis. Only wheel input changes the IK targets.
	if (PreviousTurn == Suspension->SteeringFraction()) { return; }
	const float Rim = VehicleSetup->RimDegrees*Suspension->SteeringFraction();
	Steering->SetRelativeRotation(FQuat(VehicleSetup->RimAxis.GetSafeNormal(),FMath::DegreesToRadians(Rim)));
	Transfer(1);
}

void ADriveableCar::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!IsValid(Driver))
	{
		DriverDoor->SetFraction(0);
		Occupant->SetVisibility(false);
		Suspension->SetDriving(false);
		Driver = nullptr;
		Advance(ECarPhase::Parked);
		return;
	}
	auto* PC = Cast<APlayerController>(Controller);
	if (PC)
	{
		bExitReady |= !PC->IsInputKeyDown(EKeys::E);
		float X=0, Y=0;
		if (!PC->IsLookInputIgnored()) PC->GetInputMouseDelta(X,Y);
		const auto& Options = GetWorld()->GetSubsystem<UCityInterface>()->Settings.Current;
		Orbit.Update(*Boom, FVector2D(X,Y), *VehicleSetup, DeltaSeconds, Options.CarGain,
			Options.bFlipCar, State == ECarPhase::Driving);
	}
	else if (auto* Walker = Cast<APlayerController>(Driver->GetController()))
	{
		// The character input stack is disabled to keep jump and locomotion off during approach.
		// Read only the mouse, then carry this heading across the possession change.
		float X = 0, Y = 0;
		if (!Walker->IsLookInputIgnored()) Walker->GetInputMouseDelta(X,Y);
		const auto& Options = GetWorld()->GetSubsystem<UCityInterface>()->Settings.Current;
		FRotator View = Walker->GetControlRotation();
		View.Yaw += X * VehicleSetup->Sensitivity * Options.CarGain;
		View.Pitch = FMath::Clamp(FRotator::NormalizeAxis(View.Pitch) +
			(VehicleSetup->bInvertMouseY != Options.bFlipCar ? Y : -Y) * VehicleSetup->Sensitivity * Options.CarGain,
			-62.f, 18.f);
		Walker->SetControlRotation(View);
	}
	Elapsed += DeltaSeconds;
	if (State!=ECarPhase::Driving) { PlayTransition(DeltaSeconds); }
	else if (PC) { Drive(DeltaSeconds,PC); }
}
