#include "CityDraw.h"
#include "Brushes/SlateDynamicImageBrush.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"

namespace
{
	using A=ECityAction;
	using P=ECityPage;
	const FLinearColor Night=FLinearColor::FromSRGBColor(FColor(14,18,22));
	const FLinearColor Vermilion=FLinearColor::FromSRGBColor(FColor(227,53,43));
	const FLinearColor Brass=FLinearColor::FromSRGBColor(FColor(218,189,136));

	void Fade(FCityDraw& D,double X,double Y,double W,double H,float From,float To,bool Down=false)
	{
		TArray<FSlateGradientStop> Stops;
		Stops.Emplace(FVector2f::ZeroVector,Night.CopyWithNewOpacity(From));
		Stops.Emplace(FVector2f(W*D.U,H*D.U),Night.CopyWithNewOpacity(To));
		FSlateDrawElement::MakeGradient(D.List,++D.Layer,D.Box(X,Y,W,H),MoveTemp(Stops),Down?Orient_Horizontal:Orient_Vertical);
	}

	void Stroke(FCityDraw& D,double X,double Y,TArray<FVector2D> Points,FLinearColor C,double Weight=2.)
	{
		TArray<FVector2f> Line;
		for (auto Pnt:Points) Line.Add(FVector2f((Pnt+FVector2D(X,Y))*D.U));
		FSlateDrawElement::MakeLines(D.List,++D.Layer,D.G.ToPaintGeometry(),Line,ESlateDrawEffect::None,C,true,Weight*D.U);
	}

	void Icon(FCityDraw& D,A Action,double X,double Y,FLinearColor C)
	{
		auto Line=[&](TArray<FVector2D> Pts){ Stroke(D,X,Y,MoveTemp(Pts),C,2.1); };
		switch(Action)
		{
		case A::Resume: case A::NewGame:
			D.Shape({{{X-7,Y-11},{}},{{X+10,Y},{}},{{X-7,Y+11},{}}},C);break;
		case A::Map:
			Line({{-12,10},{-12,-9},{-4,-12},{4,-8},{12,-11},{12,8},{4,11},{-4,7},{-12,10}});
			Line({{-4,-12},{-4,7}});Line({{4,-8},{4,11}});break;
		case A::Settings:
			for(int I=-1;I<=1;++I)
			{
				double V=I*8.,K=I==0?5.:-4.;
				Line({{-12,V},{K-3,V}});Line({{K+3,V},{12,V}});
				Line({{K-3,V-3},{K+3,V-3},{K+3,V+3},{K-3,V+3},{K-3,V-3}});
			}
			break;
		case A::Controls:
			Line({{-13,-8},{13,-8},{13,8},{-13,8},{-13,-8}});
			for(int I=-2;I<=2;++I)D.Rect(X+I*5.-1,Y-4,2,2,C);
			Line({{-6,3},{6,3}});break;
		case A::Main:
			Line({{-11,0},{11,0}});Line({{-2,-9},{-11,0},{-2,9}});break;
		case A::Quit:
			Line({{0,-11},{-10,-11},{-10,11},{0,11}});
			Line({{-3,0},{12,0}});Line({{5,-7},{12,0},{5,7}});break;
		default:
			Line({{-10,-11},{10,-11},{10,11},{-10,11},{-10,-11}});
			Line({{-6,-5},{6,-5}});Line({{-6,0},{6,0}});Line({{-6,5},{2,5}});break;
		}
	}

	void Rule(FCityDraw& D,double X,double Y,double W)
	{
		D.Rect(X,Y,W,1,D.Paper.CopyWithNewOpacity(.24f));
		D.Rect(X,Y-1,46,3,Vermilion);
	}

