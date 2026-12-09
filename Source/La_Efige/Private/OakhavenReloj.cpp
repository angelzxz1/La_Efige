// LA EFIGE · El reloj de Oakhaven (9-XII-2026). Ver OakhavenReloj.h.

#include "OakhavenReloj.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/LightComponent.h"
#include "Components/MeshComponent.h"
#include "Components/SkyLightComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/SkyLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"

namespace
{
	// Fronteras de los tramos (horas del día), en orden.
	constexpr double Fronteras[] = { 5.9, 8.0, 11.0, 14.0, 17.5, 18.5 };
	constexpr double Despertar = 5.9;		// 5:54
	constexpr double Margen = 0.01;			// la deriva se para a 36 s de juego del final del tramo

	float Suave(float A, float B, float X)
	{
		const float T = FMath::Clamp((X - A) / (B - A), 0.0f, 1.0f);
		return T * T * (3.0f - 2.0f * T);
	}

	bool EnRango(float H, float Desde, float Hasta)
	{
		return Desde <= Hasta ? (H >= Desde && H < Hasta) : (H >= Desde || H < Hasta);
	}
}

AOakhavenReloj::AOakhavenReloj()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Raiz")));

	// Noche: sin luz cenital, el cielo a un 4 %, niebla casi negra y neutra (sin azul: el cielo es una tapa gris).
	LuzNoche.LuzCenital = 0.0f;
	LuzNoche.Cielo = 0.04f;
	LuzNoche.LuzNubes = 0.03f;
	LuzNoche.ColorNiebla = FLinearColor(0.012f, 0.012f, 0.012f);
	LuzNoche.DensidadNiebla = 0.06f;
}

AOakhavenReloj* AOakhavenReloj::GetReloj(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	if (!World)
	{
		return nullptr;
	}
	for (TActorIterator<AOakhavenReloj> It(World); It; ++It)
	{
		return *It;
	}
	return nullptr;
}

// ── Cuentas ──

float AOakhavenReloj::HoraDe(double T)
{
	return static_cast<float>(FMath::Fmod(FMath::Max(T, 0.0), 24.0));
}

EOakhavenTramo AOakhavenReloj::TramoDe(float H)
{
	if (H < 5.9f) return EOakhavenTramo::Noche;
	if (H < 8.0f) return EOakhavenTramo::Amanecer;
	if (H < 11.0f) return EOakhavenTramo::Manana;
	if (H < 14.0f) return EOakhavenTramo::Mediodia;
	if (H < 17.5f) return EOakhavenTramo::Tarde;
	if (H < 18.5f) return EOakhavenTramo::Anochecer;
	return EOakhavenTramo::Noche;
}

double AOakhavenReloj::FinDeTramo(double T)
{
	const double Base = FMath::FloorToDouble(T / 24.0) * 24.0;
	for (int32 D = 0; D < 2; ++D)
	{
		for (const double F : Fronteras)
		{
			const double C = Base + D * 24.0 + F;
			if (C > T + 1e-6)
			{
				return C;
			}
		}
	}
	return T + 24.0;
}

float AOakhavenReloj::FactorNocheDe(float H)
{
	if (H >= 8.0f && H < 17.5f) return 0.0f;
	if (H >= 17.5f && H < 18.5f) return Suave(17.5f, 18.5f, H);		// gris que se cierra
	if (H >= 5.9f && H < 8.0f) return 1.0f - Suave(5.9f, 8.0f, H);		// gris que aclara
	return 1.0f;
}

float AOakhavenReloj::Hora() const { return HoraDe(Total); }
EOakhavenTramo AOakhavenReloj::Tramo() const { return TramoDe(Hora()); }
float AOakhavenReloj::FactorNoche() const { return FactorNocheDe(Hora()); }

int32 AOakhavenReloj::Dia() const
{
	return FMath::Max(1, FMath::FloorToInt32((Total - Despertar) / 24.0) + 1);
}

// ── Lo que mueve el tiempo ──

void AOakhavenReloj::Saltar(double Hasta)
{
	if (Hasta <= Total)
	{
		return;
	}
	Objetivo = Hasta;
	VelocidadSalto = (Objetivo - Total) / FMath::Max(DuracionSalto, 0.1f);
}

