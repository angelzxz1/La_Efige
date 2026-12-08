# -*- coding: utf-8 -*-
"""LA EFIGE · Los números de latón de las puertas de las habitaciones del Grand Hotel Heinrich (8-XII-2026).

  blender -b --python blender_numeros.py              → Fuentes_3D/Hotel/Numeros/SM_Num_*.fbx

Números recortados en chapa de latón (3 mm, canto achaflanado), 7 cm de alto, en Libre Caslon Text (una Caslon:
tipografía de imprenta inglesa de siempre; licencia SIL OFL, Fuentes_3D/Tipos/OFL.txt).
Un FBX por número; el pivote está en el centro del número, en la cara de atrás (la que toca la puerta).
Blender: el número en el plano XZ, mirando a −Y; la chapa va de y = 0 (atrás) a y = −GRUESO.

La 104 (P11): «el número se cayó y dejó la sombra del 4» (tabla de espacios). SM_Num_104_10 son el 1 y el 0 en su
sitio de «104», y SM_Num_104_sombra el 4 plano (sin grueso) donde estuvo; los dos con el mismo pivote.
numeros_hotel.py (en el editor) los importa y los pone en las puertas.
"""
import os
import sys

import bpy

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, "..", ".."))
TIPO = os.path.join(RAIZ, "Fuentes_3D", "Tipos", "LibreCaslonText.ttf")
SALIDA = os.path.join(RAIZ, "Fuentes_3D", "Hotel", "Numeros")
ALTO = 0.07            # m, altura de las cifras
GRUESO = 0.003         # m
CHAFLAN = 0.0005       # m
NUMEROS = ["101", "102", "103", "105", "106"]


def texto(cuerpo, fuente):
    cu = bpy.data.curves.new("t", "FONT")
    cu.body = cuerpo; cu.font = fuente; cu.align_x = "LEFT"
    cu.size = 1.0
    ob = bpy.data.objects.new("t", cu); bpy.context.scene.collection.objects.link(ob)
    return ob


def a_malla(ob, grueso_u, chaflan_u):
    """Curva → malla. grueso_u y chaflan_u en unidades de la curva (sin escalar)."""
    cu = ob.data
    cu.extrude = max(grueso_u / 2 - chaflan_u, 0.0) if grueso_u else 0.0
    cu.bevel_depth = chaflan_u if grueso_u else 0.0
    cu.bevel_resolution = 1
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True)
    bpy.ops.object.convert(target="MESH")
    return bpy.context.view_layer.objects.active


def escala_de_cifra(fuente):
    """Escala para que las cifras midan ALTO (se mide con «0», que no tiene rasgos que suban ni bajen)."""
    ob = texto("0", fuente)
    bpy.context.view_layer.update()
    zs = [v[1] for v in ob.bound_box]
    alto = max(zs) - min(zs)
    bpy.data.objects.remove(ob)
    return ALTO / alto


def borrar_x(ob, quedan):
    """Borra los vértices cuya x (en la curva) no cumple quedan(x)."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not quedan(v.co.x)], context="VERTS")
    bm.to_mesh(ob.data); bm.free()


def colocar(ob, cx, cz, k, nombre, material, despegue=0.0):
    """Escala a metros y pone de pie: (x, y, z) → ((x − cx)·k, −(z − zmin)·k − despegue, (y − cz)·k).
    Es un giro (det = +1): la cara de delante (z+) mira a −Y; la de atrás queda en y = 0 (o a −despegue)."""
    me = ob.data
    zmin = min(v.co.z for v in me.vertices)
    for v in me.vertices:
        x, y, z = v.co
        v.co = ((x - cx) * k, -(z - zmin) * k - despegue, (y - cz) * k)
    me.update()
    ob.name = nombre; me.name = nombre
    me.materials.clear(); me.materials.append(bpy.data.materials.get(material) or bpy.data.materials.new(material))
    return ob


def exportar(ob):
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.shade_smooth_by_angle(angle=0.6)
    bpy.ops.export_scene.fbx(filepath=os.path.join(SALIDA, ob.name + ".fbx"), use_selection=True, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS", object_types={"MESH"}, use_mesh_modifiers=True,
                             mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False, axis_forward="-Z", axis_up="Y")
    bpy.data.objects.remove(ob)


def caja(ob):
    bpy.context.view_layer.update()
    xs = [v[0] for v in ob.bound_box]; ys = [v[1] for v in ob.bound_box]
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(xs)


def main():
    os.makedirs(SALIDA, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"; bpy.context.scene.unit_settings.scale_length = 1.0
    fuente = bpy.data.fonts.load(TIPO)
    k = escala_de_cifra(fuente)
    g, c = GRUESO / k, CHAFLAN / k
    for n in NUMEROS:
        ob = texto(n, fuente); cx, cz, _ = caja(ob)
        exportar(colocar(a_malla(ob, g, c), cx, cz, k, "SM_Num_" + n, "Laton"))
    # 104: el «10» en su sitio de «104» y la sombra plana del 4 (a 0,2 mm de la tabla)
    diez = texto("10", fuente); _, _, fin10 = caja(diez); bpy.data.objects.remove(diez)
    ob = texto("104", fuente); cx, cz, _ = caja(ob)
    m = a_malla(ob, g, c); borrar_x(m, lambda x: x <= fin10 + 0.01)
    exportar(colocar(m, cx, cz, k, "SM_Num_104_10", "Laton"))
    ob = texto("104", fuente)
    m = a_malla(ob, 0, 0); borrar_x(m, lambda x: x > fin10 + 0.01)
    exportar(colocar(m, cx, cz, k, "SM_Num_104_sombra", "Sombra_numero", despegue=0.0002))
    print("NUMEROS ok %s + 104 (10 y sombra del 4), escala %.4f" % (", ".join(NUMEROS), k))


if __name__ == "__main__":
    main()
