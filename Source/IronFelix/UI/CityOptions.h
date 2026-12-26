#pragma once
#include "CoreMinimal.h"

enum class EPlanLayer : uint8 { Streets, Landmarks, Districts, Icons, Markers, Count };
struct FPlanLayers
{
	static constexpr int32 Count=int32(EPlanLayer::Count);
	static constexpr int32 All=(1<<Count)-1;
	int32 Flags=All;
	bool Has(EPlanLayer Layer) const { return (Flags & (1<<int32(Layer)))!=0; }
	void Toggle(int32 Row)
	{
		if (Row==Count) Flags=Flags?0:All;
		else if (Row>=0 && Row<Count) Flags^=1<<Row;
	}
};

struct FCityOptions
{
	FIntPoint Size = {1280,720};
	int Mode=2, Limit=0, Scale=75, Quality[10]={1,2,1,1,2,2,2,2,2,2};
	float FootGain=1.65f, CarGain=1.f, HUD=1.f, Zoom=1.f;
	bool bFlipFoot=false, bFlipCar=false, bVsync=false;
	bool bTeleport=!UE_BUILD_SHIPPING;
	bool bMap=true, bRotate=true, bHints=true, bHUD=true, bShowFPS=false;
};

class FCitySettings
{
public:
	FCityOptions Current, Draft;
	FPlanLayers Layers;
	void ToggleLayer(int32 Row);
	int Tab=0;
	double Deadline=0;
	void Load();
	void Adjust(int Index,int Step);
	void Defaults();
	void Apply(bool bPIE);
	void Confirm();
	void Cancel();
	int Count() const;
	FString Label(int Index) const;
	FString Value(int Index) const;
	bool Active(int Index,bool bPIE) const;
private:
	void Save();
};
