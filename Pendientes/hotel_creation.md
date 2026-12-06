# Grand Hotel Heinrich · lo que falta para terminarlo

> Sección: **construcción del hotel** (exterior, interior, puertas, sistemas del edificio).
> Fuentes: biblia §4.8, §10.3, §10.5, §10.6 y §16 · `09 Planos/v3/plano_v3.py` · `08 Fuentes (markdown)/07-lore-00-indice.md` (objetos MAN) · `12-mapa-pueblo.md` P13.
> Si algo de aquí choca con la biblia, manda la biblia.
> Marca `[x]` lo terminado y añade la fecha; `[~]`, hecho de forma provisional. Lo que necesita decisión del autor lleva **❓ DECIDIR**.

Última revisión: 6-XII-2026

---

## 0. Hecho hasta ahora

- [x] Modelo de Blender (plano v3) exportado en 13 mallas e importado con Nanite en `/Game/Efige/Hotel/Mallas` (`importar_hotel.py`). — 5-XII
- [x] Colocado sobre la terraza de +13,5 (planta baja a +15; fachada en y 232). — 5-XII
- [x] Una instancia de `M_Oakhaven_Superficie` por material, con el color de Blender pasado por la paleta. — 5-XII
- [x] Texturas de Fab: **ladrillo** (Brick Wall Worn) y **pizarra** (Slate Roof). — 5-XII (desde el 6-XII, por UV)
- [x] Puertas separadas de las mallas: 45 hojas, cada una un `BP_Puerta_Hotel` con bisagra (`puertas_hotel.py`). — 5-XII

---

## 1. Mallas y estructura

- [x] **UV automáticas en las mallas de Blender** (6-XII-2026). `blender_exportar_hotel.py` (uv_metros) proyecta en caja a escala real (1 UV = 1 m) en todas las mallas del hotel y en las hojas de puerta (en el marco de la hoja: la veta gira con ella). Precisión completa de UV en Unreal. Ladrillo y pizarra pasan de triplanar a UV (Tiling 0,5 = 2 m por repetición): una lectura por textura en vez de tres. Decidido con el autor: UV automáticas + UV a mano sólo en las piezas de cerca.
- [x] **Ladrillo continuo** (6-XII-2026). `uv_ladrillo_continuo` en `blender_exportar_hotel.py`: en todo el ladrillo del hotel (muros de las dos plantas, torre, porche, chimeneas, buhardillas) las hiladas doblan las esquinas y entran en las jambas sin cortarse; la única costura de cada contorno queda en la esquina más al norte (la trasera). Se rehace solo al reexportar.
- [ ] **Hiladas a la altura de dinteles e impostas.** El UV sólo puede fijar una altura; para que todas casen, las alturas del modelo tendrían que ser múltiplos de la hilada de la textura de Fab. Mirarlo cuando se cierre el modelo.
- [ ] **UV de detalle.** Revisado el 6-XII con las texturas nuevas: granito, pintura desconchada, metal oxidado y grava no tienen dirección, así que la UV automática en metros les basta (comprobado en el porche y la esquina suroeste). Sólo hará falta UV a mano cuando llegue una textura con dirección: **madera** (veta de suelos, escalera, tablones) y una ***trim sheet*** para molduras y cornisas (no están en `14-fab-lista-de-compra.md`).
- [ ] **Bandas crema del ladrillo.** Se perdieron al poner el ladrillo de Megascans. Repintarlas en el material (una banda cada 1,20 m) o con una malla de banda en la fachada.
- [ ] **Suelos reales por sala.** Hoy son los forjados en color plano. Hacen falta: madera (habitaciones, salones), baldosa hidráulica (vestíbulo, porche), piedra (cocina, office, sótano), ladrillo/tierra (carbonera, bodega).
- [ ] **Techos** de cada planta, con molduras en vestíbulo, comedor y salones.
- [ ] **Zócalos, rodapiés y marcos** de las puertas (las puertas ya no van pegadas al muro: falta el marco).
- [ ] **Escaleras:** comprobar peldaños (alto/huella), barandillas y colisión de la principal (`G10`, ida y vuelta con meseta bajo el ventanal), la de servicio (`S1`) y la de atrás (`G22` → `P6`/`P13`).
- [ ] **Cristales de las ventanas.** Comprobar si el modelo los tiene; deben cumplir la regla de luz y cristal (con luz dentro, el vidrio hace de espejo).
- [ ] **El ventanal del rellano (`P1`)**, donde se ve el semicírculo: cristal, marco y vista exterior despejada.
- [ ] **La ventana rota de la 102 (`P9`)** — de ahí sale la corriente que mueve la puerta de la 105.
- [ ] **Balcón de la 106** sobre el mirador del salón de música: puerta-ventana de dos hojas que se pueda abrir.
- [ ] **Balcones franceses** de la 101, 103, 104 y 105.
- [ ] **Desván bajo la torre** («las de arriba» de `P7`): está sin dibujar. ❓ DECIDIR si entra en el slice.
- [ ] **Buhardillas** (las del ala este, tapiadas): revisar que estén y que se lean desde la grava.
- [ ] **`S4`, puerta tapiada del sótano** — ladrillo nuevo en muro viejo. Según la biblia v1.2 es **por donde se baja al túnel** en el final; la tabla de espacios antigua dice que «no se abre en el slice». Prepararla para abrirse (o romperse) al final.
- [ ] **Bodega inundada (`S3`):** agua a la rodilla (plano de agua negra especular), suelo en pendiente desde `S6`.
- [ ] **Zonas sin excavar (`R1`–`R4`):** cerradas con tierra, que no se vean huecos.
- [ ] **Tolva del carbón** del patio de servicio (`G15`) a la carbonera (`S2`).
- [ ] **Patio de servicio a cielo abierto:** suelo, desagüe, la cuerda de tender, la tolva.

