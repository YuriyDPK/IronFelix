#if WITH_EDITOR
#include "WorldPartition/WorldPartition.h"
#include "WorldPartition/RuntimeHashSet/WorldPartitionRuntimeHashSet.h"
#include "WorldPartition/RuntimeHashSet/RuntimePartition.h"
#include "WorldPartition/WorldPartitionRuntimeSpatialHash.h"
#include "Engine/World.h"
#include "WorldPartition/HLOD/HLODLayer.h"
#include "UObject/UObjectGlobals.h"

// Compare sizes in independent cooks without saving or modifying the source map.
static void OverrideCityCook(UObject* Object)
{
	static int32 Metres=[]()
	{
		int32 Value=0;
		if(IsRunningCookCommandlet())FParse::Value(FCommandLine::Get(),TEXT("CityCookCell="),Value);
		return Value;
	}();
	if(Metres!=64 && Metres!=256)return;
	UWorld* World=Cast<UWorld>(Object);
	if(!World || World->GetPackage()->GetName()!=TEXT("/Game/Maps/Petrograd/Main/Petrograd_Blockout"))return;
	auto* WP=World->GetWorldPartition();
	auto* Hash=WP?Cast<UWorldPartitionRuntimeHashSet>(WP->RuntimeHash):nullptr;
	if(!Hash)return;
	auto* Grid=Hash->GetRuntimePartition(Hash->GetDefaultGrid());
	if(!Grid)return;
	if(auto* Cell=FindFProperty<FUInt32Property>(Grid->GetClass(),TEXT("CellSize")))
	{
		Cell->SetPropertyValue_InContainer(Grid,Metres*100);
		UE_LOG(LogTemp,Display,TEXT("CITY_COOK_CELL %d"),Metres);
	}
}
static const FDelegateHandle CityCookHook=FCoreUObjectDelegates::OnAssetLoaded.AddStatic(&OverrideCityCook);

static bool ConfigureDistanceLayers(UWorldPartitionRuntimeHashSet* Hash)
{
	const FName Main=Hash->GetDefaultGrid();
	const FName Name(TEXT("CityDistance"));
	TArray<const UHLODLayer*> Layers;
	for(const TCHAR* Key:{TEXT("Blocks"),TEXT("Monuments"),TEXT("Instances")})
	{
		const FString Path=FString::Printf(TEXT("/Game/Environment/Streaming/HLOD_%s.HLOD_%s"),Key,Key);
		auto* Layer=LoadObject<UHLODLayer>(nullptr,*Path);
		if(!Layer)return false;
		Layers.Add(Layer);
	}
	if(!Hash->GetHLODSetupNames(Main).Contains(Name) && !Hash->AddHLODSetup(Main,Name))return false;
	if(!Hash->SetHLODSetupLayers(Main,Name,Layers))return false;
	auto* Distant=Hash->GetHLODSetupPartition(Main,Name);
	if(!Distant)return false;
	auto* Cell=FindFProperty<FUInt32Property>(Distant->GetClass(),TEXT("CellSize"));
	if(!Cell)return false;
	Distant->Modify();
	Cell->SetPropertyValue_InContainer(Distant,25600);
	Distant->LoadingRange=125000;
	Distant->bBlockOnSlowStreaming=false;
	Distant->PostEditChange();
	UE_LOG(LogTemp,Display,TEXT("CITY_HLOD layers=%d size=%u range=%d"),Hash->GetHLODSetupLayers(Main,Name).Num(),Cell->GetPropertyValue_InContainer(Distant),Distant->LoadingRange);
	return true;
}

// Editor-only operation. No automatic changes on load, no package writes here.
static void ConfigurePetrograd(const TArray<FString>& Args, UWorld* World)
{
	if (!World || World->WorldType != EWorldType::Editor || Args.IsEmpty()) return;
	const FString Package = World->GetPackage()->GetName();
	if (Package != TEXT("/Game/Maps/Petrograd/Main/Petrograd_Blockout") &&
		Package != TEXT("/Game/Maps/Petrograd/Tests/Streaming_Sandbox")) return;
	UWorldPartition* WP = World->GetWorldPartition();
	if (!WP || !WP->RuntimeHash) return;
	const bool Apply = Args[0]==TEXT("Apply");
	const bool Layers = Args[0]==TEXT("Layers");
	FText Reason;
	if (Apply && !WP->CanEnableStreaming(Reason))
	{
		UE_LOG(LogTemp,Error,TEXT("CITY_GRID %s"),*Reason.ToString());
		return;
	}
	UObject* Hash = WP->RuntimeHash;
	const int Range=Args.Num()>2?FCString::Atoi(*Args[2])*100:44000;
	const int Size=Args.Num()>1?FCString::Atoi(*Args[1])*100:12800;
	if((Size!=6400 && Size!=12800 && Size!=25600) || (Range!=20000 && Range!=30000 && Range!=44000))return;
	// Edit the same single grid as World Settings, without replacing the hash or HLOD layers.
	if (auto* Set = Cast<UWorldPartitionRuntimeHashSet>(Hash))
	{
		if(Layers)
		{
			WP->Modify();
			if(!ConfigureDistanceLayers(Set))UE_LOG(LogTemp,Error,TEXT("CITY_HLOD layer setup failed"));
			return;
		}
		const auto Names = Set->GetRuntimePartitionNames();
		if (Names.Num()!=1) return;
		auto* Grid = Set->GetRuntimePartition(Names[0]);
		if (!Grid) return;
		auto* Cell = FindFProperty<FUInt32Property>(Grid->GetClass(),TEXT("CellSize"));
		if (!Cell) return;
		if (Apply && (Grid->LoadingRange!=Range || Cell->GetPropertyValue_InContainer(Grid)!=Size))
		{
			WP->Modify();
			Grid->Modify();
			Grid->LoadingRange = Range;
			Cell->SetPropertyValue_InContainer(Grid,Size);
			Grid->PostEditChange();
		}
		UE_LOG(LogTemp,Display,TEXT("CITY_GRID hashset %d %d"),Grid->LoadingRange,Cell->GetPropertyValue_InContainer(Grid));
	}
	else if (auto* Spatial = Cast<UWorldPartitionRuntimeSpatialHash>(Hash))
	{
		auto* Prop = FindFProperty<FArrayProperty>(Spatial->GetClass(),TEXT("Grids"));
		if (!Prop) return;
		auto& Grids = *Prop->ContainerPtrToValuePtr<TArray<FSpatialHashRuntimeGrid>>(Spatial);
		if (Grids.Num()!=1) return;
		if (Apply && (Grids[0].LoadingRange!=Range || Grids[0].CellSize!=Size))
		{
			WP->Modify();
			Spatial->Modify();
			Grids[0].LoadingRange = Range;
			Grids[0].CellSize = Size;
			Spatial->PostEditChange();
		}
		UE_LOG(LogTemp,Display,TEXT("CITY_GRID spatial %.0f %d"),Grids[0].LoadingRange,Grids[0].CellSize);
	}
	else return;
	if (Apply)
	{
		WP->SetEnableStreaming(true);
	}
	UE_LOG(LogTemp,Display,TEXT("CITY_GRID enabled=%d %s"),WP->IsStreamingEnabled(), *Package);
}

static FAutoConsoleCommandWithWorldAndArgs CityStreamingCommand(
	TEXT("IronFelix.CityGrid"),TEXT("Inspect, Apply [size radius] in metres, or Layers in the city editor."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&ConfigurePetrograd));
#endif
