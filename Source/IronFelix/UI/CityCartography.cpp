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
	// One camera basis for the entire map, including the circular atlas crop.
	double Sin,Cos;
	FMath::SinCos(&Sin,&Cos,FMath::DegreesToRadians(Angle));
	auto Project=[&](FVector2D P)
	{
		const auto V=P-Origin;
		return Mid+FVector2D(V.X*Cos+V.Y*Sin,V.Y*Cos-V.X*Sin)*Scale;
	};
	auto Sample=[&](FVector2D P)->FPrintUV
	{
		const auto V=P-Mid;
		return {P,FVector2D(.5,.5)+(Origin+FVector2D(V.X*Cos-V.Y*Sin,V.Y*Cos+V.X*Sin)/Scale-M.Origin)/M.Span};
	};
	auto Inside=[&](FVector2D P)
	{
		return Mini?(P-Mid).Size()<Radius-9:P.X>=0 && P.X<Side && P.Y>=0 && P.Y<D.H;
	};
	TArray<FPrintUV> V;
	V.Reserve(Mini?72:4);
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
	const auto& Layers=UI->Settings.Layers;
	const bool Icons=Mini || Layers.Has(EPlanLayer::Icons);
	const bool Markers=Mini || Layers.Has(EPlanLayer::Markers);
	const FVector2D Here=Project(UI->Position);
	TArray<FBox2D> Taken;
	auto Reserve=[&](FVector2D P,double R)
	{
		Taken.Emplace(P-FVector2D(R,R),P+FVector2D(R,R));
	};
	if(!Mini)
	{
		Reserve(Here,18);
		Taken.Emplace(FVector2D(0,D.H-68),FVector2D(210,D.H));
		if(Markers && M.Destination) Reserve(Project(*M.Destination),14);
	}
	for(int I=0;I<M.Points.Num() && Icons;++I)
	{
		const auto& Site=M.Points[I];
		if(!Site.bLandmark) continue;
		if(Mini && (Site.Pos-Origin).SizeSquared()>FMath::Square(UI->MiniRange)) continue;
		const auto P=Project(Site.Pos);
		if(!Inside(P))continue;
		const double R=Mini?5:M.Zoom<2?6:9;
		D.Dot(P,R,M.Selection==I?D.Red:D.Ink);
		D.Dot(P,R*.4,D.Paper);
		if(!Mini) Reserve(P,R+1);
	}
	auto Label=[&](const FString& Text,FVector2D P,int Font,bool Bold)
	{
		if(Mini || !Inside(P))return false;
		const double W=FMath::Min(300.,Text.Len()*Font*.65+20);
		FBox2D B(P-FVector2D(W*.5,Font*.5+7),P+FVector2D(W*.5,Font*.5+7));
		if(B.Min.X<4 || B.Min.Y<4 || B.Max.X>Side-4 || B.Max.Y>D.H-4 ||
			Taken.ContainsByPredicate([&](const FBox2D& Other){return Other.Intersect(B);}))return false;
		Taken.Add(B.ExpandBy(3.));
		D.Rect(B.Min.X,B.Min.Y,W,B.GetSize().Y,D.Paper.CopyWithNewOpacity(.91f));
		D.Text(Text,P.X,P.Y,Font,D.Ink,Bold,.5,W-10);
		return true;
	};
	if(Markers)for(const auto& Pair:UI->Markers)
	{
		auto P=Project(Pair.Value.Pos);
		if(!Inside(P))continue;
		D.Rect(P.X-4,P.Y-4,8,8,D.Red);
		Label(Pair.Value.Name,P+FVector2D(0,22),17,true);
	}
	if(!Mini)
	{
		if(Layers.Has(EPlanLayer::Districts) && M.Zoom<7)
			for(const auto& Site:M.Districts) Label(Site.Name.ToUpper(),Project(Site.Pos),21,true);
		TSet<FString> Printed;
		if(Layers.Has(EPlanLayer::Landmarks))
		{
			for(int Pass=0;Pass<2;++Pass) for(int I=0;I<M.Points.Num();++I)
			{
				const auto& Site=M.Points[I];
				if((Pass==0)!=(I==M.Selection) || (Pass && M.Zoom<(Site.bLandmark?1.45:2.4)))continue;
				if(M.RoadNames.Contains(Site.Name))continue;
				if(!Printed.Contains(Site.Name) && Label(Site.Name,Project(Site.Pos)-FVector2D(0,Icons && Site.bLandmark?28:0),17,Site.bLandmark))
					Printed.Add(Site.Name);
			}
		}
		if(Layers.Has(EPlanLayer::Streets) && M.Zoom>=2.)
		{
			for(const auto& S:M.Streets)
			{
				if(Printed.Contains(S.Name) || S.Name.IsEmpty()) continue;
				const FVector2D Delta=S.B-S.A;
				if(Delta.Size()*Scale<42 && M.Zoom<6)continue;
				const auto Point=S.A+Delta*FMath::Clamp(((M.Center-S.A)|Delta)/FMath::Max(.001,Delta.SizeSquared()),.18,.82);
				if(Label(S.Name,Project(Point),16,false)) Printed.Add(S.Name);
			}
		}
	}
	if(Markers && M.Destination)
	{
		FVector2D P=Project(*M.Destination);
		if(Mini && !Inside(P))P=Mid+(P-Mid).GetSafeNormal()*(Radius-10);
		if(Mini || Inside(P))
		{
			D.Dot(P,Mini?9:13,D.Paper); D.Dot(P,Mini?7:10,D.Red); D.Dot(P,3,D.Paper);
		}
	}
	if(Inside(Here))
	{
		D.Dot(Here,16,D.Paper);
		auto Vertex=[&](double X,double Y)->FPrintUV{return {Here+FVector2D(X,Y).GetRotated(UI->Heading-Angle),{0,0}};};
		D.Shape({Vertex(0,-16),Vertex(11,10),Vertex(-11,10)},D.Red);
	}
	if(Mini)return;
	const double X=Side+29;
	D.Rect(Side,0,378,D.H,D.Ink);
	D.Rect(X,28,44,6,D.Red);
	D.Text(TEXT("ПЕТРОГРАД"),X,67,40,D.Paper,true);
	D.Text(TEXT("ПЛАН ГОРОДА    /    XII   1917"),X,105,17,D.Muted,true);
	const bool Selected=M.Points.IsValidIndex(M.Selection);
	if(Selected)
	{
		const auto& Site=M.Points[M.Selection];
		D.Text(Site.Name,X,151,25,D.Paper,true,0,320);
		TArray<FString> Words;
		Site.Note.ParseIntoArrayWS(Words);
		FString Line;
		double Y=189;
		for(const FString& Word:Words)
		{
			if(!Line.IsEmpty() && Line.Len()+Word.Len()>32){D.Text(Line,X,Y,17,D.Muted,false,0,317);Line.Reset(); Y+=21;}
			Line+=Word+TEXT(" ");
		}
		D.Text(Line,X,Y,17,D.Muted,false,0,317);
		D.Button(A::Target,TEXT("Поставить метку"),X,255,318,37,0,false,true,19);
	}
	else
	{
		D.Text(UI->Place,X,151,24,D.Paper,true,0,318);
		D.Text(TEXT("Щелчок по плану ставит метку."),X,194,18,D.Muted);
		D.Text(TEXT("Тяните план для перемещения."),X,220,18,D.Muted);
		if(M.Destination)
			D.Button(A::Clear,FString::Printf(TEXT("Снять метку    /    %d м"),FMath::RoundToInt32((*M.Destination-UI->Position).Size())),X,255,318,37,0,false,true,19);
	}
	if(UI->Settings.Current.bTeleport)
	{
		const bool Enabled=!UI->TravelPending() && (Selected || M.Destination.IsSet());
		D.Button(A::Teleport,UI->TravelPending()?TEXT("Загрузка района…"):TEXT("Телепортироваться"),X,300,318,45,0,Enabled,Enabled,21);
		D.Text(UI->TravelMessage,X,365,17,D.Paper,false,0,320);
	}
	D.Rect(X,389,318,1,D.Muted);
	D.Text(TEXT("СЛОИ ПЛАНА"),X,412,16,D.Muted,true);
	const TCHAR* Names[]={TEXT("Названия улиц"),TEXT("Достопримечательности"),TEXT("Названия районов"),TEXT("Знаки достопримечательностей"),TEXT("Пользовательские метки")};
	for(int I=0;I<FPlanLayers::Count;++I)
	{
		const double Y=430+I*37;
		D.Button(A::Layer,Names[I],X,Y,318,36,I,false,true,17);
		D.Dot({X+305,Y+18},6,D.Paper);
		D.Dot({X+305,Y+18},Layers.Has(EPlanLayer(I))?5:4,Layers.Has(EPlanLayer(I))?D.Red:D.Ink);
	}
	D.Button(A::Layer,Layers.Flags?TEXT("Скрыть все подписи"):TEXT("Показать все подписи"),X,628,318,41,FPlanLayers::Count,false,true,19);
	D.Rect(X,687,318,1,D.Muted);
	D.Button(A::Zoom,TEXT("−                 Масштаб                  +"),X,D.H-202,318,43,0,true,true,19);
	D.Button(A::Center,TEXT("C     К персонажу"),X,D.H-151,318,43);
	D.Button(A::Back,TEXT("M    Закрыть карту"),X,D.H-97,318,43);
	D.Text(TEXT("© OpenStreetMap contributors  /  ODbL"),X,D.H-21,15,D.Muted);
	const double Metres=M.Zoom<3?200:M.Zoom<8?100:25;
	D.Rect(24,D.H-62,Metres*Scale+30,45,D.Paper);
	D.Text(FString::Printf(TEXT("%.0f м"),Metres),39,D.H-46,16,D.Ink,true);
	D.Rect(39,D.H-31,Metres*Scale,3,D.Ink);
}