	void ActionButton(FCityDraw& D,A Action,const TCHAR* Caption,double X,double Y,double W,bool Primary=false)
	{
		const bool Hot=D.S.Focused(Action);
		FBox2D Rect({X,Y},{X+W,Y+56});
		D.S.Hits.Add({Rect,Action,0});
		D.Rect(X,Y,W,56,Hot?D.Paper:Primary?D.Red:D.Paper.CopyWithNewOpacity(.14f));
		if(Hot) D.Rect(X,Y,5,56,Vermilion);
		D.Text(Caption,X+W*.5,Y+28,22,Hot?Night:D.Paper,true,.5,W-28);
	}

	// One Slate batch, in the same proportions as the loading poster.
	// Keep the angular outlines sharp at any window scale, without the poster background.
	void Masthead(FCityDraw& D,double X,double Y,double Width)
	{
		TArray<FSlateVertex> V;
		TArray<SlateIndex> Indices;
		V.Reserve(120);
		Indices.Reserve(210);
		auto Quad=[&](double X1,double Y1,double X2,double Y2,double X3,double Y3,double X4,double Y4,bool Red=false)
		{
			const int32 Start=V.Num();
			const FColor Color=(Red?Vermilion:D.Paper).ToFColor(true);
			for (FVector2D Pt : {FVector2D(X1,Y1),FVector2D(X2,Y2),FVector2D(X3,Y3),FVector2D(X4,Y4)})
			{
				Pt = FVector2D(X,Y) + Pt*(Width/310.);
				V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(D.G.GetAccumulatedRenderTransform(),
					FVector2f(Pt*D.U),FVector2f::ZeroVector,Color));
			}
			for (int32 I : {0,1,2,0,2,3}) Indices.Add(Start+I);
		};
		auto Bar=[&](double L,double T,double R,double B,bool Red=false)
		{
			Quad(L,T,R,T,R,B,L,B,Red);
		};
		// IR
		Bar(0,0,14,52);
		Bar(19,0,32,52);
		Quad(32,0,50,0,56,11,32,11);
		Quad(43,7,56,11,56,25,43,30);
		Quad(32,21,56,21,49,32,32,32);
		Quad(32,30,46,30,58,52,43,52);
		// ON
		Quad(60,7,73,0,73,52,60,45);
		Quad(84,0,97,7,97,45,84,52);
		Quad(60,7,67,0,90,0,97,7);
		Bar(66,6,90,11);
		Quad(60,45,97,45,90,52,67,52);
		Bar(66,41,90,46);
		Bar(102,0,114,52);
		Quad(102,0,116,0,141,52,127,52);
		Bar(129,0,141,52);
		// FE
		Bar(147,0,161,52,true);
		Quad(147,-4,190,-15,182,11,147,11,true);
		Quad(160,21,180,21,175,32,160,32,true);
		Bar(186,11,199,52);
		Quad(190,0,217,0,217,11,186,11);
		Bar(199,21,215,32);
		Bar(199,41,217,52);
		// LIX
		Bar(222,0,235,52);
		Bar(235,41,250,52);
		Bar(254,0,267,52);
		Quad(271,0,285,0,310,52,296,52);
		Quad(296,0,310,0,285,52,271,52);
		auto Handle=FSlateApplication::Get().GetRenderer()->GetResourceHandle(*D.White,FVector2f(256,256),1.f);
		FSlateDrawElement::MakeCustomVerts(D.List,++D.Layer,Handle,V,Indices,nullptr,0,0);
	}

	void KeyList(FCityDraw& D,double X,double Y,double W,double Pitch)
	{
		struct FBinding {const TCHAR* Key; const TCHAR* Tip;};
		const FBinding Rows[]={
			{TEXT("W A S D"),TEXT("Движение и вождение")},{TEXT("Caps Lock  /  Shift"),TEXT("Шаг, бег  /  спринт")},
			{TEXT("Пробел"),TEXT("Прыжок, преграда  /  тормоз")},{TEXT("E"),TEXT("Действие, сесть или выйти")},
			{TEXT("M  /  C"),TEXT("Карта  /  к персонажу")},{TEXT("Esc  /  P"),TEXT("Пауза  /  назад")},
			{TEXT("F10"),TEXT("Скрыть или вернуть HUD")},{TEXT("Tab  /  I"),TEXT("Снаряжение  /  инвентарь")},
			{TEXT("1   2   3"),TEXT("Руки, револьвер, винтовка")},{TEXT("ПКМ  /  ЛКМ"),TEXT("Прицелиться  /  выстрелить")},
			{TEXT("R  /  B"),TEXT("Перезарядить  /  перевязка")},
			{TEXT("H  /  Shift"),TEXT("Позвать лошадь  /  галоп")},
			{TEXT("F"),TEXT("Лошадь, козлы  /  слезть")}
#if !UE_BUILD_SHIPPING
			,{TEXT("V"),TEXT("Свободный полёт")}
#endif
		};
		for(const auto& Row:Rows)
		{
			D.Text(Row.Key,X,Y,20,Brass,true,0,FMath::Min(W*.35,245.));
			D.Text(Row.Tip,X+FMath::Min(W*.37,260.),Y,21,D.Paper,false,0,W*.62);
			Y+=Pitch;
		}
	}
}

