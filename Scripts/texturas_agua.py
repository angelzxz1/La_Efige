# -*- coding: utf-8 -*-
"""LA EFIGE · Texturas del agua de la fuente (fuera del editor, con numpy).

  python texturas_agua.py            → escribe en 10 Unreal/Fuentes_3D/Texturas/:
    · T_Agua_N.png       512×512, normal de ondas pequeñas (tangente, +Y arriba como Unreal la espera tras importar).
    · T_Agua_Vetas.png   256×512, vetas verticales de la lámina que cae (gris lineal: 1 = agua, 0 = hueco).
Las dos repiten sin costura: sólo se usan frecuencias enteras del cuadro. fuente_hotel.py las importa.
"""
import os
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.normpath(os.path.join(AQUI, "..", "..", "Fuentes_3D", "Texturas"))
SEMILLA = 1226


def ondas(n=512, kmin=3, kmax=28, pendiente=1.6, fuerza=2.2, rng=None):
    """Altura = suma de ondas de frecuencia entera en direcciones al azar; devuelve la normal codificada en RGB."""
    y, x = np.mgrid[0:n, 0:n] / n
    dx = np.zeros((n, n)); dy = np.zeros((n, n))
    for _ in range(140):
        k = rng.uniform(kmin, kmax)
        a = rng.uniform(0, 2 * np.pi)
        kx, ky = np.round(k * np.cos(a)), np.round(k * np.sin(a))
        if kx == 0 and ky == 0:
            continue
        amp = (kx * kx + ky * ky) ** (-pendiente / 2)
        f = rng.uniform(0, 2 * np.pi)
        c = np.cos(2 * np.pi * (kx * x + ky * y) + f) * amp * 2 * np.pi
        dx += c * kx; dy += c * ky
    s = fuerza / np.abs(np.concatenate([dx.ravel(), dy.ravel()])).std() / 6
    nx, ny, nz = -dx * s, -dy * s, np.ones_like(dx)
    l = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([nx / l, ny / l, nz / l], -1) * 0.5 + 0.5
    return (rgb * 255 + 0.5).clip(0, 255).astype(np.uint8)


def vetas(w=256, h=512, rng=None):
    """Ruido muy estirado en vertical (muchas frecuencias en X, pocas en Y) → hilos de agua; con un umbral suave."""
    y, x = np.mgrid[0:h, 0:w]
    x = x / w; y = y / h
    v = np.zeros((h, w))
    for _ in range(90):
        kx = int(rng.integers(4, 48)) * rng.choice([-1, 1])
        ky = int(rng.integers(0, 5))
        amp = 1.0 / (abs(kx) ** 0.9)
        v += amp * np.cos(2 * np.pi * (kx * x + ky * y) + rng.uniform(0, 2 * np.pi))
    v = (v - v.mean()) / v.std()
    v = 1 / (1 + np.exp(-(v + 0.35) * 2.2))          # más agua que hueco, bordes suaves
    return (v * 255 + 0.5).clip(0, 255).astype(np.uint8)


if __name__ == "__main__":
    os.makedirs(SALIDA, exist_ok=True)
    rng = np.random.default_rng(SEMILLA)
    Image.fromarray(ondas(rng=rng), "RGB").save(os.path.join(SALIDA, "T_Agua_N.png"))
    Image.fromarray(vetas(rng=rng), "L").save(os.path.join(SALIDA, "T_Agua_Vetas.png"))
    print("texturas en", SALIDA)
