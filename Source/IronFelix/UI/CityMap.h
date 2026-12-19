#pragma once
#include "CoreMinimal.h"

struct FCityPoint
{
	FVector2D Pos;
	FString Name, Note;
	bool bLandmark=false;
};
struct FCityStreet
{
	FVector2D A,B;
	FString Name;
};
struct FCityMap
{
	// North up. Map units are metres, X east and Y south.
	static FVector2D ToMap(FVector P) {return {P.Y*.01,-P.X*.01};}
	TArray<FCityPoint> Points;
	TArray<FCityStreet> Streets;
	TOptional<FVector2D> Destination;
	FVector2D Center=FVector2D::ZeroVector, Origin=FVector2D::ZeroVector;
	double Span=2560., Zoom=1.;
	int Selection=INDEX_NONE;
	void Load();
	FString Place(FVector2D P) const;
	void Pan(FVector2D Delta);
	void Magnify(double Factor,FVector2D Anchor);
	void Select(FVector2D P,double Radius);
};
