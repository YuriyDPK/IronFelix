#include "CityDraw.h"

void UIronScreen::PaintMap(FCityDraw& D,bool Mini) const
{
	using A=ECityAction;
	const auto& M=UI->Map;
	const double Side=D.W-378;
	const double Radius=108;
	const double Angle=Mini && UI->Settings.Current.bRotate ? UI->Heading : 0;
	const FVector2D Mid=Mini?FVector2D(159,D.H-157):FVector2D(Side*.5,D.H*.5);
	const FVector2D Origin=Mini?UI->Position:M.Center;
	const double Scale=Mini?Radius/UI->MiniRange:D.H*M.Zoom/M.Span;
	auto Project=[&](FVector2D P){return Mid+(P-Origin).GetRotated(-Angle)*Scale;};
	auto Sample=[&](FVector2D P)->FPrintUV
	{
		return {P,FVector2D(.5,.5)+(Origin+(P-Mid).GetRotated(Angle)/Scale-M.Origin)/M.Span};
	};
	auto Inside=[&](FVector2D P)
	{
		return Mini?(P-Mid).Size()<Radius-9:P.X>=0 && P.X<Side && P.Y>=0 && P.Y<D.H;
	};
	TArray<FPrintUV> V;
	if (Mini)
	{
		D.Dot(Mid,134,D.Ink.CopyWithNewOpacity(.91),72);
		D.Dot(Mid,110,D.Paper,72);
		for(int I=0;I<72;I++) V.Add(Sample(Mid+FVector2D(0,-Radius).GetRotated(I*5.)));
		const TCHAR* Letters[]={TEXT("С"),TEXT("В"),TEXT("Ю"),TEXT("З")};
		for(int I=0;I<4;I++)
		{
			auto P=Mid+FVector2D(0,-121).GetRotated(I*90.-Angle);
			D.Text(Letters[I],P.X,P.Y,17,I?D.Paper:FLinearColor(1,.26,.17),true,.5);
		}
	}
	else
	{
		MapMid=Mid; Pixels=Scale;
		D.Rect(0,0,D.W,D.H,D.Paper);
		V={Sample({0,0}),Sample({Side,0}),Sample({Side,D.H}),Sample({0,D.H})};
	}
	D.Shape(V,FLinearColor::White,&Print);
	TArray<FBox2D> Labels;
	for(int I=0;I<M.Points.Num();I++)
	{
		const auto& Site=M.Points[I];
		FVector2D P=Project(Site.Pos);
		if(!Inside(P))continue;
		if(Site.bLandmark)
		{
			D.Dot(P,Mini?5:10,M.Selection==I?D.Red:D.Ink);
			D.Dot(P,Mini?2:4,D.Paper);
		}
		if(Mini || (!Site.bLandmark && M.Zoom<1.6))continue;
		const double Width=FMath::Min(246,Site.Name.Len()*10+20);
		FBox2D B({P.X-Width*.5,P.Y-41},{P.X+Width*.5,P.Y-13});
		if(B.Min.X<0 || B.Max.X>Side || Labels.ContainsByPredicate([&](auto& Other){return Other.Intersect(B);}))continue;
		Labels.Add(B);
		D.Rect(B.Min.X,B.Min.Y,Width,28,D.Paper.CopyWithNewOpacity(.91));
		D.Text(Site.Name,P.X,P.Y-27,17,D.Ink,Site.bLandmark,.5,Width-10);
	}
	for(const auto& Pair:UI->Markers)
	{
		auto P=Project(Pair.Value.Pos);
		if(!Inside(P))continue;
		D.Rect(P.X-4,P.Y-4,8,8,D.Red);
		if(!Mini)D.Text(Pair.Value.Name,P.X,P.Y+20,17,D.Ink,true,.5);
	}
	if(M.Destination)
	{
		FVector2D P=Project(*M.Destination);
		if(Mini && !Inside(P))P=Mid+(P-Mid).GetSafeNormal()*(Radius-10);
		if(Mini || Inside(P))
		{
			D.Dot(P,Mini?9:13,D.Paper); D.Dot(P,Mini?7:10,D.Red); D.Dot(P,3,D.Paper);
		}
	}
	auto Here=Project(UI->Position);
	if(Inside(Here))
	{
		D.Dot(Here,16,D.Paper);
		auto Vertex=[&](double X,double Y)->FPrintUV{return {Here+FVector2D(X,Y).GetRotated(UI->Heading-Angle),{0,0}};};
		D.Shape({Vertex(0,-16),Vertex(11,10),Vertex(-11,10)},D.Red);
	}
	if(Mini)return;
	const double X=Side+29;
	D.Rect(Side,0,378,D.H,D.Ink);
	D.Rect(X,49,46,8,D.Red);
	D.Text(TEXT("ПЕТРОГРАД"),X,101,47,D.Paper,true);
	D.Text(TEXT("ПЛАН ГОРОДА    /    XII   1917"),X,148,19,D.Muted,true);
	D.Rect(X,183,318,1,D.Muted);
	if(M.Points.IsValidIndex(M.Selection))
	{
		const auto& Site=M.Points[M.Selection];
		D.Text(Site.Name,X,231,29,D.Paper,true,0,320);
		TArray<FString> Words;
		Site.Note.ParseIntoArrayWS(Words);
		FString Line;
		double Y=277;
		for(const FString& Word:Words)
		{
			if(Line.Len()+Word.Len()>28){D.Text(Line,X,Y,20,D.Muted);Line.Reset(); Y+=27;}
			Line+=Word+TEXT(" ");
		}
		D.Text(Line,X,Y,20,D.Muted);
		D.Button(A::Target,TEXT("Поставить метку"),X,373,316,49,0,true);
	}
	else
	{
		D.Text(TEXT("ВЫ БЛИЗ"),X,221,17,D.Muted,true);
		D.Text(UI->Place,X,257,25,D.Paper,true,0,315);
		D.Text(TEXT("Нажмите на чёрный знак,"),X,321,20,D.Paper);
		D.Text(TEXT("чтобы узнать о здании."),X,349,20,D.Paper);
		D.Text(TEXT("Щелчок по плану ставит метку."),X,394,19,D.Muted);
	}
	if(M.Destination)
	{
		D.Dot({X+9,478},9,D.Red);
		D.Text(FString::Printf(TEXT("До метки    %d м"),FMath::RoundToInt32((*M.Destination-UI->Position).Size())),X+30,478,23,D.Paper,true);
		D.Button(A::Clear,TEXT("Снять метку    /    ПКМ"),X,511,319,45,0,false,true,20);
	}
	D.Text(TEXT("Тяните план мышью"),X,D.H-277,19,D.Muted);
	D.Text(TEXT("Колесо меняет масштаб"),X,D.H-247,19,D.Muted);
	D.Button(A::Zoom,TEXT("−                 Масштаб                  +"),X,D.H-202,318,43,0,true,true,19);
	D.Button(A::Center,TEXT("C     К персонажу"),X,D.H-151,318,43);
	D.Button(A::Back,TEXT("M    Закрыть карту"),X,D.H-97,318,43);
	D.Text(TEXT("© OpenStreetMap contributors  /  ODbL"),X,D.H-21,15,D.Muted);
	const double Metres=M.Zoom<3?200:M.Zoom<8?100:25;
	D.Rect(24,D.H-62,Metres*Scale+30,45,D.Paper);
	D.Text(FString::Printf(TEXT("%.0f м"),Metres),39,D.H-46,16,D.Ink,true);
	D.Rect(39,D.H-31,Metres*Scale,3,D.Ink);
}