void UIronScreen::PaintMenu(FCityDraw& D) const
{
	const bool Home=UI->Page==P::Title, Pause=UI->Page==P::Pause;
	const double Ease=FMath::Clamp((FPlatformTime::Seconds()-UI->ChangedAt)*5.,0.,1.);
	const double X=FMath::Clamp(D.W*.065,78.,152.);
	const double Shift=18*FMath::Square(1.-Ease);
	const double Y=D.H*.5-325;
	const double Panel=Home||Pause?X+465:X+680;
	if (UI->bTitle)
	{
		D.Rect(0,0,D.W,D.H,Night);
		// Right-align the historic print and crop only the unmodelled edge below the quai.
		const double Width=D.W-Panel+260, Left=D.W-Width;
		const double ArtW=FMath::Max(Width,D.H*1600./815.);
		const double U=.5*Width/ArtW, V=D.H/ArtW*1600./900.;
		const double Top=FMath::Max(0.,(.88-V)*.23);
		D.Shape({{{Left,0},{.5-U,Top}},{{D.W,0},{.5+U,Top}},{{D.W,D.H},{.5+U,Top+V}},{{Left,D.H},{.5-U,Top+V}}},
			FLinearColor(.91f,.86f,.79f),Canal.IsValid()?Canal.Get():&Print);
		Fade(D,Left,0,Width*.48,D.H,1,0);
		Fade(D,Left,D.H*.58,Width,D.H*.42,0,.95f,true);
		Fade(D,Left,0,Width,D.H*.21,.34f,0,true);
	}
	else
	{
		D.Rect(0,0,D.W,D.H,Night.CopyWithNewOpacity(.21f));
		D.Rect(0,0,Panel-62,D.H,Night.CopyWithNewOpacity(.94f));
		Fade(D,Panel-62,0,440,D.H,.94f,0);
		Fade(D,0,D.H-265,D.W,265,0,.88f,true);
	}
	if (Home || Pause)
	{
		const double W=411;
		if (Home) Masthead(D,X-Shift,Y+39,W);
		else D.Text(TEXT("ПАУЗА"),X-4-Shift,Y+69,90,D.Paper,true,0,W);
		D.Rect(X,Y+146,35,3,Vermilion);
		D.Text(TEXT("П Е Т Р О Г Р А Д     /     Д Е К А Б Р Ь   1 9 1 7"),X+51,Y+146,17,Brass,true,0,W-51);
		double Row=Y+(Pause?205:237);
		auto Entry=[&](A Cmd,const TCHAR* Caption)
		{
			const bool Hot=Focused(Cmd);
			const FBox2D B({X,Row},{X+W,Row+59});
			Hits.Add({B,Cmd,0});
			if (Hot)
			{
				D.Rect(X,Row,W,59,PressAction==Cmd?Brass:D.Paper);
				D.Rect(X,Row,6,59,Vermilion);
				Stroke(D,X+W-29,Row+29,{{-4,-7},{3,0},{-4,7}},Night,2.2);
			}
			else D.Rect(X,Row+59,W,1,D.Paper.CopyWithNewOpacity(.15f));
			Icon(D,Cmd,X+33,Row+29.5,Hot?D.Red:Brass);
			D.Text(Caption,X+69-Shift,Row+29,25,Hot?Night:D.Paper,true,0,W-119);
			Row+=66;
		};
		Entry(Home?A::NewGame:A::Resume,Home?TEXT("Новая игра"):TEXT("Продолжить игру"));
		if (Pause) Entry(A::Map,TEXT("Карта Петрограда"));
		Entry(A::Settings,TEXT("Настройки"));
		Entry(A::Controls,TEXT("Управление"));
		Entry(Home?A::About:A::Main,Home?TEXT("Об игре"):TEXT("В главное меню"));
		Entry(A::Quit,TEXT("Выйти из игры"));
		D.Text(Home?TEXT("↑ ↓    Выбор       Enter    Открыть"):TEXT("Esc    Продолжить       M    Карта"),X,D.H-59,19,D.Muted,true,0,W);
		const double Right=D.W-X;
		FString Subject=Home?FString(TEXT("Спас на Крови")):UI->Place;
		if(!Subject.IsEmpty())
		{
			D.Text(Subject,Right-21,D.H-86,30,D.Paper,true,1,D.W-Panel-78);
			D.Text(Home?TEXT("ЕКАТЕРИНИНСКИЙ КАНАЛ"):TEXT("ТЕКУЩЕЕ МЕСТО"),Right-21,D.H-48,16,Brass,true,1);
			D.Rect(Right-4,D.H-102,4,62,Vermilion);
		}
		return;
	}
	if (UI->Page==P::Quit || UI->Page==P::Confirm || UI->Page==P::ReturnToTitle)
	{
		const bool Video=UI->Page==P::Confirm, ToTitle=UI->Page==P::ReturnToTitle;
		const double L=(D.W-656)*.5,T=(D.H-299)*.5;
		D.Rect(0,0,D.W,D.H,Night.CopyWithNewOpacity(.54f));
		D.Rect(L,T,656,299,D.Ink);
		Rule(D,L,T+1,656);
		D.Text(Video?TEXT("Сохранить режим экрана?"):ToTitle?TEXT("Вернуться в главное меню?"):TEXT("Выйти из игры?"),L+42-Shift,T+67,40,D.Paper,true,0,572);
		FString Hint=Video?FString::Printf(TEXT("Прежний режим вернётся через %d с."),FMath::Max(0,FMath::CeilToInt32(UI->Settings.Deadline-FPlatformTime::Seconds()))):
			(UI->bTitle?FString(TEXT("Игра закроется.")):FString(TEXT("Текущая сессия будет завершена.")));
		D.Text(Hint,L+42,T+125,22,D.Muted,false,0,570);
		ActionButton(D,A::Back,Video?TEXT("Вернуть"):TEXT("Отмена"),L+42,T+197,278);
		ActionButton(D,Video?A::Accept:ToTitle?A::ConfirmMain:A::Exit,Video?TEXT("Сохранить"):ToTitle?TEXT("В меню"):TEXT("Выйти"),L+336,T+197,278,true);
		return;
	}
	const bool Keys=UI->Page==P::Controls;
	D.Text(Keys?TEXT("УПРАВЛЕНИЕ"):TEXT("ОБ ИГРЕ"),X-Shift,Y+45,55,D.Paper,true);
	Rule(D,X,Y+106,600);
	if (Keys) KeyList(D,X,Y+148,600,33);
	else
	{
		D.Text(TEXT("Петроград, декабрь 1917 года"),X,Y+179,29,D.Paper,true,0,600);
		D.Text(TEXT("Пройдите от Невского до Дворцовой площади."),X,Y+254,24,D.Paper,false,0,600);
		D.Text(TEXT("Исследуйте улицы и набережные пешком"),X,Y+295,24,D.Paper,false,0,600);
		D.Text(TEXT("или за рулём «Руссо-Балта»."),X,Y+336,24,D.Paper);
		D.Text(TEXT("План города  /  © OpenStreetMap contributors  ·  ODbL 1.0"),X,Y+491,18,D.Muted,false,0,600);
	}
	ActionButton(D,A::Back,TEXT("Назад"),X,Y+611,239);
}

