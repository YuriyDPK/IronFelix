using UnrealBuildTool;

public class IronFelixEditorTarget : TargetRules
{
	public IronFelixEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.V8;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_9;
		ExtraModuleNames.Add("IronFelix");
	}
}