void AOakhavenReloj::AvanzarTramo()
{
	Saltar(FinDeTramo(FMath::Max(Total, Objetivo)) + 0.0005);
}

void AOakhavenReloj::AvanzarHasta(float HoraDelDia)
{
	const double Desde = FMath::Max(Total, Objetivo);
	double Destino = FMath::FloorToDouble(Desde / 24.0) * 24.0 + FMath::Fmod(FMath::Max(HoraDelDia, 0.0f), 24.0f);
	if (Destino <= Desde + 1e-6)
	{
		Destino += 24.0;
	}
	Saltar(Destino);
}

void AOakhavenReloj::Dormir()
{
	if (bDurmiendo)
	{
		return;
	}
	bDurmiendo = true;
	TiempoDormir = 0.0f;
	if (APlayerCameraManager* Camara = UGameplayStatics::GetPlayerCameraManager(this, 0))
	{
		Camara->StartCameraFade(0.0f, 1.0f, FundidoDormir, FLinearColor::Black, true, true);
	}
}

void AOakhavenReloj::PonerHoraTotal(double NuevoTotal)
{
	Total = Objetivo = FMath::Max(NuevoTotal, 0.0);
	VelocidadSalto = 0.0;
	Aplicar(true);
	UltimoTramo = Tramo();
	UltimaHoraEntera = FMath::FloorToInt64(Total);
}

// ── Ciclo ──

void AOakhavenReloj::BeginPlay()
{
	Super::BeginPlay();
	PrepararCache();
	PonerHoraTotal(HoraInicial);
}

void AOakhavenReloj::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	if (!HasActorBegunPlay())
	{
		Total = Objetivo = HoraInicial;
	}
}

void AOakhavenReloj::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (bDurmiendo)
	{
		const float Antes = TiempoDormir;
		TiempoDormir += DeltaSeconds;
		if (Antes < FundidoDormir && TiempoDormir >= FundidoDormir)
		{
			// A oscuras: despertar a las 5:54 del día siguiente.
			double Despierta = FMath::FloorToDouble(Total / 24.0) * 24.0 + Despertar;
			if (Despierta <= Total + 1e-6)
			{
				Despierta += 24.0;
			}
			PonerHoraTotal(Despierta);
			Avisos();
			if (APlayerCameraManager* Camara = UGameplayStatics::GetPlayerCameraManager(this, 0))
			{
				Camara->StartCameraFade(1.0f, 0.0f, FundidoDormir, FLinearColor::Black, true, false);
			}
		}
		if (TiempoDormir >= 2.0f * FundidoDormir)
		{
			bDurmiendo = false;
		}
		return;
	}

	if (Total < Objetivo)
	{
		Total = FMath::Min(Total + VelocidadSalto * DeltaSeconds, Objetivo);	// salto: deprisa, a la vista
	}
	else
	{
		Tope = FinDeTramo(Total) - Margen;									// deriva: despacio, y espera
		if (Total < Tope)
		{
			Total = FMath::Min(Total + static_cast<double>(Deriva) * DeltaSeconds, Tope);
		}
	}
	Aplicar(false);
	Avisos();
}

void AOakhavenReloj::Avisos()
{
	const EOakhavenTramo Ahora = Tramo();
	if (Ahora != UltimoTramo)
	{
		UltimoTramo = Ahora;
		OnTramoCambiado.Broadcast(Ahora, Dia());
	}
	const int64 Entera = FMath::FloorToInt64(Total);
	if (UltimaHoraEntera >= 0 && Entera > UltimaHoraEntera)
	{
		for (int64 H = FMath::Max(UltimaHoraEntera + 1, Entera - 23); H <= Entera; ++H)
		{
			OnHoraEnPunto.Broadcast(static_cast<int32>(H % 24), FMath::Max(1, FMath::FloorToInt32((H - Despertar) / 24.0) + 1));
		}
	}
	UltimaHoraEntera = Entera;
}

// ── Luz ──

