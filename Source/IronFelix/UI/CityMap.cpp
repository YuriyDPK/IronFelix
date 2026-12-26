#include "CityMap.h"
#include "Misc/Base64.h"
#include "Misc/Compression.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

void FCityMap::Load()
{
	FString Data;
	TSharedPtr<FJsonObject> Root;
	if (!FFileHelper::LoadFileToString(Data,*(FPaths::ProjectContentDir()/TEXT("Cartography/Atlas.json"))) ||
		!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Data),Root) || !Root.IsValid())
	{
		UE_LOG(LogTemp,Error,TEXT("City atlas unavailable"));
		return;
	}
	Span=Root->GetNumberField(TEXT("span"));
	const auto& O=Root->GetArrayField(TEXT("origin"));
	Origin=FVector2D(O[0]->AsNumber(),O[1]->AsNumber());
	Points.Reset(); Streets.Reset(); RoadNames.Reset(); Districts.Reset(); Blocked.Reset();
	const TArray<TSharedPtr<FJsonValue>>* Areas=nullptr;
	if (Root->TryGetArrayField(TEXT("districts"),Areas))
	{
		for (const auto& Area:*Areas)
		{
			const auto& V=Area->AsArray();
			Districts.Add(FCityPoint{{V[0]->AsNumber(),V[1]->AsNumber()},V[2]->AsString(),{},false});
		}
	}
#if !UE_BUILD_SHIPPING
	FString Encoded;
	TArray<uint8> Packed;
	if (Root->TryGetNumberField(TEXT("maskSize"),Resolution) && Resolution>0 && Resolution<=16384 && Resolution%8==0 &&
		Root->TryGetStringField(TEXT("blocked"),Encoded) && FBase64::Decode(Encoded,Packed))
	{
		Blocked.SetNumUninitialized(Resolution*Resolution/8);
		if (!FCompression::UncompressMemory(NAME_Zlib,Blocked.GetData(),Blocked.Num(),Packed.GetData(),Packed.Num()))
			Blocked.Reset();
	}
#endif
	for (const auto& Item:Root->GetArrayField(TEXT("points")))
	{
		const auto& V=Item->AsArray();
		Points.Add(FCityPoint{{V[0]->AsNumber(),V[1]->AsNumber()},V[2]->AsString(),V[3]->AsString(),!V[3]->AsString().IsEmpty()});
	}
	for (const auto& Item:Root->GetArrayField(TEXT("roads")))
	{
		const auto& V=Item->AsArray();
		RoadNames.Add(V[0]->AsString());
		Streets.Add(FCityStreet{{V[1]->AsNumber(),V[2]->AsNumber()},{V[3]->AsNumber(),V[4]->AsNumber()},V[0]->AsString()});
	}
}
FString FCityMap::Place(FVector2D P) const
{
	double Best=35.;
	FString Result;
	for (const auto& S:Streets)
	{
		const FVector2D V=S.B-S.A;
		double T=FMath::Clamp(((P-S.A)|V)/FMath::Max(.001,V.SizeSquared()),0.,1.);
		double D=(P-S.A-T*V).Size();
		if (D<Best) {Best=D;Result=S.Name;}
	}
	if (!Result.IsEmpty()) return Result;
	Best=155;
	for (const auto& Site:Points)
	{
		const double D=(P-Site.Pos).Size();
		if (D<Best) {Best=D;Result=Site.Name;}
	}
	return Result.IsEmpty()?TEXT("Петроград"):Result;
}
void FCityMap::Pan(FVector2D Delta)
{
	Center+=Delta;
	for (int i=0;i<2;++i) Center[i]=FMath::Clamp(Center[i],Origin[i]-Span*.5,Origin[i]+Span*.5);
}
void FCityMap::Magnify(double Factor,FVector2D Anchor)
{
	const double Old=Zoom;
	Zoom=FMath::Clamp(Zoom*Factor,1.,19.);
	Pan((Anchor-Center)*(1.-Old/Zoom));
}
bool FCityMap::IsOpen(FVector2D Point) const
{
	if (Blocked.IsEmpty() || Point.ContainsNaN() || Span<=0) return false;
	const FVector2D UV=(Point-Origin)/Span+FVector2D(.5,.5);
	if (UV.GetMin()<0 || UV.GetMax()>=1) return false;
	const int32 Bit=FMath::FloorToInt(UV.Y*Resolution)*Resolution+FMath::FloorToInt(UV.X*Resolution);
	return !(Blocked[Bit/8] & (128>>(Bit%8)));
}

void FCityMap::Select(FVector2D P,double Radius,bool bIcons)
{
	Selection=INDEX_NONE;
	for (int i=0;i<Points.Num();i++)
	{
		const double D=(Points[i].Pos-P).Size();
		if (bIcons && Points[i].bLandmark && D<Radius){Selection=i;Radius=D;}
	}
	if (Selection==INDEX_NONE && (P-Origin).GetAbsMax()<=Span*.5) Destination=P;
}
