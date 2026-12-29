#include "WeaponInventory.h"
#include "FelixWounds.h"
#include "../Characters/FelixTraversal.h"
#include "Camera/CameraComponent.h"
#include "Components/InputComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/DamageType.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

int32 FWeaponSlot::Transfer()
{
	const int32 N=FMath::Clamp(Capacity-Loaded,0,Reserve);
	Loaded+=N;
	Reserve-=N;
	return N;
}
int32 FWeaponSlot::Add(int32 Count)
{
	const int32 N=FMath::Clamp(Count,0,FMath::Max(0,MaxReserve-Reserve));
	Reserve+=N;
	return N;
}
UWeaponInventory::UWeaponInventory()
{
	PrimaryComponentTick.bCanEverTick=true;
	PrimaryComponentTick.bStartWithTickEnabled=false;
	Slots.SetNum(3);
	Slots[0].Title=NSLOCTEXT("Felix","Hands","Свободные руки");
	const auto Configure=[this](int32 ID,FText Name,UStaticMesh* Mesh,int32 Size,int32 Ammo,float Interval,float ReloadTime,float Damage,float Range)
	{
		auto& Item=Slots[ID];
		Item.Title=Name;
		Item.Model=Mesh;
		Item.Capacity=Item.Loaded=Size;
		Item.Reserve=Ammo;
		Item.MaxReserve=Ammo*3;
		Item.Interval=Interval;
		Item.ReloadSeconds=ReloadTime;
		Item.Damage=Damage;
		Item.Range=Range;
	};
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Short(TEXT("/Game/Environment/Street1917/Transport/Motion/SM_NT_RunRevolver"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Long(TEXT("/Game/Environment/Street1917/Transport/SM_NT_Sling"));
	static ConstructorHelpers::FObjectFinder<USoundWave> Shot(TEXT("/Game/Environment/Street1917/Transport/Motion/S_Report"));
	static ConstructorHelpers::FObjectFinder<USoundWave> Bolt(TEXT("/Game/Environment/Street1917/Transport/Motion/S_Action"));
	Report=Shot.Object;Action=Bolt.Object;
	Configure(1,NSLOCTEXT("Felix","Revolver","Револьвер"),Short.Object,7,28,.32f,2.4f,38.f,7200.f);
	Configure(2,NSLOCTEXT("Felix","Rifle","Винтовка"),Long.Object,5,20,1.05f,2.8f,90.f,23000.f);
}
void UWeaponInventory::BeginPlay()
{
	Super::BeginPlay();
	Player=CastChecked<ACharacter>(GetOwner());
	Prop=NewObject<UStaticMeshComponent>(Player);
	Prop->SetupAttachment(Player->GetRootComponent());
	Prop->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Prop->SetCanEverAffectNavigation(false);
	Prop->SetVisibility(false);
	Prop->RegisterComponent();
	Flash=NewObject<UPointLightComponent>(Player);
	Flash->SetupAttachment(Player->GetRootComponent());
	Flash->SetCastShadows(false);
	Flash->SetAttenuationRadius(195);
	Flash->SetLightColor(FLinearColor(1.f,.46f,.13f));
	Flash->SetIntensity(2600);
	Flash->SetVisibility(false);
	Flash->RegisterComponent();
	Player->GetMesh()->AddTickPrerequisiteComponent(this);
	bAudit=FParse::Param(FCommandLine::Get(),TEXT("StreetAudit"));
	if(bAudit)UE_LOG(LogTemp,Display,TEXT("ArmsAudit inventory ready"));
}
void UWeaponInventory::EndPlay(const EEndPlayReason::Type Reason)
{
	Suspend();
	if(Flash) Flash->DestroyComponent();
	if(Prop) Prop->DestroyComponent();
	Super::EndPlay(Reason);
}
const UFelixWounds* UWeaponInventory::Injuries() const { return Wounds.Get(); }
const UFelixTraversal* UWeaponInventory::Traversal() const { return Travel.Get(); }

void UWeaponInventory::Connect(UInputComponent* Input)
{
	if(!Input || Input==Bound.Get())return;
	Bound=Input;
	Wounds=Player->FindComponentByClass<UFelixWounds>();
	Travel=Player->FindComponentByClass<UFelixTraversal>();
	ViewCamera=Player->FindComponentByClass<UCameraComponent>();
	ViewArm=Player->FindComponentByClass<USpringArmComponent>();
	Input->BindKey(EKeys::One,IE_Pressed,this,&UWeaponInventory::Hands);
	Input->BindKey(EKeys::Two,IE_Pressed,this,&UWeaponInventory::Revolver);
	Input->BindKey(EKeys::Three,IE_Pressed,this,&UWeaponInventory::LongArm);
	Input->BindKey(EKeys::Tab,IE_Pressed,this,&UWeaponInventory::Open);
	Input->BindKey(EKeys::Tab,IE_Released,this,&UWeaponInventory::Close);
	Input->BindKey(EKeys::I,IE_Pressed,this,&UWeaponInventory::Toggle);
	Input->BindKey(EKeys::MouseScrollUp,IE_Pressed,this,&UWeaponInventory::Previous);
	Input->BindKey(EKeys::MouseScrollDown,IE_Pressed,this,&UWeaponInventory::Next);
	Input->BindKey(EKeys::RightMouseButton,IE_Pressed,this,&UWeaponInventory::Aim);
	Input->BindKey(EKeys::RightMouseButton,IE_Released,this,&UWeaponInventory::Lower);
	Input->BindKey(EKeys::LeftMouseButton,IE_Pressed,this,&UWeaponInventory::Shoot);
	Input->BindKey(EKeys::R,IE_Pressed,this,&UWeaponInventory::Reload);
}
bool UWeaponInventory::CanAct() const
{
	return Player && (!Wounds.IsValid() || !Wounds->Busy()) && Player->IsLocallyControlled() && Player->GetActorEnableCollision() && !Player->IsHidden()
		&& !Player->GetAttachParentActor() && !Player->GetCharacterMovement()->IsFlying()
		&& Player->GetCharacterMovement()->MovementMode!=MOVE_None && !UGameplayStatics::IsGamePaused(this);
}
void UWeaponInventory::Suspend()
{
	if(!Player)return;
	if(bOpen && WheelController.IsValid()) WheelController->SetIgnoreLookInput(false);
	bOpen=false;
	GetWorld()->GetTimerManager().ClearTimer(Loading);
	GetWorld()->GetTimerManager().ClearTimer(Extinguish);
	Current=Cursor=0;
	bAim=false;
	ReadyUntil=0;
	Zoom=Kick=Lift=Draw=CycleBolt=0;
	bPendingShot=false;
	Fired=-10;
	if(Flash)LightOff();
	if(Prop)Prop->SetVisibility(false);
	ResetView();
	SetComponentTickEnabled(false);
	OnChanged.Broadcast();
}
int32 UWeaponInventory::AddAmmo(int32 Slot,int32 Count)
{
	if(!Slots.IsValidIndex(Slot)||Slot==0)return 0;
	const int32 N=Slots[Slot].Add(Count);
	if(N)OnChanged.Broadcast();
	return N;
}
void UWeaponInventory::Select(int32 Index)
{
	if(!CanAct() || !Slots.IsValidIndex(Index))return;
	if(bOpen)
	{
		if(WheelController.IsValid())WheelController->SetIgnoreLookInput(false);
		bOpen=false;
	}
	if(!Index){Suspend();return;}
	if(!Slots[Index].Model)return;
	if(Index!=Current)
	{
		GetWorld()->GetTimerManager().ClearTimer(Loading);
		Prop->SetStaticMesh(Slots[Index].Model);
		Sound(Action,.26f,1.25f);
		Kick=Lift=Draw=CycleBolt=0;
		Fired=-10;
		bPendingShot=false;
		ReadyUntil=0;
		EmptyUntil=HitUntil=0;
	}
	Current=Cursor=Index;
	SetComponentTickEnabled(true);
	Prop->SetVisibility(true);
	UpdatePose(0);
	OnChanged.Broadcast();
	if(bAudit)UE_LOG(LogTemp,Display,TEXT("ArmsAudit slot=%d loaded=%d reserve=%d"),Current,Slots[Current].Loaded,Slots[Current].Reserve);
}
void UWeaponInventory::Cycle(int32 Dir)
{
	if(!CanAct())return;
	Cursor=(Cursor+Dir+Slots.Num())%Slots.Num();
	Axis=FVector2D::ZeroVector;
	if(!bOpen)Select(Cursor);
	else OnChanged.Broadcast();
}
void UWeaponInventory::Open()
{
	if(bOpen || !CanAct())return;
	bOpen=true;
	bPendingShot=false;
	bAim=false;
	Cursor=Current;
	Axis=FVector2D::ZeroVector;
	WheelController=Cast<APlayerController>(Player->GetController());
	if(WheelController.IsValid())WheelController->SetIgnoreLookInput(true);
	SetComponentTickEnabled(true);
	OnChanged.Broadcast();
	if(bAudit)UE_LOG(LogTemp,Display,TEXT("ArmsAudit wheel open"));
}
void UWeaponInventory::Close(){if(bOpen)Select(Cursor);}
void UWeaponInventory::Toggle(){if(bOpen)Close();else Open();}
void UWeaponInventory::Aim()
{
	if(bOpen || bAim || !CanAct())return;
	if(!Current)Select(1);
	bAim=true;
	OnChanged.Broadcast();
	if(bAudit)UE_LOG(LogTemp,Display,TEXT("ArmsAudit aim"));
}
void UWeaponInventory::Lower(){if(bAim){bAim=false; OnChanged.Broadcast();}}
float UWeaponInventory::ReloadProgress() const
{
	if(!Current)return -1;
	const float Remain=GetWorld()->GetTimerManager().GetTimerRemaining(Loading);
	return Remain<0?-1.f:1.f-Remain/Slots[Current].ReloadSeconds;
}
bool UWeaponInventory::RecentHit() const {return GetWorld()->GetTimeSeconds()<HitUntil;}
bool UWeaponInventory::IsEmpty() const {return GetWorld()->GetTimeSeconds()<EmptyUntil;}
void UWeaponInventory::Reload()
{
	if(!CanAct() || bOpen || !Current || ReloadProgress()>=0)return;
	auto& Item=Slots[Current];
	if(Item.Loaded>=Item.Capacity || !Item.Reserve)return;
	bPendingShot=false;
	ReadyUntil=0;
	GetWorld()->GetTimerManager().SetTimer(Loading,this,&UWeaponInventory::FinishReload,Item.ReloadSeconds);
	Sound(Action,.6f,.87f);
	if(bAudit)UE_LOG(LogTemp,Display,TEXT("ArmsAudit reload started"));
	OnChanged.Broadcast();
}
void UWeaponInventory::FinishReload()
{
	if(!CanAct() || !Current)return;
	auto& Item=Slots[Current];
	Item.Transfer();
	Sound(Action,.55f,1.09f);
	if(bAudit)UE_LOG(LogTemp,Display,TEXT("ArmsAudit reloaded=%d reserve=%d"),Item.Loaded,Item.Reserve);
	OnChanged.Broadcast();
}
void UWeaponInventory::Sound(USoundBase* Cue,float Volume,float Pitch)
{
	if(Cue)UGameplayStatics::PlaySound2D(this,Cue,Volume,Pitch);
}
void UWeaponInventory::LightOff(){Flash->SetVisibility(false);}

void UWeaponInventory::Shoot()
{
	if(bOpen){Close();return;}
	if(!CanAct() || !Current || ReloadProgress()>=0)return;
	auto* PC=Cast<APlayerController>(Player->GetController());
	if(!PC)return;
	const double Now=GetWorld()->GetTimeSeconds();
	if(Now<NextShot)return;
	auto& Item=Slots[Current];
	if(!Item.Loaded)
	{
		EmptyUntil=Now+.9;
		NextShot=Now+.23;
		Sound(Action,.26f,1.56f);
		OnChanged.Broadcast();
		return;
	}
	// Do not flash a shot from a holstered model or fire during the bolt stroke.
	ReadyUntil=Now+(Current==2?1.06:.65);
	if(Lift<.94f || Draw<.91f)
	{
		bPendingShot=true;
		return;
	}
	Fired=Now;
	UpdatePose(0);
	FVector Eye;
	FRotator View;
	PC->GetPlayerViewPoint(Eye,View);
	// Resolve camera parallax, then trace from the shoulder to prevent firing through cover.
	FHitResult CursorHit;
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(WeaponTrace),false,Player);
	const FVector End=Eye+View.Vector()*Item.Range;
	GetWorld()->LineTraceSingleByChannel(CursorHit,Eye,End,ECC_Visibility,Query);
	const FVector Goal=CursorHit.bBlockingHit?CursorHit.ImpactPoint:End;
	const FVector Shoulder=Player->GetActorLocation()+Player->GetActorRightVector()*14+FVector(0,0,49);
	const FVector Direction=(Goal-Shoulder).GetSafeNormal();
	FHitResult Hit;
	const FVector To=Shoulder+Direction*FMath::Min(double(Item.Range),(Goal-Shoulder).Size()+6.);
	GetWorld()->LineTraceSingleByChannel(Hit,Shoulder,To,ECC_Visibility,Query);
	--Item.Loaded;
	NextShot=Now+Item.Interval;
	if(Hit.IsValidBlockingHit() && Hit.GetActor())
	{
		const float Damage=UGameplayStatics::ApplyPointDamage(Hit.GetActor(),Item.Damage,Direction,Hit,PC,Player,UDamageType::StaticClass());
		if(Damage>0 && Hit.GetComponent() && Hit.GetComponent()->GetCollisionObjectType()==ECC_Pawn) HitUntil=Now+.2;
	}
	Kick=1;
	Sound(Report,Current==1?.71f:.88f,(Current==1?1.09f:.89f)*FMath::FRandRange(.97f,1.03f));
	const FVector Muzzle=Prop->GetComponentTransform().TransformPosition(Current==1?FVector(19,0,6):FVector(8,0,129));
	Flash->SetWorldLocation(Muzzle);
	Flash->SetVisibility(true);
	GetWorld()->GetTimerManager().SetTimer(Extinguish,this,&UWeaponInventory::LightOff,.046f);
	PC->AddPitchInput((Current==1?-.47f:-.85f));
	OnChanged.Broadcast();
	if(bAudit)UE_LOG(LogTemp,Display,TEXT("ArmsAudit shot=%d remaining=%d hit=%s"),Current,Item.Loaded,*GetNameSafe(Hit.GetActor()));
}
void UWeaponInventory::ResetView()
{
	if(bTurning)
	{
		Player->GetCharacterMovement()->bOrientRotationToMovement=bRestoreOrient;
		bTurning=false;
	}
	if(bCaptureCamera)
	{
		if(auto* Arm=ViewArm.Get())
		{
			Arm->TargetArmLength=OldLength;
			Arm->SocketOffset=OldSocket;
		}
		if(auto* Camera=ViewCamera.Get())Camera->SetFieldOfView(OldFov);
		bCaptureCamera=false;
	}
}
void UWeaponInventory::UpdatePose(float Dt)
{
	auto* Move=Player->GetCharacterMovement();
	const double Now=GetWorld()->GetTimeSeconds();
	const float Reload=ReloadProgress();
	const bool Raised=!bOpen && Reload<0 && (bAim || bPendingShot || ReadyUntil>Now);
	Lift=FMath::FInterpConstantTo(Lift,Raised?1.f:0.f,Dt,Raised?7.4f:4.7f);
	Draw=FMath::Min(1.f,Draw+Dt*4.8f);
	const auto Look=Player->GetControlRotation().GetNormalized();
	if(Raised)
	{
		if(!bTurning)
		{
			bRestoreOrient=Move->bOrientRotationToMovement;
			Move->bOrientRotationToMovement=false;
			bTurning=true;
		}
		Player->SetActorRotation(FRotator(0,Look.Yaw,0));
	}
	else if(bTurning)
	{
		Move->bOrientRotationToMovement=bRestoreOrient;
		bTurning=false;
	}
	Zoom=FMath::FInterpTo(Zoom, Raised && bAim?1.f:0.f,Dt,13.f);
	if(Zoom>.001f)
	{
		auto* Arm=ViewArm.Get();
		auto* Camera=ViewCamera.Get();
		if(Arm && Camera)
		{
			if(!bCaptureCamera)
			{
				OldLength=Arm->TargetArmLength;
				OldSocket=Arm->SocketOffset;
				OldFov=Camera->FieldOfView;
				bCaptureCamera=true;
			}
			Arm->TargetArmLength=FMath::Lerp(OldLength,155.f,Zoom);
			Arm->SocketOffset=FMath::Lerp(OldSocket,FVector(0,59,48),Zoom);
			Camera->SetFieldOfView(FMath::Lerp(OldFov,Current==1?63.f:49.f,Zoom));
		}
	}
	else if(bCaptureCamera && !Raised) ResetView();
	const bool Rifle=Current==2;
	const float Present=FMath::SmoothStep(0.f,1.f,Lift);
	const float Low=1-FMath::SmoothStep(0.f,1.f,Draw);
	const float Load=FMath::SmoothStep(0.f,.22f,Reload)*(1-FMath::SmoothStep(.77f,1.f,Reload));
	const float Age=Now-Fired;
	CycleBolt=Rifle && Reload<0 ? FMath::SmoothStep(.24f,.46f,Age)*(1-FMath::SmoothStep(.57f,.84f,Age)):0;
	const float Moving=FMath::Min(1.f,float(Move->Velocity.Size2D()/480));
	const float Sway=(1-Present)*Moving*FMath::Sin(float(Now)*12.f);
	const float Pitch=FMath::Lerp(-34.f,FMath::Clamp(float(Look.Pitch),-72.f,75.f),Present);
	const FRotator Rotation(Pitch+(Rifle?6:11)*Kick+Load*44-Low*27-CycleBolt*8+Sway*2,
		-24*Load+Low*17+Sway,Load*(Rifle?31:53)+CycleBolt*18);
	const FVector Wrist=FVector(0,16,38+13*Present-24*Low+.8*Sway)+Rotation.RotateVector(
		FVector((Rifle?32:55)-Kick*5-Load*11-Low*18,0,0));
	const FQuat Orientation=Rotation.Quaternion()*(Rifle?FRotator(-90,0,0).Quaternion():FQuat::Identity);
	Prop->SetRelativeLocationAndRotation(Wrist-Orientation.RotateVector(Rifle?FVector(4,0,35):FVector::ZeroVector),Orientation);
}
bool UWeaponInventory::GripTargets(FVector& Right,FVector& Left) const
{
	if(!Current || !Prop || !Prop->IsVisible())return false;
	const FTransform& Grip=Prop->GetComponentTransform();
	Right=Grip.TransformPosition(Current==2?FVector(3,3,33):FVector(-4,3,-1));
	Left=Grip.TransformPosition(Current==2?FVector(3,-4,57):FVector(-3,-5,-2));
	const float Reload=ReloadProgress();
	if(CycleBolt>0)
		Right=FMath::Lerp(Right,Grip.TransformPosition(FVector(-3,6,38-CycleBolt*12)),CycleBolt);
	if(Reload>0)
	{
		const float Belt=FMath::SmoothStep(.08f,.32f,Reload)*(1-FMath::SmoothStep(.35f,.57f,Reload));
		const float Feed=FMath::SmoothStep(.4f,.55f,Reload)*(1-FMath::SmoothStep(.78f,.94f,Reload));
		const float Press=FMath::Square(FMath::Sin(UE_PI*FMath::Clamp((Reload-.56f)/.22f,0.f,1.f)));
		const FVector Port=Current==2 ? FVector(-5+Press*6,-3,44) : FVector(2,-11+Press*6,5);
		Left=FMath::Lerp(Left,Grip.TransformPosition(Port),Feed);
		Left=FMath::Lerp(Left,Player->GetActorTransform().TransformPosition(FVector(18,-21,6)),Belt);
	}
	return true;
}
void UWeaponInventory::TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Tick)
{
	Super::TickComponent(Dt,Type,Tick);
	if(!CanAct()){Suspend();return;}
	const int32 OldCursor=Cursor;
	if(bOpen)
	{
		if(auto* PC=Cast<APlayerController>(Player->GetController()))
		{
			float X=0,Y=0;
			PC->GetInputMouseDelta(X,Y);
			Axis=(Axis+FVector2D(X,Y)).GetClampedToMaxSize(85.);
			if(Axis.SizeSquared()>144)
			{
				const double Angle=FMath::Atan2(Axis.X,Axis.Y);
				Cursor=FMath::Abs(Angle)<PI/3?0:Angle>0?1:2;
			}
		}
	}
	const double Now=GetWorld()->GetTimeSeconds();
	const bool Animate=Kick>.001f || ReloadProgress()>=0 || (EmptyUntil>0 && EmptyUntil>=Now-Dt);
	Kick=Kick>.001f ? FMath::FInterpTo(Kick,0.f,Dt,13.f) : 0.f;
	if(Current)UpdatePose(Dt);
	if(bPendingShot && Lift>=.94f && Draw>=.91f)
	{
		bPendingShot=false;
		Shoot();
	}
	if(OldCursor!=Cursor || (!bOpen && Animate))OnChanged.Broadcast();
}
