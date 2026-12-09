// LA EFIGE · El reloj de Oakhaven: el día, la hora y la luz (9-XII-2026).
//
// Decisiones del autor (9-XII):
//   · El juego dura 10 días (Día 1 = 4-XII-2026, llegada a las 17:54; Día 10 = 13-XII, el rito).
//   · «La historia mueve el tiempo»: el reloj nunca obliga a avanzar. Dentro de un tramo la hora DERIVA despacio (la
//     luz cambia un poco y el mundo no se queda congelado) y se para al final del tramo, esperando. El tramo sólo
//     termina cuando una escena o una acción lo gasta (AvanzarTramo / AvanzarHasta). Entonces la hora corre deprisa
//     unos segundos y todo lo que depende de ella (cielo, niebla, faroles) cambia a la vista, sin corte. Sólo dormir
//     funde a negro.
//   · El jugador no ve nunca la hora: el reloj de la 106 está parado en 5:54 (biblia §4.5).
//
// Tramos (02-narrativa: mañana, mediodía y tarde; noche de asedio):
//   Amanecer 5:54–8 · Mañana 8–11 · Mediodía 11–14 · Tarde 14–17:30 · Anochecer 17:30–18:30 · Noche 18:30–5:54.
// La luz: «gris que aclara y gris que se cierra» (02-narrativa); no sale el sol nunca (sin disco, sin sombras).
//
// Uso: un solo AOakhavenReloj en el nivel. Desde Blueprint: Get Reloj Oakhaven → Avanzar Tramo, Dormir, Hora, Dia…
// y los eventos OnTramoCambiado / OnHoraEnPunto. En el editor, «Ver hora» aplica la luz de Hora Inicial sin jugar.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "OakhavenReloj.generated.h"

class UMaterialParameterCollection;
class UMaterialInterface;
class UMeshComponent;
class ULightComponent;

UENUM(BlueprintType)
enum class EOakhavenTramo : uint8
{
	Amanecer	UMETA(DisplayName = "Amanecer (5:54–8)"),
	Manana		UMETA(DisplayName = "Mañana (8–11)"),
	Mediodia	UMETA(DisplayName = "Mediodía (11–14)"),
	Tarde		UMETA(DisplayName = "Tarde (14–17:30)"),
	Anochecer	UMETA(DisplayName = "Anochecer (17:30–18:30)"),
	Noche		UMETA(DisplayName = "Noche (18:30–5:54)")
};

/** Los valores de la luz de fuera en un extremo (día o noche). Entre los dos se interpola con el factor Noche. */
USTRUCT(BlueprintType)
struct FOakhavenLuzExterior
{
	GENERATED_BODY()

	/** Luz cenital gris sin sombra (lux). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Luz")
	float LuzCenital = 4.0f;

	/** Intensidad de la SkyLight. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Luz")
	float Cielo = 1.0f;

	/** Cuánto ilumina la luz cenital a las nubes (si no, de noche serían una mancha clara). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Luz")
	float LuzNubes = 1.6f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Luz")
	FLinearColor ColorNiebla = FLinearColor(0.36f, 0.37f, 0.38f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Luz")
	float DensidadNiebla = 0.035f;
};

/** Luces que se encienden y apagan por horario (p. ej. el farol del porche: «encendido hasta las nueve»). */
USTRUCT(BlueprintType)
struct FOakhavenLuzDeHorario
{
	GENERATED_BODY()

	/** Etiqueta de los actores cuya luz se enciende y apaga. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Luz")
	FName Etiqueta;

	/** Hora a la que se enciende (0–24). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Luz")
	float Enciende = 17.5f;

	/** Hora a la que se apaga (0–24; puede ser menor que Enciende si pasa la medianoche). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Luz")
	float Apaga = 21.0f;

	/** Material del vidrio que brilla cuando está encendida (parámetro Brillo; 0 = apagado). Opcional. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Luz")
	TObjectPtr<UMaterialInterface> MaterialVidrio;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Luz")
	float BrilloEncendido = 8.0f;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOakhavenTramoCambiado, EOakhavenTramo, Tramo, int32, Dia);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOakhavenHoraEnPunto, int32, Hora, int32, Dia);

UCLASS(meta = (DisplayName = "Reloj de Oakhaven"))
class LA_EFIGE_API AOakhavenReloj : public AActor
{
	GENERATED_BODY()

public:
	AOakhavenReloj();

	/** El reloj del nivel (el primero que haya). */
	UFUNCTION(BlueprintPure, Category = "Oakhaven|Reloj", meta = (WorldContext = "WorldContext", DisplayName = "Get Reloj Oakhaven"))
	static AOakhavenReloj* GetReloj(const UObject* WorldContext);

	// ── Estado ──

	/** Horas desde las 0:00 del Día 1 (4-XII-2026). El Día 1 empieza a las 17:54, con el autobús. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oakhaven|Reloj", meta = (DisplayName = "Hora inicial (horas desde el Día 1, 0:00)"))
	double HoraInicial = 17.9;

	/** Hora del día, 0–24. */
	UFUNCTION(BlueprintPure, Category = "Oakhaven|Reloj")
	float Hora() const;

