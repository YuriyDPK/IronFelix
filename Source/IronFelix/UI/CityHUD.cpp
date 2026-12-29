#include "CityDraw.h"
#include "WeaponHUD.inl"

void UIronScreen::PaintHUD(FCityDraw& D) const
{
	const auto& Options=UI->Settings.Current;
	if(UI->Inventory.IsValid() && UI->Inventory->IsOpen())
	{
		DrawLoadout(D,*UI->Inventory,Options.bHints);
		return;
	}
	const double R=D.W-38,B=D.H-35;
	const auto Shade=D.Ink.CopyWithNewOpacity(.89);
	D.Rect(R-243,32,243,38,Shade);
	D.Rect(R-5,32,5,38,D.Red);
	D.Text(TEXT("ДЕКАБРЬ   /   1917"),R-22,51,19,D.Paper,true,1);
	const double Age=FPlatformTime::Seconds()-UI->PlaceAt;
	const float Opacity=FMath::Clamp(FMath::Min(Age*3.,(5.-Age)*1.5),0.,1.);
	if(Opacity>0 && !UI->Place.IsEmpty())
	{
		D.Rect(R-342,74,342,47,Shade.CopyWithNewOpacity(.89*Opacity));
		D.Text(UI->Place,R-18,97,25,D.Paper.CopyWithNewOpacity(Opacity),true,1,307);
	}
	if(!UI->Objective.IsEmpty() || !UI->Context.IsEmpty())
	{
		D.Rect(38,32,405,78,Shade);
		D.Rect(38,32,5,78,D.Red);
		D.Text(UI->Objective,57,54,23,D.Paper,true,0,368);
		D.Text(UI->Context,57,86,19,D.Paper,false,0,368);
	}
	if(Options.bMap)PaintMap(D,true);
	if(UI->Inventory.IsValid()) DrawLoadout(D,*UI->Inventory,Options.bHints);
	if(UI->bInVehicle)
	{
		D.Rect(R-178,B-121,178,70,Shade);
		D.Rect(R-178,B-121,5,70,D.Red);
		D.Text(FString::FromInt(FMath::RoundToInt(UI->Speed)),R-74,B-86,51,D.Paper,true,1);
		D.Text(TEXT("км/ч"),R-16,B-78,21,D.Paper,true,1);
	}
	if(!Options.bHints)return;
	if(UI->Inventory.IsValid() && UI->Inventory->Traversal() && UI->Inventory->Traversal()->Active())
		return;
	const double Width=UI->bInVehicle?375:449;
	D.Rect(R-Width,B-43,Width,43,Shade);
	D.Text(UI->bInVehicle?TEXT("ПРОБЕЛ   Тормоз     /     E   Выйти     /     M   Карта"):TEXT("Tab   Снаряжение     /     ПКМ   Прицел     /     M   Карта"),R-13,B-22,18,D.Paper,true,1,Width-26);
	if(!UI->Prompt.IsEmpty() && !UI->bInVehicle)
	{
		const double X=D.W*.5-172,Y=D.H*.68;
		D.Rect(X,Y,344,74,Shade);
		D.Rect(X+11,Y+11,52,52,D.Paper);
		D.Text(TEXT("E"),X+37,Y+37,32,D.Ink,true,.5);
		D.Text(UI->ObjectName,X+80,Y+21,18,D.Muted,true,0,246);
		D.Text(UI->Prompt,X+80,Y+49,24,D.Paper,true,0,246);
	}
}
