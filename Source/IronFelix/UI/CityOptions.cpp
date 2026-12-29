#include "CityOptions.h"
#include "GameFramework/GameUserSettings.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "UnrealClient.h"
#include "Misc/ConfigCacheIni.h"

namespace CityOptions
{
	constexpr auto Section=TEXT("IronFelix.UI");
	const TCHAR* Video[]={TEXT("Разрешение"),TEXT("Режим экрана"),TEXT("Вертикальная синхронизация"),TEXT("Предел кадров / с"),TEXT("Профиль"),TEXT("Масштаб рендеринга"),TEXT("Тени"),TEXT("Текстуры"),TEXT("Глобальное освещение"),TEXT("Отражения"),TEXT("Сглаживание"),TEXT("Дальность прорисовки"),TEXT("Постобработка")};
	const TCHAR* Input[]={TEXT("Мышь  /  пешком"),TEXT("Мышь  /  автомобиль"),TEXT("Инверсия Y  /  пешком"),TEXT("Инверсия Y  /  автомобиль")};
	const TCHAR* Audio[]={TEXT("Общая громкость"),TEXT("Музыка"),TEXT("Эффекты"),TEXT("Диалоги")};
	const TCHAR* Display[]={TEXT("Показывать HUD"),TEXT("Масштаб HUD"),TEXT("Мини-карта"),TEXT("Вращение карты"),TEXT("Подсказки"),TEXT("Масштаб мини-карты"),TEXT("Показывать FPS")
#if !UE_BUILD_SHIPPING
		,TEXT("Разрешить телепортацию через карту")
#endif
	};
	const TCHAR* Modes[]={TEXT("Полный экран"),TEXT("Без рамки"),TEXT("В окне")};
	const TCHAR* Levels[]={TEXT("Низкое"),TEXT("Среднее"),TEXT("Высокое"),TEXT("Эпическое"),TEXT("Кино"),TEXT("Apple M4 Development"),TEXT("Своё")};
	int Preset(const FCityOptions& O)
	{
		FCityOptions Mac;
		bool Same=true, Uniform=true;
		for(int i=0;i<10;i++){Same &= O.Quality[i]==Mac.Quality[i];Uniform &= O.Quality[i]==O.Quality[0];}
		return Same && O.Scale==75 ? 5 : Uniform?O.Quality[0]:6;
	}
	template<typename T> T Cycle(T Value,TArray<T> Choices,int Step)
	{
		int i=Choices.IndexOfByKey(Value);
		if(i<0) return Step>0?Choices[0]:Choices.Last();
		return Choices[(i+Step+Choices.Num())%Choices.Num()];
	}
	FString Flag(bool b){return b?TEXT("Вкл"):TEXT("Выкл");}
	FString Percent(float V){return FString::Printf(TEXT("%d %%"),FMath::RoundToInt(V*100));}
	void ReadVideo(FCityOptions& O)
	{
		auto* G=UGameUserSettings::GetGameUserSettings();
		O.Size=G->GetScreenResolution();
		if (O.Size.X<=0||O.Size.Y<=0) O.Size={1280,720};
		O.Mode=int(G->GetFullscreenMode());
		// CLI window overrides and a manual resize can differ from GameUserSettings.
		if (!GIsEditor && GEngine && GEngine->GameViewport && GEngine->GameViewport->Viewport)
		{
			const auto* View=GEngine->GameViewport->Viewport;
			const FIntPoint Actual=View->GetSizeXY();
			if(Actual.X>0 && Actual.Y>0)
			{
				O.Size=Actual;
				O.Mode=int(View->GetWindowMode());
			}
		}
		O.bVsync=G->IsVSyncEnabled();
		O.Limit=FMath::RoundToInt(G->GetFrameRateLimit());
		float A,V,C,D;
		G->GetResolutionScaleInformationEx(A,V,C,D);
		O.Scale=FMath::RoundToInt(V);
		int Q[]={G->GetShadowQuality(),G->GetTextureQuality(),G->GetGlobalIlluminationQuality(),G->GetReflectionQuality(),G->GetAntiAliasingQuality(),G->GetViewDistanceQuality(),G->GetPostProcessingQuality(),G->GetVisualEffectQuality(),G->GetFoliageQuality(),G->GetShadingQuality()};
		for(int i=0;i<10;i++) O.Quality[i]=FMath::Clamp(Q[i],0,4);
	}
	void VideoMode(const FCityOptions& O)
	{
		auto* G=UGameUserSettings::GetGameUserSettings();
		G->SetScreenResolution(O.Size);
		G->SetFullscreenMode(EWindowMode::Type(O.Mode));
		G->ApplyResolutionSettings(false);
	}
}
using namespace CityOptions;
void FCitySettings::Load()
{
	ReadVideo(Current);
	GConfig->GetInt(Section,TEXT("PlanLayers"),Layers.Flags,GGameUserSettingsIni);
	Layers.Flags &= FPlanLayers::All;
#if !UE_BUILD_SHIPPING
	GConfig->GetBool(Section,TEXT("AllowMapTeleport"),Current.bTeleport,GGameUserSettingsIni);
#endif
	for(auto& Pair:TArray<TPair<FString,float*>>{{TEXT("Walk"),&Current.FootGain},{TEXT("Car"),&Current.CarGain},{TEXT("HUDScale"),&Current.HUD},{TEXT("Zoom"),&Current.Zoom}})
	{
		GConfig->GetFloat(Section,*Pair.Key,*Pair.Value,GGameUserSettingsIni);
		*Pair.Value=FMath::Clamp(*Pair.Value,.25f,3.5f);
	}
	Current.HUD=FMath::Clamp(Current.HUD,.65f,1.4f);
	GConfig->GetBool(Section,TEXT("ShowHUD"),Current.bHUD,GGameUserSettingsIni);
	GConfig->GetBool(Section,TEXT("ShowFPS"),Current.bShowFPS,GGameUserSettingsIni);
	GConfig->GetBool(Section,TEXT("Map"),Current.bMap,GGameUserSettingsIni);
	GConfig->GetBool(Section,TEXT("Rotate"),Current.bRotate,GGameUserSettingsIni);
	GConfig->GetBool(Section,TEXT("Hints"),Current.bHints,GGameUserSettingsIni);
	GConfig->GetBool(Section,TEXT("FlipFoot"),Current.bFlipFoot,GGameUserSettingsIni);
	GConfig->GetBool(Section,TEXT("FlipCar"),Current.bFlipCar,GGameUserSettingsIni);
	Draft=Current;
}
void FCitySettings::ToggleLayer(int32 Row)
{
	Layers.Toggle(Row);
	GConfig->SetInt(Section,TEXT("PlanLayers"),Layers.Flags,GGameUserSettingsIni);
	GConfig->Flush(false,GGameUserSettingsIni);
}
void FCitySettings::Save()
{
	const auto& O=Current;
#if !UE_BUILD_SHIPPING
	GConfig->SetBool(Section,TEXT("AllowMapTeleport"),O.bTeleport,GGameUserSettingsIni);
#endif
	GConfig->SetFloat(Section,TEXT("Walk"),O.FootGain,GGameUserSettingsIni);
	GConfig->SetFloat(Section,TEXT("Car"),O.CarGain,GGameUserSettingsIni);
	GConfig->SetFloat(Section,TEXT("HUDScale"),O.HUD,GGameUserSettingsIni);
	GConfig->SetFloat(Section,TEXT("Zoom"),O.Zoom,GGameUserSettingsIni);
	GConfig->SetBool(Section,TEXT("ShowHUD"),O.bHUD,GGameUserSettingsIni);
	GConfig->SetBool(Section,TEXT("ShowFPS"),O.bShowFPS,GGameUserSettingsIni);
	GConfig->SetBool(Section,TEXT("Map"),O.bMap,GGameUserSettingsIni);
	GConfig->SetBool(Section,TEXT("Rotate"),O.bRotate,GGameUserSettingsIni);
	GConfig->SetBool(Section,TEXT("Hints"),O.bHints,GGameUserSettingsIni);
	GConfig->SetBool(Section,TEXT("FlipFoot"),O.bFlipFoot,GGameUserSettingsIni);
	GConfig->SetBool(Section,TEXT("FlipCar"),O.bFlipCar,GGameUserSettingsIni);
	GConfig->Flush(false,GGameUserSettingsIni);
}

