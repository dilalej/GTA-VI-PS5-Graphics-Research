# 003 — A/B del signo del jitter a 4K

**Objetivo:** saber si el shimmer observado a 4K viene del jitter con ambos ejes negados, no de la cadena FSR4.
**No toca la consola desde este documento; lo ejecuta Gus/Alejandro.** Sin publicar.

## Diseño

- **Build:** uno solo para todas las celdas. Preferido `6d1132c` (tiene el guardia de cueva). Si se usa `3e20749` (el del experimento), sin VI-Patch, sin ViceTuner y sin entradas de código del PSP.
- **Modo:** FSR4-SOLIZ, render 1080p, salida 4K, FG OFF, Sharpness OFF, Color OFF.
- **SKIP TAA:** ON para todas las celdas (quita el suavizado del TAA y deja ver el shimmer de FSR4). Una celda de control con SKIP OFF.
- **Jitter:** las cuatro filas del menú, una por celda:
  1. `BOTH FLIPPED` (default; `/data/ps5-fg-fsr4-jit-game` ausente, `-jit-x`/`-jit-y` ausentes)
  2. `GAME` (`/data/ps5-fg-fsr4-jit-game`)
  3. `X FLIPPED` (`/data/ps5-fg-fsr4-jit-x`)
  4. `Y FLIPPED` (`/data/ps5-fg-fsr4-jit-y`)
- **Escena:** ruta fija de 20 s con paneo lento a 4K; incluye follaje, cables/tejado, texto de carretera, HUD y un coche en movimiento. Repetir en una pose estática de 10 s.
- **Orden:** ABBA por modo, 2 pares por modo (4 ventanas de 20 s). Una sola sesión; si se cambia de build, repetir todo.

## Qué se mide

| Señal | Cómo | Éxito |
|---|---|---|
| Shimmer en bordes | Nota 0–3 en cables, tejado, texto, palmeras; mismo observador y misma ruta | Un modo baja ≥1 punto sin subir ghosting |
| Ghosting | Nota 0–3 en coche, sombras, HUD | No sube frente a `BOTH FLIPPED` |
| Estabilidad temporal | `videos/analyze_motion.py` sobre el clip, bins 12–25 px | Un modo baja el residuo ≥10% |
| Jitter real | Log `jitter phase:` y `jitter in the UBO` | Confirma que el UBO cambia de signo entre celdas |
| FPS/GPU | `15 s pacing:` y `15 s: chain` | Sin caída >1 fps entre celdas |

## Líneas de log que deciden

- `jitter phase: apply ... | before: counter ... jitter +x +y | after: ... | ... UBO jitter +x +y` → confirma el signo aplicado.
- `15 s: chain ...` → coste de la cadena; no debe cambiar por el signo.
- `15 s TAA skip: ... SKIP ...` → confirma que el TAA está saltado.
- `15 s pacing: real ...` → FPS de la celda.

## Abortos

- Crash, CE-108255, pantalla negra o cuelgue.
- `jitter in the UBO` no cambia entre celdas: el switch no se está leyendo; no seguir.
- El modo `GAME` mete ghosting severo en todas las escenas: el default negado era correcto; cerrar la hipótesis.
- No se puede mantener la misma ruta/velocidad: la comparación visual no vale.

## Resultado esperado

- Si `GAME` gana a 4K: el default “ambos negados” está mal para 4K; proponer default por salida (4K `GAME`, 1440p `BOTH FLIPPED`) y repetir SKIP/RUN.
- Si `BOTH FLIPPED` sigue ganando: el shimmer no es el signo; mirar historia/alpha/TAA RUN y no cambiar el default.
- Si `X` o `Y` gana: hay un eje mal; es un bug de convención, no de calidad del modelo.
