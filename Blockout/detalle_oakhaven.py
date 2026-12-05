# -*- coding: utf-8 -*-
"""
LA EFIGE · Detalle urbano del blockout de Oakhaven (casco viejo + La Cuesta)
============================================================================
Python puro (no importa unreal): calcula dónde van aceras, bordillos, pretiles y muros de
contención, callejones con escalones y barandas, puertas con su escalón, contraventanas,
farolas apagadas, guardacantones de la plaza, árboles muertos y el bulevar de la Calle del Mercado.
Devuelve una lista de piezas; construir_oakhaven.py las coloca como instancias (un actor por tipo).

Coordenadas del plano: x = este, y = norte, metros, origen el roble. Rotaciones:
  ("yaw", ang_mat, pitch, roll)   → ángulo matemático del lado largo (desde el este, antihorario)
  ("eje", dx, dy, dz)             → cilindro orientado según ese vector
Se puede probar fuera del editor:  python detalle_oakhaven.py   (imprime el recuento).
"""
import math, random

R_CASCO = 200.0           # casco viejo: la cuadrícula (ver en_casco) o lo que queda a menos de 200 m del roble
CALLES_ENTERAS = ("cuesta_hotel", "calle_mercado", "procesion", "carretera")   # se detallan enteras dentro del valle
BULEVAR = "calle_mercado"
ACERA = 1.2               # ancho de acera por defecto (m); cada calle trae el suyo en oakhaven.json («acera»)

def en_casco(x, y):
    """La cuadrícula del plano v2 (x −190…205, y −190…118) o el entorno de la plaza."""
    return (-190 <= x <= 205 and -190 <= y <= 118) or math.hypot(x, y) < R_CASCO
BORDILLO = 0.17           # altura del bordillo sobre la calzada
SOBRE_CALZADA = 0.45      # la calzada del blockout queda 0,45 m sobre la cota (ver tira())