int FCitySettings::Count() const {return Tab==0?13:Tab==3?UE_ARRAY_COUNT(Display):4;}
FString FCitySettings::Label(int I) const {return Tab==0?Video[I]:Tab==1?Input[I]:Tab==2?CityOptions::Audio[I]:Display[I];}
bool FCitySettings::Active(int I,bool PIE) const {return Tab!=2 && !(Tab==0 && PIE && I<2);}
FString FCitySettings::Value(int I) const
{
	const auto& D=Draft;
	if(Tab==2) return TEXT("Недоступно");
	if(Tab==1)
	{
		if(I<2)return Percent(I?D.CarGain:D.FootGain);
		return Flag(I==2?D.bFlipFoot:!D.bFlipCar);
	}
	if(Tab==3) switch(I){
		case 0:return Flag(D.bHUD);case 1:return Percent(D.HUD);case 2:return Flag(D.bMap);
		case 3:return Flag(D.bRotate);case 4:return Flag(D.bHints);case 5:return Percent(D.Zoom);case 6:return Flag(D.bShowFPS);default:return Flag(D.bTeleport);}
	switch(I){
		case 0:return FString::Printf(TEXT("%d × %d"),D.Size.X,D.Size.Y);
		case 1:return Modes[D.Mode]; case 2:return Flag(D.bVsync);
		case 3:return D.Limit?FString::FromInt(D.Limit):TEXT("Без лимита");
		case 4:return Levels[Preset(D)];case 5:return D.Scale>0?Percent(D.Scale*.01f):FString(TEXT("Авто"));
		default:return Levels[D.Quality[I-6]];}
}

