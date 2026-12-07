# La Efige · proyecto de Unreal Engine 5.8

Juego de terror narrativo en tercera persona, adaptación de la novela *La Efige* de Angel Zuniga (el autor, con quien trabajas). El pueblo se llama **Oakhaven**.

## La fuente de verdad

- **Biblia:** `D:\The effigy\LA EFIGE - Juego\00_BIBLIA_DE_CONTEXTO.md`. Léela antes de crear nada: §0 (protocolo y checklist), §2 (lo intocable) y §16 (producción en Unreal). Si algo de este proyecto choca con la biblia, **manda la biblia**.
- **El pueblo:** `08 Fuentes (markdown)/12-mapa-pueblo.md` (lugares, cotas, propuestas) y `10 Unreal/La_Efige 5.8/Blockout/plano_v2.py` (la geometría; el v1 está en `_versiones/plano_v1 (3-XII-2026)/`).
- **El mapa de Damian** (cuaderno → portátil → teléfono): `08 Fuentes (markdown)/13-mapa-de-damian.md`.
- **Assets de Fab:** `08 Fuentes (markdown)/14-fab-lista-de-compra.md` y `10 Unreal/Fab/fab_manifiesto.json`.
- **No edites la biblia ni los documentos del autor sin que te lo pida.** Si fijas un hecho de diseño nuevo, propónselo y que él decida.

## Ejes y escala (iguales que el plano, el mapa 3D y el blockout)

- X de Unreal = **norte** · Y = **este** · Z = arriba · **1 m = 100 uu**.
- Origen = el tronco del roble, en la plaza. Cota 0 = el suelo de la plaza.
- Landscape: heightmap 1009 × 1009, Scale 150 / 150 / 100, Location 0,0,0.
- Blockout: `10 Unreal/La_Efige 5.8/Blockout/construir_oakhaven.py` (dentro del repo). Nivel: `/Game/Efige/Mapas/L_Oakhaven`. Todo lo que coloca lleva la etiqueta `OakhavenBlockout` y cuelga de la carpeta **Oakhaven** del Outliner. Se puede volver a ejecutar: borra lo suyo y lo coloca de nuevo.

## Reglas del juego que afectan al nivel (no se tocan)

- **No sale el sol.** No hay sombras direccionales en exteriores; el cielo es gris «de tapa». Sin pájaros, sin estrellas.
- **Sin HUD y sin minimapa.** Sólo subtítulos, avisos de interacción y accesibilidad. El mapa es el cuaderno, el portátil de la 106 y el teléfono, y se sacan y se miran parado.
- **Los Vecinos nunca corren, golpean, hablan ni persiguen:** ocupan huecos. No hay animación de carrera para ellos. Los guardianes y las criaturas de las brujas sí corren y atacan (§14).
- **Paleta:** color realista y apagado, no gris (referente: Nobsa, Boyacá, bajo cielo cubierto; biblia §10.5, 7-XII-2026). Nada vivo; orientativo ≤ 35 % de saturación en superficies grandes. El suelo nunca más claro que el cielo. Los únicos colores plenos son el ámbar de lámpara, el verde de los invernaderos y del huerto de Margaretha, la tinta roja `#8E1B14` y el ladrillo del Grand Hotel Heinrich.
- **Luz y cristal:** con luz dentro, el vidrio hace de espejo y ellos te ven. Toda fuente de luz cumple esa regla, también las pantallas.
- **La Efige no tiene forma ni cara.** Nada nombrable bajo el roble.

## Convenciones del proyecto

- **Carpetas propias:** `Content/Efige/…` (Mapas, Materiales, Blueprints, UI, Datos). Lo que se derive de Megascans (instancias de material, Blueprints) va aquí.
- **Fab y Megascans no se versionan.** Viven en `Content/Fab/` (excluido en `.gitignore`); no los muevas a carpetas propias. Cada asset descargado se apunta en `fab_manifiesto.json` con su `ruta_ue`.
- **Materiales:** los Megascans se usan siempre a través de una instancia de un material maestro de Oakhaven (tono, saturación y brillo hacia el color realista de la biblia), nunca con su material original.
- **Prefijos:** `BP_`, `WBP_`, `SM_`, `SK_`, `M_`, `MI_`, `T_`, `DT_`, `NS_`, `L_` (niveles).
- **Idioma:** los textos del juego, los nombres de lugar y los comentarios para el autor van en **español**.

## Cómo trabajar

- **Antes de una sesión que cambie cosas, comprueba que no hay cambios sin commit** y, si los hay, pide al autor que haga commit. Así todo lo que hagas se puede deshacer.
- Haz tareas acotadas (un barrio, un edificio, un sistema), comprueba el resultado en el editor y resume qué cambió.
- Unreal MCP es experimental: después de cada acción importante, verifica el resultado (que el actor exista, que el asset guarde) en vez de darlo por hecho.
- **Rendimiento:** el objetivo es 1080p/60 en una RTX 3060 con Lumen software. Si algo lo pone en riesgo (Megascans en 8K, demasiados actores sueltos), avisa.
