# Oakhaven en bloques · Unreal Engine 5.8

El pueblo entero colocado con piezas básicas del motor (cubos, cilindros y conos) a escala real.

**Plano v2 (diciembre de 2026).** El pueblo es ahora más compacto (60 % del v1) y sigue el modelo de Nobsa (Boyacá): cuadrícula colonial alrededor de una plaza mayor cuadrada con jardín, casas bajas en hilera con balcones de madera, y montañas que cierran el valle. La geometría sale de `plano_v2.py` (genera `oakhaven.json` y el heightmap). El plano del autor (`12-mapa-pueblo.md`, `geo_pueblo.py`) sigue describiendo el v1 hasta que él decida actualizarlo. Sirve para caminar el pueblo, medir distancias y planificar. Después cada bloque se sustituye por su versión de detalle.

**Qué coloca (unas 2.700 piezas y 8.900 instancias de detalle):**
- **Unas 425 casas**, en hilera por manzanas, con tejado a dos aguas con alero.
- **Calles en cuadrícula, la carretera y el arroyo**; la Cuesta de la Procesión sale en diagonal hacia San Cipriano.
- **La plaza mayor (cuadrada, con jardín):** losa, anillo de 8 m, los seis adoquines en las horas pares y el roble con sus seis dedos; además, el ayuntamiento y la placita.
- **El Grand Hotel Heinrich:** desde el 5-XII-2026 es el **modelo de Blender** (plano v3), no un blockout: lo importa y coloca `Scripts/importar_hotel.py` (etiqueta `OakhavenHotel`, carpeta Oakhaven/Hotel; este script no lo borra). Si el hotel importado no está, el script dibuja en su lugar los bloques grises con la misma planta. Va sobre una **terraza a +13,5 m** que forma parte del relieve (`plano_v2.TERRAZA`).
- **Las puertas del hotel** van aparte de sus mallas: 45 hojas, cada una un `BP_Puerta_Hotel` con el origen en la bisagra (etiqueta `OakhavenPuertas`, carpeta Oakhaven/Hotel/Puertas). Las coloca `Scripts/puertas_hotel.py` a partir de `Fuentes_3D/Hotel/puertas.json`, que escribe `blender_exportar_hotel.py`. El Blueprint lo crea `Scripts/crear_bp_puerta.py`; su lógica (Interactuar, Abrir, Cerrar, Desbloquear) está en el propio asset.
- **La estación**, con el andén y la marquesina.
- **La nave Abramov y los seis invernaderos.**
- **Las cinco Estaciones y el hueco de la sexta.**
- **San Cipriano** (nave, crucero, espadaña y seis escalones), la casa parroquial, el atrio y los tejos negros.
- **El cementerio:** muro, arco DESCANSO, lápidas, el cobertizo del sepulturero, la fosa siempre abierta, la caseta de la esclusa y la tumba de Margaretha.
- **La casa de Andrew y la casa vieja de la Calle del Tejo**, con el huerto.
- **Rótulos** con los nombres, una **luz gris sin sombras** (la biblia: ninguna sombra direccional exterior), cielo, niebla y un **PlayerStart en la verja del hotel**.
- **Detalle urbano** de la cuadrícula, La Cuesta, la Cuesta de la Procesión y la carretera dentro del valle (`detalle_oakhaven.py`):
  - aceras con bordillo, pretiles, muros de contención y barandas en las calles empinadas;
  - callejones (pasantes y sin salida) abiertos partiendo casas de relleno;
  - puertas con escalones, contraventanas y balcones de madera en las casas de dos plantas;
  - el jardín de la plaza: paseo, cuatro caminos que se paran antes del anillo, parterres, árboles muertos y bancos;
  - farolas apagadas y guardacantones alrededor de la plaza;
  - árboles muertos y el bulevar de la Calle del Mercado, con bancos;
  - puentes con pretil sobre el arroyo.

  Va como instancias (`BP_Instancias`, un actor por tipo de pieza) para no cargar el nivel de actores sueltos. Para rehacer sólo esto, y las casas, sin tocar el resto: `py "…/construir_oakhaven.py" detalle`.

## Archivos

