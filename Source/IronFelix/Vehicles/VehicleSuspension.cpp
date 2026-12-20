#include "VehicleSuspension.h"
#include "VehicleSetup.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"

void UVehicleSuspension::Initialize(UBoxComponent* InHull, const TArray<TObjectPtr<UStaticMeshComponent>>& InWheels, UVehicleSetup* InSetup)
{
	Hull = InHull;
	Wheels = InWheels;
	Setup = InSetup;
	Hull->SetBoxExtent(Setup->HalfExtents);
	Hull->SetCollisionObjectType(ECC_Vehicle);
	Hull->SetMassOverrideInKg(NAME_None,Setup->MassKg);
	Hull->SetCenterOfMass(FVector(0,0,Setup->CenterOfMassZ));
	Hull->SetAngularDamping(1.2f);
	Hull->SetLinearDamping(.018f);
	Hull->SetUseCCD(true);
	for (const auto& Wheel : Wheels) { Mounts.Add(Wheel->GetRelativeLocation()); }
}

void UVehicleSuspension::SetDriving(bool Driving)
{
	Hull->SetSimulatePhysics(Driving);
	if (Driving)
	{
		Hull->WakeAllRigidBodies();
	}
	else
	{
		Turn = Pedal = 0;
		for (const auto& Wheel : Wheels) { Wheel->SetRelativeRotation(FRotator(Roll,0,0)); }
	}
}

float UVehicleSuspension::Speed() const
{
	return Hull->GetPhysicsLinearVelocity().Size();
}

