#include "IronScreen.h"
#include "Engine/World.h"
#include "Brushes/SlateDynamicImageBrush.h"
#include "../Combat/WeaponInventory.h"
#include "CityDraw.h"
#include "Engine/Texture2D.h"
#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"

void UIronScreen::Prepare()
{
	SetIsFocusable(true);
	if (!WidgetTree->RootWidget) WidgetTree->RootWidget=WidgetTree->ConstructWidget<UCanvasPanel>();
	if (UI->bTitle)
	{
		const FName File(*(FPaths::ProjectContentDir()/TEXT("Slate/IronFelix/Canal.png")));
		const FIntPoint Size=FSlateApplication::Get().GetRenderer()->GenerateDynamicImageResource(File);
		if (Size.X>0 && Size.Y>0)
		{
			Canal=MakeShared<FSlateDynamicImageBrush>(File,FVector2f(Size.X,Size.Y));
			return;
		}
	}
	Image=LoadObject<UTexture2D>(nullptr,UI->bTitle?TEXT("/Game/Interface/T_Front.T_Front"):TEXT("/Game/Interface/T_CityPlan.T_CityPlan"));
	Print.SetResourceObject(Image);
	Print.DrawAs=ESlateBrushDrawType::Image;
}

int32 UIronScreen::NativePaint(const FPaintArgs& Args,const FGeometry& G,const FSlateRect& Cull,FSlateWindowElementList& Out,int32 L,const FWidgetStyle& Style,bool Enabled) const
{
	L=Super::NativePaint(Args,G,Cull,Out,L,Style,Enabled);
	if(!UI || G.GetLocalSize().GetMin()<=0)return L;
	Units=FMath::Min(G.GetLocalSize().X/1440.,G.GetLocalSize().Y/900.);
	if(UI->Page==ECityPage::HUD) Units*=UI->Settings.Current.HUD;
	FCityDraw D(*this,G,Out,L,Units);
	Hits.Reset();
	switch (UI->Page)
	{
	case ECityPage::HUD:
		if(UI->bHidden) break;
		if(UI->Settings.Current.bHUD || (UI->Inventory.IsValid() && UI->Inventory->IsOpen())) PaintHUD(D);
		if(UI->Settings.Current.bShowFPS && !UI->FPSLabel.IsEmpty())
		{
			D.Rect(12,6,92,23,D.Ink.CopyWithNewOpacity(.72f));
			D.Text(UI->FPSLabel,58,17.5,17,D.Paper,true,.5,86);
		}
		break;
	case ECityPage::Map: PaintMap(D,false);break;
	case ECityPage::Settings: PaintOptions(D);break;
	default:PaintMenu(D);break;
	}
	return D.Layer;
}

FVector2D UIronScreen::At(FVector2D P) const{return UI->Map.Center+(P-MapMid)/Pixels;}
bool UIronScreen::Focused(ECityAction Action,int32 Index) const
{
	return FocusAction==Action && FocusIndex==Index;
}

void UIronScreen::ResetMenuInput()
{
	using P=ECityPage; using A=ECityAction;
	Hits.Reset();
	bDrag=false;
	PressAction=A::None;
	Cursor={-1,-1};
	FocusIndex=0;
	switch(UI->Page)
	{
	case P::Title: FocusAction=A::NewGame; break;
	case P::Pause: FocusAction=A::Resume; break;
	case P::Settings: FocusAction=A::Tab; FocusIndex=UI->Settings.Tab; break;
	default: FocusAction=A::Back; break;
	}
}

void UIronScreen::Choose(ECityAction Action,int32 Index,int32 Direction)
{
	UI->Action(Action,Index,Direction);
	Invalidate(EInvalidateWidgetReason::Paint);
}

void UIronScreen::Navigate(int32 Step,bool Horizontal)
{
	using A=ECityAction;
	if (Hits.IsEmpty()) return;
	Cursor={-1,-1};
	int32 I=Hits.IndexOfByPredicate([this](const FCityHit& H){return Focused(H.Action,H.Index);});
	if (I==INDEX_NONE) I=0;
	const A Current=Hits[I].Action;
	if (Horizontal && Current==A::Adjust)
	{
		Choose(Current,Hits[I].Index,Step);
		return;
	}
	if (Horizontal && Current==A::Tab)
	{
		Choose(A::Tab,(Hits[I].Index+Step+4)%4,1);
		return;
	}
	// The tabs form a single stop when navigating vertically.
	do { I=(I+Step+Hits.Num())%Hits.Num(); }
	while (Hits[I].Action==A::Tab && Hits[I].Index!=UI->Settings.Tab);
	FocusAction=Hits[I].Action;
	FocusIndex=Hits[I].Index;
	Invalidate(EInvalidateWidgetReason::Paint);
}

FReply UIronScreen::NativeOnKeyDown(const FGeometry&,const FKeyEvent& E)
{
	const FKey K=E.GetKey();
	using A=ECityAction; using P=ECityPage;
	const bool Menu=UI->Page!=P::Map && UI->Page!=P::HUD;
	if (Menu && (K==EKeys::Down || K==EKeys::Up || K==EKeys::Right || K==EKeys::Left || K==EKeys::Tab))
	{
		const bool Reverse=K==EKeys::Left || K==EKeys::Up || (K==EKeys::Tab && E.IsShiftDown());
		Navigate(Reverse?-1:1,K==EKeys::Right || K==EKeys::Left);
	}
	else if (!E.IsRepeat())
	{
		if(K==EKeys::Escape || K==EKeys::P) Choose(A::Back,0,1);
		else if(K==EKeys::M) Choose(A::Map,0,1);
		else if(!Menu && K==EKeys::C) Choose(A::Center,0,1);
		else if(!Menu && K==EKeys::Delete) Choose(A::Clear,0,1);
		else if(Menu && (K==EKeys::Enter || K==EKeys::SpaceBar))
		{
			for (const auto& Hit: Hits)
				if (Focused(Hit.Action,Hit.Index)) { Choose(Hit.Action,Hit.Index,1); break; }
		}
	}
	return FReply::Handled();
}

