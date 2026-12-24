# Dark Saint Beats (@darksaintbeats)

Canal de dark trap con los 8 beats «Dark Beats» publicados en Payhip. Propuesta:
`docs/research/dark-trap-competencia.md`. **Activo desde el 2026-12-24** (primer video público: 27/12, 15:00 AR). ID `UC7LDt-3jIHFN_lnrtz3x0sA`.

Piloto privado (2026-12-24): `t-td0h5W8dQ` (no cuenta como publicación). YouTube rechazó la miniatura
propia: el canal no está verificado por teléfono (`longUploadsStatus: eligible` por API); queda la
automática hasta verificarlo en youtube.com/verify.

Revisión del 2026-12-24: las 8 fichas de Payhip ofrecen descarga gratis. Pendiente: en No Safe Zone y
Blackout Protocol el MP3 de Dropbox no tiene el mismo hash que el registrado en `payhip_links.json`
(falta confirmar contra el archivo que entrega Payhip).

## Cómo funciona
- Imagen sin texto (solo el sello). El piloto muestra una etiqueta de BPM y tono que se quitó.
- Workflow `darktrap-daily` (08:07 AR). Cada 3 días, 15:00 AR, desde el 2026-12-27; corta a las 16
  publicaciones (`darktrap.Finished`, la corrida termina sin error).
- Doble llave encendida: variable `DARKTRAP_ENABLED` y `public_enabled` en `config/darktrap.json`.
- Secreto `DARKTRAP_YT_TOKEN_JSON` (entorno `kit-weekly`) y variable `DARKTRAP_CHANNEL_ID`.
- El MP3 entra con `-c:a copy`: no se recodifica ni se toca el volumen.
- Estado en Dropbox `datos/darktrap.json`. Lo vigila el `watchdog`.

## Comandos
```
.venv\Scripts\python.exe scripts\darktrap_run.py --preview 16
.venv\Scripts\python.exe scripts\darktrap_run.py --output contenido\darktrap\dry-run.mp4
.venv\Scripts\python.exe scripts\darktrap_run.py --check
```

## Pausar
`gh variable set DARKTRAP_ENABLED --body false` y sacar el Watch de `core/watchdog.py` (si no, avisa a
diario). Los videos ya programados en YouTube salen igual: se cancelan desde YouTube Studio.

Si queda `pending` en el estado (subida dudosa), revisar YouTube Studio antes de limpiarlo.
