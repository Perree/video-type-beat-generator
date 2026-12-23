# Alabama (@DIRTBOY-i6x)

Canal que promociona los 12 beats «Alabama Trap» publicados en Payhip. Investigación:
`docs/research/alabama-competencia.md`. **Activo desde el 2026-12-23**: primeros programados 24/12 (`kPsHun5uA18`) y 26/12 (`e1s67du5zI0`), 18:00 AR.
YouTube rechazó la miniatura propia (canal sin verificar por teléfono): queda la automática.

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

## Pausar
`gh variable set ALABAMA_ENABLED --body false` (y sacar el Watch de `core/watchdog.py`, si no avisa a diario).
Los videos ya programados en YouTube salen igual.

Si queda `pending` en el estado (subida dudosa), revisar YouTube Studio antes de limpiarlo.
