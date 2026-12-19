#pragma once
#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "CityInterface.h"
#include "IronScreen.generated.h"

struct FCityHit
{
	FBox2D Rect;
	ECityAction Action;
	int Index;
};
class FCityDraw;

UCLASS(Blueprintable)
class IRONFELIX_API UIronScreen : public UUserWidget
{
	GENERATED_BODY()
public:
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly,Category="Print")
	FLinearColor Ink=FLinearColor::FromSRGBColor(FColor(30,33,32));
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly,Category="Print")
	FLinearColor Paper=FLinearColor::FromSRGBColor(FColor(236,226,199));
	UPROPERTY(EditDefaultsOnly,BlueprintReadOnly,Category="Print")
	FLinearColor Accent=FLinearColor::FromSRGBColor(FColor(183,45,33));
	UPROPERTY(Transient)
	TObjectPtr<UCityInterface> UI;
	void Prepare();
	virtual int32 NativePaint(const FPaintArgs& Args,const FGeometry& Geometry,const FSlateRect& Cull,
		FSlateWindowElementList& Out,int32 Layer,const FWidgetStyle& Style,bool Enabled) const override;
	virtual FReply NativeOnKeyDown(const FGeometry&,const FKeyEvent&) override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry&,const FPointerEvent&) override;
	virtual FReply NativeOnMouseButtonUp(const FGeometry&,const FPointerEvent&) override;
	virtual FReply NativeOnMouseMove(const FGeometry&,const FPointerEvent&) override;
	virtual FReply NativeOnMouseWheel(const FGeometry&,const FPointerEvent&) override;
	mutable TArray<FCityHit> Hits;
	FVector2D Cursor=FVector2D(-1,-1);
protected:
	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> Image;
	FSlateBrush Print;
private:
	mutable FVector2D MapMid;
	mutable double Pixels=1,Units=1;
	FVector2D Press,Previous;
	bool bDrag=false;
	void PaintHUD(FCityDraw& D) const;
	void PaintMap(FCityDraw& D,bool Mini) const;
	void PaintMenu(FCityDraw& D) const;
	void PaintOptions(FCityDraw& D) const;
	FVector2D At(FVector2D P) const;
};
