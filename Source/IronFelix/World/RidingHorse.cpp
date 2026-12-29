#include "RidingHorse.h"
#include "Components/BoxComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"
#include "UObject/ConstructorHelpers.h"

namespace Riding
{
	// Origin midway up the combined animal and rider. Clear enough space for small kerbs.
	const FVector Extent(117,46,117);
	constexpr float Height=131;
}

ARidingHorse::ARidingHorse()
{
	PrimaryActorTick.bCanEverTick=false;
	Hull=CreateDefaultSubobject<UBoxComponent>(TEXT("HorseHull"));
	SetRootComponent(Hull);
	Hull->InitBoxExtent(Riding::Extent);
	Hull->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Hull->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);
	Hull->CanCharacterStepUpOn=ECB_No;
	Hull->SetCanEverAffectNavigation(false);
	Hull->SetGenerateOverlapEvents(false);
	Mesh=CreateDefaultSubobject<UPoseableMeshComponent>(TEXT("Bay"));
	Mesh->SetupAttachment(Hull);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetGenerateOverlapEvents(false);
	Mesh->SetCanEverAffectNavigation(false);
	Mesh->SetRelativeLocation(FVector(0,0,-Riding::Height));
	static ConstructorHelpers::FObjectFinder<USkeletalMesh> Bay(TEXT("/Game/Environment/Street1917/Transport/Motion/Bay/SK_RunBay"));
	static ConstructorHelpers::FObjectFinder<USoundWave> Hoof(TEXT("/Game/Environment/Street1917/Transport/Motion/S_Hoof"));
	Mesh->SetSkinnedAssetAndUpdate(Bay.Object);
	Beat=Hoof.Object;
}

void ARidingHorse::BeginPlay()
{
	Super::BeginPlay();
	const auto* Asset=Cast<USkeletalMesh>(Mesh->GetSkinnedAsset());
	if(!Asset) return;
	const auto& Rig=Asset->GetRefSkeleton();
	const auto Index=[&Rig](FString Name){return Rig.FindBoneIndex(FName(*Name));};
	Body=Index(TEXT("Body"));
	Neck=Index(TEXT("Neck"));
	Tail=Index(TEXT("Tail"));
	if(Body<0 || Neck<0 || Tail<0) return;
	for(int I=0;I<4;++I)
	{
		const auto N=FString::FromInt(I);
		Legs[I]={Index(TEXT("Limb")+N),Index(TEXT("Shank")+N),Index(TEXT("Hoof")+N)};
		if(Legs[I].Thigh<0 || Legs[I].Shin<0 || Legs[I].Foot<0) return;
	}
	if(Rig.GetNum()!=Mesh->BoneSpaceTransforms.Num()) return;
	Rest=Rig.GetRefBonePose();
	for(int I=0;I<Rest.Num();++I)
	{
		const int Parent=Rig.GetParentIndex(I);
		Parents.Add(Parent);
		if(Parent>=0) Rest[I]*=Rest[Parent];
	}
	Pose=Rest;
	// Refresh only after a gait change. The idle horse owns no frame callbacks.
	Mesh->SetComponentTickEnabled(false);
	Animate(0);
}

bool ARidingHorse::FindStand(UWorld& World,FVector Near,float Yaw,const AActor* Ignore,FVector& Center)
{
	const FQuat Facing=FRotator(0,Yaw,0).Quaternion();
	FCollisionQueryParams Query(SCENE_QUERY_STAT(HorseStand),false,Ignore);
	float Base=0;
	for(int I:{0,1,-1})
	{
		const auto P=Near+Facing.RotateVector(FVector(I*78,0,0));
		FHitResult Hit;
		if(!World.LineTraceSingleByChannel(Hit,P+FVector(0,0,36),P-FVector(0,0,49),ECC_Pawn,Query)
			|| !Hit.IsValidBlockingHit() || Hit.ImpactNormal.Z<.87 || !Hit.GetComponent()
			|| Hit.GetComponent()->GetCollisionObjectType()!=ECC_WorldStatic) return false;
		if(!I) Base=Hit.ImpactPoint.Z;
		else if(FMath::Abs(Hit.ImpactPoint.Z-Base)>22) return false;
	}
	Center=FVector(Near.X,Near.Y,Base+Riding::Height);
	return !World.OverlapBlockingTestByChannel(Center,Facing,ECC_Pawn,FCollisionShape::MakeBox(Riding::Extent),Query);
}

FVector ARidingHorse::Seat() const
{
	return GetActorTransform().TransformPosition(FVector(-8,Bank,159-Riding::Height+Bob));
}

void ARidingHorse::Halt()
{
	Speed=0;
	Animate(0);
}

