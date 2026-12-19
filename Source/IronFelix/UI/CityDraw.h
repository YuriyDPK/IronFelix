#pragma once
#include "IronScreen.h"
#include "Rendering/DrawElements.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/SlateRenderer.h"
#include "Fonts/FontMeasure.h"
#include "Styling/CoreStyle.h"

struct FPrintUV { FVector2D Pos, UV; };
class FCityDraw
{
public:
	const UIronScreen& S;
	const FGeometry& G;
	FSlateWindowElementList& List;
	int Layer;
	double U,W,H;
	FLinearColor Ink,Paper,Red,Muted;
	const FSlateBrush* White;
	FCityDraw(const UIronScreen& Screen,const FGeometry& Geometry,FSlateWindowElementList& Out,int L,double Scale):
	S(Screen),G(Geometry),List(Out),Layer(L),U(Scale),W(G.GetLocalSize().X/U),H(G.GetLocalSize().Y/U),
	Ink(S.Ink),Paper(S.Paper),Red(S.Accent),Muted(FLinearColor::FromSRGBColor(FColor(181,170,145))),
	White(FCoreStyle::Get().GetBrush(TEXT("WhiteBrush"))){}
	FPaintGeometry Box(double X,double Y,double Width,double Height)
	{
		return G.ToPaintGeometry(FVector2f(Width*U,Height*U),FSlateLayoutTransform(FVector2f(X*U,Y*U)));
	}
	void Rect(double X,double Y,double Width,double Height,FLinearColor C)
	{
		FSlateDrawElement::MakeBox(List,++Layer,Box(X,Y,Width,Height),White,ESlateDrawEffect::None,C);
	}
	void Text(const FString& Value,double X,double Y,double Size,FLinearColor Color,bool Heavy=false,double Align=0,double Max=0)
	{
		if(Value.IsEmpty())return;
		auto Font=FCoreStyle::GetDefaultFontStyle(Heavy?TEXT("Bold"):TEXT("Regular"),12);
		Font.Size=FMath::Max(1.,Size*U*.75);
		auto Measure=FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
		FVector2D Ext=Measure->Measure(Value,Font);
		if(Max>0 && Ext.X>Max*U){Font.Size*=Max*U/Ext.X;Ext=Measure->Measure(Value,Font);}
		FSlateDrawElement::MakeText(List,++Layer,Box(X-Align*Ext.X/U,Y-Ext.Y/U*.5,Ext.X/U+4,Ext.Y/U+2),Value,Font,ESlateDrawEffect::None,Color);
	}
	void Shape(const TArray<FPrintUV>& V,FLinearColor C,const FSlateBrush* Brush=nullptr)
	{
		TArray<FSlateVertex> Vertices;
		TArray<SlateIndex> Indices;
		Vertices.Reserve(V.Num());
		for(const auto& P:V)
		{
			int I=Vertices.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(G.GetAccumulatedRenderTransform(),
				FVector2f(P.Pos*U),FVector2f(P.UV),C.ToFColor(true)));
			if(I>=2){Indices.Add(0);Indices.Add(I-1);Indices.Add(I);}
		}
		auto Handle=FSlateApplication::Get().GetRenderer()->GetResourceHandle(Brush?*Brush:*White,FVector2f(256,256),1.f);
		FSlateDrawElement::MakeCustomVerts(List,++Layer,Handle,Vertices,Indices,nullptr,0,0);
	}
	void Dot(FVector2D Center,double R,FLinearColor C,int Steps=18)
	{
		TArray<FPrintUV> V;
		for(int I=0;I<Steps;I++) V.Add({Center+FVector2D(R,0).GetRotated(360.*I/Steps),{0,0}});
		Shape(V,C);
	}
	void Button(ECityAction Action,const FString& Name,double X,double Y,double Width,double Height,int Id=0,bool Chosen=false,bool Enabled=true,double Size=23)
	{
		FBox2D B({X,Y},{X+Width,Y+Height});
		const bool Hot=Enabled && B.IsInside(S.Cursor);
		if(Enabled) S.Hits.Add({B,Action,Id});
		if(Hot||Chosen) Rect(X,Y,Width,Height,Hot?Red:Paper);
		Text(Name,X+14,Y+Height*.5,Size,!Enabled?Paper.CopyWithNewOpacity(.42f):Chosen&&!Hot?Ink:Paper,true,0,Width-25);
	}
};