class Geo:
    def __init__(self, D, cota):
        self.D, self.cota = D, cota
        self.calles = D["calles"]
        self.casas = [c for c in D["casas"]]
        self.quitadas = set()     # casas de relleno que se quitan para abrir callejones
        # edificios con nombre (no son relleno: no se quitan ni se pisan). (cx, cy, w, d, ángulo en grados)
        L = D["lugares"]
        inv = L["invernaderos"]
        ys = [y for _, _, y, _, _ in inv]
        self.obstaculos = [tuple(L["nave"]), tuple(L["ayuntamiento"]), tuple(L["casa_andrew"]),
                           (inv[0][1], (max(ys) + min(ys)) / 2, inv[0][3], max(ys) - min(ys) + inv[0][4], 0),
                           (L["capilla"][0] - 4, L["capilla"][1] + 2, 26, 11, D["angProcesion"] - 180),
                           (L["casa_parroquial"][0], L["casa_parroquial"][1], 15, 10, D["angProcesion"] - 120)]
        self.partes = []          # trozos de casa que quedan a los lados de cada callejón
        self.indexar()

    def indexar(self):
        self.rejilla = {}
        for i, (cx, cy, w, d, a, h, k) in enumerate(self.casas):
            if i in self.quitadas: continue
            r = math.hypot(w, d) / 2 + 1
            for gx in range(int((cx - r) // 20), int((cx + r) // 20) + 1):
                for gy in range(int((cy - r) // 20), int((cy + r) // 20) + 1):
                    self.rejilla.setdefault((gx, gy), []).append(i)

    def casa_en(self, x, y, margen=0.0):
        for i in self.rejilla.get((int(x // 20), int(y // 20)), ()):
            if i in self.quitadas: continue
            cx, cy, w, d, a, h, k = self.casas[i]
            c, s = math.cos(a), math.sin(a)
            lx = (x - cx) * c + (y - cy) * s; ly = -(x - cx) * s + (y - cy) * c
            if abs(lx) <= w / 2 + margen and abs(ly) <= d / 2 + margen:
                return i
        for cx, cy, w, d, a in self.obstaculos:
            a = math.radians(a); c, s = math.cos(a), math.sin(a)
            lx = (x - cx) * c + (y - cy) * s; ly = -(x - cx) * s + (y - cy) * c
            if abs(lx) <= w / 2 + margen + 0.5 and abs(ly) <= d / 2 + margen + 0.5:
                return -1         # edificio con nombre
        return None

    def en_calzada(self, x, y, extra=0.0, salvo=None):
        """¿Cae (x, y) sobre la calzada de alguna calle (ancho/2 + extra)?"""
        for k, c in self.calles.items():
            if k == salvo: continue
            if _dpoly(x, y, c["pts"]) < c["w"] / 2 + extra:
                return k
        return None

    def en_plaza(self, x, y, extra=0.0):
        for pol in (self.D["plaza"], self.D["placita"]):
            xs = [p[0] for p in pol]; ys = [p[1] for p in pol]
            if min(xs) - extra <= x <= max(xs) + extra and min(ys) - extra <= y <= max(ys) + extra: return True
        return False


def _segd(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    L2 = vx * vx + vy * vy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / L2))
    return math.hypot(px - (ax + t * vx), py - (ay + t * vy))

def _dpoly(px, py, pts):
    return min(_segd(px, py, *pts[i], *pts[i + 1]) for i in range(len(pts) - 1))

def _dentro(x, y, P):
    ins = False; j = len(P) - 1
    for i in range(len(P)):
        xi, yi = P[i]; xj, yj = P[j]
        if (yi > y) != (yj > y) and x < xi + (y - yi) * (xj - xi) / (yj - yi): ins = not ins
        j = i
    return ins

def _densa(pts, paso):
    out = [tuple(pts[0])]
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        n = max(1, int(math.ceil(math.hypot(bx - ax, by - ay) / paso)))
        for k in range(1, n + 1):
            out.append((ax + (bx - ax) * k / n, ay + (by - ay) * k / n))
    return out


def _casas_en_franja(G, sx, sy, nx, ny, largo, ancho):
    casas = set()
    for q in range(0, int(largo * 2) + 1):
        px, py = sx + nx * q * 0.5, sy + ny * q * 0.5
        for e in (-ancho / 2 - 0.3, 0.0, ancho / 2 + 0.3):
            i = G.casa_en(px - ny * e, py + nx * e)
            if i is not None: casas.add(i)
    return casas

def _partir(casa, sx, sy, nx, ny, hueco):
    """Parte una casa de relleno en dos para que pase el callejón (dirección n por el punto s), dejando un hueco
    de «hueco» metros. Devuelve las partes que quedan (las de menos de 3 m se descartan)."""
    cx, cy, w, d, a, h, k = casa
    c, s = math.cos(a), math.sin(a)
    lx, ly = nx * c + ny * s, -nx * s + ny * c                      # dirección del callejón en ejes de la casa
    px, py = (sx - cx) * c + (sy - cy) * s, -(sx - cx) * s + (sy - cy) * c
    partes = []
    if abs(ly) >= abs(lx):     # cruza los lados largos «w»: se corta a lo ancho
        xc = px - py * lx / ly; g = min(6.0, hueco / abs(ly))
        for a0, a1 in ((-w / 2, xc - g / 2), (xc + g / 2, w / 2)):
            if a1 - a0 >= 3.0:
                m = (a0 + a1) / 2; partes.append((cx + m * c, cy + m * s, a1 - a0, d, a, h, k))
    else:
        yc = py - px * ly / lx; g = min(6.0, hueco / abs(lx))
        for a0, a1 in ((-d / 2, yc - g / 2), (yc + g / 2, d / 2)):
            if a1 - a0 >= 3.0:
                m = (a0 + a1) / 2; partes.append((cx - m * s, cy + m * c, w, a1 - a0, a, h, k))
    return partes

def trazar_callejones(G, separacion=35.0, ancho=2.6, pasante_max=60, ciego=22, patio=6.0):
    """Pasajes rectos que entran en las manzanas del casco. Las casas del casco están pegadas (huecos de 0 a 2 m),
    así que cada casa de relleno que pisa el callejón se parte en dos y el pasaje queda entre fachadas.
    Si llega a otra calle en pasante_max metros es pasante; si no, es un callejón sin salida de «ciego» metros
    que acaba en un patio. Devuelve [(x0, y0, x1, y1, con_patio)]; marca G.quitadas y añade las partes a G.casas
    (G.partes = [(índice original, sufijo, casa)])."""
    cand = []
    for nombre, c in G.calles.items():
        if c["tipo"] not in ("pri", "sec"): continue
        w = c["w"]
        d = _densa(c["pts"], 5.0)
        for (ax, ay), (bx, by) in zip(d[:-1], d[1:]):
            L = math.hypot(bx - ax, by - ay)
            if L < 0.05: continue
            mx, my = (ax + bx) / 2, (ay + by) / 2
            if not en_casco(mx, my): continue
            ux, uy = (bx - ax) / L, (by - ay) / L
            for lado in (1, -1):
                nx, ny = -uy * lado, ux * lado
                sx, sy = mx + nx * (w / 2 + 0.2), my + ny * (w / 2 + 0.2)
                if G.en_calzada(sx + nx * 3, sy + ny * 3, 12.0, salvo=nombre) or G.en_plaza(sx, sy, 15): continue  # lejos de cruces
                llega = None
                for paso in range(3, pasante_max + 1):
                    x, y = sx + nx * paso, sy + ny * paso
                    if G.en_plaza(x, y, 2.0): llega = -1; break
                    if G.en_calzada(x, y, 0.0, salvo=nombre): llega = paso; break
                if llega and llega >= 12:
                    casas = _casas_en_franja(G, sx, sy, nx, ny, llega, ancho)
                    if -1 in casas or len(casas) * 30 < llega: continue      # un solar no es un callejón
                    cand.append((len(casas) / llega, (sx, sy, sx + nx * llega, sy + ny * llega, False), casas, (nx, ny)))
                elif llega is None:      # sin salida
                    ex, ey = sx + nx * ciego, sy + ny * ciego
                    if G.en_calzada(ex, ey, patio, salvo=nombre): continue
                    casas = _casas_en_franja(G, sx, sy, nx, ny, ciego, ancho)
                    if -1 in casas or not casas: continue
                    if G.casa_en(ex - nx * patio / 2, ey - ny * patio / 2, patio / 2) == -1: continue
                    cand.append((1.4 * len(casas) / ciego, (sx, sy, ex, ey, True), casas, (nx, ny)))
    cand.sort(key=lambda c: c[0])
    elegidos = []; ciegos = 0
    for coste, (x0, y0, x1, y1, con_patio), casas, (nx, ny) in cand:
        if coste > 0.14: break          # más de una casa cada 7 m: no compensa
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if any(math.hypot(cx - (a + e) / 2, cy - (b + f) / 2) < separacion for a, b, e, f, _ in elegidos): continue
        if any(_cruzan((x0, y0, x1, y1), o[:4]) for o in elegidos): continue
        if casas & G.quitadas: continue
        if con_patio:
            if ciegos >= 10: continue      # en la cuadrícula, los sin salida son zaguanes hacia el patio
            ciegos += 1
        elegidos.append((x0, y0, x1, y1, con_patio)); G.quitadas |= casas
        for i in sorted(casas):
            for j, parte in enumerate(_partir(G.casas[i], x0, y0, nx, ny, ancho + 0.6)):
                G.partes.append((i, "abcd"[j], parte))
    for i, suf, parte in G.partes:
        G.casas.append(parte)
    G.indexar()
    return elegidos

def _cruzan(p, q):
    (ax, ay, bx, by), (cx, cy, dx, dy) = p, q
    def o(px, py, qx, qy, rx, ry): return (qx - px) * (ry - py) - (qy - py) * (rx - px)
    return (o(ax, ay, bx, by, cx, cy) * o(ax, ay, bx, by, dx, dy) < 0) and (o(cx, cy, dx, dy, ax, ay) * o(cx, cy, dx, dy, bx, by) < 0)


def generar(D, cota, semilla=1226):
    G = Geo(D, cota)
    rnd = random.Random(semilla)
    trazados = trazar_callejones(G)
    callejones = [((a + e) / 2, (b + f) / 2, a, b, e, f) for a, b, e, f, _ in trazados]
    P = []   # (tipo, malla, material, (x, y, z), (sx, sy, sz), rotación)

    def caja(tipo, mat, c, t, ang=0.0, pitch=0.0, roll=0.0):
        P.append((tipo, "CUBO", mat, c, t, ("yaw", ang, pitch, roll)))

    def cil(tipo, mat, c, t, eje=None):
        P.append((tipo, "CILINDRO", mat, c, t, ("eje",) + eje if eje else ("yaw", 0.0, 0.0, 0.0)))

    def en_ambito(nombre, x, y):
        return (nombre in CALLES_ENTERAS and math.hypot(x, y) < 330) or en_casco(x, y)

    # ── 1 · ACERAS, BORDILLOS, PRETILES Y MUROS DE CONTENCIÓN ──
    aceras = []   # (x, y, nx, ny, z_acera, calle, ang) por tramo: sirven para farolas y árboles
    for nombre, c in G.calles.items():
        if c["tipo"] not in ("pri", "sec", "carretera"): continue
        w = c["w"]; ac = c.get("acera", ACERA)
        if ac <= 0: continue
        d = _densa(c["pts"], 3.0)
        s_calle = 0.0
        for (ax, ay), (bx, by) in zip(d[:-1], d[1:]):
            L = math.hypot(bx - ax, by - ay)
            s_calle += L
            if L < 0.05: continue
            mx, my = (ax + bx) / 2, (ay + by) / 2
            if not en_ambito(nombre, mx, my): continue
            ux, uy = (bx - ax) / L, (by - ay) / L
            ang = math.degrees(math.atan2(uy, ux))
            za, zb = cota(ax, ay), cota(bx, by)
            incl = math.degrees(math.atan2(zb - za, L))
            z_eje = (za + zb) / 2 + SOBRE_CALZADA          # la calzada, plana en sección
            for lado in (1, -1):
                nx, ny = -uy * lado, ux * lado
                o_c = w / 2 + ac / 2
                px, py = mx + nx * o_c, my + ny * o_c                     # centro de la acera
                ix, iy = mx + nx * (w / 2 + 0.1), my + ny * (w / 2 + 0.1)  # borde de la calzada
                ex, ey = mx + nx * (w / 2 + ac), my + ny * (w / 2 + ac)    # borde exterior
                if G.en_plaza(px, py, 1.0) or G.en_plaza(ex, ey): continue
                if G.en_calzada(px, py, ac / 2 + 0.2, salvo=nombre) or G.en_calzada(ix, iy, 0.3, salvo=nombre): continue
                if _dpoly(px, py, c["pts"]) < w / 2 + ac / 2 - 0.3: continue   # parte interior de una curva
                if G.casa_en(px, py, 0.1) is not None or G.casa_en(ix, iy) is not None: continue
                z_top = z_eje + BORDILLO
                t_ext = cota(ex, ey)
                fondo = min(z_eje - 0.3, t_ext - 0.3)
                caja("Aceras", "acera", (px, py, (z_top + fondo) / 2), (L + 0.1, ac, z_top - fondo), ang, incl)
                caja("Bordillos", "piedra", (ix, iy, z_top - 0.2), (L + 0.1, 0.22, 0.42), ang, incl)
                aceras.append((px, py, nx, ny, z_top, nombre, ang, lado, s_calle))
                if G.casa_en(ex + nx * 0.6, ey + ny * 0.6) is not None: continue   # la fachada hace de muro
                caida = (z_eje - SOBRE_CALZADA) - t_ext     # lo que la calle (plana en sección) queda sobre el terreno
                qx, qy = ex - nx * 0.2, ey - ny * 0.2
                if caida > 0.35:      # la acera queda en alto: pretil de piedra hasta el terreno, 0,9 m de antepecho
                    base = t_ext - 0.4; tope = z_top + 0.9
                    caja("Pretiles", "piedra", (qx, qy, (base + tope) / 2), (L + 0.1, 0.4, tope - base), ang, incl)
                elif caida < -0.5:    # el terreno sube: muro de contención que asoma 0,3 m
                    tope = t_ext + 0.3; base = z_top - 0.2
                    caja("Muros_contencion", "piedra_osc", (qx, qy, (base + tope) / 2), (L + 0.1, 0.4, tope - base), ang, incl)
                elif abs(zb - za) / L > 0.06:   # calle empinada sin fachada: baranda de hierro al borde de la acera
                    caja("Barandas", "hierro", (qx, qy, z_top + 0.5), (0.06, 0.06, 1.0), ang)
                    caja("Barandas", "hierro", (qx, qy, z_top + 1.0), (L + 0.06, 0.05, 0.05), ang, incl)
                    caja("Barandas", "hierro", (qx, qy, z_top + 0.5), (L + 0.06, 0.04, 0.04), ang, incl)

    # ── 1b · PUENTES: donde una calle cruza el viejo arroyo, pretiles de piedra a los dos lados ──
    arr = D["arroyo"]
    for nombre, c in G.calles.items():
        w = c["w"] * (0.75 if c["tipo"] == "senda" else 1.0)
        for (ax, ay), (bx, by) in zip(c["pts"][:-1], c["pts"][1:]):
            for (px_, py_), (qx_, qy_) in zip(arr[:-1], arr[1:]):
                if not _cruzan((ax, ay, bx, by), (px_, py_, qx_, qy_)): continue
                d1x, d1y, d2x, d2y = bx - ax, by - ay, qx_ - px_, qy_ - py_
                den = d1x * d2y - d1y * d2x
                s = ((px_ - ax) * d2y - (py_ - ay) * d2x) / den
                x, y = ax + d1x * s, ay + d1y * s
                L = math.hypot(d1x, d1y); ux, uy = d1x / L, d1y / L
                ang = math.degrees(math.atan2(uy, ux))
                z = max(cota(x - ux * 7, y - uy * 7), cota(x + ux * 7, y + uy * 7)) + SOBRE_CALZADA
                caja("Puentes", "piedra", (x, y, z - 1.2), (14.0, w + 1.2, 2.4), ang)            # tablero
                for lado in (1, -1):
                    ox, oy = -uy * lado * (w / 2 + 0.35), ux * lado * (w / 2 + 0.35)
                    caja("Pretiles", "piedra", (x + ox, y + oy, z + 0.5), (14.0, 0.5, 1.0), ang)
                    for e in (-7.0, 7.0):  # remate: el pretil se abre un poco a la salida
                        caja("Pretiles", "piedra", (x + ox + ux * e, y + oy + uy * e, z + 0.4), (0.7, 0.7, 1.2), ang)

    # ── 2 · FAROLAS APAGADAS (sin luz: «farolas apagadas», como en la glorieta del hotel) ──
    proxima = {}   # (calle, lado) → distancia a la que toca la siguiente; un lado va desfasado 13 m
    for px, py, nx, ny, z, calle, ang, lado, s in aceras:
        if G.calles[calle]["tipo"] != "pri": continue
        if s < proxima.setdefault((calle, lado), 6.0 if lado == 1 else 19.0): continue
        proxima[(calle, lado)] = s + 26.0
        ac = G.calles[calle].get("acera", ACERA)
        fx, fy = px + nx * (ac / 2 - 0.35), py + ny * (ac / 2 - 0.35)
        caja("Farolas", "hierro", (fx, fy, z + 2.1), (0.16, 0.16, 4.2), ang)
        bx_, by_ = fx - nx * 0.45, fy - ny * 0.45
        caja("Farolas", "hierro", (bx_, by_, z + 4.15), (0.9, 0.08, 0.08), ang + 90)
        caja("Farolas", "hierro", (fx - nx * 0.85, fy - ny * 0.85, z + 3.85), (0.32, 0.32, 0.5), ang)

    # ── 3 · GUARDACANTONES alrededor de la plaza (el anillo no se toca: nadie lo cruza y no hace falta valla) ──
    pl = D["plaza"]
    for i in range(len(pl)):
        (ax, ay), (bx, by) = pl[i], pl[(i + 1) % len(pl)]
        L = math.hypot(bx - ax, by - ay); n = int(L / 2.6)
        for k in range(1, n):
            x, y = ax + (bx - ax) * k / n, ay + (by - ay) * k / n
            x, y = x * 0.985, y * 0.985                      # en el borde de la plaza, por dentro: la calle la rodea
            if min(abs(x), abs(y)) < 2.6: continue             # se deja libre la entrada de los caminos
            zpl = max(cota(a, b) for a, b in pl) + 0.35
            cil("Guardacantones", "piedra", (x, y, zpl + 0.4), (0.32, 0.32, 0.8))

    # ── 4 · CALLEJONES (trazados al principio de generar(); escalonados si la pendiente pasa del 8 %) ──
    for a, b, e, f, con_patio in trazados:
        if con_patio:      # patio al fondo del callejón sin salida
            L = math.hypot(e - a, f - b); ang = math.degrees(math.atan2(f - b, e - a))
            px_, py_ = e - (e - a) / L * 3.0, f - (f - b) / L * 3.0
            if G.casa_en(px_, py_, 1.0) is not None: continue
            caja("Callejones", "calle", (px_, py_, cota(px_, py_) + SOBRE_CALZADA - 0.3), (6.0, 6.0, 0.6), ang)
    for k, (cx_, cy_, x0, y0, x1, y1) in enumerate(callejones):
        L = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / L, (y1 - y0) / L
        ang = math.degrees(math.atan2(uy, ux))
        pend = abs(cota(x1, y1) - cota(x0, y0)) / L
        ancho = 2.0 + rnd.random() * 0.8
        if pend > 0.08:      # escalinata: huellas de 1,2 m, cada una plana a su cota
            n = max(2, int(L / 1.2))
            for i in range(n):
                t = (i + 0.5) / n; x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                z = cota(x, y) + SOBRE_CALZADA
                caja("Callejones", "calle", (x, y, z - 0.5), (L / n + 0.02, ancho, 1.0), ang)
        else:
            n = max(1, int(L / 4.0))
            for i in range(n):
                t0, t1 = i / n, (i + 1) / n
                xa, ya = x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0; xb, yb = x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1
                za, zb = cota(xa, ya) + SOBRE_CALZADA, cota(xb, yb) + SOBRE_CALZADA
                caja("Callejones", "calle", ((xa + xb) / 2, (ya + yb) / 2, (za + zb) / 2 - 0.3), (L / n + 0.1, ancho, 0.6), ang,
                     math.degrees(math.atan2(zb - za, L / n)))
        if pend > 0.10:      # baranda de hierro en un costado: postes cada 2 m y pasamanos
            bx_, by_ = -uy * (ancho / 2 - 0.15), ux * (ancho / 2 - 0.15)
            np_ = max(2, int(L / 2.0))
            for i in range(np_ + 1):
                t = i / np_; x, y = x0 + (x1 - x0) * t + bx_, y0 + (y1 - y0) * t + by_
                caja("Barandas", "hierro", (x, y, cota(x, y) + SOBRE_CALZADA + 0.5), (0.06, 0.06, 1.0), ang)
            for i in range(np_):
                xa, ya = x0 + (x1 - x0) * i / np_ + bx_, y0 + (y1 - y0) * i / np_ + by_
                xb, yb = x0 + (x1 - x0) * (i + 1) / np_ + bx_, y0 + (y1 - y0) * (i + 1) / np_ + by_
                za, zb = cota(xa, ya) + SOBRE_CALZADA + 1.0, cota(xb, yb) + SOBRE_CALZADA + 1.0
                l = math.hypot(xb - xa, yb - ya)
                caja("Barandas", "hierro", ((xa + xb) / 2, (ya + yb) / 2, (za + zb) / 2), (l + 0.06, 0.05, 0.05), ang,
                     math.degrees(math.atan2(zb - za, l)))

    # ── 5 · ACCESOS: puerta con escalones y contraventanas oscuras en la fachada que da a la calle ──
    vias = [(c["pts"], c["w"]) for c in G.calles.values()] + [([(a, b), (e, f)], 2.4) for _, _, a, b, e, f in callejones]
    for i, (cx, cy, w, d, a, h, k) in enumerate(G.casas):
        if k == 2 or i in G.quitadas: continue
        c, s = math.cos(a), math.sin(a)
        # cada lado: (normal hacia fuera, dirección del lado, largo del lado, fondo)
        lados = []
        for (tx, ty), (nx, ny), largo, fondo in [((c, s), (-s, c), w, d), ((-c, -s), (s, -c), w, d),
                                                  ((-s, c), (-c, -s), d, w), ((s, -c), (c, s), d, w)]:
            mx, my = cx + nx * fondo / 2, cy + ny * fondo / 2
            dist = min(_dpoly(mx, my, pts) - ww / 2 for pts, ww in vias)
            lados.append((dist, mx, my, nx, ny, tx, ty, largo))
        lados.sort()
        dist, mx, my, nx, ny, tx, ty, largo = lados[0]
        if dist > 7.0 or largo < 4.0: continue
        ang_l = math.degrees(math.atan2(ty, tx))
        desp = (rnd.random() - 0.5) * (largo - 3.0) * 0.6
        px, py = mx + tx * desp, my + ty * desp
        t_fuera = cota(px + nx * 1.2, py + ny * 1.2)
        esc = rnd.choice((1, 1, 2, 2, 3))
        z_umbral = t_fuera + 0.17 * esc
        for e in range(esc):      # escalones de 17 cm, de fuera adentro
            z_e = t_fuera + 0.17 * (e + 1)
            fondo_e = 0.35 * (esc - e)
            caja("Accesos", "piedra", (px + nx * fondo_e / 2, py + ny * fondo_e / 2, (z_e + t_fuera - 0.3) / 2),
                 (1.6, fondo_e + 0.02, z_e - t_fuera + 0.3), ang_l)
        caja("Puertas", "puerta", (px + nx * 0.04, py + ny * 0.04, z_umbral + 1.1), (1.1, 0.12, 2.2), ang_l)
        # contraventanas: una por cada 3 m de fachada y por planta (planta baja y, si cabe, primera)
        plantas = [1.6] + ([4.4] if h >= 6.0 else [])
        nv = int(largo // 3.0)
        for j in range(nv):
            off = (j + 0.5) * largo / nv - largo / 2
            for zp in plantas:
                if zp < 3 and abs(off - desp) < 1.6: continue        # no tapar la puerta
                vx, vy = mx + tx * off + nx * 0.04, my + ty * off + ny * 0.04
                caja("Contraventanas", "puerta", (vx, vy, z_umbral + zp + 0.1), (0.9, 0.08, 1.3), ang_l)
                # balcón de madera en la planta alta (casas de dos plantas, como en los pueblos boyacenses)
                if zp > 3 and rnd.random() < 0.35:
                    zb_ = z_umbral + zp - 0.75
                    bx_, by_ = mx + tx * off + nx * 0.5, my + ty * off + ny * 0.5
                    caja("Balcones", "puerta", (bx_, by_, zb_), (1.9, 0.95, 0.12), ang_l)
                    caja("Balcones", "puerta", (bx_ + nx * 0.43, by_ + ny * 0.43, zb_ + 0.95), (1.9, 0.06, 0.08), ang_l)
                    caja("Balcones", "puerta", (bx_ + nx * 0.43, by_ + ny * 0.43, zb_ + 0.5), (1.9, 0.03, 0.85), ang_l)

    # ── 6 · ÁRBOLES MUERTOS: bulevar de la Calle del Mercado + sueltos en patios y baldíos del casco ──
    def arbol(x, y, z, alto=None):
        alto = alto or 5.0 + rnd.random() * 2.5
        cil("Arboles_troncos", "arbol", (x, y, z + alto / 2), (0.38, 0.38, alto))
        n = rnd.choice((3, 4, 4, 5))
        for b in range(n):
            rb = math.radians(b * 360.0 / n + rnd.random() * 40); t = math.radians(28 + rnd.random() * 30)
            dx, dy, dz = math.sin(t) * math.cos(rb), math.sin(t) * math.sin(rb), math.cos(t)
            Lb = 2.2 + rnd.random() * 1.8; z0 = z + alto * (0.55 + rnd.random() * 0.35)
            cil("Arboles_ramas", "arbol", (x + dx * Lb / 2, y + dy * Lb / 2, z0 + dz * Lb / 2), (0.16, 0.16, Lb), (dx, dy, dz))
            # una ramilla en la punta de cada rama
            t2 = t + math.radians(15 + rnd.random() * 20); rb2 = rb + math.radians((rnd.random() - 0.5) * 70)
            ex, ey, ez = x + dx * Lb, y + dy * Lb, z0 + dz * Lb
            ddx, ddy, ddz = math.sin(t2) * math.cos(rb2), math.sin(t2) * math.sin(rb2), math.cos(t2)
            Lr = 1.0 + rnd.random() * 0.8
            cil("Arboles_ramas", "arbol", (ex + ddx * Lr / 2, ey + ddy * Lr / 2, ez + ddz * Lr / 2), (0.08, 0.08, Lr), (ddx, ddy, ddz))
        caja("Alcorques", "piedra_osc", (x, y, z), (1.3, 1.3, 0.1))

    arboles = []

    # ── 6a · LA PLAZA MAYOR CON SU JARDÍN (como la de Nobsa): paseo alrededor, cuatro caminos que llegan hasta
    # el anillo y se paran — nadie lo cruza —, parterres de tierra oscura con árboles muertos y bancos mirando
    # hacia el roble. Nada vivo: el único verde del invierno es el de Margaretha y los invernaderos.
    pl = D["plaza"]
    hx = max(abs(p[0]) for p in pl); hy = max(abs(p[1]) for p in pl)
    zp = max(cota(x, y) for x, y in pl) + 0.35            # la losa de la plaza (construir_oakhaven.py)
    R_ANILLO = D["k"]["anillo"]
    paseo, camino = 4.0, 3.0
    for sx in (1, -1):              # parterres en «L» en cada cuadrante, dejando libre el entorno del anillo
        for sy in (1, -1):
            for (x0, x1, y0, y1) in ((R_ANILLO + 4, hx - paseo, camino / 2 + 0.5, hy - paseo),
                                     (camino / 2 + 0.5, R_ANILLO + 4, R_ANILLO + 4, hy - paseo)):
                cx_, cy_ = sx * (x0 + x1) / 2, sy * (y0 + y1) / 2
                caja("Plaza_parterres", "piedra_osc", (cx_, cy_, zp + 0.12), (x1 - x0, y1 - y0, 0.24))
                for (bx_, by_, lx, ly) in ((cx_, sy * y0, x1 - x0, 0.25), (cx_, sy * y1, x1 - x0, 0.25),
                                           (sx * x0, cy_, 0.25, y1 - y0), (sx * x1, cy_, 0.25, y1 - y0)):
                    caja("Plaza_bordillos", "piedra", (bx_, by_, zp + 0.2), (lx, ly, 0.4))
    for ang_c in (0, 90, 180, 270):  # los cuatro caminos: de cada lado al anillo, y se acaban a 1 m de él
        a = math.radians(ang_c); ux, uy = math.cos(a), math.sin(a)
        r0, r1 = R_ANILLO + 1.0, (hx if ux else hy) - paseo
        caja("Plaza_caminos", "acera", (ux * (r0 + r1) / 2, uy * (r0 + r1) / 2, zp + 0.03), (r1 - r0, camino, 0.06), ang_c)
    for i in range(4):               # paseo perimetral
        a = math.radians(90 * i); ux, uy = math.cos(a), math.sin(a)
        caja("Plaza_caminos", "acera", (ux * (hx - paseo / 2), uy * (hy - paseo / 2), zp + 0.03), (paseo, 2 * hy, 0.06), 90 * i)
    k_b = 0
    for t in [x for x in range(-int(hx) + 10, int(hx) - 9, 9)]:   # árboles muertos en el borde exterior de los parterres
        for (x, y) in ((t, hy - paseo - 1.6), (t, -(hy - paseo - 1.6)), (hx - paseo - 1.6, t), (-(hx - paseo - 1.6), t)):
            if abs(t) < camino: continue
            arbol(x, y, zp + 0.24, 4.2 + rnd.random() * 1.6); arboles.append((x, y))
            # banco en el paseo, de espaldas a la calle y mirando al roble
            ux, uy = (0, 1 if y > 0 else -1) if abs(y) > abs(x) else (1 if x > 0 else -1, 0)
            bx_, by_ = x + ux * 2.9 + uy * 4.5, y + uy * 2.9 + ux * 4.5
            ang_b = math.degrees(math.atan2(ux, -uy))
            if abs(bx_) < hx - 0.8 and abs(by_) < hy - 0.8:
                k_b += 1
                caja("Bancos", "cobertizo", (bx_, by_, zp + 0.42), (1.8, 0.5, 0.08), ang_b)
                caja("Bancos", "cobertizo", (bx_ + ux * 0.24, by_ + uy * 0.24, zp + 0.72), (1.8, 0.06, 0.6), ang_b)

    ultimo = {}
    for px, py, nx, ny, z, calle, ang, lado, s in aceras:
        if calle != BULEVAR: continue
        if s < ultimo.setdefault(lado, 4.0): continue
        ultimo[lado] = s + 9.0
        ax_, ay_ = px + nx * 0.6, py + ny * 0.6
        arbol(ax_, ay_, z); arboles.append((ax_, ay_))
        # banco entre árbol y árbol, de espaldas a la fachada
        bx_, by_ = px + nx * 0.6 - ny * 4.5, py + ny * 0.6 + nx * 4.5
        if G.casa_en(bx_, by_, 0.5) is None and not G.en_calzada(bx_, by_, 0.6):
            caja("Bancos", "cobertizo", (bx_, by_, z + 0.42), (1.8, 0.5, 0.08), ang)
            caja("Bancos", "cobertizo", (bx_ + nx * 0.24, by_ + ny * 0.24, z + 0.72), (1.8, 0.06, 0.6), ang)
            for sgn in (-1, 1):
                caja("Bancos", "hierro", (bx_ + math.cos(math.radians(ang)) * 0.8 * sgn, by_ + math.sin(math.radians(ang)) * 0.8 * sgn, z + 0.2),
                     (0.06, 0.45, 0.4), ang)

    intentos = 0
    while len(arboles) < 70 and intentos < 6000:
        intentos += 1
        x, y = -185 + rnd.random() * 385, -185 + rnd.random() * 300    # patios de las manzanas
        if not en_casco(x, y): continue
        if G.casa_en(x, y, 3.0) is not None or G.en_calzada(x, y, 3.0) or G.en_plaza(x, y, 4.0): continue
        if any(math.hypot(x - a, y - b) < 12 for a, b in arboles): continue
        if any(_segd(x, y, a, b, e, f) < 3.0 for _, _, a, b, e, f in callejones): continue
        arbol(x, y, cota(x, y)); arboles.append((x, y))

    return P, {"callejones": len(callejones), "arboles": len(arboles), "casas_quitadas": sorted(G.quitadas), "casas_partidas": G.partes}


if __name__ == "__main__":
    import json, os, collections, time
    AQUI = os.path.dirname(os.path.abspath(__file__))
    D = json.load(open(os.path.join(AQUI, "oakhaven.json"), encoding="utf-8"))
    import sys; sys.path.insert(0, AQUI)
    import plano_v2
    t0 = time.time()
    P, info = generar(D, plano_v2.cota)
    print("%.1f s · %d piezas · %s" % (time.time() - t0, len(P), info))
    for (tipo, malla, mat), n in sorted(collections.Counter((p[0], p[1], p[2]) for p in P).items()):
        print("  %-18s %-8s %-11s %5d" % (tipo, malla, mat, n))
