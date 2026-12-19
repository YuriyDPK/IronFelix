#include "CityDraw.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"

namespace
{
	void KeyList(FCityDraw& D,double X,double Y,double W)
	{
		const TCHAR* Keys[]={TEXT("W A S D"),TEXT("CAPS LOCK  /  SHIFT"),TEXT("ПРОБЕЛ"),TEXT("E"),TEXT("M  /  C"),TEXT("ESC  /  P"),TEXT("F10")};
		const TCHAR* Tips[]={TEXT("Движение и вождение"),TEXT("Шаг, бег  /  спринт"),TEXT("Прыжок  /  тормоз"),TEXT("Действие, сесть или выйти"),TEXT("План  /  к персонажу"),TEXT("Пауза  /  назад"),TEXT("Скрыть или вернуть HUD")};
		for(int I=0;I<7;I++)
		{
			D.Text(Keys[I],X,Y+I*40,20,D.Muted,true);
			D.Text(Tips[I],X+W,Y+I*40,21,D.Paper,false,1);
		}
	}
}

void UIronScreen::PaintMenu(FCityDraw& D) const
{
	using A=ECityAction; using P=ECityPage;
	const bool Home=UI->Page==P::Title;
	const bool Pause=UI->Page==P::Pause;
	const double Ease=FMath::Clamp((FPlatformTime::Seconds()-UI->ChangedAt)*5.,0.,1.);
	const double X=75-18*FMath::Square(1.-Ease);
	const double Y=D.H*.5-400;
	D.Rect(0,0,D.W,D.H,D.Ink.CopyWithNewOpacity(UI->bTitle?1:.64));
	if(UI->bTitle && Image)
	{
		const double Aspect=Image->GetSizeX()/double(FMath::Max(1,Image->GetSizeY()));
		const double LX=Home?542:810,Width=D.W-LX;
		const double DU=FMath::Min(.5,Width*.5/D.H/Aspect);
		const double DV=FMath::Min(.5,D.H*.5*Aspect/Width);
		D.Shape({{{LX,0},{.5-DU,.5-DV}},{{D.W,0},{.5+DU,.5-DV}},{{D.W,D.H},{.5+DU,.5+DV}},{{LX,D.H},{.5-DU,.5+DV}}},FLinearColor(.83,.77,.64),&Print);
		D.Rect(LX,D.H-79,D.W-LX,79,D.Ink);
		D.Text(TEXT("ПЕТРОГРАД     /     ЕКАТЕРИНИНСКИЙ КАНАЛ"),D.W-45,D.H-40,18,D.Paper,true,1,Width-80);
	}
	const double Panel=Home||Pause?542:810;
	D.Rect(0,0,Panel,D.H,D.Ink);
	D.Rect(X,Y+43,57,9,D.Red);
	D.Text(TEXT("ПЕТРОГРАД    /    ДЕКАБРЬ  1917"),X,Y+88,20,D.Muted,true);
	if(Home || Pause)
	{
		D.Text(Home?TEXT("IRONFELIX"):TEXT("ПАУЗА"),X-4,Y+169,89,D.Paper,true,0,410);
		D.Rect(X,Y+241,386,2,D.Red);
		double Row=Y+299;
		auto Entry=[&](A Cmd,const TCHAR* Caption,bool Available=true)
		{
			D.Button(Cmd,Caption,X,Row,388,58,0,Row==Y+299,Available,26);Row+=66;
		};
		Entry(Home?A::NewGame:A::Resume,Home?TEXT("Новая игра"):TEXT("Продолжить игру"));
		if(Home)Entry(A::None,TEXT("Продолжить"),false);else Entry(A::Map,TEXT("Карта Петрограда"));
		Entry(A::Settings,TEXT("Настройки"));
		Entry(Home?A::About:A::Controls,Home?TEXT("Об игре"):TEXT("Управление"));
		if(!Home)Entry(A::Main,TEXT("Выход в главное меню"));
		Entry(A::Quit,TEXT("Выход из игры"));
		D.Text(Home?TEXT("Сохранений пока нет"):TEXT("ESC   /   P      Вернуться в игру"),X,Y+769,18,D.Muted);
		return;
	}
	if(UI->Page==P::Controls)
	{
		D.Text(TEXT("УПРАВЛЕНИЕ"),X,Y+175,57,D.Paper,true);
		KeyList(D,X,Y+292,635);
	}
	else if(UI->Page==P::About)
	{
		D.Text(TEXT("IRONFELIX"),X,Y+178,73,D.Paper,true);
		D.Text(TEXT("Историческое приключение в Петрограде."),X,Y+316,27,D.Paper,true);
		D.Text(TEXT("Конец декабря 1917 года. Пройдите от Невского"),X,Y+388,24,D.Paper);
		D.Text(TEXT("до Дворцовой площади, исследуйте набережные"),X,Y+427,24,D.Paper);
		D.Text(TEXT("пешком или за рулём Руссо-Балта."),X,Y+466,24,D.Paper);
		D.Text(TEXT("План города  /  © OpenStreetMap contributors  ·  ODbL 1.0"),X,Y+599,19,D.Muted);
	}
	else
	{
		const bool Video=UI->Page==P::Confirm;
		D.Text(Video?TEXT("СОХРАНИТЬ РЕЖИМ?"):TEXT("ВЫЙТИ ИЗ ИГРЫ?"),X,Y+238,54,D.Paper,true);
		D.Text(Video?FString::Printf(TEXT("Возврат к прежнему режиму через %d с"),FMath::Max(0,FMath::CeilToInt32(UI->Settings.Deadline-FPlatformTime::Seconds()))):FString(TEXT("Текущая сессия будет завершена.")),X,Y+348,24,D.Muted);
		D.Button(Video?A::Accept:A::Exit,Video?TEXT("Подтвердить"):TEXT("Выйти"),X,Y+469,304,58);
	}
	D.Button(A::Back,TEXT("Назад"),X,Y+688,304,58,0,true);
}

