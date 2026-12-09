// LA EFIGE · módulo del juego (9-XII-2026).
using UnrealBuildTool;

public class La_Efige : ModuleRules
{
	public La_Efige(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine" });
	}
}
