// LA EFIGE · objetivo de juego (9-XII-2026). El código C++ sólo lleva lo que la producción decidió sacar de
// Blueprint (08-vertical-slice: «toda la lógica va en Blueprint salvo el gestor de flags y el ciclo día/noche»).
using UnrealBuildTool;

public class La_EfigeTarget : TargetRules
{
	public La_EfigeTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("La_Efige");
	}
}
