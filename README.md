# puntek-ig-automation
Puntek IG automáticos

El script `scripts/publish_calendar.py` (workflow `.github/workflows/publish.yml`) lee el Google Sheet del calendario
(publicado como CSV) y publica en Instagram las filas cuya fecha ya llegó y que no estén en `state/published_state.json`.

## Columnas del Sheet

Las columnas se leen **por nombre de encabezado** (fila 1), no por posición.

| Col | Encabezado | Descripción |
| --- | --- | --- |
| A | `Fecha y hora de publicación` | ISO 8601 con offset, ej. `2026-12-18T19:00:00-06:00` |
| B | `Pieza` | Nombre de la pieza |
| C | `Tipo` | `Foto`, `Carrusel` o `Reel` |
| D | `Media URL(s) (separadas por coma si es carrusel)` | URL(s) pública(s) del media. Para Reels se usa solo la primera |
| E | `Caption` | Texto de la publicación |
| F | `Estado` | `Listo` (si empieza con "Falta" se salta) |
| G | `ID` | Identificador único de la pieza (se guarda en el estado) |
| H | `Portada URL` | **Opcional, solo Reels.** URL pública de la portada (`cover_url`) |
| I | `Thumb offset (ms)` | **Opcional, solo Reels.** Milisegundo del video a usar de portada (`thumb_offset`) |

### Portada de los Reels (columna H, opcional)

- Pon en `Portada URL` la URL pública de la imagen, p. ej. `https://drive.google.com/uc?export=download&id=<id>`.
- Meta exige que la portada sea **JPEG** (máx. 8 MB, sRGB), en un servidor público. Recomienda 9:16 (1080×1920);
  si no es 9:16 la recorta al centro. Un PNG puede ser rechazado.
- Si la fila no tiene `Portada URL`, el Reel se publica exactamente como antes (primer cuadro del video).
- Si hay `Portada URL` y también `Thumb offset (ms)`, Meta usa la portada e ignora el offset.
- `Thumb offset (ms)` sin portada elige el cuadro del video (0 = primer cuadro; debe ser menor a la duración del video).
- Si Meta rechaza la portada, el script reintenta el Reel sin portada y lo publica igual (queda un `[WARN]` en el log).
- Las columnas H e I son opcionales: si no existen o la fila es más corta, no pasa nada.

## Pruebas

```
python -m py_compile scripts/publish_calendar.py
python -m unittest discover -s tests -v
```
