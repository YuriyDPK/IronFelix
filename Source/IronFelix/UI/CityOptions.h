#pragma once
#include "CoreMinimal.h"

struct FCityOptions
{
	FIntPoint Size = {1280,720};
	int Mode=2, Limit=0, Scale=75, Quality[10]={1,2,1,1,2,2,2,2,2,2};
	float FootGain=1.65f, CarGain=1.f, HUD=1.f, Zoom=1.f;
	bool bFlipFoot=false, bFlipCar=false, bVsync=false;
	bool bMap=true, bRotate=true, bHints=true, bHUD=true, bShowFPS=false;
};

class FCitySettings
{
public:
	FCityOptions Current, Draft;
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