void AOakhavenReloj::PrepararCache()
{
	Cache.Reset();
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	for (const FOakhavenLuzDeHorario& L : LucesDeHorario)
	{
		FLuzCacheada& C = Cache.AddDefaulted_GetRef();
		for (TActorIterator<AActor> It(World); It; ++It)
		{
			AActor* A = *It;
			if (!L.Etiqueta.IsNone() && A->ActorHasTag(L.Etiqueta))
			{
				TArray<ULightComponent*> Luces;
				A->GetComponents(Luces);
				for (ULightComponent* Luz : Luces)
				{
					C.Luces.Add(Luz);
				}
			}
			if (L.MaterialVidrio)
			{
				TArray<UMeshComponent*> Prims;
				A->GetComponents(Prims);
				for (UMeshComponent* P : Prims)
				{
					for (int32 I = 0; I < P->GetNumMaterials(); ++I)
					{
						if (P->GetMaterial(I) == L.MaterialVidrio)
						{
							C.Vidrios.Add(P);
							break;
						}
					}
				}
			}
		}
	}
}

void AOakhavenReloj::AplicarLuzExterior(float Noche)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	const FOakhavenLuzExterior& D = LuzDia;
	const FOakhavenLuzExterior& N = LuzNoche;

	for (TActorIterator<ADirectionalLight> It(World); It; ++It)
	{
		if (UDirectionalLightComponent* C = Cast<UDirectionalLightComponent>(It->GetLightComponent()))
		{
			C->SetIntensity(FMath::Lerp(D.LuzCenital, N.LuzCenital, Noche));
			const float Nubes = FMath::Lerp(D.LuzNubes, N.LuzNubes, Noche);
			C->CloudScatteredLuminanceScale = FLinearColor(Nubes, Nubes, Nubes);	// sin setter en 5.8: se asigna y se marca
			C->MarkRenderStateDirty();
		}
		break;
	}
	for (TActorIterator<ASkyLight> It(World); It; ++It)
	{
		if (USkyLightComponent* C = It->GetLightComponent())
		{
			C->SetIntensity(FMath::Lerp(D.Cielo, N.Cielo, Noche));
		}
		break;
	}
	for (TActorIterator<AExponentialHeightFog> It(World); It; ++It)
	{
		if (UExponentialHeightFogComponent* C = It->GetComponent())
		{
			C->SetFogInscatteringColor(FMath::Lerp(D.ColorNiebla, N.ColorNiebla, Noche));
			C->SetFogDensity(FMath::Lerp(D.DensidadNiebla, N.DensidadNiebla, Noche));
		}
		break;
	}
}

void AOakhavenReloj::Aplicar(bool bForzar)
{
	const float H = Hora();
	const float Noche = FactorNocheDe(H);

	if (bForzar || FMath::Abs(Noche - UltimaNoche) > 0.002f)
	{
		AplicarLuzExterior(Noche);
		UltimaNoche = Noche;
	}

	if (Parametros)
	{
		UKismetMaterialLibrary::SetScalarParameterValue(this, Parametros, TEXT("Noche"), Noche);
		UKismetMaterialLibrary::SetScalarParameterValue(this, Parametros, TEXT("Hora"), H);
	}

	for (int32 I = 0; I < LucesDeHorario.Num() && I < Cache.Num(); ++I)
	{
		const FOakhavenLuzDeHorario& L = LucesDeHorario[I];
		FLuzCacheada& C = Cache[I];
		const int8 Encendida = EnRango(H, L.Enciende, L.Apaga) ? 1 : 0;
		if (!bForzar && Encendida == C.Encendida)
		{
			continue;
		}
		C.Encendida = Encendida;
		for (const TWeakObjectPtr<ULightComponent>& Luz : C.Luces)
		{
			if (Luz.IsValid())
			{
				Luz->SetVisibility(Encendida == 1);
			}
		}
		for (const TWeakObjectPtr<UMeshComponent>& P : C.Vidrios)
		{
			if (P.IsValid())
			{
				P->SetScalarParameterValueOnMaterials(TEXT("Brillo"), Encendida ? L.BrilloEncendido : 0.0f);
			}
		}
	}
}

void AOakhavenReloj::VerHoraEnEditor()
{
	Total = Objetivo = HoraInicial;
	AplicarLuzExterior(FactorNocheDe(Hora()));
	UE_LOG(LogTemp, Log, TEXT("Oakhaven · reloj: vista de las %.2f (noche %.2f). Ojo: cambia la luz del nivel; si se guarda, queda así hasta el próximo Play."),
		Hora(), FactorNocheDe(Hora()));
}