void UVehicleSuspension::Simulate(float Dt, float Throttle, float Steering, bool Brake)
{
	const auto& C = *Setup;
	const FVector Forward = Hull->GetForwardVector();
	const FVector Up = Hull->GetUpVector();
	const FVector Linear = Hull->GetPhysicsLinearVelocity();
	const FVector Omega = Hull->GetPhysicsAngularVelocityInRadians();
	const FVector Center = Hull->GetCenterOfMass();
	const float V = Forward.Dot(Linear);
	const float Wheelbase = FMath::Max(1.f,float(Mounts[0].X-Mounts[2].X));
	const float Step = FMath::Max(.01f,Dt);
	const float Limit = FMath::Max(1.f,(Throttle < 0 ? C.ReverseKmh : C.TopSpeedKmh)/.036f);
	const float Ratio = FMath::Clamp(FMath::Abs(V)*.036f/FMath::Max(1.f,C.TopSpeedKmh),0.f,1.f);
	const float Rate = Steering == 0.f || Steering*Turn < 0.f ? C.SteeringRate*1.5f : C.SteeringRate;
	Turn = FMath::FInterpConstantTo(Turn, Steering, Dt, Rate);
	// Bicycle model: a = v² tan(delta) / wheelbase. Keep tight turns at parking speed.
	const float SafeAngle = FMath::RadiansToDegrees(FMath::Atan2(C.LateralLimit*Wheelbase,V*V));
	const float Yaw = Turn * FMath::Min(SafeAngle,FMath::Lerp(C.LowSpeedAngle,C.HighSpeedAngle,Ratio));
	const FVector FrontHeading = Forward.RotateAngleAxis(Yaw,Up);
	const float Radius = FMath::Max(5.f,C.Radius);
	Roll = FMath::UnwindDegrees(Roll-FMath::RadiansToDegrees(Dt*V/Radius));
	const bool bStop = Brake || V*Throttle < -8;
	Pedal = FMath::FInterpConstantTo(Pedal, bStop ? 0.f : Throttle, Dt, C.PedalRate);
	const float PowerLimit = C.EngineKW*C.PowerMultiplier*1.e7f / (C.MassKg*FMath::Max(100.f,FMath::Abs(V)));
	float Drive = Pedal * FMath::Min(C.Acceleration, PowerLimit) * FMath::Clamp((Limit-FMath::Abs(V))/100.f,0.f,1.f);
	if (bStop || (Throttle == 0 && FMath::IsNearlyZero(Pedal)))
	{
		const float Decel = bStop ? C.Braking : 42.f;
		Drive = FMath::Clamp(-V*FMath::Min(10.f,.8f/Step),-Decel,Decel);
	}
	const float Gravity = -GetWorld()->GetGravityZ();
	const float ContactRadius = Radius * .93f;
	const float Offset = Radius - ContactRadius;
	const float Gain = FMath::Min(13.f,.65f/Step);
	const float Lift = C.Travel + Radius;
	const FCollisionShape Tire = FCollisionShape::MakeSphere(ContactRadius);
	FVector RoadNormal = FVector::ZeroVector;
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(CarWheel),false,GetOwner());
	Contacts = 0;
	for (int32 I=0; I<4; ++I)
	{
		const bool Front = I<2;
		const FVector Rest = Hull->GetComponentTransform().TransformPosition(Mounts[I]);
		const FVector Origin = Rest-Up*Offset;
		FHitResult Hit;
		const bool Ground = GetWorld()->SweepSingleByChannel(Hit, Origin+Up*Lift, Origin-Up*C.Travel,
			FQuat::Identity, ECC_Vehicle, Tire,Params)
			&& !Hit.bStartPenetrating && Hit.ImpactNormal.Z > .2 && Hit.ImpactNormal.Dot(Up) > .40;
		const float Compression = Ground ? FMath::Clamp(Lift-Hit.Distance,-C.Travel,C.Travel) : -C.Travel;
		Wheels[I]->SetRelativeLocationAndRotation(Mounts[I] + FVector(0,0,Compression),
			FRotator(Roll,Front ? Yaw : 0,0));
		if (!Ground) { continue; }
		++Contacts;
		const float Share = .5f * (Front ? -Mounts[2].X : Mounts[0].X) / Wheelbase;
		const float Mass = C.MassKg*Share;
		const FVector Velocity = Linear + Omega.Cross(Rest-Center);
		const FVector Normal = Hit.ImpactNormal;
		// Static preload balances the chassis at the authored hub height. N/m * cm = kg cm/s².
		// Reduce feedback on long game frames, retaining the resting preload.
		const float Damping = FMath::Min(C.Damping, .82f*Mass/Step);
		const float Spring = FMath::Min(C.SpringRate, .48f*Mass/(Step*Step));
		const float Load = FMath::Clamp(float(Mass*Gravity + Spring*Compression -
			Damping*Velocity.Dot(Normal)),0.f,4.f*Mass*Gravity);
		if (Normal.Z > .75) { RoadNormal += Normal; }
		const FVector Heading = Front ? FrontHeading : Forward;
		const FVector Along = FVector::VectorPlaneProject(Heading,Normal).GetSafeNormal();
		const FVector Side = Normal.Cross(Along);
		const double Slip = Side.Dot(Linear + Omega.Cross(Hit.ImpactPoint-Center));
		// Normalize braking into the original tire friction circle, then restore the
		// longitudinal axis. More brake authority must not increase cornering grip.
		const double BrakeScale = bStop ? C.BrakingGrip / FMath::Max(.01f, C.Grip) : 1.;
		const FVector Demand = Along * (Drive / FMath::Max(.01, BrakeScale)) - Side * (Slip * Gain);
		FVector Grip = Demand.GetClampedToMaxSize(C.Grip * Load / Mass);
		if (bStop)
		{
			Grip += Along * (Grip.Dot(Along) * (BrakeScale - 1.));
		}
		Hull->AddForceAtLocation(Normal*Load + Grip*Mass,Hit.ImpactPoint);
	}

	// Follow the cross-slope with a damped restoring torque. Keep pitch free on ramps.
	FVector Assist = FVector::ZeroVector;
	// The hull corner can turn a violent roll into a vertical launch before a tire
	// takes load. Only dissipate the upward excess just as the hull leaves a road.
	const float MaxRebound = FMath::Sqrt(2.f * Gravity * 3.f * C.HalfExtents.Z);
	const bool bSideRebound = C.RollStiffness > 0 && Contacts < 3 && Linear.Z > MaxRebound
		&& (Up.Z < 0 || FMath::Abs(Hull->GetRightVector().Z) > .5);
	bool bRoadAtImpact = !RoadNormal.IsNearlyZero();
	if (!bRoadAtImpact && ((Contacts == 0 && Up.Z < .75) || bSideRebound))
	{
		const FVector Start = Hull->GetComponentLocation();
		FHitResult Floor;
		const double Reach = Hull->Bounds.BoxExtent.Z + C.Travel;
		const double Rise = bSideRebound ? FMath::Min(Linear.Z * Dt, 2. * Radius) : 0.;
		if (GetWorld()->LineTraceSingleByChannel(Floor, Start, Start - FVector::UpVector * (Reach + Rise),
			ECC_Vehicle, Params) && Floor.ImpactNormal.Z > .75)
		{
			bRoadAtImpact = true;
			// Do not steer an airborne hull back toward a surface it is leaving.
			if (!bSideRebound && Floor.Distance <= Reach) { RoadNormal = Floor.ImpactNormal; }
		}
	}
	if (bSideRebound && bRoadAtImpact)
	{
		Hull->AddImpulse(FVector::UpVector * (MaxRebound - Linear.Z), NAME_None, true);
	}
	if (!bSideRebound && C.RollStiffness > 0 && (Contacts > 0 || !RoadNormal.IsNearlyZero()))
	{
		const FVector TargetUp = RoadNormal.GetSafeNormal(UE_SMALL_NUMBER,FVector::UpVector);
		float Error = Up.Cross(TargetUp).Dot(Forward);
		// Avoid a dead point when the roof is flat against the ground.
		if (Up.Dot(TargetUp) < 0) { Error = Error < 0 ? -1.f : 1.f; }
		// When one side loses the road its springs no longer provide a restoring couple.
		// Blend in extra roll support only near a confirmed floor. Keep the normal handling
		// and timestep limits when steering, crossing a crest or landing on all four wheels.
		const float Recovery = Contacts < 3 && !RoadNormal.IsNearlyZero()
			? FMath::GetMappedRangeValueClamped(FVector2f(.05f,.25f), FVector2f(0.f,1.f), FMath::Abs(Error))
			: 0.f;
		const float Stiffness = FMath::Min(C.RollStiffness * (1.f + Recovery),.45f/(Step*Step));
		const float Damping = FMath::Min(1.3f*FMath::Sqrt(Stiffness),.7f/Step);
		Assist += Forward * (Stiffness*Error - Damping*Omega.Dot(Forward));
	}
	if (Contacts >= 3)
	{
		const float TargetRate = V*FMath::Tan(FMath::DegreesToRadians(Yaw))/Wheelbase;
		const float Response = FMath::Min(C.YawAssist,.5f/Step);
		Assist += Up * ((TargetRate-Omega.Dot(Up))*Response);
	}
	if (!Assist.IsNearlyZero()) { Hull->AddTorqueInRadians(Assist,NAME_None,true); }
}
