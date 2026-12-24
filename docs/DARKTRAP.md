# Dark Saint Beats (@darksaintbeats)

Canal de dark trap con los 8 beats «Dark Beats» publicados en Payhip. Propuesta:
`docs/research/dark-trap-competencia.md`. **En pausa** (falta la fase 4). ID `UC7LDt-3jIHFN_lnrtz3x0sA`.

Piloto privado (2026-12-24): `t-td0h5W8dQ`. YouTube rechazó la miniatura propia (seguramente el canal
no está verificado por teléfono, como pasó con Alabama): queda la automática.

## Cómo funciona
- Imagen sin texto (solo el sello). El piloto muestra una etiqueta de BPM y tono que se quitó.
- Workflow `darktrap-daily` (08:07 AR). Cada 3 días, 15:00 AR, desde el 2026-12-27; corta a las 16
  publicaciones (`darktrap.Finished`, la corrida termina sin error).
- Doble llave apagada: variable `DARKTRAP_ENABLED` y `public_enabled` en `config/darktrap.json`.
- Secreto `DARKTRAP_YT_TOKEN_JSON` (entorno `kit-weekly`) y variable `DARKTRAP_CHANNEL_ID`.
- El MP3 entra con `-c:a copy`: no se recodifica ni se toca el volumen.
- Estado en Dropbox `datos/darktrap.json`.

## Comandos
```
.venv\Scripts\python.exe scripts\darktrap_run.py --preview 16
.venv\Scripts\python.exe scripts\darktrap_run.py --output contenido\darktrap\dry-run.mp4
.venv\Scripts\python.exe scripts\darktrap_run.py --check
```