## 2. Materiales y texturas (Fab)

Instancias que siguen en **color plano** y lo que les toca (ver `14-fab-lista-de-compra.md`):

- [~] `HOT_Piedra_clara` — **Gray Granite**, desaturado y teñido con el crema de Blender, 1 m por repetición (6-XII, `importar_fab_cache.py` + `importar_hotel.py fab`). Provisional: el grano de granito se nota; lo ideal es una caliza o arenisca clara (añadir a la lista de compra). La Kinnekulle Limestone descargada con Bridge no sirve (es rojiza, sin normal y empaquetada para otra ruta).
- [x] `HOT_Pintura_verde_oscuro` — **Flaked Paint Wall** teñido de verde oscuro (6-XII, `importar_fab_cache.py` + `importar_hotel.py fab`).
- [x] `HOT_Hierro_forjado` — **Rusty Metal**, desaturado al 90 % (6-XII, `importar_fab_cache.py` + `importar_hotel.py fab`).
- [x] `HOT_Granito_pulido` — **Gray Granite**, rugosidad 0,45 (6-XII, `importar_fab_cache.py` + `importar_hotel.py fab`). También `HOT_Zocalo_almohadillado`.
- [ ] `HOT_Baldosa_del_porche` — baldosa hidráulica (también el vestíbulo).
- [x] `HOT_Losas_de_piedra` — **Gray Granite** con humedad 0,3 (6-XII, `importar_fab_cache.py` + `importar_hotel.py fab`).
- [x] `HOT_Grava` — **Gravel Road** (6-XII, `importar_fab_cache.py` + `importar_hotel.py fab`). `HOT_Tierra` → **Gravel Ground**.
- [ ] `HOT_Tablones_viejos` — tablones de las ventanas tapiadas. **Falta una superficie de tablas de Fab:** la *Wooden Planks* descargada es un objeto 3D y su textura es un atlas que no se repite (probada y quitada el 6-XII). Lo mismo para `Clavada_tapiada`, `Escalera` y `Forjado`.
- [ ] `HOT_Hiedra_seca`, `HOT_Seto_muerto`, `HOT_Cesped_muerto`, `HOT_Tierra`, `HOT_Corteza` — vegetación muerta.
- [ ] `HOT_Letras_doradas` — el rótulo GRAND HOTEL HEINRICH (metal dorado gastado; ¿cuenta como color pleno? ❓ DECIDIR).
- [ ] `HOT_Esfera_del_reloj` — las tres esferas paradas a las **5:54**.
- [ ] `Forjado`, `Escalera`, `Puerta_cerrada`, `Clavada_tapiada`, `Enjalbegada` — materiales de trabajo del blockout; sustituirlos por los reales. Provisional desde el 6-XII: `Puerta_cerrada` y `Enjalbegada` con **Flaked Paint Wall**; la madera, en color plano (ver `HOT_Tablones_viejos`).
- [ ] Interiores: papel pintado, yeso húmedo, madera de suelo, sábanas, terciopelo (`REA_Cortina_terciopelo`, color pleno permitido).
- [ ] **Desconchones, manchas de humedad y hollín** (decals) en las alas selladas.
- [ ] Revisar la **paleta**: saturación ≤ 12 % fuera, salvo ladrillo, farol y terciopelo; el suelo nunca más claro que el cielo.

