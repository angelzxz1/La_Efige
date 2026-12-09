// LA EFIGE · objetivo del editor (9-XII-2026).
using UnrealBuildTool;

public class La_EfigeEditorTarget : TargetRules
{
	public La_EfigeEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("La_Efige");
	}
}