void FCitySettings::Adjust(int I,int Step)
{
	auto& D=Draft;
	if(Tab==1)
	{
		if(I<2){auto& V=I?D.CarGain:D.FootGain; V=FMath::Clamp(V+Step*.1f,.25f,3.5f);}
		else {bool& V=I==2?D.bFlipFoot:D.bFlipCar;V=!V;}
	}
	if(Tab==3) switch(I){
		case 0:D.bHUD=!D.bHUD; break;case 1:D.HUD=FMath::Clamp(D.HUD+Step*.05f,.65f,1.4f);break;
		case 2:D.bMap=!D.bMap;break;case 3:D.bRotate=!D.bRotate;break;case 4:D.bHints=!D.bHints;break;
		case 5:D.Zoom=FMath::Clamp(D.Zoom+Step*.1f,.5f,2.f);break;
		case 6:D.bShowFPS=!D.bShowFPS;break;
#if !UE_BUILD_SHIPPING
		case 7:D.bTeleport=!D.bTeleport;break;
#endif
	}
	if(Tab!=0)return;
	switch(I){
	case 0:D.Size=Cycle<FIntPoint>(D.Size,{{1024,768},{1280,720},{1440,900},{1600,900},{1920,1080},{2560,1440}},Step); break;
	case 1:D.Mode=(D.Mode+Step+3)%3;break;
	case 2:D.bVsync=!D.bVsync; break;
	case 3:D.Limit=Cycle<int>(D.Limit,{0,30,45,60,90,120},Step);break;
	case 4:{
		int Q=Cycle<int>(Preset(D),{0,1,2,3,5},Step);
		FCityOptions Mac;
		for(int N=0;N<10;N++)D.Quality[N]=Q==5?Mac.Quality[N]:Q;
		D.Scale=Q==5?75:Q==0?50:Q==1?67:100;
		break;}
	case 5:D.Scale=FMath::Clamp((D.Scale>0?D.Scale:100)+Step*5,50,100);break;
	default: D.Quality[I-6]=FMath::Clamp(D.Quality[I-6]+Step,0,3);break;
	}
}
void FCitySettings::Defaults()
{
	const FCityOptions Default;
	switch (Tab)
	{
	case 0:
		Draft.Size=Default.Size; Draft.Mode=Default.Mode; Draft.Limit=Default.Limit;
		Draft.Scale=Default.Scale; Draft.bVsync=Default.bVsync;
		FMemory::Memcpy(Draft.Quality,Default.Quality,sizeof(Default.Quality));
		break;
	case 1:
		Draft.FootGain=Default.FootGain; Draft.CarGain=Default.CarGain;
		Draft.bFlipFoot=Default.bFlipFoot; Draft.bFlipCar=Default.bFlipCar;
		break;
	case 3:
		Draft.HUD=Default.HUD; Draft.Zoom=Default.Zoom; Draft.bHUD=Default.bHUD;
		Draft.bMap=Default.bMap; Draft.bRotate=Default.bRotate; Draft.bHints=Default.bHints;
		Draft.bShowFPS=Default.bShowFPS; Draft.bTeleport=Default.bTeleport;
		break;
	}
}
void FCitySettings::Apply(bool PIE)
{
	if(PIE){Draft.Mode=Current.Mode;Draft.Size=Current.Size;}
	if(Current.Mode!=Draft.Mode||Current.Size!=Draft.Size)
	{
		VideoMode(Draft);Deadline=FPlatformTime::Seconds()+15;return;
	}
	Confirm();
}
void FCitySettings::Confirm()
{
	auto* G=UGameUserSettings::GetGameUserSettings();
	if(Deadline)G->ConfirmVideoMode();
	Deadline=0;
	const auto& Q=Draft.Quality;
	if (Draft.Limit!=Current.Limit || Draft.bVsync!=Current.bVsync || Draft.Scale!=Current.Scale ||
		FMemory::Memcmp(Q,Current.Quality,sizeof(Q))!=0)
	{
		G->SetVSyncEnabled(Draft.bVsync);G->SetFrameRateLimit(Draft.Limit);
		G->SetShadowQuality(Q[0]);G->SetTextureQuality(Q[1]);G->SetGlobalIlluminationQuality(Q[2]);
		G->SetReflectionQuality(Q[3]);G->SetAntiAliasingQuality(Q[4]);G->SetViewDistanceQuality(Q[5]);
		G->SetPostProcessingQuality(Q[6]);G->SetVisualEffectQuality(Q[7]);G->SetFoliageQuality(Q[8]);G->SetShadingQuality(Q[9]);
		if(Draft.Scale>0)G->SetResolutionScaleValueEx(Draft.Scale);
		G->ApplyNonResolutionSettings();
	}
	G->SaveSettings();Current=Draft;Save();
}
void FCitySettings::Cancel()
{
	if (Deadline)
	{
		VideoMode(Current);
		auto* G=UGameUserSettings::GetGameUserSettings();
		G->ConfirmVideoMode();
		G->SaveSettings();
		Deadline=0;
	}
	Draft=Current;
}