	/** Día de juego, 1–10. Cambia al despertar (5:54), no a medianoche: la noche pertenece al día que la empezó. */
	UFUNCTION(BlueprintPure, Category = "Oakhaven|Reloj")
	int32 Dia() const;

	UFUNCTION(BlueprintPure, Category = "Oakhaven|Reloj")
	EOakhavenTramo Tramo() const;

	/** 0 = día, 1 = noche (con las transiciones del amanecer y el anochecer). */
	UFUNCTION(BlueprintPure, Category = "Oakhaven|Reloj")
	float FactorNoche() const;

	/** ¿Está corriendo deprisa hacia otra hora (un salto)? */
	UFUNCTION(BlueprintPure, Category = "Oakhaven|Reloj")
	bool EstaSaltando() const { return Total < Objetivo; }

	// ── Lo que mueve el tiempo (la historia) ──

	/** Gasta el tramo actual: la hora corre hasta el principio del siguiente. */
	UFUNCTION(BlueprintCallable, Category = "Oakhaven|Reloj")
	void AvanzarTramo();

	/** La hora corre (deprisa, sin corte) hasta la próxima vez que sean HoraDelDia (0–24). */
	UFUNCTION(BlueprintCallable, Category = "Oakhaven|Reloj")
	void AvanzarHasta(float HoraDelDia);

	/** Dormir en la 106: fundido a negro, despertar a las 5:54 del día siguiente, fundido de vuelta. */
	UFUNCTION(BlueprintCallable, Category = "Oakhaven|Reloj")
	void Dormir();

	/** Pone la hora sin transición (cargar partida, pruebas). Total = horas desde el Día 1, 0:00. */
	UFUNCTION(BlueprintCallable, Category = "Oakhaven|Reloj")
	void PonerHoraTotal(double NuevoTotal);

	UFUNCTION(BlueprintPure, Category = "Oakhaven|Reloj")
	double HoraTotal() const { return Total; }

	// ── Eventos ──

	UPROPERTY(BlueprintAssignable, Category = "Oakhaven|Reloj")
	FOakhavenTramoCambiado OnTramoCambiado;

	/** Cada hora en punto (las 21:00 de la Norma I y IV, las 7:00 de la campana callada…). */
	UPROPERTY(BlueprintAssignable, Category = "Oakhaven|Reloj")
	FOakhavenHoraEnPunto OnHoraEnPunto;

	// ── Ritmo ──

	/** Horas de juego por segundo real mientras deriva dentro de un tramo (0,004 ≈ 3 h en 12 min). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Oakhaven|Ritmo")
	float Deriva = 0.004f;

	/** Segundos que dura un salto de tramo, sea cual sea su largo. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Oakhaven|Ritmo")
	float DuracionSalto = 8.0f;

	/** Segundos del fundido a negro al dormir (y otros tantos de vuelta). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Oakhaven|Ritmo")
	float FundidoDormir = 1.5f;

	// ── Luz ──

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Oakhaven|Luz")
	FOakhavenLuzExterior LuzDia;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Oakhaven|Luz")
	FOakhavenLuzExterior LuzNoche;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Oakhaven|Luz")
	TArray<FOakhavenLuzDeHorario> LucesDeHorario;

	/** Colección de parámetros de material: Noche (0–1) y Hora (0–24), para el vidrio y lo que lo necesite. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Oakhaven|Luz")
	TObjectPtr<UMaterialParameterCollection> Parametros;

	/** En el editor: aplica la luz de Hora inicial (para ver cómo queda sin jugar). */
	UFUNCTION(CallInEditor, Category = "Oakhaven|Reloj", meta = (DisplayName = "Ver hora"))
	void VerHoraEnEditor();

	virtual void Tick(float DeltaSeconds) override;
	virtual void OnConstruction(const FTransform& Transform) override;

protected:
	virtual void BeginPlay() override;

private:
	/** Horas desde las 0:00 del Día 1. */
	double Total = 17.9;
	/** Hasta dónde corre deprisa (salto). */
	double Objetivo = 17.9;
	/** Hasta dónde deriva despacio (fin del tramo). */
	double Tope = 17.9;
	/** Velocidad del salto en curso (horas por segundo). */
	double VelocidadSalto = 0.0;

	EOakhavenTramo UltimoTramo = EOakhavenTramo::Anochecer;
	int64 UltimaHoraEntera = -1;
	float UltimaNoche = -1.0f;
	bool bDurmiendo = false;
	float TiempoDormir = 0.0f;

	struct FLuzCacheada
	{
		TArray<TWeakObjectPtr<ULightComponent>> Luces;
		TArray<TWeakObjectPtr<UMeshComponent>> Vidrios;
		int8 Encendida = -1;
	};
	TArray<FLuzCacheada> Cache;

	static float HoraDe(double T);
	static EOakhavenTramo TramoDe(float H);
	static double FinDeTramo(double T);
	static float FactorNocheDe(float H);

	void Saltar(double Hasta);
	void Aplicar(bool bForzar);
	void AplicarLuzExterior(float Noche);
	void PrepararCache();
	void Avisos();
};
