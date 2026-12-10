# 004 — A/B de SKIP TAA a 4K

**Objetivo:** medir el ahorro real de SKIP a 4K (esperado 3,3 ms) y sus efectos en imagen: historia, alpha, otras salidas y shimmer.
**No toca la consola desde este documento; lo ejecuta Gus/Alejandro.** Sin publicar.

## Diseño

- **Build:** `6d1132c` (guardia de cueva) o `3e20749` solo si no hay VI-Patch/ViceTuner/PSP con código en el padding.
- **Modos:** FSR4-SOLIZ y FSR4 FULL, uno por bloque. Render 1080p, salida 4K.
- **TAA:** RUN (control) vs SKIP (`/data/ps5-fg-fsr4-skip-taa`).
- **FG:** OFF. **Sharpness/Color:** OFF. **Jitter:** el ganador de 003; si no se ha hecho 003, `BOTH FLIPPED` y anotarlo.
- **FPS:** primero `UNLOCK 120HZ` para ver el coste crudo; después `40 LOCK 120HZ` para ver si el pacing aguanta.
- **Ventanas:** 30 s de medida + 5 s de asentamiento; ABBA por par; 2 pares de screening y 6 de confirmación.
- **Escenas:** conducción (coche/sombras), follaje/HUD (minimapa, texto), transición RUN→SKIP→RUN.

## Qué se mide

| Señal | Log | Esperado |
|---|---|---|
| TAA real | `15 s: chain ... TAA 3.3 ms` | SKIP: ~0 ms |
| Cadena | `15 s: chain ... GPU 4.4–4.5 ms` (SOLIZ) / `8.6` (FULL) | No cambia |
| Total | `upscaler_total_ms` (TAA + cadena) | SKIP: 7,8 → 4,4–4,5 |
| FPS | `15 s pacing: real ...` | SOLIZ 33 → 37–38; FULL 29 → ~32 |
| Skip activo | `15 s TAA skip: ... SKIP ... frames with the TAA's dispatches skipped N` | N > 0 y ~todos los frames con bloque |
| Rechazos | `frames with our block where the TAA still ran ...` | 0 en el camino normal; si >0, leer `SKIP: NOT patched` |
| Historia | Transición SKIP→RUN | Ghosting ≤1 s; si dura más, el reset 002 es necesario |
| Alpha | HUD/texto/cristales/partículas | Sin alpha viejo visible; si aparece, no publicar SKIP como seguro |
| Shimmer | Paneo lento a 4K | No debe empeorar frente a RUN; si empeora, el ahorro no es gratis |

## Líneas que obligan a abortar

- `15 s TAA skip: ... RUN ... skipped 0` con SKIP activado: el switch no se leyó o el bloque no entra.
- `frames with our block where the TAA still ran ...` > 10%: la firma no pasa la lista; no es SKIP limpio.
- `taa_ms` > 0,5 ms con SKIP: solo se saltó una parte.
- Crash, CE-108255, pantalla negra, cuelgue o `NO ROOM` en el loader.
- Ghosting >1–2 s en la transición, o alpha claramente viejo en HUD/texto.
- `real_fps` cae >2 fps frente a RUN: el coste se está pagando en otro sitio.

## Cuentas que deben salir

- SOLIZ 4K: 30,3 ms − 3,3 = 27,0 ms → **37,0 fps**. Si sale 33–34, el TAA no se saltó o el coste no era 3,3.
- FULL 4K: 34,5 ms − 3,3 = 31,2 ms → **32,0 fps**. Si sale 29–30, igual.
- A SOLIZ le faltan **~2,0 ms** para 25 ms; a FULL, **~6,2 ms**. SKIP solo no lleva a 40.
- Si SOLIZ+SKIP sale ≥37 y el shimmer no empeora, la siguiente prueba es recortar 2 ms (barreras/RCAS/exposure), no bajar el render.

## Después

- Si SKIP funciona y SOLIZ 4K queda en 37–38: probar el parche 002 (reset de historia) y la matriz 003 (jitter) antes de proponer un default.
- Si SKIP funciona pero el shimmer/alpha empeora: mantener SKIP como modo de rendimiento documentado, no como recomendación general.
- Si SKIP no funciona: guardar `SKIP: NOT patched` y comparar la firma con 01.002.003; no cambiar el build a ciegas.
