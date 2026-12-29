// The same viewport scale and paper palette as the map and title cards.
#include "../Combat/WeaponInventory.h"
#include "../Combat/FelixWounds.h"
#include "../Characters/FelixTraversal.h"

namespace
{
void PrintWeapon(FCityDraw& D,int32 Id,double X,double Y,FLinearColor C)
{
	auto Shape=[&](std::initializer_list<FVector2D> V)
	{
		TArray<FPrintUV> P;
		for(auto Q:V) P.Add({Q+FVector2D(X,Y),FVector2D::ZeroVector});
		D.Shape(P,C);
	};
	if(Id==2)
	{
		Shape({{-71,1},{-34,-4},{-27,4},{-70,16}});
		D.Rect(X-36,Y-7,71,11,C);D.Rect(X+31,Y-6,43,4,C);
		D.Rect(X+67,Y-9,4,4,C);D.Rect(X-21,Y-12,7,9,C);
		D.Rect(X-21,Y+3,4,7,C);D.Rect(X-8,Y+3,3,7,C);D.Rect(X-20,Y+9,15,2,C);
	}
	else if(Id==1)
	{
		Shape({{-28,-9},{-12,-6},{-24,24},{-40,21}});
		D.Rect(X-27,Y-13,39,19,C);D.Rect(X+11,Y-12,31,7,C);
		D.Rect(X+8,Y-3,24,3,C);D.Rect(X+34,Y-16,5,4,C);
		D.Rect(X-32,Y-18,8,7,C);D.Rect(X-4,Y+5,3,7,C);D.Rect(X-20,Y+11,18,3,C);
	}
	else
	{
		for(int I=0;I<4;I++)D.Rect(X-16+I*8,Y-23+FMath::Abs(I-1)*4,6,24,C);
		D.Rect(X-16,Y-1,30,18,C);
		D.Rect(X-12,Y+15,21,8,C);
		Shape({{11,4},{24,-7},{29,-3},{13,16}});
	}
}

bool DrawLoadout(FCityDraw& D,const UWeaponInventory& Bag,bool Hints)
{
	const FVector2D O(D.W*.5,D.H*.5);
	if(Bag.IsOpen())
	{
		D.Rect(0,0,D.W,D.H,D.Ink.CopyWithNewOpacity(.45f));
		D.Dot(O,263,D.Ink.CopyWithNewOpacity(.86f),96);
		D.Text(TEXT("С Н А Р Я Ж Е Н И Е"),O.X,O.Y-305,27,D.Paper,true,.5);
		D.Rect(O.X-29,O.Y-280,58,4,D.Red);
		// All arcs share one atlas entry and one layer. Don't submit one batch per slice.
		TArray<FSlateVertex> Vertices;
		TArray<SlateIndex> Indices;
		Vertices.Reserve(4*59*2);
		Indices.Reserve(4*58*6);
		auto Band=[&](int32 Sector,double Inner,double Outer,FLinearColor Tint)
		{
			const FColor Color=Tint.ToFColor(true);
			for(int J=-29;J<=29;++J)
			{
				const FVector2D Ray=FVector2D(0,-1).GetRotated(Sector*120.+2.*J);
				const int32 N=Vertices.Num();
				for(double R:{Inner,Outer})
					Vertices.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(D.G.GetAccumulatedRenderTransform(),
						FVector2f((O+R*Ray)*D.U),FVector2f::ZeroVector,Color));
				if(J>-29)
				{
					Indices.Add(N-2);Indices.Add(N-1);Indices.Add(N+1);
					Indices.Add(N-2);Indices.Add(N+1);Indices.Add(N);
				}
			}
		};
		for(int32 I=0;I<3;++I)Band(I,99,246,I==Bag.Highlight()?D.Paper:D.Ink);
		Band(Bag.Highlight(),246,256,D.Red);
		const auto Handle=FSlateApplication::Get().GetRenderer()->GetResourceHandle(*D.White,FVector2f(256,256),1.f);
		FSlateDrawElement::MakeCustomVerts(D.List,++D.Layer,Handle,Vertices,Indices,nullptr,0,0);
		for(int32 I=0;I<3;++I)
		{
			const bool Hot=I==Bag.Highlight();
			const FLinearColor Color=Hot?D.Ink:D.Paper;
			const FVector2D At=O+FVector2D(0,-172).GetRotated(120.*I);
			const auto& Slot=Bag.Items()[I];
			D.Text(FString::FromInt(I+1),At.X,At.Y-49,19,Hot?D.Red:D.Muted,true,.5);
			PrintWeapon(D,I,At.X,At.Y-12,Color);
			D.Text(Slot.Title.ToString(),At.X,At.Y+28,21,Color,true,.5,161);
			if(I)D.Text(FString::Printf(TEXT("%02d   /   %02d"),Slot.Loaded,Slot.Reserve),At.X,At.Y+54,19,Hot?D.Red:D.Muted,true,.5);
		}
		const auto& Item=Bag.Items()[Bag.Highlight()];
		D.Text(TEXT("ВЫБОР"),O.X,O.Y-27,16,D.Muted,true,.5);
		D.Text(Item.Title.ToString(),O.X,O.Y+1,23,D.Paper,true,.5,161);
		D.Text(Bag.Highlight()?FString::Printf(TEXT("%d / %d"),Item.Loaded,Item.Capacity):TEXT("Без оружия"),O.X,O.Y+32,17,D.Muted,false,.5);
		D.Text(TEXT("Мышь или колесо   /   Отпустить Tab или нажать ЛКМ для выбора"),O.X,O.Y+304,19,D.Paper,true,.5);
		return true;
	}
	if(const auto* W=Bag.Injuries(); W && W->HitPoints()<100)
	{
		const double X=D.W-284,Y=D.H-232;
		const float Aid=W->Progress();
		const FString Label=W->HitPoints()<=0 ? TEXT("Оглушение") : Aid>=0?TEXT("Перевязка"):
			FString::Printf(TEXT("Здоровье  %d"),FMath::CeilToInt(W->HitPoints()));
		D.Rect(X,Y,246,52,D.Ink.CopyWithNewOpacity(.91));
		D.Text(Label,X+12,Y+21,18,D.Paper,true);
		if(Hints && !W->Busy() && (!Bag.Traversal() || !Bag.Traversal()->Active()))
			D.Text(TEXT("B  Перевязка"),X+235,Y+21,15,D.Muted,true,1);
		D.Rect(X,Y+47,246*(Aid>=0?Aid:W->HitPoints()*.01),5,Aid>=0?D.Paper:D.Red);
	}
	if(Hints && Bag.Traversal())
	{
		const FString Hint=Bag.Traversal()->Hint();
		if(!Hint.IsEmpty())
		{
			D.Rect(O.X-298,D.H-126,596,44,D.Ink.CopyWithNewOpacity(.92));
			D.Text(Hint,O.X,D.H-104,18,D.Paper,true,.5,575);
		}
	}
	if(!Bag.Selected())return false;
	const auto& Item=Bag.Items()[Bag.Selected()];
	const double X=D.W-284,Y=D.H-169;
	const float Reload=Bag.ReloadProgress();
	D.Rect(X,Y,246,83,D.Ink.CopyWithNewOpacity(.91));
	D.Rect(X,Y,4,83,D.Red);
	D.Text(Reload>=0?TEXT("Перезарядка"):Bag.IsEmpty()?TEXT("Нет патронов"):Item.Title.ToString(),X+16,Y+27,20,D.Paper,true,0,131);
	D.Text(FString::Printf(TEXT("%02d"),Item.Loaded),X+192,Y+28,37,D.Paper,true,1);
	D.Text(FString::Printf(TEXT("/ %02d"),Item.Reserve),X+231,Y+30,17,D.Muted,true,1);
	for(int32 I=0;I<Item.Capacity;++I)D.Rect(X+17+I*12,Y+51,8,16,I<Item.Loaded?D.Paper:D.Muted.CopyWithNewOpacity(.25));
	if(Hints && Reload<0)
	{
		const TCHAR* Hint=Item.Loaded<Item.Capacity && Item.Reserve ? TEXT("R   Зарядить") : TEXT("Tab   Выбор");
		D.Text(Hint,X+229,Y+60,15,D.Muted,true,1);
	}
	if(Reload>=0)D.Rect(X,Y+80,246*Reload,3,D.Red);
	else
	{
		const double Gap=(Bag.IsAiming()?5:10)+Bag.Recoil()*10;
		const FLinearColor C=Bag.RecentHit()?D.Red:D.Paper;
		for(double Sign:{-1.,1.})
		{
			D.Rect(O.X+Sign*(Gap+4)-6,O.Y-2,12,4,D.Ink);
			D.Rect(O.X-2,O.Y+Sign*(Gap+4)-6,4,12,D.Ink);
			D.Rect(O.X+Sign*(Gap+4)-5,O.Y-1,10,2,C);
			D.Rect(O.X-1,O.Y+Sign*(Gap+4)-5,2,10,C);
		}
		D.Dot(O,1.8,C,10);
	}
	return false;
}
}
