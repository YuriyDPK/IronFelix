#if WITH_DEV_AUTOMATION_TESTS

#include "InteractionTestActor.h"
#include "InteractionTrace.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FInteractionTraceTest, "IronFelix.Interaction.TraceAndInteraction",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FInteractionTraceTest::RunTest(const FString& Parameters)
{
	FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
	UWorld* World = UWorld::CreateWorld(EWorldType::Game, false);
	if (!TestNotNull(TEXT("Test world"), World))
	{
		return false;
	}
	Context.SetCurrentWorld(World);
	World->InitializeActorsForPlay(FURL());
	AActor* Interactor = World->SpawnActor<AActor>();
	AInteractionTestActor* Target = World->SpawnActor<AInteractionTestActor>(FVector(200.0, 0.0, 0.0), FRotator::ZeroRotator);
	if (!TestNotNull(TEXT("Interactor"), Interactor) || !TestNotNull(TEXT("Interaction target"), Target))
	{
		World->DestroyWorld(false);
		GEngine->DestroyWorldContext(World);
		return false;
	}
	const FVector CameraLocation(-300.0, 0.0, 0.0);
	const FVector Direction = FVector::ForwardVector;
	auto FindTarget = [&]()
	{
		return IronFelix::Interaction::FindTarget(World, Interactor, CameraLocation, Direction, 250.0f, ECC_Visibility);
	};
	TestTrue(TEXT("A visible, enabled object within range is selected"), FindTarget() == Target);
	TestFalse(TEXT("The object supplies a non-empty prompt"), IInteractable::Execute_GetInteractionPrompt(Target, Interactor).IsEmpty());
	AInteractionTestActor* Occluder = World->SpawnActor<AInteractionTestActor>(FVector(100.0, 0.0, 0.0), FRotator::ZeroRotator);
	if (TestNotNull(TEXT("Occluding object"), Occluder))
	{
		Occluder->bInteractionEnabled = false;
		TestNull(TEXT("A blocking unavailable object prevents interaction through it"), FindTarget());
		Occluder->Destroy();
	}
	const FRotator BeforeInteraction = Target->GetActorRotation();
	IInteractable::Execute_Interact(Target, Interactor);
	TestFalse(TEXT("Interaction rotates the test object"), Target->GetActorRotation().Equals(BeforeInteraction));
	Target->bInteractionEnabled = false;
	TestNull(TEXT("An unavailable object is not selected"), FindTarget());
	const FRotator DisabledRotation = Target->GetActorRotation();
	IInteractable::Execute_Interact(Target, Interactor);
	TestTrue(TEXT("A disabled object does not rotate"), Target->GetActorRotation().Equals(DisabledRotation));
	Target->bInteractionEnabled = true;
	Target->SetActorLocation(FVector(400.0, 0.0, 0.0));
	TestNull(TEXT("An object outside the character's range is not selected"), FindTarget());
	World->DestroyWorld(false);
	GEngine->DestroyWorldContext(World);
	return true;
}

#endif
