#include "Modules/ModuleManager.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "MoviePlayer.h"

// The built-in handler discards early key presses while the menu is loading.
// StopMovie latches the request until the engine can actually hand off the window.
class FIntroKeys final : public IInputProcessor
{
public:
	void Tick(float, FSlateApplication&, TSharedRef<ICursor>) override {}
	bool HandleKeyDownEvent(FSlateApplication&, const FKeyEvent& Key) override
	{
		if (!IsInGameThread() || !GetMoviePlayer()->IsMovieCurrentlyPlaying()) return false;
		GetMoviePlayer()->StopMovie();
		UE_LOG(LogTemp,Display,TEXT("INTRO_SKIP requested"));
		return true;
	}
};

class FIronFelixModule final : public FDefaultGameModuleImpl
{
public:
	virtual void StartupModule() override
	{
		if (IsRunningGame() && FSlateApplication::IsInitialized() && IsMoviePlayerEnabled())
		{
			IntroKeys=MakeShared<FIntroKeys>();
			FSlateApplication::Get().RegisterInputPreProcessor(IntroKeys,0);
			GetMoviePlayer()->OnMoviePlaybackFinished().AddRaw(this,&FIronFelixModule::EndIntro);
			FCoreDelegates::OnFEngineLoopInitComplete.AddRaw(this,&FIronFelixModule::EndIntro);
		}
#if WITH_EDITOR
		// In uncooked -game the instance layer can load before the editor plugin's Default phase.
		if (IsRunningGame())
		{
			FModuleManager::LoadModuleChecked<IModuleInterface>(TEXT("WorldPartitionHLODUtilities"));
		}
#endif
	}

	void ShutdownModule() override { EndIntro(); }
private:
	void EndIntro()
	{
		if (!IntroKeys) return;
		if (FSlateApplication::IsInitialized()) FSlateApplication::Get().UnregisterInputPreProcessor(IntroKeys);
		if (IsMoviePlayerEnabled() && GetMoviePlayer()) GetMoviePlayer()->OnMoviePlaybackFinished().RemoveAll(this);
		FCoreDelegates::OnFEngineLoopInitComplete.RemoveAll(this);
		IntroKeys.Reset();
	}
	TSharedPtr<FIntroKeys> IntroKeys;
};

IMPLEMENT_PRIMARY_GAME_MODULE(FIronFelixModule, IronFelix, "IronFelix");
