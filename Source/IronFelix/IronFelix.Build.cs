using UnrealBuildTool;

public class IronFelix : ModuleRules
{
	public IronFelix(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore", "UMG" });
		PrivateDependencyModuleNames.AddRange(new[] { "EnhancedInput", "SlateCore", "Slate", "Json", "NavigationSystem", "AnimationCore", "RenderCore", "RHI", "MoviePlayer" });
		if (Target.bBuildEditor)
		{
			PrivateDependencyModuleNames.AddRange(new[] { "UnrealEd", "MeshDescription", "StaticMeshDescription", "AnimGraph", "BlueprintGraph" });
		}
	}
}
