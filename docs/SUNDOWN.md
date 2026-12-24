# Sundown Silk (@sundownsilk) — Afro x R&B

Canal `UCNMW2RLPBBDi4Mn3DIIRDiw`. Propuesta aprobada el 2026-12-24: `docs/research/afro-rnb-competencia.md`.
**Estado: ACTIVO** desde el 2026-12-24 (OK del usuario). YouTube conectado el 2026-12-24 (secreto y variable cargados en `kit-weekly`) y
dry run en GitHub Actions en verde. Piloto privado subido (`G8TGCIqu5Nk`); YouTube rechazó la miniatura propia
(verificar el canal en youtube.com/verify).

- 12 beats propios hechos con IA (Dropbox `AI Beats - Pro/Afrowyre/Subidos a Payhip`), vendidos en Payhip Melodic Saint.
- Cada 3 días a las 18:00 de Argentina. Fecha ancla provisoria: 2026-12-28 (`config/sundown.json`).
- 30 títulos fijos; después sigue con los nombres de reserva, sin frenar. Los nombres son de videos de travebeats
  (pedido del usuario, 2026-12-24); el nombre original del beat queda en la descripción.
- Imagen fija sobre negro (`core/alabama_render.py`); el MP3 se copia sin recodificar. Miniatura: el mismo cuadro.
- Capítulos Intro / Hook / Verse estimados por la energía de cada compás (`core/sundown_chapters.py`). Son
  una estimación: conviene confirmarlos de oído.
- Declara contenido sintético a YouTube.
- Estado en Dropbox: `datos/sundownsilk.json`.

## Links de Payhip

El 2026-12-24 los 12 productos seguían ocultos (sin sesión redirigen a la tienda). Payhip responde 403 a
los scripts, así que se verifican en un navegador sin sesión y se anotan en `verified_public`. En vivo
frena si falta alguno. Si después se oculta un producto, no se detecta solo.

## Comandos

```powershell
.venv\Scripts\python.exe scripts/sundown_run.py --preview 10
.venv\Scripts\python.exe scripts/sundown_run.py --output exported_videos/sundown_pilot.mp4
.venv\Scripts\python.exe scripts/sundown_run.py --connect
.venv\Scripts\python.exe scripts/sundown_run.py --private-pilot
```

`--connect` abre la autorización en Chrome.

## Para activar (solo con OK del usuario)

1. Hacer visibles los 12 productos, revisar portadas y que la ficha diga los mismos términos de uso gratis
   que la descripción.
2. Verificar los 12 links y completar `verified_public`.
3. `--connect`, cargar el secreto `SUNDOWN_YT_TOKEN_JSON` (environment `kit-weekly`) y la variable
   `SUNDOWN_CHANNEL_ID`; piloto privado.
4. `public_enabled`, `commercial_rights_confirmed` y `metadata_approved` en `true`, ajustar
   `schedule_anchor`, `active: true` en la ficha y variable `SUNDOWN_ENABLED=true`.
5. Sumar `sundown-daily` al watchdog (`core/watchdog.py`).

Actualizado el 2026-12-24: los 12 links abren sin sesión (`verified_public` completo); la descripción aclara que la música es de IA y que la demo gratis es solo para evaluación privada, como la ficha de Payhip.
