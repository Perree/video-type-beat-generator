# lowseason (@lowseason-e3o) — variante B de Afro x R&B

Canal `UCuvMuS8fj5dgDYnoxY3l9uQ`. Investigación: `docs/research/afro-rnb-variante-b.md`.
**Estado: ACTIVO** desde el 2026-12-24 (OK del usuario). YouTube conectado el 2026-12-24 (secreto y variable en `kit-weekly`); piloto privado subido el 2026-12-24 (`cz4KDnWKBps`); falta revisar en Studio los reclamos y restricciones. Video de prueba v2 aprobado el 2026-12-24.

- Los mismos 12 beats y links que Sundown Silk (`docs/SUNDOWN.md`), empezando por el séptimo para que
  no coincidan el mismo día. Cada 3 días a las 15:00 de Argentina (hora propuesta, ancla 2026-12-29).
- Video: un loop sin texto (tomas en `config/lowseason_loops.json`) con el nombre del beat; el MP3 se
  copia sin recodificar. Miniatura: un cuadro del video.
- Loops en Dropbox `contenido/canales/afro-rnb-b/loops`. Todos los `.mp4` de la carpeta rotan. Para sumar
  uno: clips en `contenido/afro-rnb-b/clips/`, una entrada nueva en `config/lowseason_loops.json` y
  `.venv\Scripts\python.exe scripts/lowseason_loops.py` (los ya subidos se saltean).
- Nombres (`NAMES` y `RESERVE` en `core/lowseason.py`): copiados de travebeats, de videos con más vistas
  que suscriptores. El nombre original del beat queda en la descripción.

## Derechos

Los clips son de videoclips oficiales: puede haber reclamo de Content ID, bloqueo o strike. El usuario lo
sabe. La primera subida es privada, para ver qué marca YouTube. No se agregan ajustes para eludir Content ID.

## Para activar (solo con OK del usuario)

1. Conectar: `scripts/lowseason_run.py --connect` (Chrome); cargar `LOWSEASON_YT_TOKEN_JSON` y
   `LOWSEASON_CHANNEL_ID` en `kit-weekly`.
2. Piloto privado y revisar en Studio qué marca YouTube.
3. Los mismos pasos de Payhip y aprobaciones que en `docs/SUNDOWN.md`, en `config/lowseason.json`;
   variable `LOWSEASON_ENABLED=true` y sumar `lowseason-daily` al watchdog.

Actualizado el 2026-12-24: los 12 links abren sin sesión (`verified_public` completo); la descripción no aclara nada sobre IA (pedido del usuario; se declara solo con la opción de YouTube) y aclara que la demo gratis es solo para evaluación privada, como la ficha de Payhip.
Bucles: playa_v2, dynamite, summer, tea. Clips y sus .shots en `contenido/afro-rnb-b/clips/`.
