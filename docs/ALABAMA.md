# Alabama (@DIRTBOY-i6x)

Canal que promociona los 12 beats «Alabama Trap» publicados en Payhip. Investigación:
`docs/research/alabama-competencia.md`. **En pausa** hasta el OK del usuario.

## Cómo funciona
- Workflow `alabama-daily` (07:37 AR), programa los videos de los próximos 3 días; sale uno cada 2 días a las 18:00 AR.
- Título `[FREE] <artista> Type Beat - "NOMBRE"`; artistas en rueda de 6, corrida un lugar en cada vuelta.
- Nunca frena: los 12 beats, los fondos y el banco de nombres (`core/alabama_names.py`) vuelven a empezar.
- Video: foto de `contenido/canales/alabama/fondos` entera, centrada sobre negro, sin texto. El MP3 entra
  con `-c:a copy`: no se recodifica ni se toca el volumen.
- Se declara contenido de IA a YouTube.
- Beat nuevo: carpeta propia dentro de `Alabama Trap` y su ficha en `products` de `config/alabama.json`.
- Avisos por Telegram al quedar 5 y 0 beats sin estrenar, o menos de 50 fondos.
- Estado (historial y reserva de subida) en Dropbox `datos/alabama.json`.

## Comandos
```
.venv\Scripts\python.exe scripts\alabama_run.py --preview 24
.venv\Scripts\python.exe scripts\alabama_run.py --output contenido\alabama\dry-run.mp4
.venv\Scripts\python.exe scripts\alabama_run.py --connect
```

## Activar (solo con el OK del usuario)
1. `public_enabled: true` en `config/alabama.json`.
2. Sumar `Watch('alabama-daily', 34, ('schedule',), {'mode': 'live', 'date': ''})` en `core/watchdog.py`,
   `alabama-daily` al `workflow_run` de `watchdog.yml` y actualizar `tests/test_watchdog.py`.
   No se suma antes: en pausa avisaría por Telegram todos los días.
3. Commit, merge a `master`, push; `gh variable set ALABAMA_ENABLED --body true`.
4. `gh workflow run alabama-daily.yml -f mode=live` y pasar días, hora y links.

Si queda `pending` en el estado (subida dudosa), revisar YouTube Studio antes de limpiarlo.
