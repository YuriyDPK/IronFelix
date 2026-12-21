#include "VehicleDoorComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"

void UVehicleDoorComponent::Bind(UStaticMeshComponent* Panel, float Degrees)
{
	Mesh = Panel;
	Closed = Mesh->GetRelativeRotation().Quaternion();
	Angle = Mesh->GetRelativeLocation().Y > 0 ? -Degrees : Degrees;
	FVector Min, Max;
	Mesh->GetLocalBounds(Min, Max);
	Width = FMath::Max(20.f, float(Max.X-Min.X));
}

void UVehicleDoorComponent::SetFraction(float Fraction)
{
	Mesh->SetRelativeRotation(Closed * FRotator(0, Angle * FMath::SmoothStep(0.f,1.f,Fraction), 0).Quaternion());
}

FVector UVehicleDoorComponent::GripPoint(bool bInside) const
{
	// Pivot at the leading edge. Use the inner rail when pulling from the seat.
	FVector Min, Max;
	Mesh->GetLocalBounds(Min, Max);
	const float Face = (Side()>0) != bInside ? .92f : .12f;
	return Mesh->GetRelativeTransform().TransformPosition(FVector(
		FMath::Lerp(Min.X,Max.X,bInside ? .55 : .13),
		FMath::Lerp(Min.Y,Max.Y,double(Face)),Max.Z-6));
}

FVector UVehicleDoorComponent::StandingPoint() const
{
	const FVector Pivot = Mesh->GetRelativeLocation();
	return GetOwner()->GetActorTransform().TransformPosition(FVector(Pivot.X - Width - 14, Pivot.Y + Side()*75, 0));
}

bool UVehicleDoorComponent::IsClear(const AActor* Occupant) const
{
	FCollisionQueryParams Params(SCENE_QUERY_STAT(DoorArc),false,GetOwner());
	Params.AddIgnoredActor(Occupant);
	FVector Min, Max;
	Mesh->GetLocalBounds(Min, Max);
	const FVector Centre = (Max + Min)*.5;
	const FCollisionShape Shape = FCollisionShape::MakeBox((Max-Min)*.5 + FVector(2,5,2));
	const int Steps = FMath::Max(1, FMath::CeilToInt(FMath::Abs(Angle)/5.f));
	for (int I=0; I<=Steps; ++I)
	{
		const FQuat Rot = GetOwner()->GetActorQuat() * Closed * FRotator(0,Angle*I/Steps,0).Quaternion();
		if (GetWorld()->OverlapBlockingTestByChannel(Mesh->GetComponentLocation()+Rot.RotateVector(Centre),
			Rot,ECC_Pawn,Shape,Params)) { return false; }
	}
	return true;
}
