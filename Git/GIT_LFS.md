# Git LFS para el proyecto de Unreal · La Efige

**Decisión del autor (4-XII-2026):** el proyecto de UE 5.8 va en **Git con LFS**. Los assets de **Fab / Megascans NO entran en el repositorio**: cada uno se descarga aparte desde Fab y queda apuntado en `Fab/fab_manifiesto.json`.

## Por qué así

- Los `.uasset` y los `.umap` son binarios. LFS los guarda fuera del historial normal y **lockable** permite bloquearlos para que dos personas no editen el mismo.
- Los Megascans pesan mucho y se pueden volver a descargar gratis cuando haga falta. Meterlos en el repositorio sólo gastaría cuota de LFS.

## Montarlo (una vez)

1. Instala **Git** y **Git LFS**, y ejecuta `git lfs install` una vez.
2. Crea el proyecto de Unreal en su propia carpeta, por ejemplo `D:\The effigy\LaEfige_UE\`. No va dentro de la carpeta de documentos.
3. Antes del primer commit, copia a la raíz del proyecto:
   - `gitattributes.txt` → renómbralo a **`.gitattributes`**
   - `gitignore.txt` → renómbralo a **`.gitignore`**
4. En la carpeta del proyecto:

```
git init
git lfs install
git add .gitattributes .gitignore
git commit -m "Git LFS y exclusiones (Fab y Megascans aparte)"
git add .
git commit -m "Proyecto UE 5.8 vacío"
```

5. **Remoto:** crea un repositorio privado en tu servicio (GitHub, Azure DevOps, GitLab…) y haz `git remote add origin …` y `git push -u origin main`. Antes, **revisa la cuota de LFS** de ese servicio; cada uno pone límites distintos de almacenamiento y descarga.
6. **Bloqueos en el editor (opcional):** el plugin comunitario **Git LFS 2** (ProjectBorealis) permite bloquear y liberar archivos desde el propio Unreal. Sin él, se bloquea a mano con `git lfs lock Content/…/archivo.uasset`.

## Los assets de Fab

1. Descarga cada asset desde la ventana de Fab del editor (Window → Fab).
2. **Mira dónde ha caído.** `.gitignore` ya excluye `Content/Fab/`, `Content/Megascans/` y `Content/MSPresets/`. Si cae en otra carpeta, añádela a `.gitignore` **antes** de hacer commit.
3. Apunta en `fab_manifiesto.json` la ruta donde quedó (`ruta_ue`).
4. **No muevas los assets de Fab a carpetas propias**, porque entonces sí entrarían en git. Lo que hagamos a partir de ellos (instancias de material con la paleta de Oakhaven, Blueprints) va en `Content/Efige/…`, que sí se versiona.
5. Quien clone el proyecto descarga los assets del manifiesto y ejecuta `Fab/comprobar_fab.py`, que lista lo que falta.

> Si falta un asset de Fab, el proyecto abre igualmente: las piezas que lo usan salen sin malla o con el material por defecto hasta que se descarga.