void UIronScreen::PaintOptions(FCityDraw& D) const
{
	using A=ECityAction;
	const auto& Settings=UI->Settings;
	const double X=(D.W-1110)*.5,Y=(D.H-840)*.5;
	const bool PIE=GetWorld()->IsPlayInEditor();
	D.Rect(0,0,D.W,D.H,D.Ink);
	D.Rect(X,Y+19,10,49,D.Red);
	D.Text(TEXT("НАСТРОЙКИ"),X+28,Y+42,47,D.Paper,true);
	D.Text(TEXT("IRONFELIX     /     ПЕТРОГРАД"),X+1110,Y+43,18,D.Muted,true,1);
	const TCHAR* Tabs[]={TEXT("Графика"),TEXT("Управление"),TEXT("Звук"),TEXT("Интерфейс")};
	for(int I=0;I<4;I++)D.Button(A::Tab,Tabs[I],X+I*280,Y+94,270,49,I,Settings.Tab==I);
	for(int I=0;I<Settings.Count();I++)
	{
		const double Top=Y+166+I*41;
		const bool Active=Settings.Active(I,PIE);
		FBox2D Row({X,Top},{X+1110,Top+40});
		if(Active)
		{
			Hits.Add({Row,A::Adjust,I});
			if(Row.IsInside(Cursor))D.Rect(X,Top,1110,40,D.Red);
		}
		const auto C=Active?D.Paper:D.Muted;
		D.Text(Settings.Label(I),X+13,Top+19,21,C);
		D.Text(Settings.Value(I),X+874,Top+19,21,C,true,.5,350);
		if(Active)
		{
			D.Text(TEXT("−"),X+654,Top+19,25,C,true);
			D.Text(TEXT("+"),X+1080,Top+19,24,C,true);
		}
		D.Rect(X,Top+40,1110,1,D.Muted.CopyWithNewOpacity(.24));
	}
	if(Settings.Tab==1)KeyList(D,X+14,Y+400,1070);
	if(Settings.Tab==2)D.Text(TEXT("Звуковые группы ещё не подключены."),X+13,Y+389,22,D.Muted);
	D.Text(Settings.Tab==0 && PIE?TEXT("Режим окна меняется в отдельной игре."):TEXT("Щёлкните слева или справа в строке, чтобы изменить значение."),X,Y+726,18,D.Muted);
	D.Button(A::Back,TEXT("Отмена"),X,Y+770,235,54);
	D.Button(A::Defaults,TEXT("По умолчанию"),X+483,Y+770,288,54);
	D.Button(A::Apply,TEXT("Применить"),X+848,Y+770,262,54,0,true);
}