## 3. Puertas

- [ ] **Hojas interiores de verdad.** Hoy son tablas lisas de 5 cm en color plano. Buscar en Fab una puerta de época (cuarterones, pomo de latón) y cambiarla en `SM_Puerta_hoja_*`.
- [ ] **Picaportes y bocallaves.** El del cuarto del bebé (`G9`), **sin polvo**.
- [ ] **Puertas clavadas** (101, 103, 104, `P7`, `P16`): que se vean los tablones clavados, no una caja.
- [ ] **Número caído de la 104** y la sombra del 4 en la puerta.
- [ ] **La 105 se mueve** con la corriente de la 102 (susto 27): animación propia, una abertura de pocos grados.
- [ ] **La puerta enjalbegada** (`G6`→`G7`): que sea pared hasta el hechizo MAN-13 y luego aparezca.
- [ ] **`G8`→`G9`** (cuarto del bebé): con `MIRADA 0` es pared; con Mirada se ve la puerta.
- [ ] **Puertas exteriores bloqueadas:** el portón de carros y la de proveedores. ❓ DECIDIR si se abren en algún momento.
- [ ] **La leñera «no cierra bien»:** que quede entornada o golpee con el viento.
- [ ] **Sonidos:** abrir, cerrar, intentar abrir una cerrada (picaporte que no cede), crujidos.
- [ ] **Colisión de las hojas al abrirse:** que no atraviesen muebles ni al jugador (barrido o comprobar el hueco).
- [ ] **Navmesh** con las puertas abiertas y cerradas (para Clair y los Vecinos).

## 4. Interior: salas y objetos

Por planta, lo que tiene que haber en cada sala (tabla de espacios del plano v3 y objetos MAN):

**Planta baja**
- [ ] `G1` Vestíbulo — el mostrador, la llave y el nombre en tinta roja `#8E1B14` (MAN-01), el libro de registro (MAN-02).
- [ ] `G10` Escalera principal — el tapiz y **la piedra de fundación como dintel** (MAN-07); bajo la escalera, la puerta de servicio.
- [ ] `G2` Salón de espera — sillones bajo sábanas, chimenea apagada, mirador.
- [ ] `G12` Salón de música — piano cerrado, el único cristal grande de la planta, mirador.
- [ ] `G6` Biblioteca podrida — gotera, libros hinchados; MAN-12, MAN-13 (la pluma), MAN-14.
- [ ] `G7` Administración — armario con llave, el registro de 2008 (MAN-16), MAN-05, MAN-17.
- [ ] `G3` Comedor sin ventanas — la mesa donde Clair explica.
- [ ] `G21` Antecomedor — aparador, el paso de los platos.
- [ ] `G5` Galería de retratos — diez metros, placas MAN-08…MAN-11, **tu cara** en los retratos.
- [ ] `G8` Corredor frío — sin lámpara, el sitio más frío.
- [ ] `G9` Cuarto del bebé — la cuna (MAN-20), MAN-25 (la sexta muesca).
- [ ] `G4` Cocina y despensa — la lata que cae, llave inglesa.
- [ ] `G14` Office y lavadero, `G16` Cuarto de la ropa (alcanfor, sábanas), `G15` Patio, `G20` Leñera, `G18` Guardarropa (perchas con número, un paraguas), `G13` Gabinete, `G23` Cuarto de plancha, `G17` Corredor de servicio (siete puertas).

**Planta primera**
- [ ] `P1` Rellano — el ventanal, la placa de las normas (MAN-04).
- [ ] `P3` **106** — mini-casa (dormitorio, sala, cocina), el reloj a las 5:54 (MAN-06), el radiador que no gana, la lámpara, **el portátil** (mapa de Damian), punto de guardado.
- [ ] `P4` 105 — la de Agnes; MAN-18, MAN-19; comparte muro con la 106.
- [ ] `P9` 102 — ventana rota. `P8` Baño — espejo empañado (susto 57). `P5`/`P10`/`P11` — clavadas; dentro, sábanas, el armario abierto de la 103.
- [ ] `P6` Office de planta, `P13` Descansillo de atrás, `P15` Corredor del ala oeste, `P14` Cuarto del fondo (MAN-24), `P16` Habitación sin número, `P7`/`P7b` Ala este tapiada; maniquí (MAN-23); caja de música del ala fría (MAN-15); MAN-21, MAN-22.

