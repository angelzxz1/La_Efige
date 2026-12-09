# Grand Hotel Heinrich · lo que falta para terminarlo

> Sección: **construcción del hotel** (exterior, interior, puertas, sistemas del edificio).
> Fuentes: biblia §4.8, §10.3, §10.5, §10.6 y §16 · `09 Planos/v3/plano_v3.py` · `08 Fuentes (markdown)/07-lore-00-indice.md` (objetos MAN) · `12-mapa-pueblo.md` P13.
> Si algo de aquí choca con la biblia, manda la biblia.
> Marca `[x]` lo terminado y añade la fecha; `[~]`, hecho de forma provisional. Lo que necesita decisión del autor lleva **❓ DECIDIR**.

Última revisión: 6-XII-2026

---

## 0. Hecho hasta ahora
- [x] **Hotel por piezas, como un lego** (6-XII). La estructura, la fachada, la cubierta, el porche, la torre, la escalinata y los tablones salen por piezas: 394 actores sueltos en `Oakhaven/Hotel/<Grupo>/<familia>`, con 170 mallas (`/Game/Efige/Hotel/Piezas/`); las piezas iguales comparten malla, giradas o en espejo (6 esquinas de sillares con 2 mallas; 106 ventanas con 19; 44 arcos con 5). Para cambiar todas las copias de una pieza, se cambia su malla; para una sola, se le pone otra al actor.
- [x] **Todo el resto, también por piezas** (6-XII). La hiedra (213 matas), el jardín, los setos, la verja (en tramos de 15 barrotes: 39 tramos iguales con una malla), los faroles (uno solo, repetido: 8 del camino y 2 de la escalinata, otra malla), el césped y el realismo (cada bajante con su embudo y sus abrazaderas, cada canalón, cada cortina con su barra, cada chorretón…). En total 841 piezas y 481 mallas.
- [x] **Lo tocado a mano se respeta** (6-XII). `importar_hotel.py` ya no machaca lo que se mueva, gire, escale, cambie de malla o borre en el editor (etiquetas `Pieza=` y `Puesta=` en cada actor; el registro es la nota `Hotel_Registro_piezas`). Para volver a lo de Blender: `importar_hotel.py colocar reiniciar`.
- [x] **Hiedra de Quixel** (7-XII). La hiedra seca de Blender ya no se exporta: `blender_exportar_hotel.py` apunta en `hiedra.json` qué trozos de qué muros cubría (rejilla de 40 cm, 2.000 celdas en 33 caras de muro) e `importar_hotel.py` los llena con 532 matas de la English Ivy de Quixel (https://www.fab.com/listings/3b14e8ce-d4fe-4efa-af61-16335108b36f), pegadas a la pared, de cara afuera (cada mata se prueba con trazas contra el muro ya puesto: si se sale por una esquina o queda sobre una ventana, va una más pequeña o ninguna; así no flota), con giro, tamaño y espejo al azar (semilla fija). Las matas son copias con Nanite (`/Game/Efige/Hotel/Hiedra`) y van con `MI_Hotel_Hiedra_Quixel`, hija del nuevo maestro de follaje `M_Oakhaven_Follaje` (`material_follaje.py`): hojas de otoño, cada una al azar entre óxido y ocre, mates (7-XII). **Excepción a la paleta de exteriores, decidida por el autor:** saturación 25 % en vez de ≤ 12 % (con 12 % se veía gris junto al ladrillo); falta apuntarla en la biblia. Sin colisión. Se respetan si se tocan a mano, como las piezas.
- [x] **Parpadeo entre fachada y estructura** (6-XII). Las caras de objetos distintos que coincidían en el mismo plano (las jambas de piedra del portón con las de ladrillo, las buhardillas con su carpintería, las chimeneas con los muros…) se separan 4 mm al exportar (`separar_coplanares`); el marco siempre queda delante del vidrio.
- [ ] **Muros por tramos.** Los muros de cada planta (`PB_Muros`, `P1_Muros`, `SO_Muros`) siguen siendo una pieza cada uno, porque en Blender son un solo sólido. Partirlos en tramos (entre esquinas y vanos) corta el ladrillo continuo; decidir si compensa.
- [ ] **Rendimiento con 841 actores.** Con Nanite no debería notarse; si hiciera falta, las piezas repetidas pueden pasar a instancias (ISM) o a un HLOD sin perder la edición por piezas.


- [x] Modelo de Blender (plano v3) exportado en 13 mallas e importado con Nanite en `/Game/Efige/Hotel/Mallas` (`importar_hotel.py`). — 5-XII
- [x] Colocado sobre la terraza de +13,5 (planta baja a +15; fachada en y 232). — 5-XII
- [x] Una instancia de `M_Oakhaven_Superficie` por material, con el color de Blender pasado por la paleta. — 5-XII
- [x] Texturas de Fab: **ladrillo** (Brick Wall Worn) y **pizarra** (Slate Roof). — 5-XII (desde el 6-XII, por UV)
- [x] Puertas separadas de las mallas: 45 hojas, cada una un `BP_Puerta_Hotel` con bisagra (`puertas_hotel.py`). — 5-XII
- [x] **Números de las habitaciones** (8-XII, `blender_numeros.py` + `numeros_hotel.py`): latón recortado, 7 cm, Libre Caslon (OFL, en `Fuentes_3D/Tipos`), en la cara del pasillo a 1,55 m y colgados de la hoja: 101, 102, 103, 105 y 106 (ésta, hacia el rellano). La 104 tiene el «10» y la sombra del 4 (`MI_Hotel_Sombra_numero`). La P16 no lleva número.

---

## 1. Mallas y estructura

- [x] **UV automáticas en las mallas de Blender** (6-XII-2026). `blender_exportar_hotel.py` (uv_metros) proyecta en caja a escala real (1 UV = 1 m) en todas las mallas del hotel y en las hojas de puerta (en el marco de la hoja: la veta gira con ella). Precisión completa de UV en Unreal. Ladrillo y pizarra pasan de triplanar a UV (Tiling 0,5 = 2 m por repetición): una lectura por textura en vez de tres. Decidido con el autor: UV automáticas + UV a mano sólo en las piezas de cerca.
- [x] **Ladrillo continuo** (6-XII-2026). `uv_ladrillo_continuo` en `blender_exportar_hotel.py`: en todo el ladrillo del hotel (muros de las dos plantas, torre, porche, chimeneas, buhardillas) las hiladas doblan las esquinas y entran en las jambas sin cortarse; la única costura de cada contorno queda en la esquina más al norte (la trasera). Se rehace solo al reexportar.
- [x] **Hiladas a la altura de dinteles e impostas** (6-XII). La textura del ladrillo va a su tamaño (2,55 × 1,275 m: hilada de 7,5 cm; antes salía estirada al doble de alto) y la V del ladrillo ya no es la altura sin más: `hiladas(z)` lleva a una junta cada altura donde el ladrillo empieza o acaba (zócalo, alféizares a 0,90, cabezas de ventana a 2,45, impostas a 3,20/3,50 y 6,20/6,50, cornisa a 7,00…; 23 alturas, el 95 % del borde del ladrillo), estirando la hilada entre ellas como mucho un 5 %. Se rehace solo al reexportar.
- [ ] **Cabezas de las puertas de la planta baja (2,20 m).** Quedan a un tercio de hilada de la junta: con las ventanas a 2,45 no caben las dos (25 cm = 3⅓ hiladas). Si los huecos de puerta subieran a 2,225 m (o bajaran a 2,15) en Blender, casarían. Decisión del autor (toca el modelo).
- [ ] **UV de detalle.** Revisado el 6-XII: granito, arenisca, pintura, metal, grava y telas no tienen dirección; la UV automática en metros les basta. La madera (Wooden Planks y Wood Planks) tiene las tablas a lo largo de V: en muros van en vertical y en suelos hacia el norte. Revisar sala por sala cuando se amueble (en algunas el suelo debería ir este-oeste) y en la escalera (las tablas, a lo largo del peldaño). Molduras: `SICKA_MouldingSet` (3D, con UV propias) en lugar de una *trim sheet*.
- [x] **Bandas crema del ladrillo** (8-XII): interruptor `Bandas` en `M_Oakhaven_Superficie` (`material_maestro.py`). Dos hiladas crema cada 1,20 m (16 hiladas), contadas por la V de la UV, así que caen en las juntas de la textura. Tinte de la banda en `importar_hotel.py` (`bandas=`).
- [x] **Paredes interiores y suelos por sala** (6-XII). En la exportación (`SALA_MAT` de `blender_exportar_hotel.py`, con las salas de `geo_v3.json`): las caras de ladrillo que miran a una sala pasan a papel pintado (salones, habitaciones, vestíbulo, pasillo), yeso (servicio, cocina, baño, alas tapiadas) o pared clara (cuarto del bebé). Los suelos de trabajo de cada sala salen con su suelo: madera, baldosa hidráulica (vestíbulo), baldosa sucia (cocina, office, corredor de servicio, aseos, baño), piedra o tierra (sótano, leñera), losas (patio). El sótano y el patio conservan su piedra o ladrillo. No se toca el `.blend`. Para cambiar el material de una sala, se edita `SALA_MAT` y se reexporta.
- [ ] **Yeso, pared clara y techos con textura.** Hoy son color plano (`INT_Pared_yeso`, `INT_Pared_clara`, `INT_Techo`). Falta una superficie de yeso de Fab (p. ej. «Old Damaged Wall» de la Fase 1). Las jambas de puertas y ventanas siguen en ladrillo por dentro.
- [~] **Techos** de cada planta: las caras de abajo de los forjados ya son `INT_Techo` (6-XII). Faltan el techo de la planta primera (bajo la cubierta) y las molduras del vestíbulo, el comedor y los salones (`SICKA_MouldingSet`).
- [x] **Zócalos, rodapiés y marcos** de las puertas. Marcos hechos (8-XII, `marcos_hotel.py medir` → `blender_marcos.py` → `marcos_hotel.py`): chambrana de madera por las dos caras con cornisa y plintos, y forro en el hueco, en las 38 puertas interiores (no en la enjalbegada ni en las exteriores). El grueso del muro se mide en el nivel. Los 10 arcos (sin hoja) llevan el mismo marco a su medida (`SM_Arco_*`). **Rodapiés** (`blender_rodapies.py`): 17 cm + junquillo en toda pared interior de la planta baja y la primera que llega al suelo (827 m); el sótano es de piedra y no lleva. Faltan zócalos (friso de madera) si se quieren en alguna sala.
- [x] **El tabique de la puerta de servicio** (8-XII, `SM_Tabique_servicio`, en `blender_marcos.py`): en el plano v3 la puerta sólo tenía dos machones. Ahora hay muro sobre ella hasta el forjado y el lado este del hueco de la bajada al sótano está cerrado, escalonado bajo los peldaños y la meseta. Corregirlo también en `geo_v3.py` si se vuelve a construir el hotel desde Blender.
- [ ] **Escaleras:** comprobar peldaños (alto/huella), barandillas y colisión de la principal (`G10`, ida y vuelta con meseta bajo el ventanal), la de servicio (`S1`) y la de atrás (`G22` → `P6`/`P13`).
- [x] **Cristales de las ventanas** (8-XII, `vidrios_hotel.py`): el modelo los tenía opacos; ahora `M_Oakhaven_Vidrio`, translúcido de dos caras con reflejo por píxel (opacidad 0,12 de frente, 0,65 de canto). `importar_hotel.py` lo mantiene al reimportar. Falta comprobar de noche la regla de luz y cristal con la 106 encendida. **Ojo:** hasta el 8-XII (tarde) las mallas con vidrio seguían en Nanite, que no pinta translúcidos: el cristal no se veía. Ahora esas 12 mallas (ventanas, miradores, ojiva de la torre, chorretones) van sin Nanite (`sin_nanite` en `importar_hotel.py` y `chorretones_hotel.py`).
- [x] **Chorretones bajo los alféizares** (8-XII, `chorretones_hotel.py`): en Unreal salían como 24 rectángulos negros opacos (el alfa de Blender no se exporta). Ahora `M_Oakhaven_Chorreton`, modulado: oscurece el ladrillo en hilos verticales, fuerte bajo la piedra y deshecho hacia abajo. `importar_hotel.py` lo mantiene al reimportar.
- [~] **El ventanal del rellano (`P1`)**, donde se ve el semicírculo: cristal, marco y vista exterior despejada. Comprobado (8-XII): cristal (desde que va sin Nanite), carpintería de 3 × 3 y vista despejada a la glorieta, la fuente y la verja. Por dentro era ladrillo visto: ahora forro, repisa, faldón y chambrana de madera (`SM_Ventanal_rellano`, `blender_marcos.ventanal`). Reflejos de capa frontal de Lumen activados en `Exposicion_fija` (`construir_oakhaven.py`): sin ellos el vidrio no refleja la sala. Falta comprobar de noche, con las dos lámparas, que «devuelve a Damian» (hace falta la noche).
- [~] **La ventana rota de la 102 (`P9`)** — de ahí sale la corriente que mueve la puerta de la 105. Hecha la rotura (8-XII, `blender_ventana_rota.py` + `ventana_rota_hotel.py`): en el modelo era sólo la carpintería, sin cristal. Ahora arriba a la izquierda quedan dientes en el marco, arriba a la derecha el cristal entero, abajo a la izquierda un trozo grande colgando y abajo a la derecha nada (por ahí entra el aire); y 70 cristales en la tarima, hacia dentro (la rompieron desde fuera), y seis en el travesaño. Vidrio sucio propio (`MI_Vidrio_roto`, opacidad 0,4: con el limpio no se veían). Falta: el vaho que se tuerce hacia el pasillo (interactuable) y el sonido del aire.
- [x] **Balcón de la 106** sobre el mirador del salón de música: puerta-ventana de dos hojas que se pueda abrir. (8-XII, `blender_balcon_106.py` + `balcon_106.py`): la pieza fija `Ventana_16` se cambia por un cerco fijo (con el montante de arriba) y dos hojas `BP_Puerta_Hotel` que se abren hacia dentro, 85°, cada una por su lado, con el mismo aviso «[E] ABRIR» que las puertas. Las cortinas se recogen 45 cm. El rodapié ya no cruza el umbral (`blender_rodapies.con_muro`). **Si se vuelve a pasar `importar_hotel.py`, la pieza fija vuelve: hay que pasar `balcon_106.py` otra vez.**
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

- [x] `HOT_Piedra_clara` — **Rough Sandstone Rock**, desaturada y teñida con el crema de Blender, 1 m por repetición, normal al 30 % (piedra labrada) (6-XII, `importar_hotel.py fab`). Sustituye al granito provisional.
- [x] `HOT_Pintura_verde_oscuro` — **Flaked Paint Wall** teñido de verde oscuro (6-XII, `importar_fab_cache.py` + `importar_hotel.py fab`).
- [x] `HOT_Hierro_forjado` — **Rusty Metal**, desaturado al 90 % (6-XII, `importar_fab_cache.py` + `importar_hotel.py fab`).
- [x] `HOT_Granito_pulido` — **Gray Granite**, rugosidad 0,45 (6-XII, `importar_fab_cache.py` + `importar_hotel.py fab`). También `HOT_Zocalo_almohadillado`.
- [x] `HOT_Baldosa_del_porche` — **Patterned Floor Tiles**, desaturación 0,88 (6-XII, `importar_hotel.py fab`). Falta llevarla al vestíbulo (hoy su suelo es `Forjado`).
- [x] `HOT_Losas_de_piedra` — **Gray Granite** con humedad 0,3 (6-XII, `importar_fab_cache.py` + `importar_hotel.py fab`).
- [x] `HOT_Grava` — **Gravel Road** (6-XII, `importar_fab_cache.py` + `importar_hotel.py fab`). `HOT_Tierra` → **Gravel Ground**.
- [x] `HOT_Tablones_viejos` y `Clavada_tapiada` — **Wooden Planks** (superficie de 4×2 m, `Proporcion` 2) (6-XII, `importar_hotel.py fab`). `Escalera` y `Forjado` → **Wood Planks** (2×2 m). La «Wooden Planks» 3D (`vkbhceaqx`) se descartó: es un atlas.
- [ ] `HOT_Seto_muerto`, `HOT_Cesped_muerto`, `HOT_Tierra`, `HOT_Corteza` — vegetación muerta.
- [x] `HOT_Letras_doradas` — el rótulo GRAND HOTEL HEINRICH (6-XII). La exportación convierte en malla los textos visibles de Blender (las etiquetas ocultas siguen fuera); las letras y los herrajes del portón van en latón (`MI_Brass_dim`). ❓ DECIDIR si el dorado cuenta como color pleno; hoy, de noche y sin luz directa, se lee apagado.
- [ ] `HOT_Esfera_del_reloj` — las tres esferas paradas a las **5:54**.
- [~] `Forjado`, `Escalera`, `Puerta_cerrada`, `Clavada_tapiada`, `Enjalbegada` — materiales de trabajo del blockout. Provisionales desde el 6-XII: madera de Fab en forjados, escalera y puertas clavadas; **Flaked Paint Wall** en `Puerta_cerrada` y `Enjalbegada`. Cuando haya suelos reales por sala (§1), cada sala con el suyo.
- [~] Interiores. Hecho el 6-XII: sábanas (`REA_Sabanas_polvo` → **White Gray Linen**, teñido `#878174`), cortinas (`REA_Cortina_terciopelo` → **Red Velvet**, granate `#4C1D1B`, color pleno) y latón (`REA_Laton` → `MI_Brass_dim` de RealMaterials). Papel pintado (**Old Decorative Wallpaper**) y suelos (**Wood Planks**, **Patterned Floor Tiles**, **Dirty Floor Tiles**), puestos por sala. Falta el yeso húmedo.
- [ ] **Desconchones, manchas de humedad y hollín** (decals) en las alas selladas.
- [ ] Revisar la **paleta**: saturación ≤ 12 % fuera, salvo ladrillo, farol y terciopelo; el suelo nunca más claro que el cielo.

## 3. Puertas

- [ ] **Hojas interiores de verdad.** Hoy son tablas lisas de 5 cm. Buscar en Fab una puerta de época (cuarterones, pomo de latón) y cambiarla en `SM_Puerta_hoja_*`.
- [x] **Puertas como nuevas** (6-XII, decisión del autor: el hotel está reparado). Interiores (`Puerta_cerrada`) y exteriores (`Puerta_pintura_nueva`, el verde de la carpintería) en pintura satinada lisa, sin desconchones; herrajes del portón en latón (`MI_Brass_dim`). La carpintería de las ventanas (`HOT_Pintura_verde_oscuro`), también lisa y nueva (6-XII; el autor lo fija en la biblia §10.6). Las alas muertas siguen tapiadas y deterioradas.
- [x] **Puertas dobles sin hueco** (6-XII): en el modelo, las hojas del portón y del portón de carros dejaban 2 cm en el centro; la exportación lleva el canto de cada hoja hasta el eje.
- [ ] **Picaportes y bocallaves.** El del cuarto del bebé (`G9`), **sin polvo**.
- [ ] **Puertas clavadas** (101, 103, 104, `P7`, `P16`): que se vean los tablones clavados, no una caja.
- [x] **Número caído de la 104** y la sombra del 4 en la puerta (8-XII, `numeros_hotel.py`).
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
- [~] **Lámparas de ámbar** con caída a cero en 4 m (regla de §10.5). Hechos (8-XII, `blender_aplique.py` + `luces_hotel.py`): seis apliques de latón con tulipa opalina, 2300 K, 12 cd, radio 4 m: cuatro en el pasillo `P2` y dos en el rellano `P1`. Etiqueta `OakhavenLuces` para el apagador general. Faltan el resto de salas.
- [~] **El farol del porche** encendido hasta las nueve, luego apagado. Encendido (8-XII, `luces_hotel.py`): vidrio emisivo (`MI_Hotel_HOT_Farol_encendido` → `M_Oakhaven_Tulipa`) y PointLight de 2200 K bajo su base, etiqueta `OakhavenFarolPorche`. Falta que lo apague el reloj del juego a las nueve (aún no hay reloj).
- [ ] **Faroles y farolas del jardín:** apagados.
- [ ] **Regla de luz y cristal** en cada ventana con luz dentro (también la pantalla del portátil).
- [ ] La 106 pierde un 15 % de saturación cada noche (postproceso por volumen).
- [ ] Lumen software: probar interiores oscuros y el rendimiento.

## 6. Blueprints y sistemas del edificio

- [x] **Sistema de interacción** (8-XII, `Scripts/interaccion.py`): componente `BP_Interaccion` en el personaje; traza desde la cámara hasta 2,2 m más allá de Damian; aviso `WBP_Aviso` abajo y centrado: «[E]   ABRIR» / «[E]   CERRAR» / «CERRADA», con la tecla que tenga asignada `IA_Interact` (no escrita a mano); la salida Started de `IA_Interact` llama a `Interactuar` de la puerta. Falta: el resto de objetos (EXAMINAR, APAGAR…) cuando existan; hoy sólo puertas.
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

- [x] Glorieta de carruajes con la fuente de dos tazas, **con agua que corre** (7-XII, a petición del autor; antes «fuente seca» con hielo): `Scripts/fuente_hotel.py` (+ `blender_fuente.py`, `texturas_agua.py`). **Sonido del agua** (8-XII, `Scripts/sonido_hotel.py`): un AmbientSound en bucle con el agua corriendo (*Forest Stream 2 Water* de *Essential Ambience SFX*, sin pájaros; `ATT_Fuente`, se oye a unos 35 m y se apaga con filtro). **Salpicaduras** (8-XII, `Scripts/salpicaduras_hotel.py`): `NS_Fuente_Salpicadura` (Niagara, gotas en CPU, `M_Oakhaven_Gota` iluminada y sin sombras, se apaga a más de 40 m) en los dos anillos donde cae el agua de las tazas (r 1,30 m en el pilón, 0,74 m en la taza grande).
- [x] **Árboles muertos** (8-XII). Los dos *Dead Tree* de Quixel de la lista de compra (6 m, `qlEtl`, y 9 m, `rlthg`; calidad media, glTF) en los 9 marcadores de `Oakhaven/Hotel/Arboles_pendientes`: `Scripts/arboles_hotel.py` elige el de altura más parecida, lo escala (×0,88…×1,19), lo gira al azar con semilla fija y lo entierra 25 cm. Copias con Nanite y colisión compleja en `/Game/Efige/Hotel/Arboles`, con `MI_Hotel_Arbol_muerto_*` (hija de `M_Oakhaven_Superficie`: desaturación 0,75, brillo 0,62). Actores en `Oakhaven/Hotel/Arboles_muertos`.
- [x] Setos de boj seco (8-XII). `Scripts/setos_hotel.py`: las piezas de Blender conservan su forma recortada y se cubren con 2.007 matas del *Boxwood* de Quixel (calidad media; copias con Nanite en `/Game/Efige/Hotel/Boj`, `MI_Hotel_Boj_seco` hija de `M_Oakhaven_Follaje`, paja y pardo rojizo al 30 %), en un solo actor `Setos_boj` con un componente instanciado por variante y recorte a 250 m. El núcleo pasa a ramaje pardo oscuro y las piezas paran al jugador con su forma. Hay que volver a ejecutarlo después de `importar_hotel.py`.
- [x] Verja y pilares (8-XII). La verja ya tenía el hierro oxidado (`HOT_Hierro_forjado`) y colisión. **El portón, entreabierto y oxidado** (decisión del autor, 8-XII): `Scripts/blender_porton.py` hace una hoja de hierro forjado (barrotes con lanza, arco que sube al centro, anillas, barrotes «de perros», pernios) y `Scripts/porton_hotel.py` pone dos entre los pilares: la del oeste cerrada; la del este abierta 68° hacia dentro, vencida y atascada en la grava de la rampa. Queda un paso de algo más de un metro. Material `MI_Hotel_Porton_hierro` (hija del hierro de la verja).
- [x] **La Cuesta y la rampa del portón** (8-XII). `Scripts/rampa_hotel.py`: La Cuesta entera (las 16 piezas `cuesta_hotel_*`) empedrada con el *Cobblestone Road* de Quixel (`MI_Oakhaven_Empedrado`, proyectado desde el mundo, oscurecido a la luminancia de la grava). Las calles del blockout van 45 cm por encima del terreno y La Cuesta acababa en un escalón de medio metro tras el portón: ahora baja a la grava por `Rampa_porton` (3,80 m, 14 %). Hay que volver a ejecutarlo después de `construir_oakhaven.py`.
- [x] **Rampa y camino de carros** (8-XII). `Scripts/carros_hotel.py`: la rampa del portón de carros (G15), empedrada como La Cuesta; un camino de grava desde la explanada, por el costado este (y 26,5…30 m), hasta el patio de carros (antes era un rectángulo de grava que no llevaba a ninguna parte). Hay que volver a ejecutarlo después de `importar_hotel.py colocar`. La carretera, empedrada también (el autor, 8-XII; `rampa_hotel.py`).
- [x] **La grava del jardín** (8-XII): la *Gravel Road* se leía como asfalto liso; ahora *Roof Gravel* de Quixel, suelta y parda (`TEXTURAS_FAB` en `importar_hotel.py`, modo `fab`).
- [x] **Pasos según el suelo** (8-XII, `Scripts/sonido_hotel.py` + `BP_Pasos`): un componente en el personaje da un paso cuando un pie de la animación toca el suelo y al caer (8-XII, a petición del autor). Cada pie se mide sobre el suelo que tiene debajo (vale en cuestas y bordillos), con umbrales que van de andar (baja de 11 cm tras subir de 15) a correr (12 / 20); los pies alternan y hay 0,2 s mínimo entre pasos, para que las juntas de las piezas no den pasos dobles. Corre a partir de 5 m/s, y lo hace sonar según el Surface Type de debajo (grava, piedra, madera, tierra, metal, hojas, barro; por defecto, piedra lisa). Materiales físicos `PM_*` en `/Game/Efige/Audio`, puestos en las instancias de material y en los componentes; el Landscape, tierra. Sonidos de *Essential Footsteps SFX*. Hay que volver a ejecutarlo después de `importar_hotel.py` y de los scripts que vuelven a poner piezas.
- [x] La grava como **sonido firma**: los once pasos del susto 23 (8-XII, `Scripts/susto_pasos_hotel.py` + `BP_Susto_Pasos`). Once pasos de grava, graves y regulares (cada 1,35 s), que vienen del camino de carros y se paran bajo el balcón de la 106. Hoy se disparan 20 s después de entrar en la 106 (una caja); cuando exista el guion del slice, que llame a `Empezar` el autoguardado del min. 22. Falta: que la lámpara encendida con alguien fuera suba la VIGILANCIA (guion 4.3), cuando exista ese sistema.
- [~] ~~La parada del autobús en la grava~~ — no va en el hotel (8-XII, decisión del autor): el autobús del Día 1 para en el andén de la **estación de autobuses** (guion 1.2; sector Báthory, 243 / −112, cota −5) y Andrew lleva a Damian en coche al hotel. Se hace con la estación. Biblia y `08-vertical-slice` dicen «para en la grava»: pendiente de que el autor los iguale.

## 8. Audio del edificio

- [ ] Viento que no para, crujidos de madera, gotera de la biblioteca.
- [ ] Radiador de la 106 (100 Hz, «no gana nunca»).
- [ ] Puertas (ver §3). Pasos: hechos (grava, madera, baldosa = piedra); falta el agua (charcos: Surface Type propio y sonido de chapoteo).
- [ ] Sin pájaros, insectos ni perros.

## 9. Rendimiento

- [ ] **La hiedra**: ya no son los 374.580 triángulos de Blender sino 532 matas de Quixel con Nanite (hoja enmascarada; con 724 eran 645.000 triángulos). Medir su coste con `stat unit` y `stat gpu` cerca de las alas muertas; si pesa, subir `HIEDRA_CELDA` en el exportador (menos matas).
- [ ] **Colisión compleja como simple** en las mallas grandes: medir; pasar a colisión simple las que se pisan poco.
- [ ] Contar actores sueltos (45 puertas + objetos) y luces dinámicas.
- [ ] Objetivo: **1080p/60 en una RTX 3060** con Lumen software; medir con `stat unit` dentro y fuera.

## Nota técnica (9-XII)

- **Git LFS dejaba los `.uasset` de solo lectura** tras cada commit (`lockable` en `.gitattributes`), y Unreal no podía volver a guardar un recurso ya commiteado: fallaba sin aviso en pantalla («Cannot remove … as it is read only» en el log). Se desactivó en este repositorio (`git config lfs.setlockablereadonly false`, en `.git/config`) y se volvieron a guardar los marcos, los rodapiés, el aplique y `M_Oakhaven_Tulipa`. En otro clon hay que repetir ese `git config`.

- **Puertas y ventanas dobles = un solo actor (9-XII).** `BP_Puerta_Hotel` tiene una segunda hoja (`Hoja2`, vacía en las sencillas) que gira en espejo (`Yaw_hoja2 − Angulo_actual`); un «[E] ABRIR» abre o cierra las dos. Así quedan el portón (`EXT_porton`), el portón de carros (`EXT_carros`) y el balcón de la 106 (`P3_balcon`): 43 actores para 45 hojas. Una doble nueva se añade en `puertas_hotel.DOBLES` (las dos hojas tienen que abrir en sentidos contrarios). De paso se arregló `Actualizar`: la hoja giraba un paso por delante de `Angulo_actual` y el tick se apagaba dos pasos antes de llegar.