FReply UIronScreen::NativeOnMouseButtonDown(const FGeometry& G,const FPointerEvent& E)
{
	Cursor=G.AbsoluteToLocal(E.GetScreenSpacePosition())/Units;
	const bool Left=E.GetEffectingButton()==EKeys::LeftMouseButton;
	if(Left)for(const auto& Hit:Hits)
	{
		if(Hit.Rect.IsInside(Cursor))
		{
			PressAction=Hit.Action;
			PressIndex=Hit.Index;
			PressDirection=Hit.Direction(Cursor.X);
			Invalidate(EInvalidateWidgetReason::Paint);
			return FReply::Handled().CaptureMouse(TakeWidget());
		}
	}
	if(UI->Page==ECityPage::Map && Cursor.X<MapMid.X*2)
	{
		if(UI->TravelPending()) return FReply::Handled();
		if(Left){bDrag=true; Press=Previous=Cursor;return FReply::Handled().CaptureMouse(TakeWidget());}
		if(E.GetEffectingButton()==EKeys::RightMouseButton)UI->Action(ECityAction::Clear);
		Invalidate(EInvalidateWidgetReason::Paint);
	}
	return FReply::Handled();
}

FReply UIronScreen::NativeOnMouseButtonUp(const FGeometry& G,const FPointerEvent& E)
{
	if (E.GetEffectingButton()!=EKeys::LeftMouseButton) return FReply::Handled();
	Cursor=G.AbsoluteToLocal(E.GetScreenSpacePosition())/Units;
	if (PressAction!=ECityAction::None)
	{
		const ECityAction Action=PressAction;
		PressAction=ECityAction::None;
		for (const auto& Hit:Hits)
		{
			if (Hit.Action!=Action || Hit.Index!=PressIndex || !Hit.Rect.IsInside(Cursor)) continue;
			if ((Action==ECityAction::Adjust || Action==ECityAction::Zoom) && Hit.Direction(Cursor.X)!=PressDirection) break;
			FocusAction=Action;
			FocusIndex=PressIndex;
			Choose(Action,PressIndex,PressDirection);
			break;
		}
		Invalidate(EInvalidateWidgetReason::Paint);
		// FInputModeGameOnly just recaptured the pointer when resuming.
		return UI->Page==ECityPage::HUD ? FReply::Handled() : FReply::Handled().ReleaseMouseCapture();
	}
	if(bDrag && UI->Page==ECityPage::Map)
	{
		if(!UI->TravelPending() && (Cursor-Press).Size()<5 && Cursor.X<MapMid.X*2)
		{
			UI->TravelMessage.Reset();
			UI->Map.Select(At(Cursor),15/Pixels,UI->Settings.Layers.Has(EPlanLayer::Icons));
		}
		Invalidate(EInvalidateWidgetReason::Paint);
	}
	bDrag=false;
	return FReply::Handled().ReleaseMouseCapture();
}

void UIronScreen::NativeOnMouseLeave(const FPointerEvent& E)
{
	Super::NativeOnMouseLeave(E);
	if (!bDrag) Cursor={-1,-1};
	Invalidate(EInvalidateWidgetReason::Paint);
}

void UIronScreen::NativeOnMouseCaptureLost(const FCaptureLostEvent& E)
{
	Super::NativeOnMouseCaptureLost(E);
	PressAction=ECityAction::None;
	bDrag=false;
	Invalidate(EInvalidateWidgetReason::Paint);
}

FReply UIronScreen::NativeOnMouseMove(const FGeometry& G,const FPointerEvent& E)
{
	if (E.GetCursorDelta().IsNearlyZero() && !bDrag) return FReply::Handled();
	Cursor=G.AbsoluteToLocal(E.GetScreenSpacePosition())/Units;
	if (!bDrag && UI->Page!=ECityPage::Map)
	{
		for (const auto& Hit:Hits)
			if (Hit.Rect.IsInside(Cursor)) { FocusAction=Hit.Action; FocusIndex=Hit.Index; break; }
	}
	if (bDrag && E.IsMouseButtonDown(EKeys::LeftMouseButton) && UI->Page==ECityPage::Map)
	{
		UI->Map.Pan((Previous-Cursor)/Pixels);Previous=Cursor;
	}
	Invalidate(EInvalidateWidgetReason::Paint);
	return FReply::Handled();
}
FReply UIronScreen::NativeOnMouseWheel(const FGeometry& G,const FPointerEvent& E)
{
	Cursor=G.AbsoluteToLocal(E.GetScreenSpacePosition())/Units;
	if(UI->Page==ECityPage::Map && Cursor.X<MapMid.X*2)
		UI->Map.Magnify(FMath::Pow(1.22,E.GetWheelDelta()),At(Cursor));
	Invalidate(EInvalidateWidgetReason::Paint);
	return FReply::Handled();
}
