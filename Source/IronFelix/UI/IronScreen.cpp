#include "IronScreen.h"
#include "CityDraw.h"
#include "Engine/Texture2D.h"
#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"

void UIronScreen::Prepare()
{
	SetIsFocusable(true);
	if (!WidgetTree->RootWidget) WidgetTree->RootWidget=WidgetTree->ConstructWidget<UCanvasPanel>();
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
		if(UI->Settings.Current.bHUD) PaintHUD(D);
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
FReply UIronScreen::NativeOnKeyDown(const FGeometry&,const FKeyEvent& E)
{
	const FKey K=E.GetKey();
	if(E.IsRepeat())return FReply::Handled();
	if(K==EKeys::Escape || K==EKeys::P) UI->Action(ECityAction::Back);
	else if(K==EKeys::M) UI->Action(ECityAction::Map);
	else if(UI->Page==ECityPage::Map && K==EKeys::C)UI->Action(ECityAction::Center);
	else if(UI->Page==ECityPage::Map && K==EKeys::Delete)UI->Action(ECityAction::Clear);
	return FReply::Handled();
}
FReply UIronScreen::NativeOnMouseButtonDown(const FGeometry& G,const FPointerEvent& E)
{
	Cursor=G.AbsoluteToLocal(E.GetScreenSpacePosition())/Units;
	const bool Left=E.GetEffectingButton()==EKeys::LeftMouseButton;
	if(Left)for(auto Hit:Hits)
	{
		if(Hit.Rect.IsInside(Cursor))
		{
			UI->Action(Hit.Action,Hit.Index,Cursor.X<Hit.Rect.GetCenter().X?-1:1);
			Invalidate(EInvalidateWidgetReason::Paint);
			return FReply::Handled();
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
	if(bDrag && UI->Page==ECityPage::Map)
	{
		Cursor=G.AbsoluteToLocal(E.GetScreenSpacePosition())/Units;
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
FReply UIronScreen::NativeOnMouseMove(const FGeometry& G,const FPointerEvent& E)
{
	Cursor=G.AbsoluteToLocal(E.GetScreenSpacePosition())/Units;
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