void ARidingHorse::Ride(float Delta,float Throttle,float Turn,bool bGallop)
{
	if(!Ready()) return;
	float Remaining=FMath::Min(Delta,.15f);
	float Travel=0;
	if(!Throttle && !Speed && !Turn) return;
	while(Remaining>0)
	{
		const float Dt=FMath::Min(1.f/24.f,Remaining);
		Remaining-=Dt;
		const float Target=Throttle*(Throttle<0?140.f:bGallop?965.f:330.f);
		Speed=FMath::FInterpConstantTo(Speed,Target,Dt,FMath::Abs(Target)>FMath::Abs(Speed)?525.f:890.f);
		const float Yaw=GetActorRotation().Yaw+Turn*Dt*(96-.043f*FMath::Abs(Speed));
		const FRotator Facing(0,Yaw,0);
		const FVector Old=GetActorLocation();
		FVector Next;
		const FVector Foot=Old+Facing.Vector()*Speed*Dt-FVector(0,0,Riding::Height);
		if(!FindStand(*GetWorld(),Foot,Yaw,this,Next) || FMath::Abs(Next.Z-Old.Z)>19)
		{
			Speed=0;
			break;
		}
		FHitResult Hit;
		SetActorLocationAndRotation(Next,Facing,true,&Hit);
		Travel+=FVector::Dist2D(Old,GetActorLocation())*FMath::Sign(Speed);
		if(Hit.bBlockingHit){Speed=0; break;}
	}
	Animate(Travel);
}

// Phase follows swept distance. The four contacts change from a walk to an
// asymmetric gallop with a suspension phase. No ticking while unoccupied.
void ARidingHorse::Animate(float Travel)
{
	if(!Ready()) return;
	const float Effort=FMath::SmoothStep(0.f,150.f,FMath::Abs(Speed));
	const float Fast=FMath::SmoothStep(330.f,870.f,FMath::Abs(Speed));
	const float Stride=FMath::Lerp(155.f,396.f,Fast);
	const float Old=Phase;
	Phase=FMath::Frac(1.f+Phase+Travel/Stride);
	const float T=Phase*2*UE_PI;
	Bob=Effort*FMath::Lerp(1.7f*FMath::Cos(T*2),6.f*FMath::Sin(T-1),Fast);
	Bank=Effort*1.6f*FMath::Sin(T);
	const FVector Bounce(0,Bank,Bob);
	Pose=Rest;
	auto Set=[&](int Id,FVector P,float Angle)
	{
		Pose[Id].SetLocation(P);
		Pose[Id].SetRotation((FQuat(FVector::YAxisVector,Angle)*Rest[Id].GetRotation()).GetNormalized());
	};
	Set(Body,Rest[Body].GetLocation()+Bounce,.064f*Fast*FMath::Sin(T));
	Set(Neck,Rest[Neck].GetLocation()+Bounce,Effort*(.06f+.08f*Fast)*FMath::Sin(T+.45f));
	Set(Tail,Rest[Tail].GetLocation()+Bounce,Effort*.14f*FMath::Cos(T));
	const float Contact=FMath::Lerp(.54f,.235f,Fast);
	constexpr float Walk[]={0,.75f,.5f,.25f};
	constexpr float Gallop[]={.36f,0,.49f,.13f};
	bool bSound=false;
	for(int I=0;I<4;++I)
	{
		const auto& L=Legs[I];
		const float Offset=FMath::Lerp(Walk[I],Gallop[I],Fast);
		const float U=FMath::Frac(1.f+Phase-Offset);
		const float Air=FMath::Max(0.f,(U-Contact)/(1-Contact));
		const float Shift=Effort*.5f*Contact*Stride*(U<Contact?1-2*U/Contact:-FMath::Cos(UE_PI*Air));
		const float Lift=Effort*FMath::Square(FMath::Sin(UE_PI*Air))*(13+21*Fast);
		const FVector A=Rest[L.Thigh].GetLocation()+Bounce;
		const FVector C=Rest[L.Foot].GetLocation()+FVector(Shift,0,Lift);
		const FVector B=(A+C)*.5+FVector((I%2?-1:1)*(Lift*.76+3),0,1);
		const auto Angle=[](FVector V){return float(FMath::Atan2(-V.X,-V.Z));};
		Set(L.Thigh,A,Angle(B-A)-Angle(Rest[L.Shin].GetLocation()-Rest[L.Thigh].GetLocation()));
		Set(L.Shin,B,Angle(C-B)-Angle(Rest[L.Foot].GetLocation()-Rest[L.Shin].GetLocation()));
		Set(L.Foot,C,.24f*Effort*FMath::Sin(Air*2*UE_PI));
		bSound|=Travel!=0 && (Travel>0?U:1-U)<FMath::Abs(Travel)/Stride;
	}
	for(int I=0;I<Pose.Num();++I)
		Mesh->BoneSpaceTransforms[I]=Parents[I]<0?Pose[I]:Pose[I].GetRelativeTransform(Pose[Parents[I]]);
	Mesh->RefreshBoneTransforms();
	if(bSound && Beat) UGameplayStatics::PlaySoundAtLocation(this,Beat,GetActorLocation(),.47f,.92f+.12f*Fast);
}