**Sótano**
- [ ] `S1` Escalera de servicio, `S6` Paso, `S2` Carbonera (la palanca, la pala), `S7` Caldera (muere al amanecer del Día 2), `S5` Despensa fría (el tarro de Margaretha, la lata), `S3` Bodega (vaho doble, susto 47).

**General**
- [ ] Muebles bajo sábanas en las alas selladas.
- [ ] Ninguna figura ni cara bajo nada; nada nombrable que sea la Efige.

## 5. Luz

- [ ] Sin luz direccional fuera; cielo gris de tapa.
- [ ] **Lámparas de ámbar** con caída a cero en 4 m (regla de §10.5).
- [ ] **El farol del porche** encendido hasta las nueve, luego apagado.
- [ ] **Faroles y farolas del jardín:** apagados.
- [ ] **Regla de luz y cristal** en cada ventana con luz dentro (también la pantalla del portátil).
- [ ] La 106 pierde un 15 % de saturación cada noche (postproceso por volumen).
- [ ] Lumen software: probar interiores oscuros y el rendimiento.

## 6. Blueprints y sistemas del edificio

- [ ] **Personaje y sistema de interacción** (traza desde la cámara, aviso «Abrir», llamada a `Interactuar` de `BP_Puerta_Hotel` y del resto de objetos). Sin HUD: sólo el aviso.
- [ ] **Objetos examinables** (MAN-01…25): Blueprint común con texto, niveles de Mirada y flag.
- [ ] **Flags del slice** que tocan el hotel: `LLAVE_106`, `CLAIR_PRESENTADA`, `REGISTRO_HOJEADO`, `NORMA_LEIDA`, `LAMPARA_APAGADA`, `SEMICIRCULO_VISTO`, `CALDERA_MUERTA`, `PALANCA`, `REGISTRO_2008`, `MIRADA_1`, `CAJA_MUSICA`, `PLUMA_ENCONTRADA`, `LA_105`.
- [ ] **Interruptor de la lámpara** de la 106 (`LAMPARA_APAGADA`).
- [ ] **Guardado sólo en la 106.**
- [ ] **El reloj de la torre y el de la 106**: parados a las 5:54.
- [ ] **La caldera** que muere y el radiador.
- [ ] **Desbloqueos por día:** biblioteca (Día 3), escalera de atrás (Día 3), la 105 (la abre Clair).
- [ ] **Clair** tras el mostrador: puntos de colocación y recorrido.
- [ ] **Navmesh** de las tres plantas para Clair y los Vecinos (que ocupan huecos, no persiguen).

## 7. Exterior del hotel

- [ ] Glorieta de carruajes con la **fuente seca** de dos tazas.
- [ ] **Árboles muertos** (Dead Tree de Fab) en el jardín.
- [ ] Setos de boj seco: material y colisión (hoy sin colisión).
- [ ] Verja y pilares: material de hierro; el portón de la verja (¿se abre?).
- [ ] Rampa de carros y patio de carros.
- [ ] La grava como **sonido firma** (pasos; los once pasos del susto 23).
- [ ] La parada del autobús en la grava (llegada del Día 1).

## 8. Audio del edificio

- [ ] Viento que no para, crujidos de madera, gotera de la biblioteca.
- [ ] Radiador de la 106 (100 Hz, «no gana nunca»).
- [ ] Puertas (ver §3), pasos sobre grava, madera, baldosa y agua.
- [ ] Sin pájaros, insectos ni perros.

## 9. Rendimiento

- [ ] **La hiedra seca tiene 374.580 triángulos**: comprobar el coste con Nanite y, si hace falta, aligerarla en Blender.
- [ ] **Colisión compleja como simple** en las mallas grandes: medir; pasar a colisión simple las que se pisan poco.
- [ ] Contar actores sueltos (45 puertas + objetos) y luces dinámicas.
- [ ] Objetivo: **1080p/60 en una RTX 3060** con Lumen software; medir con `stat unit` dentro y fuera.