| Archivo | Para qué |
|---|---|
| `Oakhaven_Heightmap_1009.png` | El relieve: heightmap de 16 bits, 1009 × 1009 píxeles, 1,5 m por píxel |
| `Oakhaven_Heightmap_1009_TRASPUESTO.png` | El mismo relieve girado, por si el primero se importa al revés (el script lo detecta) |
| `plano_v2.py` | El plano v2: relieve, calles, manzanas y lugares. `python plano_v2.py` regenera `oakhaven.json` y los dos heightmaps |
| `construir_oakhaven.py` | Script de Python del editor que coloca todo |
| `oakhaven.json` | La geometría del pueblo, que lee el script; tiene que estar en la misma carpeta |
| `detalle_oakhaven.py` | Calcula el detalle urbano (Python puro; `python detalle_oakhaven.py` da el recuento fuera del editor) |

## Pasos

**1. Proyecto.** Crea un proyecto en UE 5.8 con la plantilla **Games → Third Person**. Así, al pulsar Play caminas por el pueblo con el maniquí a escala real. Ponlo en su propia carpeta, por ejemplo `D:\The effigy\LaEfige_UE\`. Monta Git LFS antes de nada: ver `Git/GIT_LFS.md`.

**2. Plugins** (Edit → Plugins): activa **Python Editor Script Plugin** y **Editor Scripting Utilities**, y reinicia. Si vas a trabajar con Claude Code, activa también **Unreal MCP** y **All Toolsets**.

**3. Nivel.** File → New Level → **Empty Open World**. Guárdalo como `/Game/Efige/Mapas/L_Oakhaven_Blockout`.

**4. Landscape.** Landscape Mode → Manage → New → **Import from File**:

| Campo | Valor |
|---|---|
| Heightmap File | `Oakhaven_Heightmap_1009.png` |
| Location | 0 · 0 · 0 |
| Rotation | 0 · 0 · 0 |
| Scale | X **150** · Y **150** · Z **100** |
| Section Size | 63 × 63 quads |
| Sections Per Component | 2 × 2 |
| Number of Components | 8 × 8 (resolución total 1009 × 1009) |
| Material | ninguno por ahora |

Pulsa **Import**. El roble queda en el origen y la plaza a cota 0. Las cotas van de −8 m (el arroyo) a +143 m (las cumbres que cierran el valle); dentro del pueblo, lo más alto es la tumba de Margaretha (+44 m).

**5. Script.** Abre el Output Log, cambia el desplegable de «Cmd» a **Python** y escribe:

```
py "D:/The effigy/LA EFIGE - Juego/10 Unreal/La_Efige 5.8/Blockout/construir_oakhaven.py"
```

Tarda unos minutos y enseña una barra de progreso.

**6. Lee la comprobación.** Antes de colocar nada, el script lanza rayos sobre el terreno en ocho puntos conocidos y compara la altura con el plano. Busca en el log:
- **«TERRENO CORRECTO»:** todo está bien.
- **«EL TERRENO NO COINCIDE»:** borra el Landscape, impórtalo de nuevo con `…_TRASPUESTO.png` y vuelve a ejecutar el script.
- **Si cambias el relieve** en `plano_v2.py` (p. ej. la terraza), no hace falta reimportar: `python plano_v2.py` y, en el editor, `py ".../Scripts/actualizar_terreno.py"`, que vuelca el heightmap en el Landscape existente. Después, `comprobar` y reconstruir.
- Para comprobar sólo el terreno, sin colocar nada:

```
py "…/construir_oakhaven.py" comprobar
```

**7. Pulsa Play.** Apareces en la verja del hotel, mirando al norte, hacia el portón. La plaza queda a unos 190 m cuesta abajo, a tu espalda.

## Convenciones

- **Ejes:** X de Unreal = norte · Y de Unreal = este · Z = arriba · 1 m = 100 unidades. Son los mismos números que en `12-mapa-pueblo.md` y en el mapa 3D.
- **Repetir es seguro:** todo lo que coloca lleva la etiqueta `OakhavenBlockout`. Volver a ejecutarlo borra el blockout anterior y lo coloca de nuevo; no toca nada más.
- **Organización:** todo cuelga de la carpeta **Oakhaven** del Outliner, separado en Casas, Calles, Hotel, Cementerio, etc. Los materiales van a `/Game/Efige/Blockout/Materiales`.
- **Simplificaciones:** tejados simples, plaza cuadrada (v2), sin interiores ni subsuelo. Es un blockout.

## Con Claude Code

Si tienes Unreal MCP activo, puedes pedirle a Claude Code que ejecute el script y lea el log de comprobación. Después puedes encargarle tareas concretas de detalle, por ejemplo «sustituye los bloques del cementerio por lápidas de Megascans».