void UIronScreen::PaintOptions(FCityDraw& D) const
{
	const auto& Settings=UI->Settings;
	const double W=1080, X=(D.W-W)*.5, Y=(D.H-840)*.5;
	const bool PIE=GetWorld()->IsPlayInEditor();
	D.Rect(0,0,D.W,D.H,Night);
	D.Text(TEXT("НАСТРОЙКИ"),X,Y+41,49,D.Paper,true);
	D.Text(TEXT("IRONFELIX    /    ПЕТРОГРАД"),X+W,Y+44,17,Brass,true,1);
	const TCHAR* Tabs[]={TEXT("Графика"),TEXT("Управление"),TEXT("Звук"),TEXT("Интерфейс")};
	for(int I=0;I<4;I++)
	{
		const double Left=X+I*W/4;
		const bool Hot=Focused(A::Tab,I), Selected=Settings.Tab==I;
		Hits.Add({FBox2D({Left,Y+91},{Left+W/4,Y+143}),A::Tab,I});
		D.Rect(Left,Y+91,W/4,52,Hot?D.Paper:Selected?D.Ink:D.Paper.CopyWithNewOpacity(.045f));
		D.Rect(Left,Y+140,W/4,3,Selected?Vermilion:D.Muted.CopyWithNewOpacity(.24f));
		D.Text(Tabs[I],Left+W/8,Y+116,22,Hot?Night:Selected?D.Paper:D.Muted,true,.5);
	}
	for(int I=0;I<Settings.Count();I++)
	{
		const double Top=Y+165+I*41, Middle=X+W-226;
		const bool Active=Settings.Active(I,PIE), Hot=Active && Focused(A::Adjust,I);
		const auto C=Active?D.Paper:D.Muted;
		if(Hot || I%2==0) D.Rect(X,Top,W,40,D.Paper.CopyWithNewOpacity(Hot?.115f:.027f));
		D.Text(Settings.Label(I),X+14,Top+20,21,C,false,0,585);
		D.Text(Settings.Value(I),Middle,Top+20,21,Active?Brass:C,true,.5,348);
		if(Active)
		{
			// Only the value field changes a setting. Split at the actual midpoint of its two arrows.
			const FBox2D Field({X+W-452,Top},{X+W,Top+40});
			Hits.Add({Field,A::Adjust,I,Middle});
			for (int Step : {-1,1})
			{
				const bool Over=Field.IsInside(Cursor) && ((Cursor.X<Middle)==(Step<0));
				const double CX=Middle+Step*203;
				if(Over) D.Rect(CX-21,Top+2,42,36,D.Red);
				Stroke(D,CX,Top+20,{{-3.*Step,-6},{3.*Step,0},{-3.*Step,6}},Over?D.Paper:Brass);
			}
		}
	}
	if(Settings.Tab==1) KeyList(D,X+15,Y+358,W-30,25);
	if(Settings.Tab==2) D.Text(TEXT("Регулировка звука пока недоступна."),X+14,Y+389,22,D.Muted);
	D.Text(Settings.Tab==0 && PIE?TEXT("Режим окна меняется в отдельной игре."):TEXT("↑ ↓    Выбор      ← →    Изменить      Esc    Отмена"),X,Y+725,18,D.Muted);
	Rule(D,X,Y+747,W);
	ActionButton(D,A::Back,TEXT("Отмена"),X+W-716,Y+769,190);
	if(Settings.Tab!=2) ActionButton(D,A::Defaults,TEXT("Сбросить раздел"),X+W-510,Y+769,256);
	ActionButton(D,A::Apply,TEXT("Применить"),X+W-238,Y+769,238,true);
}
