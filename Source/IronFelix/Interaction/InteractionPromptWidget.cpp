#include "InteractionPromptWidget.h"

#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/TextBlock.h"

void UInteractionPromptWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();

	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass());
	WidgetTree->RootWidget = Canvas;
	PromptText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass());
	PromptText->SetJustification(ETextJustify::Center);
	PromptText->SetShadowOffset(FVector2D(1.0, 1.0));
	PromptText->SetShadowColorAndOpacity(FLinearColor::Black);
	FSlateFontInfo Font = PromptText->GetFont();
	Font.Size = 20;
	PromptText->SetFont(Font);

	UCanvasPanelSlot* Slot = Canvas->AddChildToCanvas(PromptText);
	Slot->SetAnchors(FAnchors(0.5f, 0.8f));
	Slot->SetAlignment(FVector2D(0.5, 0.5));
	Slot->SetAutoSize(true);
	SetVisibility(ESlateVisibility::Collapsed);
}

void UInteractionPromptWidget::SetPrompt(const FText& Text)
{
	if (PromptText)
	{
		PromptText->SetText(Text);
	}
	SetVisibility(Text.IsEmpty() ? ESlateVisibility::Collapsed : ESlateVisibility::HitTestInvisible);
}
