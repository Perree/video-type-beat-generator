# Plan: automatizar publicación de type beats (biblioteca + BPM/key + YouTube + Dropbox)

## Canales Juice WRLD — kissxcurse y vltnights (2026-12-28)

- [x] **Fase 1 – Globos de chat, banco de nombres, fichas y pilotos.** ✅ COMPLETADA (2026-12-28):
  `core/juice_beats.py` (beats Juice WRLD de 2:30 a 3:00, 263 en `docs/juicewrld.ranking.txt`,
  primero los más escuchados, sin repetir audio entre canales), `core/beat_juice_seo.py` (modo
  `juice_v1`, sin el nombre de BeatStars), `core/beat_chat_bubble.py` (globos A/B/C desde el segundo
  0, rotan por video, audio sin tocar), `docs/juicewrld.nombres.txt` (193 nombres con dos líneas),
  `docs/{kissxcurse,vltnights}.channel.json` en pausa (un video por día 16:00 AR, `fixed_bars` con
  foco horizontal por imagen). Pilotos locales en `contenido/pilotos/`.
  Calendario (2026-12-28): arrancan el lunes 2027-01-04, un video por día en cada canal,
  kissxcurse 16:00 y vltnights 20:00 AR; cada canal usa su mitad del banco de nombres.
  Cargadas en pausa en la config y en el registro (2026-12-28).
  YouTube conectado (2026-12-28). Activos con `upload_from` (`core/beat_start.py`): kissxcurse sube desde el domingo 3/1 18:00 y publica
  desde el lunes 4/1 16:00; vltnights sube desde el martes 5/1 18:00 y publica desde el miércoles 6/1 20:00.

## WyreScapes en la nube — sin PC prendida (2026-11-29)

Motivo: cortes de luz frecuentes; la tarea local de las 09:00 exige la PC prendida. Pasa a GitHub
Actions como los beats: material y estados en Dropbox, títulos de un **banco mensual** escrito por
adelantado (sin API de Claude). **Cada fase en un chat distinto, ejecutada con Sonnet (o Haiku donde
se indica); Opus solo planifica.** Cada fase: tests verdes → marcar acá → commit → merge master → push.

Dropbox (bajo `/Soft Projects/Type Beat Generator`): `contenido/canales/wyrescapes/{tracks,imagenes}/`
(imágenes sin `Refes`), `datos/wyrescapes/titulos/banco_AAAA-MM.json`,
`datos/wyrescapes/{state,images,published}.json` (CAS). Reusar `core/kit_cloud.py` (`read_json_rev`,
`write_json`), `core/beat_assets.py` (`DropboxAssets`), `core/dropbox_layout.py`, patrón de token de
`core/beat_worker.py:75-87`, y del flujo local `mixtape`, `mixtape_render`, `image_rotation`,
`wyrescapes_daily.validate_metadata`/`slot_for`, `wyrescapes_upload.upload_scheduled`.

- [x] **Fase 1 – Banco de títulos (Sonnet).** `core/wyrescapes_bank.py` (esquema
  `{month, items:[{title, description_body, question, hashtags}]}`, `next_entry` = primer título no
  publicado, `build_metadata` validado con `validate_metadata`). Banco de diciembre 2026 con 35
  entradas estilo «someone is still beside you.» (minúscula, punto final, nicho dormir/calma/noche/mar
  azul; sin repetir publicados ni `MANUAL_TITLES`; nunca «nowayout»). CLI
  `scripts/wyrescapes_bank.py upload|check` (check = cuántos quedan). `tests/test_wyrescapes_bank.py`.
  ✅ COMPLETADA (2026-11-29): `load_bank`, `validate_bank`, `next_entry` / `remaining` (con la lista
  del registro de publicados), `build_metadata` (sin link de Spotify, lo antepone
  `validate_metadata`) y `dropbox_path(mes)`. `config/wyrescapes_bank_2026-12.json` (35 entradas,
  sin duración en el texto porque cambia con los tracks). Subido de verdad a
  `datos/wyrescapes/titulos/banco_2026-12.json` y releído idéntico; credenciales: env
  `BEAT_DROPBOX_*` o el llavero de la app (usar `.venv`, el Python del sistema no tiene `dropbox`).
  Suite 1058 OK, 4 omitidas.
- [x] **Fase 2 – Material y estado a Dropbox (Sonnet).** `core/wyrescapes_cloud.py` (rutas, estados con
  CAS + reintento, listar/descargar assets a temp). CLI `scripts/wyrescapes_sync.py [--dry-run]`:
  sube una vez `Desktop\WyreScapes\Tracks`, `Imagenes` (sin `Refes`) y los 3 JSON de `config/`;
  idempotente. Corrida real y verificación en Dropbox. Tests con transporte falso.
  ✅ COMPLETADA (2026-11-29): `read_state` / `write_state` / `update_state` (estado faltante = error,
  nunca un vacío), `read_bank(mes)` (cae al mes anterior), `list_tracks` / `list_images` /
  `downloaded_media` (temporal; nombres originales, baja con `DropboxAssets.download`), subida por
  partes de 8 MB. CLI con `--force` solo para los JSON. Corrida real: 8 tracks y 36 imágenes (el
  `.gif` no, la rotación no lo usa) iguales por nombre y hash, 3 estados iguales a los locales;
  segunda corrida sin subir nada. `tests/test_wyrescapes_cloud.py` 27 OK; suite 1085 OK, 4 omitidas.
  **Para las fases siguientes:** (a) solo existe el banco de diciembre: antes del 1/12 `read_bank`
  del mes actual falla; (b) mientras siga la tarea local, los estados de Dropbox quedan atrasados:
  al apagarla y **antes de que corra el primer cron** (el workflow de la Fase 4 ya lo tendría) correr
  `wyrescapes_sync.py --force`, si no la nube puede subir dos veces el mismo día o repetir títulos.
- [x] **Fase 3 – Corrida en la nube (Sonnet).** `scripts/wyrescapes_cloud_run.py` (Linux, cwd temporal):
  estados → si hoy ya se subió, salir → descargar → orden/imagen → render → siguiente título del banco
  del mes (si falta el nuevo, sigue el anterior) → subir programado 12:00 AR → guardar estados con CAS
  solo si subió. Token de `WYRESCAPES_YT_TOKEN_JSON`. `--dry-run`, `--private-pilot`. Telegram si
  quedan ≤7 títulos o falla la subida. Tests con fakes.
  ✅ COMPLETADA (2026-11-29): `core/wyrescapes_cloud_run.py` (flujo),
  `core/wyrescapes_cloud_save.py` (los 3 estados por CAS, `published` primero, reaplicar no duplica)
  y el CLI `scripts/wyrescapes_cloud_run.py [--date] [--dry-run | --private-pilot]`. Relee
  `published` justo antes de subir; los días perdidos solo se anotan junto con una subida real y sin
  `--date`. Corrida real `--dry-run --date 2026-12-01` desde un temporal, en Windows: 8 tracks,
  31:33, 1893,0 s, 79 MB, ~3 min, título «you can put the day down now.», 35 títulos libres, estados
  sin tocar. No probada en Linux ni con subida real. `tests/test_wyrescapes_cloud_run.py` 31 OK;
  suite 1116 OK, 4 omitidas.
  **Para la Fase 4:** (a) dependencias: `ffmpeg` por apt y `requirements-worker.txt`; (b) secretos:
  `WYRESCAPES_YT_TOKEN_JSON` (= contenido de `tokens/wyrescapes.json`), `BEAT_DROPBOX_APP_KEY`,
  `BEAT_DROPBOX_REFRESH_TOKEN` y, opcionales, `KIT_TELEGRAM_TOKEN` / `KIT_TELEGRAM_CHAT_ID`;
  (c) un grupo `concurrency` sin `cancel-in-progress` (dos corridas a la vez podrían subir dos
  veces, y cancelar entre la subida y el guardado también); (d) los tres modos respetan «día ya
  subido», y antes del 1/12 no hay banco (noviembre falla): para `dry_run`/`private_pilot` conviene
  un input `date` → `--date`.
- [x] **Fase 4 – Workflow (Haiku).** `.github/workflows/wyrescapes-daily.yml` (commit `db41403`):
  `workflow_dispatch` (`dry_run`, `private_pilot`, `date` opcional → `--date`), environment
  `wyrescapes` solo master, timeout 90, concurrency sin cancelar. **`schedule` queda comentado**
  hasta la Fase 5 (evita doble subida con la tarea local). Secretos cargados por Matías:
  `WYRESCAPES_YT_TOKEN_JSON`, `BEAT_DROPBOX_APP_KEY`, `BEAT_DROPBOX_REFRESH_TOKEN`; Telegram
  (`KIT_TELEGRAM_*`) **no** cargado: el script corre sin avisos. Corridas: dry-run
  `46280154160` OK (título y metadata válidos, sin subir); piloto privado `46280409234` OK
  (https://youtu.be/-ixxsy6CIYM, privado, sin fecha, día no registrado). Matías lo revisó y está OK.
  Sin cambios de código en Linux: las dependencias ya estaban en `requirements-worker.txt`.
- [x] **Fase 5 – Activación (Haiku).** ✅ COMPLETADA (2026-11-29). Lo hecho:
  (1) hueco del 30/11: `read_bank(mes, dbx, published)` usa el banco más cercano subido (anterior o
  siguiente), prefiriendo uno con títulos sin usar; a igual distancia gana el anterior. Sin banco ⇒ error.
  (2) aviso de banco bajo **sin Telegram**: la corrida deja `titles_left` y `month` en un JSON
  (`WYRESCAPES_BANK_STATUS`); el paso `Aviso de banco de títulos` (`if: always()`) corre
  `scripts/wyrescapes_bank_alert.py` con `gh` y `GITHUB_TOKEN`: ≤7 títulos abre o actualiza (nunca
  dos) el issue «WyreScapes: recargar banco de títulos»; >7 lo cierra con un comentario; 0 títulos
  falla la corrida (mail de GitHub). Decisión en `core/wyrescapes_bank_alert.py` (sin dependencias).
  `issues: write` solo en el job del workflow. (3) corte: el 29/11 ya lo había subido la tarea local
  (11:45 AR, programado 12:01), el remoto `published.json` lo incluye (verificado leyendo Dropbox);
  `wyrescapes_sync.py --force` sin cambios; tarea programada local `wyrescapes-daily` **pausada**
  (no borrada); `schedule` activo (`0 12 * * *` y `0 14 * * *`). (4) dry-run manual sin fecha
  (`dry_run=true`) en la nube para comprobar banco y estados de hoy/mañana.
  Tests: suite 1138 OK, 4 omitidas.
  **Operación mensual del banco:** cuando el aviso diga pocos títulos, en un chat con Sonnet pedir
  «banco de títulos WyreScapes de <mes>» (mes siguiente), guardar la respuesta como
  `config/wyrescapes_bank_AAAA-MM.json` (esquema del de diciembre) y desde la PC correr
  `python scripts/wyrescapes_bank.py check` y luego `python scripts/wyrescapes_bank.py upload`.
  El issue se cierra solo en la próxima corrida con más de 7 títulos.
  **Material nuevo** (tracks e imágenes): se tiran en las carpetas de Dropbox
  `contenido/canales/wyrescapes/tracks` e `imagenes` (sin `Refes`); la corrida los toma sola.
  **Desde Fase 5 la PC no hace falta.** Corre en GitHub Actions a las 09:00 y 11:00 AR, sube a
  las 12:00 AR. La tarea local queda pausada como respaldo: no reactivarla (puede subir doble).
**Búfer de 3 días (2026-12-01):** el `schedule` de GitHub en este repo no es confiable: el 30/11 y el
1/12 los crons de `wyrescapes-daily` (de a 5 por la mañana) no dispararon nunca y hubo que subir a
mano; `type-beats-daily` llega ~5 h tarde y no se nota porque programa 14 días antes. Ahora cada
corrida deja subidos y programados a las 12:00 AR hoy y los 3 días siguientes
(`scripts/wyrescapes_cloud_run.py --ahead 3`, `core/wyrescapes_buffer.py`): en orden, de a uno,
salteando lo que ya está en `published.json`, guardando estados tras cada subida y cortando en el
primer fallo (lo hecho queda). Cada día usa el banco de su mes. Crons: 00:17, 09:37 y 17:47 AR
(cualquiera completa el búfer); `workflow_dispatch` con `ahead` 0–3 (por defecto 3; el piloto privado
hace un solo día); timeout 120. Tope 3 por la cuota de YouTube (~1600 unidades por subida, 10.000 por
día). El banco se gasta 3 días antes: recargar con ese margen. Los días perdidos se anotan igual que
antes (al procesar hoy sin `--date`). Reemplaza los horarios de respaldo del 30/11. Suite 1265 OK, 4
omitidas.
Ojo: si una subida falla a medias (subió pero no quedó anotada), la corrida siguiente puede
duplicarla: desactivar el workflow y mirar YouTube Studio.
**Respaldo desde beats (2026-12-01):** como los crons propios no habían disparado nunca,
`wyrescapes-daily` también corre (`workflow_run`, `requested`) cuando arranca `type-beats-daily` por
cron, que sí dispara aunque horas tarde; las corridas manuales de beats quedan salteadas. Sin permisos
nuevos y sin tocar el workflow de beats. Va por nombre de workflow: no renombrar `type-beats-daily`
(hay test). Desactivar `wyrescapes-daily` corta las dos vías. Suite 1266 OK, 4 omitidas.

## WyreScapes — Mixtapes ambient diarias en AllusionBeatz (2026-11-21)

Canal de música propia (no venta de beats), nicho dormir/calmarse. YouTube AllusionBeatz
(@AllusionBeatz, `UCrC-LCmo-lccKZaTOmGI4ig`), artista WyreScapes en Spotify; link fijo
`https://open.spotify.com/playlist/1GqQd4yh4r79yH0zrkib6p`. Material en `Desktop\WyreScapes`
(`Tracks/`, `Imagenes/`, `Videos/`). Primer video subido a mano: «someone is still beside you.» (31:34).
**Corre local** en la PC de Matías (prendida) y **sube por API**: excepción pedida por el usuario al
modo manual sin API. Código nuevo en `core/` (módulos chicos), sin tocar la nube ni otros canales.

- [x] **Fase 1 – Mixtape.** Lee `Tracks/` cada vez (`.wav`/`.mp3`, ignora `.asd`): los tracks nuevos
  entran solos. Cada track **una sola vez** por video, nunca repetido; orden al azar distinto del
  video anterior. Duración = suma de los tracks (30 min con 8 está bien). Objetivo 2 h solo como tope:
  si la música supera ~2 h, elige una parte priorizando los menos usados. Render con imagen fija 1080p
  (rápido aunque dure horas). Estado de uso en un JSON local; tests con audio sintético.
  ✅ COMPLETADA (2026-11-21): `core/mixtape.py` (selección y estado en
  `config/wyrescapes_state.json`, git-ignored), `core/mixtape_render.py` (concat + imagen fija
  1 fps `stillimage`, cover 1920×1080, AAC 320k), CLI `scripts/wyrescapes_render.py --image …
  [--dry-run]` → `Desktop\WyreScapes\Videos`; el estado se guarda solo si el render sale bien.
  Render real: 8 tracks, 31:33, 1893,0 s vs 1892,94 s de suma, en ~1,5 min.
  `tests/test_mixtape.py` 13 OK; suite 980 OK, 4 omitidas.
- [x] **Fase 2 – Imágenes.** Regla corregida por el usuario: se usan **todas** las imágenes de
  `Imagenes` (incluidas `nowayout_16x9_*`, `descargar*`, `.jfif` y `.png`), **excepto** las de la
  subcarpeta `Imagenes\Refes`, que nunca van a un video. No se mueven ni borran archivos. Rotación sin
  repetir hasta usar todas; la vuelta nueva no arranca con la última; avisar cuando queden pocas.
  ✅ COMPLETADA (2026-11-21): `core/image_rotation.py` lee la carpeta en cada corrida sin
  subcarpetas (jpg/jpeg/png/jfif/webp; saltea `.gif` y lo que ffmpeg no decodifica, con aviso),
  aviso con ≤3 sin usar, estado en `config/wyrescapes_images.json` (git-ignored, vecino del de
  tracks). El CLI elige la imagen de la rotación si no se pasa `--image`; `--no-record` renderiza
  sin tocar estados (pruebas). Encuadre cover 1920×1080 (recorte central) del render de la Fase 1.
  El CLI tolera nombres con emoji (`🌊.jfif`) en consola cp1252. 36 imágenes válidas hoy.
  Render real de prueba con `--no-record` (imagen de la rotación `nowayout_16x9_01_nodog.jpg`):
  1920×1080, 31:33, estados intactos para el primer día real. `tests/test_image_rotation.py`
  12 OK; suite 991 OK, 4 omitidas.
- [x] **Fase 3 – Subida.** OAuth del canal (una vez, lo hace Matías), token en `tokens/` (git-ignored).
  Reusar `core/youtube.py` / `core/publish_at.py`: subida privada programada 12:00 Argentina con título,
  descripción (Spotify en la primera línea), tags y miniatura = la imagen. El comentario fijado no se
  puede por API: queda escrito en un `.txt` para fijarlo a mano.
  ✅ COMPLETADA (2026-11-21): `core/wyrescapes_upload.py` + CLI `scripts/wyrescapes_upload.py`
  (`--connect`, `--check`, `--video V.mp4 --meta meta.json [--dry-run]`). OAuth en memoria con la
  llave del llavero; el token se guarda en `tokens/wyrescapes.json` solo si el canal es
  `UCrC-LCmo-lccKZaTOmGI4ig` (el id tenía una «I» mal tipeada en este plan: es «l» minúscula), y
  antes de cada subida se re-verifica el canal. Próximo 12:00 AR (UTC−3) con ≥45 min de margen,
  si no al día siguiente. Miniatura 1280×720 cover < 2 MB (`<video>.miniatura.jpg`), comentario en
  `<video>.comentario.txt`, registro `config/wyrescapes_published.json` (git-ignored; títulos para la
  Fase 4 y bloqueo de doble subida). El render deja `<video>.json` con la imagen y los tracks.
  OAuth real hecho por Matías, `--check` OK. Aún no se subió ningún video por API.
  `tests/test_wyrescapes_upload.py` 11 OK; suite 1003 OK, 4 omitidas.
- [x] **Fase 4 – Tarea diaria.** Tarea programada local (PC prendida): render → Claude mira la imagen y
  escribe título en minúscula estilo «someone is still beside you.», descripción y
  tags → sube programado 12:00 (Seen 3AM usa las 10:00). Registro de lo publicado para no repetir títulos.
  ✅ COMPLETADA (2026-11-21): `core/wyrescapes_daily.py` + CLI `scripts/wyrescapes_daily.py
  prepare|publish [--date] [--no-record|--dry-run]`. `prepare` deja `Videos/<AAAA-MM-DD>/` con
  `wyrescapes_<AAAAMMDD>.mp4` (+ `.json`), `imagen.txt`, `info.json` (minutos reales, títulos usados)
  y `metadata.json` con los tags base precargados; si el video del día ya existe no re-renderiza.
  `publish` valida (título ≤100, minúscula con punto, no repetido contra el registro + el título
  manual del 21/11; descripción; tags ≤500 contados como YouTube; sin «nowayout») y
  sube con la Fase 3 a las 12:00 AR de ese día; si ya pasó (margen 45 min) no sube para otro horario.
  Idempotente: un día ya subido no se vuelve a subir. Tarea programada `wyrescapes-daily` 09:00 local
  (prepare → Claude mira la imagen y escribe metadata → publish → `log.txt` del día). Corrida de
  prueba sin subir (render `--no-record` + metadata + `publish --dry-run`) en
  `Videos/prueba-2026-11-22`. Primera subida real por API: la tarea del 2026-11-22.
  `tests/test_wyrescapes_daily.py` 21 OK; suite 1024 OK, 4 omitidas.
  **Reintentos si la PC estuvo apagada (pedido de Matías, 2026-11-21):** paso `status`
  (uploaded/prepared/rendered/pending, sin render) para que una corrida termine enseguida si hoy
  ya se subió y reuse lo preparado sin re-renderizar ni reescribir el texto; `prepare` no hace nada
  si el día ya se subió. Pasadas las 12:00 AR se sube igual y se publica a `max(12:00, ahora+15 min)`;
  un día ya terminado nunca se publica. Si la subida falla, no se registra y la corrida siguiente
  reintenta. Días sin video (PC apagada todo el día) se anotan una vez en el registro
  (`missed: true`) y no se recuperan: nunca dos videos el mismo día. Cron objetivo de la tarea:
  `0 9-23 * * *` (cada hora hasta las 23). La app de escritorio corre las tareas solo con la app
  abierta; una ejecución vencida con la app cerrada se corre al volver a abrirla (según la
  herramienta de tareas). Las corridas horarias cubren además una PC prendida tarde.
  **Sin comentario fijado (pedido de Matías):** «no automatices los comentarios»: no hay
  `pinned_comment` en `metadata.json` ni `.comentario.txt` (si llega uno viejo, se ignora). La
  pregunta para comentarios dentro de la descripción se mantiene.
  `tests/test_wyrescapes_daily.py` 29 OK; suite 1032 OK, 4 omitidas.

## Mat produced this one — barras negras laterales ✅ COMPLETADA (2026-11-21)

- Foto y montaje usan `fixed_bars`: recorte central 1232×1080 con franjas negras de 344 px.
  Antes los montajes llenaban el cuadro y las fotos usaban `contain`.
- Config activa de Dropbox actualizada por CAS y releída; solo cambió este canal (17 intactos).
- Miniaturas: mismo encuadre de la foto. Las 35 fotos eran verticales o cuadradas,
  así que ya tenían barras. 967 pruebas OK, 4 omitidas.

## prodbySSJBeatzz — Fase E: conexión, piloto y activación ✅ COMPLETADA (2026-11-19)

- OAuth verificó `prodbySSJBeatzz` / `UCqXxj8NtAk35YE4Q2DXBTSg`; token directo a GitHub Secrets
  por slug (`kit-weekly`), sin disco. `BEAT_CHANNELS` suma `prodbyssjbeatzz` (16 previos intactos).
- Piloto local aprobado por el usuario ("Fighting Myself": intro, clips fixed_bars, miniatura con
  logo, `ssj_v1`). Fases C–E mergeadas a master (fast-forward `5a35a11`, pedido del usuario).
- Perfil y registro cargados pausados por CAS (otros 16 canales idénticos); dry-run remoto
  44584847779 OK (planned=14, eligible=4, errores 0). Con OK del usuario: activo, `test_start`
  = 2026-11-19 (primer video), corrida real 44587379270 OK: uploaded=4, errores 0.
- Programados 19–22/11 a las 18:00 AR; cron diario mantiene el búfer. Detalle: `docs/PRODBYSSJBEATZZ.md`.

## prodbySSJBeatzz — Fase D: miniaturas A/B con y sin logo ✅ COMPLETADA (2026-11-19)

- Miniatura por video con las 29 fotos de `canales/prodbyssjbeatzz/miniaturas/`: la ficha usa
  `thumbnail_source: auto` + `dropbox_images.melodic` (rotación LRU existente, sin repetir hasta
  usar todas, como los 16 fondos de WyreLatinBeatz) e `image_fit: fixed_bars` (foto central
  1232×1080 entre franjas de 344 px, escalada a 1280×720), vía `beat_render.compose`.
- `core/beat_thumb_logo.py`: `visual.thumbnail_logo = {logo, cycle: [7, 7], corner?}` validado
  en `beat_visual.options`. Variante = subidas `uploaded` previas del canal módulo 14 (7 con
  logo, 7 sin logo, en bucle), congelada en `job.thumbnail_snapshot = {variant, upload_index,
  image}` (validado en `beat_media_schema`): un reintento reusa la misma variante y foto.
  `render_reserved` devuelve también `thumbnail_variant`.
- Logo SSJ limpio como en la intro, ~24 % del ancho, arriba a la izquierda dentro de la foto
  (abajo choca con el sujeto en las fotos de recital), sombra difusa + mezcla `screen`.
- Tests: `tests/test_beat_thumb_logo.py` (geometría, ciclo 7/7 en 30 subidas con reintentos,
  rotación de 29 fotos en 60 subidas, schema, render integrado). Suite worker: 481 OK.
- Previews enviados al usuario (subidas 6–7 con logo, 8–9 sin logo y alternativa de esquina).
  Nada cargado en la config activa de Dropbox; otros canales intactos.

## prodbySSJBeatzz — Fase C: títulos y descripción `ssj_v1` ✅ COMPLETADA (2026-11-19)

- `core/beat_ssj_seo.py`, registrado en `beat_seo.MODES`. Dos variantes de título que se
  alternan para comparar: solo `[FREE] {main} Type Beat{year} "{name}"` y dúo
  `[FREE] {main} x {second} Type Beat{year} "{name}"`. Patrón por slot diario desde
  `test_start`: S D S D / D S D S (cada variante recibe 2026, 2027 y sin año por igual).
- Principal por mes de prueba (aniversarios de `seo.test_start`): mes 1 Polo G, mes 2
  Lil Tjay, alterna según `seo.main_rotation`.
- Segundo artista: NO sale de los tags del beat (pedido del usuario). Rotación fija
  `seo.second_rotation` (Lil Tjay, Scorey, Sleepy Hallow, Toosii, Juice WRLD) contada solo
  en los slots dúo; `seo.second_every` = {"Juice WRLD": 2} → Juice WRLD en 1 de cada 2
  vueltas. Si el principal está en la rotación, su lugar lo toma el otro principal
  (mes 2: Polo G en lugar de Lil Tjay).
- Año por día desde `test_start`: ' 2026' / '' / ' 2027' / '', y un año ya vencido en la
  fecha de publicación se omite (nunca 2026 en fechas 2027).
- `manual_profile` acepta `main_rotation`, `test_start`, `second_rotation` y
  `second_every` solo con `ssj_v1` (validados). Repeticiones: mismo título, tags rotados.
  El snapshot guarda en `experiment` variante (solo/dúo), principal, segundo, año, mes de
  prueba, índice de slot y día; se revalida.
- Descripción propia en la ficha: título (misma variante), `{url}`, tienda matwyre,
  `{music_info}`, `Prod. MatWyre` (+ colaboradores), términos (free non-profit, lease, sin
  Content ID), `{artist_tags}` y `{hashtags}` solo con los artistas del título.
- Ficha `docs/prodbyssjbeatzz.channel.json`: `test_start` provisorio `2026-12-01`, a fijar
  al activar el canal (Fase E). Config activa de Dropbox y otros canales sin tocar.
- Tests: `tests/test_beat_ssj_seo.py` (unitarios + simulación de 60 slots diarios: 30 solo /
  30 dúo, cambio de principal en el mes 2 con Polo G como segundo, Juice WRLD menos
  frecuente, sin 2026 desde 2027).

## prodbySSJBeatzz — Fase B: intro con logo y barras en video ✅ COMPLETADA (2026-11-19)

- `core/beat_intro.py`: intro de 3,5 s (1920×1080/30, sin audio) con el logo SSJ BEATZ sobre
  negro: fondo gris del PNG llevado a negro puro, logo al 43 % del ancho, entra desenfocado y
  oscuro → nítido en 0,9 s, zoom lento + dos pulsos y corte. Cuadros con Pillow, FFmpeg codifica.
  Caché en `%LOCALAPPDATA%/TypeBeat/cache/intros/<canal>-<sha16 logo>-<cuadros>f-v1.mp4`.
- Perfil: `visual.intro = {logo, seconds}` (Dropbox, 1,5–8 s, redondeado a cuadros) validado en
  `beat_visual.options`; `video_fit = fixed_bars` recorta cada clip al centro a 1232×1080 entre
  franjas negras de 344 px (misma geometría que `image_fit=fixed_bars`).
- `beat_montage.render_montage(intro=…)`: intro + montaje en loop recortado a
  `duración − intro`; el audio arranca en 0 y el total es la duración del beat.
  `beat_video` baja el logo de Dropbox y usa la intro cacheada.
- Ficha: `source_trim_seconds` 12 → 0 (los segmentos de 12 s ya vienen sin bordes; con 12
  se descartaban todos). Tests: `tests/test_beat_intro.py`. Preview real revisado
  (beat "summer love" 3:12 con 12 segmentos: duración exacta, franjas negras).

## prodbySSJBeatzz — Fase A: assets y ficha del canal ✅ COMPLETADA (2026-11-19)

- Canal nuevo estilo prodbyDSI con logo propio SSJ BEATZ. Fases siguientes: B intro con
  logo y barras en video, C títulos `ssj_v1` (Polo G mes 1, Lil Tjay mes 2, siempre dos
  artistas, 2026/2027), D miniaturas 7 con logo / 7 sin logo, E OAuth, piloto y activación.
- Catálogo matwyre: 1.151 beats, 583 elegibles por 26 tags de los 7 artistas pedidos
  (Polo G 3, Lil Tjay 1, Toosii 0: el principal va fijo en el título, no por tag).
- 83 segmentos de 12 s (8 videos de Polo G/Scorey, 1080p sin audio, uno negro descartado),
  29 fotos y el logo subidos a Dropbox `canales/prodbyssjbeatzz/` y verificados byte por byte.
- Ficha borrador pausada `docs/prodbyssjbeatzz.channel.json`, sin cargar en la config activa;
  otros canales intactos. Detalle: `docs/PRODBYSSJBEATZZ.md`.

## WyreLatinBeatz — títulos de la captura y 16 fondos ✅ COMPLETADA (2026-11-11)

- Modo `wyrelatin_v1` activo y releído: `Bad Bunny x Feid Type Beat - "NOMBRE" |
  Latin [género] Type Beat`. Pareja editorial de la captura, nombre real en
  mayúsculas y género por tags. Modos/snapshots históricos conservados.
- Causa de repetición: único MP4 de imagen fija. 16 JFIF locales distintos
  copiados y releídos byte por byte; composición completa sobre negro inspeccionada.
  Perfil activo en modo imagen; 17 selecciones remotas simuladas prueban que usa
  las 16 antes de repetir. Inventario en docs/wyrelatinbeatz.assets.json.
- Próxima subida nueva: 14/11 15:00 Argentina. La del 12/11 ya programada conserva
  el fondo y título anteriores. Estado y demás canales idénticos; registro/config
  guardados por CAS. Sin editar videos existentes ni hacer subidas nuevas.
- Código publicado 9580f05; 507 pruebas locales OK (tres omitidas), 138 snapshots
  del catálogo y todos los históricos validados. Corrida remota 43030788373 success:
  448 pruebas con FFmpeg OK; simulación sin turnos elegibles, sin errores ni subidas.
  Detalles: docs/WYRELATINBEATZ.md.

## MurrayBeats — retiro automático del título 2026 ✅ COMPLETADA (2026-11-10)

- Modo `murray_reggaeton_v2` activo y releído. Desde el 1/1/2027, los turnos de
  la variante 2026 usan el título sin año. Se mantiene una variante 2027 cada
  seis publicaciones y las cinco restantes quedan sin año.
- Se usa la fecha de publicación argentina, incluso si la subida se prepara en
  diciembre. Los registros de la rotación anterior siguen validando. Pruebas de
  cierre de año y 442 pruebas del worker con FFmpeg aprobadas.

## MurrayBeats — rotación de títulos ✅ COMPLETADA (2026-11-10)

- Modo `murray_reggaeton_v1` activo en Dropbox y releído. Desde el 14/11 se usa
  el título sin año en cuatro de cada seis turnos, `2026` en uno y `2027` en uno.
  La variante depende de la fecha argentina del turno y se conserva al reintentar.
- Tres videos programados preservados. De los once turnos siguientes, siete van
  sin año y dos con cada año. La primera variante 2026 corresponde al 14/11 y la
  primera 2027 al 17/11. Todos mantienen las 21:00 Argentina.
- Se validaron los títulos del catálogo elegible en las seis posiciones de la
  rotación, los registros históricos y las 441 pruebas del worker con FFmpeg.

## MurrayBeats — publicación diaria a las 21:00 ✅ COMPLETADA (2026-11-10)

- Canal `UCgIiwbKMWl7sfUHvvzfC61w` conectado y verificado por OAuth. Perfil y registro
  activos, `murraybeats` agregado a la automatización compartida. Turnos diarios a
  las 21:00 Argentina desde el 11/11, con subidas escalonadas de 2 a 4 días.
- 100 beats etiquetados como reguetón. Se cruzaron los enlaces de compra de los
  87 videos públicos, se excluyeron 59 IDs históricos del canal y quedaron 63
  beats elegibles del género. Los 23 archivos de fondo se copiaron a Dropbox,
  se compararon con los originales y se compusieron a 1920×1080, centrados y sin texto.
- Título `[FREE] REGGAETON TYPE BEAT - "{name}"`. Descripción corta con enlace
  individual, Instagram, uso no comercial en YouTube, BPM, tonalidad y coproductores
  cuando figuran. `SIN TI` sigue elegible sin BPM ni tonalidad.
- Compatibilidad restablecida para seis registros históricos de PoppyVibes y
  MatWyreBeats. Se validaron los 170 trabajos existentes sin reescribir el historial.
- 440 pruebas locales y remotas con FFmpeg. Simulación con 14 turnos y tres subidas
  elegibles, sin errores. Perfil en `docs/murraybeats.channel.json`.
- Corrida `42933162631`: tres subidas programadas sin errores, con fondos distintos.
  `CIAErgDTmhM` (SUITE), `24bfEbzBDGM` (Hora) y `Qd6Yfneu00E` (SIN TI) para el
  11, 12 y 13/11 respectivamente a las 21:00 Argentina. Once turnos en cola hasta el 24/11.
- Verificación `42933305062`: YouTube devolvió los tres horarios, títulos, tags y
  descripciones esperados. Los enlaces de compra corresponden al ID de cada beat.

## Mat produced this one — prueba de fondos alternados ✅ COMPLETADA (2026-11-08)

- Configuración activa en Dropbox y releída. Foto fija propia intercalada con
  montajes de Make You Beats. Ambos formatos usan el catálogo de fotos de Mat
  para las miniaturas, con el encuadre habitual.
- Reservas del 11 al 14/11 comprobadas con recursos reales. Foto el 11 y 13,
  montaje el 12 y 14. Los otros canales conservan su configuración.
- 93 pruebas pasaron y 2 se omitieron. El envío real de la nueva miniatura
  personalizada queda para la primera subida programada.

## afterbeachbeats — encuadre uniforme ✅ COMPLETADA (2026-11-08)

- Los tres montajes usan un recorte central de 1080×1080 en un lienzo de 1920×1080.
  Las bandas laterales de 420 px y el overlay mantienen la misma posición en cada corte.
- Validación con nueve fuentes reales y 23 pruebas de montaje y perfil con FFmpeg.

## afterbeachbeats — conexión y activación ✅ COMPLETADA (2026-11-08)

- OAuth confirmó afterbeachbeats, UCqSN_dCTnhNcRcMmW3qc3JQ. Secretos propios
  del slug emotional-house en kit-weekly; token solo en memoria/stdin.
- BEAT_CHANNELS ampliado a quince conservando los catorce anteriores.
  Perfil y registro activos, cada dos días a las 18:00 Argentina desde 10/11.
- 420 pruebas locales y remotas OK. Simulación 42502449664: planned=6,
  eligible=1, uploaded=0 y errores en cero. Código publicado en master.
- Primera ejecución detenida antes de subir por limpieza incorrecta de "I'm free".
  Cero intentos/videos, lease libre. Modo v2 versionado preserva el nombre y v1
  histórico; siete pruebas específicas y 73 snapshots v2 OK, publicado 03fb4b1.
- Ejecución corregida 42503228240: success, 421 pruebas remotas OK, uploaded=1,
  sin errores ni miniatura personalizada; lease libre. I'm free, 3lcuzQJgEHI,
  scheduled para 10/11 a las 18:00 Argentina. Cinco reservas desde 12/11 a 20/11.
- Metadata y programación verificadas por API en 42503503105. Un video verificado, cero diferencias.
  Detalles: docs/EMOTIONAL_HOUSE_SETUP.md.

## afterbeachbeats — clips de hoy y tres muestras ✅ COMPLETADA (2026-11-08)

- Destino aportado: UCqSN_dCTnhNcRcMmW3qc3JQ, afterbeachbeats según HTML público.
  Perfil interno emotional-house asociado a ese ID, todavía pausado; configuración
  y registro remotos guardados por CAS y releídos. Otros catorce perfiles iguales.
- Nueve MP4 creados el 8/11 en 4K Video Downloader+; siete videos del 7/11
  excluidos. Originales intactos. Tres grupos de tres clips, copias locales
  y en Dropbox; 15.527.195 bytes releídos y comparados byte por byte.
- Todos los originales decodificados completos. Dos tienen baja resolución,
  documentada. Inventario verificable: docs/emotional-house.assets.json.
- Tres muestras reales de 24 s, con ventanilla roja/grano, bandas negras,
  cero fuentes descartadas y audio silencioso de prueba; duración/pistas
  comprobadas con ffprobe, audio decodificado y nueve cuadros inspeccionados.
- Corregida la duración utilizable: cortes por duración de imagen cuando
  el audio del contenedor es más largo. Regresión y 22 pruebas específicas OK,
  incluidos smokes FFmpeg reales. Sin cambios en main.py ni otros perfiles.
- Catálogo real: 1.151 beats, 73 elegibles, 73 snapshots SEO válidos. Simulación
  local: planned=6, eligible=1, uploaded=0 y errores en cero, sin reservas reales.
- OAuth iniciado por navegador; primer intento confirmó ID pero falló el guardado
  por la guarda de pruebas activada indirectamente al importar Google. Reabierto
  con el interruptor documentado de credenciales reales. Conexión todavía pendiente.
  Detalle: docs/EMOTIONAL_HOUSE_SETUP.md. Sin subidas a YouTube.

## Canal emocional house — preparación local y overlay ✅ COMPLETADA (2026-11-08)

- Referencia: cuatro capturas de Klein Beats. Perfil provisional emotional-house
  pausado, cada dos días, 18:00 Argentina provisional. Sin ID ficticio ni conexión.
- Tres grupos de clips separados con rotación A/B/C por turno: emocional, club,
  afro-calido. Cortes 4–7, 2–4 y 3–6 s; audio fuente descartado, vertical completo
  sobre negro, sin miniatura personalizada ni texto sobre el video.
- Modo SEO optativo emotional_house_v1: estructura de títulos de referencia,
  nombres/enlaces/créditos propios y cruces musicales según tags reales.
- Overlay optativo film_gate_red_v1: ventanilla lateral roja y grano suave.
  Aproximación original a las capturas, sin afirmar el filtro/cámara exactos.
  Solo el perfil nuevo lo activa; main.py y otros perfiles intactos.
- Validación: seis pruebas específicas, incluido render FFmpeg/ffprobe real;
  quince pruebas del montaje existente, incluidos dos smokes reales, aprobadas.
  Suite oficial worker: 419 pruebas OK, sin omisiones. Suite amplia de Beats:
  475 pruebas OK en el entorno del proyecto (antes de sumar las seis nuevas).
- Pendiente siguiente fase: clips que aportará el usuario, canal de destino,
  hora definitiva, catálogo real, muestra audiovisual y activación del worker.
  No se copiaron materiales ni se realizaron cambios remotos/subidas.
  Detalles: docs/EMOTIONAL_HOUSE_SETUP.md.

## IslaBeats — artistas predeterminados y variantes Afro ✅ COMPLETADA (2026-11-08)

- Usuario pidió eliminar títulos solo de género: Bad Bunny x Mora predeterminados
  cuando faltan artistas; se conservan los artistas etiquetados cuando existen.
  Modo versionado latin_dysmo_v2 publicado bf1ea4b y activo por CAS.
- 138 snapshots validados, 71 con pareja editorial predeterminada. Los tags fuente
  no se alteran; título y tags de búsqueda usan la referencia editorial solicitada.
- VERTE DE NUEVO FkYJK_CIeZI corregido en YouTube y releído: título/tags coinciden;
  descripción y status completos conservados, incluido 10/11 15:00 Argentina.
  Solo su snapshot sincronizado por CAS; estado restante idéntico y respaldado.
- Pedido adicional: variar con Afro y Afro Reggaeton. Modo latin_dysmo_v3 publicado
  0a81a46 y activo/releído. Ocho beats Afro y dos Afro Reggaeton entre 138 elegibles;
  familias según tags reales. Selección, imágenes, calendario y otros canales intactos.
- Todos los snapshots revalidados; 413 pruebas locales OK (dos omitidas). Simulación
  v2 42499009444 aprobada, sin subidas ni errores. Verificación final v3 42499554038:
  413 pruebas remotas con FFmpeg real; verified=2, failed=0, differences=[].
- Modos anteriores conservados para snapshots históricos. Sin nuevas subidas ni
  cambios en main.py. Detalles y comprobantes: docs/ISLABEATZ.md.

## IslaBeats — títulos y tags como DysmoBeats ✅ COMPLETADA (2026-11-08)

- Pedido explícito de mayor similitud con la competencia de las capturas. Nuevo modo
  optativo latin_dysmo_v1: artistas, nombre propio y cierre `| Género Type Beat`,
  con emoción si existe en los tags. Sin inventar parejas ni copiar marcas SOLD.
- Tags amplios con combinaciones y orden de búsqueda de artistas/género reales,
  hasta 40 entradas y 450 caracteres. 138 snapshots del catálogo revalidados.
- Código publicado db6c182; configuración activa por CAS y releída. Otros trece
  canales, selección, fondos y horarios conservados. Modos históricos intactos.
- Dos videos existentes editados con autorización temporal de Google. Verificación
  posterior por API en 42498318065: verified=2, failed=0, differences=[].
  Es tan fina conserva 8/11 15:00; VERTE DE NUEVO conserva 10/11 15:00 Argentina.
  Descripciones y status completo idénticos al respaldo; 21 y nueve tags respectivamente.
- Dos snapshots actualizados por CAS con respaldos privados; demás estado idéntico.
  405 pruebas remotas OK con FFmpeg real; simulación 42497347567 sin errores ni subidas.
- Verificador de solo lectura y opción manual del workflow publicados en 55e7c36,
  para comprobar metadata sin OAuth adicional, sin publicar ni modificar datos.
  Detalles y límites en docs/ISLABEATZ.md. main.py sin cambios.

## IslaBeats — copiar perfil latino, imágenes y activación ✅ COMPLETADA (2026-11-08)

- Base copiada de WyreLatinBeatz: filtros latinos, descripción comercial, cada dos días
  a las 15:00 Argentina y escalonado 2–4 días. Identidad y marca propias de IslaBeats.
- Referencias del usuario: IslaBeats y DysmoBeats. Modo existente latin_v2: artistas,
  género y emoción por tags reales del catálogo de descarga; sin forzar parejas.
- 17 JFIF de images/islabaetz/Principal copiados a Dropbox y comparados byte por byte.
  Imagen fija completa, centrada con bandas negras, sin texto ni miniatura separada.
  17 composiciones verificadas y preview real FFmpeg de 3 s inspeccionado.
- 138 snapshots SEO válidos; 17 pruebas y 18 subtests específicos OK. Simulación:
  planned=7, eligible=1, uploaded=0, sin fallos. 398 pruebas worker OK local y remoto.
- OAuth verificado: IslaBeats, UCPDszmzMcBNuR2h1ReIRupg. Secretos propios en kit-weekly;
  perfil/registro activos y releídos, BEAT_CHANNELS ampliado a catorce conservando los trece.
- Primera corrida real 42494221965 exitosa: uploaded=2, sin failed/unknown/orphan/
  blocked/budget/expired/calendar_unavailable/thumbnail_failed. Recibos scheduled:
  8/11 Es tan fina gH_XRs4cRxQ; 10/11 VERTE DE NUEVO FkYJK_CIeZI, ambos 15:00.
- Cinco reservas desde 12/11 hasta 20/11. Detalles y límites: docs/ISLABEATZ.md.
  Sin cambios en main.py ni código nuevo; reutiliza módulos existentes.

## WyreLatinBeatz — formato de títulos como Taimet ✅ COMPLETADA (2026-11-07)

- Pedido: títulos más parecidos a las capturas de Taimet. Modo optativo
  latin_taimet_v1: `(FREE) ARTISTA x ARTISTA TYPE BEAT - "NOMBRE"`, mayúsculas,
  sin sufijo de género/emoción ni año. Un artista si solo hay uno etiquetado;
  género como alternativa si no hay artistas. Sin inventar parejas.
- Módulos anteriores y snapshots conservados. Descripciones y tags idénticos
  para los 138 beats elegibles comprobados; calendario, fondos y demás canales
  intactos. Cinco pendientes desde 12/11 usarán el nuevo modo. BEAUTY GIRL ya
  programado para 10/11 y el piloto conservan sus títulos anteriores.
- Código publicado b37f760; config activa y plantilla del registro actualizadas
  por CAS y releídas. Sin cambios en el estado ni edición de videos de YouTube.
- 393 pruebas worker OK, local (dos omitidas) y remoto. Dry-run 42436934787:
  success; planned/eligible/uploaded/failed/orphan/unknown=0. No ejercitó un render
  nuevo; 138 snapshots reconstruidos y validados localmente.
- Integrado origin/master 69336d3 con los modos Guitar/Koena conservados. Detalle:
  docs/WYRELATINBEATZ.md. Sin cambios en main.py.

## Make You Beats — títulos de Koena 🔄 EN CURSO (2026-11-07)

- Corrección explícita del usuario: usar Guitar x Hurricane Wisdom x Nino Paid
  y Guitar x Nino Paid x FattMack, con el nombre real de cada instrumental.
- Modo optativo koena_v1 publicado y activado en la config remota por CAS;
  selección de beats, horarios, otros canales y modos históricos conservados.
- 611 snapshots generados/revalidados y 388 pruebas locales OK (dos omitidas).
- Pendiente: editar los tres títulos ya subidos y sus snapshots. El OAuth con
  permiso adicional de edición venció sin completarse; no se aplicaron
  esas ediciones en YouTube. Reabrir autorización y comprobar el ID antes de editar.
- Simulación adicional 42433527359 cancelada en cola, sin tocar la corrida
  ajena que la precedía. Detalle: docs/GUITAR_TRAP_ASSETS.md.

## Make You Beats — automatización diaria ✅ COMPLETADA (2026-11-07)

- Usuario pidió automatizar `UCwo47db3RCos_jTzzr1nsdg` y subir a diario. OAuth
  confirmó Make You Beats; slug `guitar-trap`, horario inicial 18:00 Argentina.
- Config/registro activos por CAS y releídos; secretos propios en kit-weekly,
  BEAT_CHANNELS ampliado a doce conservando los once anteriores y sus calendarios.
- Selección optativa guitar-trap:v1 y SEO guitar_v1: 611 elegibles sobre 1.151,
  snapshots validados; artista/instrumento por tags, datos musicales disponibles,
  créditos y enlace real por beat. Código en core, sin modificar main.py.
- Siete videos y 35 miniaturas en Dropbox: montaje 1080p/30 FPS, fragmentos
  3–6 s sin audio fuente; margen optativo de 15 s, miniaturas rotativas con bandas.
- 387 pruebas locales y remotas aprobadas con FFmpeg real. Muestra de 204 s
  validada y frames inspeccionados. Dry-run 42430925997: planned=14, eligible=3.
- Piloto 42431249016: uploaded=1, video 8g2abkDlkV8 privado (turno 8/11).
- Corrida 42431772121: uploaded=2, sin failed/unknown/orphan. Lovers YRndKj7tJNs
  para 9/11, Vida de Rock _icpxvFht34 para 10/11, ambos 18:00; once pendientes.
- Pendiente separado: YouTube rechazó las tres miniaturas personalizadas;
  solicitada comprobación de habilitación al usuario, causa aún no confirmada.
  La publicación diaria queda activa. Recibos verificados, sin reproducción ni
  lectura posterior del status por API. Detalle: docs/GUITAR_TRAP_ASSETS.md.

## Guitar trap — materiales en Dropbox ✅ COMPLETADA (2026-11-07)

- Usuario aportó dos carpetas locales y autorizó copiarlas a Dropbox.
- Copiados siete videos originales y 35 miniaturas, separados en `fondos` y
  `miniaturas`, bajo `contenido/canales/guitar-trap` (identificador provisional).
- Los 42 archivos se releyeron y verificaron por tamaño y content hash;
  542.378.546 bytes. Imágenes verificadas con Pillow; videos con ffprobe.
- Originales conservados; sin conversión, render ni publicaciones en YouTube.
- Pendientes: identidad del canal, selección por tags del catálogo, configuración
  editorial, calendario y prueba audiovisual. Ver `docs/GUITAR_TRAP_ASSETS.md`.

## WyreLatinBeatz — conexión, piloto y activación ✅ COMPLETADA (2026-11-07)

- OAuth confirmó WyreLatinBeatz, UCsG-_JcI6ItbS89eHyvjjsw; conexión propia en
  kit-weekly y BEAT_CHANNELS ampliado a once, conservando los diez anteriores.
  Token únicamente en memoria y GitHub Secrets. Config/registro activos, releídos.
- Cada dos días a las 15:00 Argentina. MP4 local decodificado completo mediante
  FFmpeg temporal; tres frames inspeccionados: imagen fija, bandas negras, sin texto.
- Dry-run 42400468689: success, planned=7, eligible=2, uploaded=0, sin errores.
- Piloto 42400704460: success, uploaded=1, sin errores; Na Naa TK25183840,
  video zCE5-L0v92U, recibo private_pilot. Consume el turno 8/11 y queda privado.
- Corrida normal 42418626392: success, uploaded=1, sin errores. BEAUTY GIRL
  TK18759646, video tLGLB16eCNQ, recibo scheduled para 10/11 15:00 Argentina.
  Cinco pendientes para 12, 14, 16, 18 y 20/11. Dos intentos normales, sin excepciones.
- 382 pruebas aprobadas en cada corrida remota, incluidas las reales de FFmpeg;
  siete pruebas locales Latin OK con la copia activa. Cron y demás canales intactos.
  Límite: sin reproducción de YouTube ni lectura posterior del status por API;
  solicitudes y recibos verificados. Detalle: docs/WYRELATINBEATZ.md.

## WyreLatinBeatz — preparación de automatización latina ✅ COMPLETADA (2026-11-07)

- Pedido: cada dos días a las 15:00 Argentina, videos propios de WyreLatinBeatz.
  Configuración y ficha del registro guardadas por CAS y releídas, pausadas;
  otros diez canales conservados. Ancla 8/11, sin reservar ni programar en YouTube.
- Modo optativo latin_v2: artistas/género/emoción por tags reales, descripción
  propia, BPM/key disponibles y hashtags alineados; enlace individual verificado
  por ID. latin_v1 y snapshots anteriores conservados. Sin cambios en main.py.
- Catálogo MatWyre: 1.151 beats; 138 elegibles y snapshots validados. Once capturas
  de competencia documentadas, sin atribuir vistas a metadatos ni copiar bloques SEO.
- Búsqueda local: MP4 de so pretty en Escritorio/wyrelatinbeatz/principal, 5,9 MB;
  copiado a fondos propios en Dropbox y cotejado por tamaño/content hash. Windows:
  2:38, 1920x1080, 25 FPS. Sin decodificación local por falta de FFmpeg/ffprobe.
- Integrado origin/master acc8e62 por fast-forward. Control worker: 381 pruebas OK
  (dos omitidas); siete pruebas Latin y nueve MatWyre posteriores OK. Simulación
  local contra Dropbox: planned=7, eligible=2, uploaded/failed/orphan/unknown=0.
- Código publicado en master: 38e0174. Siguiente fase: OAuth/identidad del canal,
  secretos, alta en BEAT_CHANNELS, piloto audiovisual y activación.
  Detalle y límites: docs/WYRELATINBEATZ.md. No se subieron videos a YouTube.

## matwyrebeats — Automatización por tags y familias ✅ COMPLETADA (2026-11-07)
- Usuario aprobó automatización y amplió a tags musicales compatibles sin forzar artistas.
- Modo matwyre_v1, selección versionada y mezcla 50/30/20; exclusión conservadora
  de nombres históricos. 404 beats elegibles del catálogo actual de 1.151.
- OAuth propio confirmado, 24 imágenes sincronizadas y config/registro activos,
  releídos. Lunes/miércoles/viernes, 18:00 Argentina como horario inicial.
- 404 snapshots validados y 375 pruebas worker OK, local y remoto (dos omisiones).
  Dry-run `42396922345` aprobado; corrida real `42397167599` exitosa: uploaded=1,
  failed/blocked/unknown/orphan/calendar_unavailable/thumbnail_failed=0.
- OLVIDARTE `O22BXIPrDSE`, programado para el 9/11 a las 18:00 según recibo;
  cinco pendientes hasta el 20/11. Imagen/hash inspeccionados; otros nueve canales
  conservados. Límites de verificación: `docs/MATWYREBEATS_AUTOMATIZACION.md`.

## matwyrebeats — Análisis de competencia y propuesta SEO ✅ COMPLETADA (2026-11-07)
- Historial propio contrastado con 14 capturas de Santu, Grow Beatz, Yhiem y Nikill;
  cobertura del export y límites de comparación registrados.
- Propuesta de tres líneas por beat: núcleo melodic/emo, Milo J acústico/emocional
  y prueba acotada de trap. Títulos, descripciones y tags condicionados al audio.
- Filtro propuesto para el catálogo propio de BeatStars; pilotos y métricas
  definidos sin implementar ni activar. Detalle: `docs/MATWYREBEATS_PROPUESTA_SEO.md`.
- Propuesta aprobada por el usuario; implementación en la fase indicada arriba.
  Durante esta investigación no se modificaron metadatos ni se programaron videos.

## afrowyre — conexión, piloto privado y activación ✅ COMPLETADA (2026-11-07)

- OAuth e identidad verificados: AfroWyre, `@afrowyre`, `UCakkqBMHo6tRnihgqpJg_Sg`.
  Secretos propios en `kit-weekly`; BEAT_CHANNELS ampliado conservando los ocho previos.
- 28 fondos sincronizados y verificados por tamaño/content hash; config y registro
  propios guardados por CAS, releídos y activos. Cada tres días, 14:00 Argentina.
- Integrados los cambios actuales de master; código publicado. 366 pruebas worker
  OK (dos omitidas), local y en Actions; seis pruebas Afro con config activa OK.
- Dry-run `42393131030`: success, planned=5, eligible=1, uploaded=0, sin errores.
- Piloto `42393378694`: success, uploaded=1, failed/orphan/unknown/blocked=0.
  MUJERES `TK19637168`, video `IRXRIqpRRC4`; solicitud privada sin publishAt,
  recibo Dropbox `private_pilot`. Un intento del cupo normal; sin excepciones.
- Enlace individual `https://bsta.rs/iDfeG7` resuelve al beat correcto (HTTP 200).
  Frame reproducido desde la imagen del snapshot e inspeccionado. Sin acceso a Edge:
  revisión audiovisual en Studio pendiente del usuario; límites en `docs/AFROWYRE.md`.
- El piloto consume el turno 8/11 y permanece privado. Cuatro pendientes desde
  11/11, 14/11, 17/11 y 20/11, a las 14:00, sujetos a subida exitosa y cupo.
  Cron/escalonado/búfer existentes y demás canales conservados.


## afrowyre — preparación de selección Afro y títulos por beat ✅ COMPLETADA (2026-11-07)

- Canal aportado: `@afrowyre`. Cada tres días, 14:00 Argentina; borrador local
  pausado en `docs/afrowyre.channel.json`, fecha base provisional 8/11.
- Filtro explícito `afro*`: variantes de la familia Afro y etiquetas compuestas,
  sin cambiar los filtros exactos de los demás canales. Catálogo público de
  MatWyre: 1.151 beats, 25 elegibles; sus snapshots generados y revalidados.
- Nuevo modo `afro_v1`: estilo/artistas solo por tags, nombre real y descripción
  del usuario; BPM/tono solo si existen. Enlace individual corto obligatorio:
  si falta, no llama al uploader ni consume intentos. Otros modos conservados.
- 28 imágenes locales verificadas y copiadas a carpeta propia, con coincidencias
  de las capturas; sin alterar originales ni usar imágenes de competidores.
- Control worker: 352 pruebas OK (dos omitidas); detalles y análisis de las
  referencias en `docs/AFROWYRE.md`. Sin cambios en `main.py`.
- Próxima fase pendiente: registro/config remotos, sincronización de fondos,
  OAuth/ID, publicación del código, dry-run, piloto privado y activación.
  Sin push, subidas ni cambios de configuración remota durante esta preparación.
## Lovesickk — Variantes de títulos por tags y seguimiento básico ✅ COMPLETADA (2026-11-06)
- Nuevo modo `rnb_test_v1`: hasta cuatro familias compatibles con los tags reales;
  asignación estable por beat y registro de familia/versión/tags en el snapshot.
- Descripciones con contexto propio del beat; BPM/tono solo cuando están disponibles.
- Registro automático de vistas, likes y comentarios a partir de los días 7/28;
  datos ausentes y muestras tardías explícitos. Sin selección automática de ganador.
- Código publicado y configuración/registro de Lovesickk actualizados por CAS y
  releídos. Horarios, otros canales, estado y títulos ya programados conservados.
- 90 snapshots del catálogo real validados; 359 pruebas locales y remotas OK
  (dos omisiones opcionales). Dry-run remoto `42265734697` exitoso: eligible=0,
  failed=0, uploaded=0; no ejercitó un nuevo render ni una subida en esta corrida.
- Cuatro pendientes sin snapshot usarán el modo nuevo, desde la publicación
  prevista del 12/11 a las 18:00 Argentina, sujeta al procesamiento normal.
- Pendiente separado: integrar impresiones, CTR, tiempo de reproducción y búsqueda
  mediante Analytics. Detalle: `docs/LOVESICKK_PRUEBAS_TITULOS.md`.

## Lovesickk — Referencias para pruebas de títulos ✅ COMPLETADA (2026-11-06)
- Cinco capturas del usuario registradas: títulos, estructura de descripciones,
  vistas/fechas observadas y límites de comparación.
- Cuatro familias propuestas: género simple, género con detalle, cruce de géneros
  y artistas; selección futura condicionada por tags reales y licencia propia.
- Contrastados los tags públicos de Her eyes, Couwart, Intriga y Nevermind.
- Solo documentación; rotación, registro de variantes y métricas pendientes de
  implementación. Sin cambios en configuración activa ni videos de YouTube.
- Referencia: `docs/LOVESICKK_SEO_REFERENCIAS.md`.

## Mat produced this one — título fijo Fattmack x Topoppgen ✅ COMPLETADA (2026-11-06)
- Pedido explícito: `(FREE) Fattmack x Topoppgen Type Beat - "{name}"`; solo cambia
  el nombre del beat. Modo melodic_fixed_v1 conserva descripción y tags por beat.
- Cuatro videos existentes corregidos en YouTube y releídos, con fechas y demás
  metadatos conservados. Autorización de edición en memoria, sin guardar el token ampliado.
- Config, registro y snapshots actualizados por CAS; historial previo conservado.
  Selección de audio y publicación diaria 18:00 Argentina conservadas.
- Los 566 beats elegibles validan el formato; 352 pruebas worker OK (dos omitidas).
- Detalle: `docs/MAT_PRODUCED_THIS_ONE.md`.

## Mat produced this one — automatización diaria ✅ COMPLETADA (2026-11-06)
- OAuth verificado: `UC7q99p1bly7hLMsK53wfV0Q`; token en GitHub Secrets por slug.
- 1.147 beats de matwyre, 566 elegibles por artistas solicitados y Melodic.
- 35 fondos locales verificados y copiados a carpeta propia de Dropbox.
- Config/registro activos por CAS y releídos; un video diario 18:00 Argentina.
- Nuevo modo melodic_v1 por etiquetas reales. 351 pruebas worker OK (dos omitidas).
- Dry-run remoto `42237868882`: planned=14, eligible=4, sin errores ni escrituras.
  Nueva opción include_paused permite probar un canal pausado solo en dry-run.
- Corrida real `42238364215` exitosa: uploaded=4, failed/blocked/orphan/unknown=0.
  Videos programados 6–9/11 a las 18:00; hoy `JxlB37KZzsA` (NOCHE FRÍA).
  Diez pendientes restantes en el búfer; cron diario mantiene las próximas subidas.
- Cuatro recibos scheduled e imágenes distintas verificados en Dropbox. Otros canales
  conservan su configuración; BEAT_CHANNELS ampliado con el slug propio.
- Detalle: `docs/MAT_PRODUCED_THIS_ONE.md`.

## mattwyyre — Imágenes y franjas uniformes ✅ COMPLETADA (2026-11-04)

- Causa: `image_fit=contain` conservaba cada foto completa, variando el ancho visible y las barras.
- Nuevo `visual.image_fit=fixed_bars`: imagen central 1232 × 1080 y franjas negras de
  344 px por lado en 1920 × 1080, siguiendo la captura del usuario; recorte centrado sin deformar.
- Miniatura automática con el mismo encuadre; originales y videos ya subidos intactos.
  Cambio de configuración limitado a mattwyyre; `cover` y `contain` siguen disponibles.
- Verificación: 27 pruebas de imagen y render aprobadas; geometría idéntica para cuatro
  proporciones y tres previews con fondos reales del canal, inspección visual aprobada.
- Código en `core/`, sin cambios en `main.py`. Detalle: `docs/TYPE_BEATS_CHANNELS.md`.

## Kiezah — forma habitual de títulos y etiquetas por beat ✅ COMPLETADA (2026-11-03)
- Pedido: misma forma de las capturas, con géneros y tags variables según BeatStars.
- Modo `club_v2`: `[FREE] {style} Type Beat - "{name}" | {detail}`, nombre en mayúsculas;
  géneros y combinaciones solo por tags reales. Ya no alterna estructuras distintas.
- Tags YouTube generados de cada género/tag relacionado del beat; marca/genéricos
  conservados. Sin Makar ni `club instrumental` asignado fijo a todos los beats.
- `club_v1` intacto para el snapshot del piloto privado. Config/registro activos
  actualizados por CAS y releídos; los seis pendientes todavía sin snapshot usarán v2.
- Estado y su revisión conservados: piloto, reservas, horarios y otros canales intactos.
  Sin edición del video privado ni subidas nuevas durante esta fase.
- 70 snapshots del catálogo real validados; 44 pruebas específicas y control del
  worker de 343 pruebas OK (dos omitidas). Detalle y ejemplos: `docs/KIEZAH.md`.


## Kiezah — piloto privado con excepción única de cupo ✅ COMPLETADA (2026-11-03)
- Usuario autorizó una subida extra solo para esta prueba, ante diez reservas internas.
- Permiso separado de un uso para Kiezah, día y corrida; sin alterar el tope diario,
  las reservas anteriores ni los bloqueos reales de YouTube. Pruebas de concurrencia,
  respuestas perdidas y límites aprobadas. Worker: 340 pruebas OK (dos omitidas).
- Run `41762124991` exitoso: uploaded=1, failed/orphan/unknown/blocked=0.
  Freedom `TK18104778`, título `[FREE] Deep House Type Beat - "Freedom"`, imagen propia 01.
- Video privado `MhnAtBKyNM0`, sin publishAt; recibo de Dropbox confirmado y permiso
  consumido. Límite y reservas normales conservados en 10. Sin subidas adicionales.
- El piloto consume el slot 5/11; no se publicará automáticamente. Seis pendientes
  restantes desde 7/11 a las 15:00 Argentina, cada dos días. Detalle: `docs/KIEZAH.md`.


## Kiezah — automatización House / Club y cadencia cada dos días ✅ COMPLETADA (2026-11-03)
- OAuth e identidad pública verificados: Kiezah, `@Kiezahhouse`,
  `UCcgj7ZzsuADHGg4qcyYe2Kw`. Secretos propios por slug en `kit-weekly`.
- Catálogo matwyre: 1.147 beats, 70 elegibles por House/Afro House/Deep House/
  Melodic House/Club Banger/EDM y variantes reales. Historial por canal existente:
  puede compartir beats con RaveWaveBeatz, sin apuntar a Makar en títulos ni tags SEO.
- 27 imágenes verificadas y copiadas desde house beats by matwyre a carpeta propia;
  originales intactos. Imagen completa, bandas negras, sin texto, miniatura automática.
- Nuevo modo `club_v1`: género real, nombre del beat y tres estructuras estables.
  Descripción del usuario adaptada a enlaces individuales y tienda BeatStars;
  enlaces de wyrebeats.vercel.app sustituidos al comprobar HTTP 404.
- `interval_schedule`: cada dos días desde 5/11 a las 15:00 Argentina (hora asumida).
  Ancla persistente entre corridas, sin días semanales; editor propio en Mis canales.
  Conserva buffer de 14 días, subidas escalonadas y cupo compartido. Otros canales sin cambios.
- Código publicado; registro y config activos por CAS, releídos. `BEAT_CHANNELS`
  incluye kiezah conservando los seis anteriores. Corridas antiguas finalizadas antes del cambio.
- Dry-run remoto `41760970327` intento 2 aprobado: planned=7, eligible=1, failed=0,
  uploaded=0. Intento inicial falló por respuesta transitoria de BeatStars; reintento en vivo OK.
- 70 snapshots validados, 397 pruebas Beats (2 omitidas), control worker de 335
  (2 omitidas), y comprobaciones del editor/guardado en nube aprobadas.
- Sin subidas ni reservas reales durante esta fase. Cron normal 4/11 19:00 Argentina;
  primera publicación prevista 5/11 15:00, sujeta a subida exitosa y cupo. Detalle: `docs/KIEZAH.md`.


## poppyvibes — configuración, conexión y activación ✅ COMPLETADA (2026-11-03)
- Identidad verificada por ID de la captura y OAuth: poppyvibes,
  `UCrYqzwzKeGieAUTcRSX_A-Q`, handle actual `@poppyvibes-u7t` (antes `@prodmatwyre`).
  Secretos propios cargados en `kit-weekly`, token solo en memoria y GitHub Secrets.
- Catálogo matwyre: 1.147 beats, 21 elegibles por indie/pop/bedroom y tags relacionados,
  ampliados por indicación del usuario. Nuevo modo `indie_v1`: títulos por tags reales,
  tres estructuras estables, sin artistas inventados. Descripción del usuario;
  enlaces web 404 sustituidos por enlace individual y tienda real de BeatStars.
- 31 imágenes verificadas y copiadas desde Trap Indie Type Beats a la carpeta del
  canal. Imagen fija completa sin texto; originales intactos. Lunes/jueves/sábado
  18:00 Argentina; buffer, escalonado y cupo compartido existentes conservados.
- Worker y registro activos por CAS; `BEAT_CHANNELS` ampliado sin tocar otros canales.
  Código publicado. Dry-run remoto `41757514367`: planned=6, eligible=1, sin errores.
- Corrida real `41757764440` (piloto privado por defecto del dispatch): verde,
  planned=6, uploaded=0, budget=1 por cupo compartido agotado. Llegó a render/enlace;
  no se comprobó una subida real. Seis reservas en Dropbox: 5, 7, 9, 12, 14 y 16/11.
- Primera publicación prevista 5/11 a las 18:00, sujeta a subida tras renovar cupo.
  Próximo cron normal 4/11 19:00. No se subió ni programó en YouTube durante esta fase.
- Validación: 21 snapshots, simulación con calendario de YouTube, 51 pruebas SEO,
  326 del control worker (2 omitidas) y 388 de regresión Beats (2 omitidas), aprobadas.
  Evidencia y límites: `docs/POPPYVIBES.md`.

## kiezsa loops — aviso de autoaltas en catálogo cerrado ✅ COMPLETADA (2026-11-03)
- El dry-run exitoso avisaba de seis carpetas fuera del catálogo: tres kits excluidos,
  un bundle y dos versiones gratuitas. Los cuatro kits aprobados tenían sus links.
- `kit_preview.autoadd_enabled: false` permite respetar el catálogo cerrado sin pedir
  un enlace general. Por defecto, los otros canales conservan las autoaltas.
- Config propia actualizada en Dropbox por CAS y releída; catálogo de cuatro kits,
  enlaces individuales y horarios conservados. Sin subidas ni programaciones reales.
- 39 pruebas de autoaltas/conteo/calendario y smoke multicanal aprobados. Incluyen
  catálogo vacío o ausente: nunca se habilitan todas las carpetas como alternativa.

## kiezsa loops — activación semanal ✅ COMPLETADA (2026-11-03)
- Autorizado por el usuario: código publicado en `master` y `kiezsa-loops=6` agregado
  a `KIT_CHANNELS`, conservando los tres canales anteriores y sus días.
- Corrida remota `41755326855` con `dry_run=true` completada en verde:
  `preview 1/1: ok`. No renderiza ni sube; no acredita una subida real.
- Registro de Dropbox cambiado por CAS a `activo: true` y releído; otros canales
  intactos. Cuatro kits y enlaces individuales, lunes 18:00 Argentina, sin cambios.
- Primera corrida automática prevista: domingo 8/11 a las 20:00 Argentina, para
  publicar el lunes 9/11 a las 18:00, sujeto a calendario, cuota y corrida real.
- Validación local: 36 pruebas de conteo de loops, catálogo y calendario aprobadas.
  Sin subidas ni programaciones reales durante esta activación.

## kiezsa loops — conexión de YouTube ✅ COMPLETADA (2026-11-03)
- OAuth autorizado por el usuario en su navegador. Identidad verificada por API:
  kiezsa loops, `@kiezsa-loops`, `UCabIT1klRK7dWEobaW4lHhQ`.
- Token únicamente en memoria durante la autorización y guardado directamente en
  GitHub Secrets del Environment `kit-weekly-kiezsa-loops`, restringido a `master`.
  Cargados `KIT_YT_CHANNEL` y `KIT_YT_TOKEN_JSON`; nombres releídos sin revelar valores.
- Canal conservado en pausa; sin cambios en `KIT_CHANNELS`, sin subidas. Pendiente
  publicar el código del worker y activar la automatización.

## kiezsa loops — catálogo y enlaces definitivos ✅ COMPLETADA (2026-11-03)
- Cargados los enlaces exactos de Rekonise aportados por el usuario para 999,
  Take Me Back, MIDNIGHT y Lucid Dreams, en Dropbox y la copia versionada.
- Cold Summer, SAUCO y Yourself quitados del catálogo de este canal por pedido
  explícito. Sin cambios en las carpetas de audio ni en los demás canales.
- Catálogo validado, actualización por CAS y lectura posterior. Inventario real:
  cuatro kits elegibles, sin autoaltas; enlaces individuales sin tracking.
- Conservados lunes 18:00 Argentina y canal pausado. Pendientes de activación:
  OAuth/identidad YouTube y publicación del código del worker. Sin subidas.

## kiezsa loops — preparación de canal de guitarras ✅ COMPLETADA (2026-11-03)
- Base real de WyreSounds, siete productos de guitarras verificados en Dropbox:
  Cold Summer, Lucid Dreams, MIDNIGHT, SAUCO, Take Me Back, Yourself y 999.
  Excluidos House/Reggaeton, copia, bundles y demos repetidas.
- Config y catálogo propios guardados por CAS y releídos; canal registrado en pausa,
  conservando los demás. Un video semanal, lunes 18:00 Argentina, primer horario de la base.
- Descripción y etiquetas aportadas; título Guitar Sample Pack con `{loop_count}` del
  preview real. Sin SEO de artistas, nombres generados ni tracking en Rekonise.
- Config y catálogo validados; selección real sin links devuelve cola vacía. Prueba de
  integración del conteo y smokes SEO/multicanal aprobados. Smoke semanal general con
  expectativa vieja de mensajes Telegram; detalle en `docs/KIEZSA_LOOPS.md`.
- Activación pendiente: enlaces de Rekonise por kit, OAuth/identidad YouTube y publicación
  del código del worker. Sin cambios en `KIT_CHANNELS`, sin subidas ni programaciones.

## RaveWaveBeatz — configuración y activación ✅ COMPLETADA (2026-11-03)
- Identidad: el handle público y el OAuth del usuario coinciden en RaveWaveBeatz
  `UC9_V3H6Mv2BXbgVIT9O7yDw`. Secretos por slug cargados en `kit-weekly`; `BEAT_CHANNELS`
  suma `ravewavebeatz` conservando los cuatro canales anteriores.
- Fondos: el original 4K HEVC (154,6 s, 295,8 MiB) queda intacto. Seis fragmentos 1080p sin
  audio (6,1–10,8 s, 23 MB), sin letras superpuestas, en `contenido/canales/ravewavebeatz/fondos`.
  Miniaturas: 10 sin texto (9 originales + 1 con el subtítulo recortado), en `miniaturas`.
- Catálogo compartido de matwyre (los videos del canal ya enlazan ahí; no hay tienda propia):
  filtro del borrador + melodic house / melodic deep house / club house → 68 elegibles.
- `core/beat_house_seo.py` (`title_mode=house_v1`): Afro House / Deep House / House por las
  etiquetas reales de cada beat. `beat_seo` despacha los modos por una tabla, sin cambiar latin_v1.
  Descripción sin los enlaces caídos de wyrebeats.vercel.app; `{url}` corto e individual verificado.
- Cronograma pedido por el usuario: martes, jueves, viernes y domingo a las 15:00 Argentina.
- Corrección necesaria para todos los canales: cinco tests del worker seguían esperando el tope
  de 6 intentos tras `5eec311` y frenaban el control previo de cada corrida. Actualizados a 10.
  Control del worker: 323 pruebas OK (2 omitidas), local y en Actions.
- Registro y config remota publicados por CAS (primero pausado, luego activo), releídos.
  Dry-run en Actions `41715221839`: planned=8, eligible=2, failed/blocked/orphan/unknown=0.
  Simulación local: 5, 6, 8, 10, 12, 13, 15 y 17/11 a las 15:00 (Ready, I'm free, Freedom…).
- No se subió ni programó ningún video en esta sesión: el cupo de hoy está reservado por la
  transición del contador. La primera subida real queda para el cron del 2026-11-04 (19:00).
  Detalle y pendientes: `docs/RAVEWAVEBEATZ.md` § Estado operativo.

## RaveWaveBeatz — investigación y ficha inicial ✅ COMPLETADA (2026-11-03)
- Revisadas diez capturas del usuario: canal propio, Olbeats y Avram. Propuesta en
  `docs/RAVEWAVEBEATZ.md`, sin gastos de vidIQ ni métricas privadas inventadas.
- Preparado el borrador (hoy `docs/ravewavebeatz.channel.json`): canal pausado, martes/viernes 15:00
  Argentina, selección Makar/House/Deep House/Afro House, título base House, descripción
  basada en la licencia visible y enlace individual por beat. Miniaturas sin texto añadido.
- Localizados 14 JPG y un video en la carpeta antigua de Dropbox RAVEBEATZ. Inspeccionados
  tres JPG. El video pesa 310.149.077 bytes y supera el límite de 256 MiB del worker.
- Activación PENDIENTE: comprobar identidad OAuth de @RaveWaveBeatz, preparar video más chico,
  copiar material a las carpetas propuestas, verificar catálogo, integrar registro/config y
  probar render/calendario. El borrador no está cargado en producción y no programa videos.

## Subidas escalonadas de Type Beats ✅ COMPLETADA (2026-11-02)
- Pedido del usuario: mismo cronograma (días y horas), pero que el worker no suba todos los beats el
  mismo día. Antes la corrida diaria subía de golpe el búfer de 14 días (hasta 6 por corrida).
- `core/upload_spread.py`: cada trabajo se sube recién a 2–4 días de su horario (estable por id del
  trabajo), así cada corrida diaria sube 1 o 2. `beat_daily` saltea los que todavía no tocan; siguen
  planificados. Mínimo 2 días: si falla una corrida queda otra antes de que venza el horario.
- Config por canal `upload_spread`: `{"min_days": 1..14, "max_days": ..14}` o `false` (todo el búfer).
- `core/human_schedule.py` (variación de minutos/día) queda disponible pero APAGADA por defecto: el usuario
  prefiere horarios fijos. Se activa por canal con `human_schedule`.
- Loop kits sin cambios: el worker semanal ya corre en el día propio de cada canal (KIT_CHANNELS).
- Tests viejos suben todo el búfer (conftest y smoke_beat_hardening); nuevos: test_upload_spread y
  test_human_schedule. Suite 709 ok; las 4 fallas previas son del entorno (llavero/CLI).

## Loop kits — Kit nuevo ESTAMOS BIEN en WyreSounds y WyreAfro ✅ COMPLETADA (2026-11-21)
- Carpeta ya en la tienda: `Individual Kits/ESTAMOS BIEN - Emotional Melodic Reggaeton (Loop Kit)` con `LOOPS/`
  (8 loops WAV+MP3). Link de venta https://wyresounds.com/b/OCQqb (9,99 US$).
- Sumado activo, género `reggaeton house`, al `kits.json` de WyreSounds (canal por defecto, nombre completo)
  y de WyreAfro (nombre corto `ESTAMOS BIEN`, como el resto de su catálogo). Guardado con CAS y releído.
- Entra en las próximas corridas semanales de cada canal; no se renderizó ni subió nada.

## Configuración y activación de WyreAfro ✅ COMPLETADA
- Canal @wyreafro, configuración y catálogo propios en datos/loop_kits/wyreafro, registro e índice.
  Solo kits de reguetón/house por nombre y catálogo: excluidas guitarras mal etiquetadas. Tres activos
  (SOLA, VERTIGO, CYPRUS); MEMORIES, SAHARA NIGHTS y el bundle conservan su estado inactivo.
- Horario final recomendado: martes 12:17 y viernes 16:43 Argentina, dos publicaciones semanales.
  Se reemplazó el horario heredado; no se cambiaron otros canales. No se atribuye efecto antispam al horario.
- Carpeta de imágenes propia: contenido/loop_kits/referencias/wyreafro. Copiados 28 fondos desde
  reggaeton_house/fondos, sin modificar los originales. cover_mode=dropbox, sin IA ni texto superpuesto;
  render existente encaja imagen completa en 16:9 con bandas negras. Generación de nombres desactivada.
- Descripción proporcionada por el usuario guardada con {link} por kit y track_links=false. Veintitrés tags
  relevantes (448 caracteres según el cálculo de YouTube, incluidas comillas por espacios). Título: [FREE] "{name}" - REGGAETON HOUSE LOOP KIT
  (Melodic, Reggaeton, House). Nombres cortos reales del catálogo, sin nombres inventados ni IA.
- Los kits desconocidos sin enlace específico no se autoactivan con un enlace genérico: quedan pendientes
  de completar en el catálogo. Se conserva el filtro de palabras reggaeton/reggaetón/regueton/house.
- Verificación real: descarga y lectura de imagen de Dropbox sin IA; simulación semanal exit 0 con
  dos kits distintos para dos slots. Títulos <=100, descripción <=5000, enlaces específicos y tags validados.
  Leídos de vuelta config y catálogo guardados. No se renderizaron ni subieron videos.
- OAuth autorizado por el usuario: ID comprobado contra forHandle=wyreafro, título WyreAfro,
  UCvgYRm5VPy0-dOco30y5-GQ. YouTube guardado en kit-weekly-wyreafro, restringido a master.
- Telegram y Dropbox compartidos comprobados como ok. No hacen falta claves de IA para este canal.
- Activado con autorización explícita del usuario: KIT_CHANNELS=default=6,wyreafro=6,wyreguitars=3
  y activo=true en el registro, verificados por lectura. Preparación semanal domingo 20:00 Argentina;
  publicación martes 12:17 y viernes 16:43. Dry-run real 41381488657 exitoso con preview 1/2 y 2/2 ok.
- Primera tanda manual autorizada explícitamente. Run 41381815208 rechazado antes de subir por invalidTags:
  YouTube cuenta también las comillas implícitas en tags con espacios. Eliminadas tres etiquetas genéricas
  y verificada configuración con 448 caracteres. Reintento 41382205295 ✅ COMPLETADO exitosamente:
  yJ4yPmnkgBk programado 2026-11-03 12:17 Argentina, nsmqNaBEkl0 programado 2026-11-06 16:43 Argentina.
  Ambos recibos confirmados como scheduled en el estado de Dropbox, sin duplicados. Automatización activa.
- Consulta sobre kits nuevos: detección existente por carpeta/palabras y contenido en loops, en cada
  corrida (no escucha inmediata ni clasificación del audio). Sin enlace específico se avisa por Telegram
  y no se agrega/publica automáticamente. Verificado código y 19 pruebas de test_kit_autoadd aprobadas.

## Corrección incremental — Motivo visible en la prueba de Telegram ✅ COMPLETADA (2026-11-01)
- La pantalla de Conexiones ocultaba KitNotifyError bajo «La prueba falló», incluso con una respuesta
  específica de Telegram. Ahora muestra mensajes propios para token rechazado, chat no encontrado,
  bot bloqueado/sin permisos, límite temporal, errores de red y certificados; nunca el texto remoto ni tokens.
- Cambio aislado en core/telegram_errors.py, kit_notify.py y cloud_worker.py. Sin cambios de secretos
  ni del calendario. El test del asistente ya simula el envío y comprueba el secreto global en el repo.
- Validación: 20 tests offline aprobados (incluida UI y ocultamiento de errores externos), diff limpio;
  conexión HTTPS local a Telegram confirmada con credencial ficticia. La causa del fallo con los datos
  nuevos del usuario sigue pendiente de reintentar la prueba en la app reiniciada.

## Ajuste WyreGuitars y Telegram compartido — EN CURSO (2026-11-01)
- Solicitado: WyreGuitars solo martes/jueves 10:00 Argentina, incluyendo videos futuros ya programados.
- Preparado: mantenimiento explícito con lectura previa, lock por canal, actualización de configuración,
  fechas de YouTube y recibos en Dropbox, con verificación posterior por video.
- Telegram se guarda una vez a nivel repositorio; los canales nuevos lo heredan. La conexión se prueba
  antes de guardarla. Avisos de inicio y resultado; un fallo de aviso no se cuenta como fallo de subida.
- Validación: 17 pruebas de configuración/horarios y regresión que comprueba que el fallo de aviso
  no repite seis subidas aprobadas; compilación y diff sin errores.
- Publicado con autorización explícita: commit 300e058. Configuración real de WyreGuitars guardada
  con martes/jueves 10:00 Argentina. Encontrados tres videos futuros (2, 4 y 6 de noviembre a las 18:00).
- La API rechazó el primer intento de reprogramar videos (HttpError); no se confirmó cambio en YouTube.
  El token actual solo solicita youtube.upload + youtube.readonly; videos.update exige un scope de edición.
- Prueba real de Telegram: getMe devuelve 401. Se indicó regenerar el token mediante BotFather.
- La revisión automática rechazó eliminar copias antiguas de secretos; se conservaron todas. Preparada
  alternativa con AUTOMATION_TELEGRAM_TOKEN/CHAT_ID en el repo y prioridad en ambos workflows,
  sin eliminar credenciales. Publicada con aprobación explícita en bfe3bdc/0674fa5; diecinueve pruebas pasan.
- Prueba real adicional autorizada de las copias por canal (run 41377856678): tanto kit-weekly como
  kit-weekly-wyreguitars reciben 401 en getMe. La copia general del repo también recibió 401.
  No se exportaron, copiaron ni borraron secretos; no existe una copia válida confirmada para reutilizar.
  Revisados github-pages (sin secretos Telegram), entorno local y configuración archivada (sin Telegram).
- Telegram compartido ✅ COMPLETADO: el usuario guardó credenciales vigentes en
  AUTOMATION_TELEGRAM_TOKEN/CHAT_ID; run 41379216848 aprobado con getMe, getChat y sendMessage
  reales aceptados. Ambos workflows priorizan esas claves para todos los canales actuales y futuros.
  Los avisos de inicio/resultado quedaron habilitados sin configurar Telegram de nuevo por canal.
- Pendiente del ajuste de calendario: reprogramar los tres videos existentes con permiso de edición
  de YouTube. El horario configurado de nuevas publicaciones ya fue actualizado.

## Context
La app (PyQt, `main.py` 2055 líneas) genera videos con FFmpeg pero la publicación y la promoción son manuales.
Objetivo: reducir tiempo de creación → subida. Dolor principal: subir a YouTube y armar la descripción
(link BeatStars, BPM, key). Además: navegar Dropbox, guardar beats con metadata, y saber hace cuánto se subió cada uno.
Restricciones del usuario: varias cuentas de Google distintas; pocos tokens (plan barato de Claude) → fases chicas,
una sesión por fase, prompts cortos y específicos.

Código existente a reutilizar (`main.py`): `VideoGeneratorWorker` (L147, genera el video; recibe `beats_info`),
`ChannelManager` (L410, canales/grupos en `config/app_config.json`), `MainWindow._load_beats_from_files` (L1178),
`_assign_channel_to_beats` (L1433), `_process_finished` (L1905, punto donde enganchar la subida), `EditBeatDialog`
(`edit_beat_dialog.py`, ideal para editar BPM/key/link).

## Reglas de ahorro de tokens (aplican a todas las fases)
- Una fase = una sesión nueva. No arrastrar contexto viejo (`/clear` entre fases).
- No pedir "analiza todo el proyecto": en cada prompt nombrar los archivos y líneas exactos.
- Módulos nuevos chicos en `core/` (no seguir engordando `main.py`); así Claude lee archivos pequeños.
- Pedir primero un plan de 5 líneas y recién después el código; pedir diffs, no reescrituras completas.
- Modelo: **Sonnet** para casi todo; **Haiku** para tareas mecánicas (Fase 0, plantillas, tests simples);
  **Opus** solo si Sonnet falla 2 veces en algo difícil (OAuth/auditoría YouTube).
- Hacer commit al terminar cada fase para poder volver atrás.

## Fase 0 — Preparación de automatización Type Beats ✅ COMPLETADA (revisión aplicada)
Esta fase prepara el roadmap aprobado de Type Beats sin cambiar el comportamiento productivo.
- Alcance: documentación del roadmap, inventario de smokes aplicables, línea base y revisión de exposición documental.
- Organización futura: lógica nueva en módulos pequeños `core/beat_*`; el panel de automatización será separado de la UI existente;
  los entry points y verificaciones irán en scripts propios bajo `scripts/`.
- Límites: no tocar Loopkits ni marca personal; no ampliar `main.py`; no alterar el flujo actual de generación, configuración,
  publicación o render. Las fases 1+ ya descritas siguen siendo el roadmap aprobado y no se reescriben en esta preparación.
- Revisión aplicada: alcance, smokes y exposición documental revisados; sin hallazgos que amplíen el alcance ni expongan secretos o rutas personales.
- Línea base (2026-10-12, `.venv\\Scripts\\python.exe`): `smoke_publish_at.py` no corre porque falta `tzdata`
  para `America/Argentina/Buenos_Aires`; `smoke_transcribe_extract.py` no corre porque no se encuentra `ffmpeg`/`ffprobe`
  en `bin/` ni en `PATH`. No se habilitó la variante de Whisper que descarga un modelo.
- Revisión documental: no se encontraron valores de credenciales; las guías nombran variables secretas y archivos locales
  sin publicar sus contenidos. No hay rutas personales concretas en la documentación vigente; el `app_config.json` local
  contiene rutas del equipo y permanece fuera del cambio para no alterar configuración ni comportamiento.

## Fase 1 — Catálogo público de BeatStars para Type Beats ✅ COMPLETADA (2026-10-12)
- Alcance de esta fase: extractor público en `core/beat_http.py`, `beat_queries.py`, `beat_source.py`,
  `beat_catalog.py` y `beat_sync.py`, independiente de la UI y de la biblioteca histórica.
- Lee el perfil configurado en `beat_automation.beatstars_profile_url`, sin login ni cambios en BeatStars:
  queries públicas de solo lectura, sin descargar audios. Captura título, URL, tags, duración y referencias
  estables para resolver el preview en otra fase; no guarda URLs de audio temporales ni datos privados del perfil.
- Catálogo SQLite separado y versionado por perfil/ID estable: actualización incremental, altas, reactivaciones,
  tracks inactivos y revisiones de las últimas 20 versiones. Solo aplica escaneos completos en una transacción.
- Seguridad: destino HTTPS fijo, allowlist, sin redirects/cookies/auth/proxies del entorno, límites de recursos,
  timeouts y errores con códigos fijos. Revisión de seguridad sin vulnerabilidades confirmadas en este alcance.
- Bugbot: corregidos los dos hallazgos sobre duraciones enteras enormes y límite de tracks realmente acumulados.
  Validación: 22 tests sin red con fixtures/fakes aprobados; prueba real del perfil configurado con 1138 tracks,
  seguida de otra sincronización con 1138 sin cambios y la misma versión del catálogo.
- Uso y límites: `docs/BEATSTARS_CATALOG.md`. Configuración y catálogo locales excluidos de Git.
  Limitaciones: endpoint público sin contrato garantizado; plazo global comprobado entre operaciones de socket.
  Resolución/descarga de previews, UI y automatización de videos quedan para fases posteriores.
- Sin cambios en `main.py`, `kit_*`, Loopkits ni marca personal. Las fases históricas siguientes se conservan.

## Fase 2 — Estado y planificación Type Beats ✅ COMPLETADA (2026-10-12, revisión aplicada)
- Implementación aislada en `core/beat_schema.py`, `beat_cloud.py`, `beat_state.py`,
  `beat_schedule.py` y `beat_fakes.py`; configuración y estado versionados en `/type-beats/`
  con credenciales `BEAT_DROPBOX_*`, sin reutilizar estado ni configuración de Loopkits.
- Escrituras por rev, reintentos limitados, lock con vencimiento y token de dueño,
  migración idempotente de esquema 0 a 1 y validación de documentos.
- Slots Buenos Aires, buffer de 14 días, rondas por prioridad y ciclos por canal;
  identidad track ID + canal + ciclo + slot. Presupuesto global atómico de seis
  intentos diarios, cargados antes de cada futura llamada y sin devolución ante fallos.
- Dry-run determinista: `scripts/plan_type_beats.py`, con dobles Dropbox y pruebas
  de concurrencia sin red. Uso, decisiones y límites: `docs/TYPE_BEATS_PLANNING.md`.
- Sin render, uploads ni integración con UI/workers. La Fase 2 histórica siguiente se conserva.
- Revisión local aplicada (2026-10-12): corregidos documentos v1 incompletos/JSON ambiguo,
  vencimiento de lock durante reintentos, resultado del plan tras respuesta perdida
  y retroceso del ciclo por cancelación. 49 tests aprobados y dry-run determinista verificado.
- Cierre autorizado después de la revisión. No se hizo una prueba con Dropbox real;
  la validación del adaptador usa el SDK oficial con un cliente falso.

## Fase 3 — Panel de automatizaciones Type Beats ✅ COMPLETADA (2026-10-12, revisión aplicada)
- Panel PyQt independiente en `core/beat_panel.py` y `beat_panel_form.py`:
  perfil público, canales de Beats, horarios Buenos Aires, prioridad, tags, géneros,
  carpeta local de imágenes, activa/pausada, estado y cuota global de seis intentos.
- `beat_settings.py` guarda solo `beat_automation` en la configuración local,
  mediante reemplazo atómico; simulación pura del buffer de 14 días con Fase 2.
- `beat_tasks.py` analiza metadata pública con el extractor de Fase 1 en QThread,
  con progreso, cancelación cooperativa, descarte de resultados y cierre diferido.
  Lectura opcional del estado Dropbox de Beats, sin escrituras ni reservas.
- Revisión de bugs aplicada: metadata/JSON inválidos, prioridades sin truncar,
  resúmenes obsoletos, cancelación de backoff y estado remoto ausente. Tabla con
  modelo `beat_job_model.py` para no crear miles de celdas en el hilo de UI.
- Revisión independiente de seguridad: sin vulnerabilidades confirmadas.
  Validación: 67 tests offline, smokes de secciones y panel Loopkits, carga de
  `main.py` y whitespace aprobados. Uso y límites: `docs/TYPE_BEATS_PANEL.md`.
- `main.py` contiene seis líneas nuevas de cableado; Loopkits y marca personal
  sin cambios. No hay render, uploads ni worker de publicación. No se probaron
  servicios reales durante el cierre; solicitudes en curso esperan su timeout.
- Cierre y commit autorizados por el usuario después de revisión y correcciones.
  Las fases históricas siguientes se conservan.

## Corrección incremental — Dropbox local del panel de Beats ✅ COMPLETADA (2026-10-12, /review-bugbot aplicada)
- El panel reutiliza `tokens/dropbox_worker.json` en memoria; token inválido no
  cambia de cuenta. Sin archivo usa `BEAT_DROPBOX_*`; Actions mantiene esos nombres.
- Navegador remoto para videos, imágenes por género y miniatura, con rutas relativas
  a la raíz visible de la app, QThread, límites de páginas/entradas/plazo y cancelación.
- Guardado local separado de publicación explícita CAS de `/type-beats/config.json`.
  Exige lectura previa y recarga ante conflicto o respuesta incierta; nunca overwrite.
- Sin inicialización ni escrituras de estado remoto; no se modificaron Loopkits,
  Marca Personal, `main.py`, workflows ni archivos privados de configuración/tokens.
- Documentación operativa actualizada. 21 tests nuevos offline; suite final con
  260 aprobados y 2 omitidos, smokes de panel Loopkits y secciones aprobados.
- `/review-bugbot` en el mismo agente según la skill: sin bugs encontrados.
  Sin llamadas a Dropbox real. Commit posterior a la revisión, según lo solicitado.

## Fase 4 — Preview y render Type Beats ✅ COMPLETADA (2026-10-12, revisión aplicada)
- Resolución pública HLS para un job ya reservado, descarga acotada y validación
  de hosts, redirects, tipo, tamaño, duración y decodificación local.
- Fallback Dropbox solo con asociación explícita por track ID en el estado;
  catálogo y rotación de imágenes por canal/género, render 16:9 y miniatura.
- Corrección visual revisada: imagen completamente fija (default),
  montaje opcional de videos locales/Dropbox, fragmentos normalizados sin su audio,
  loop hasta la duración del beat y opciones por canal en el panel de Beats.
- Módulos pequeños `core/beat_preview.py`, `beat_download.py`, `beat_assets.py`,
  `beat_media_schema.py`, `beat_render.py` y `beat_video.py`; temporales y cleanup.
- CLI con dry-run y smokes offline con HLS, Dropbox y FFmpeg falsos.
  Uso, límites y campos opcionales: `docs/TYPE_BEATS_RENDER.md`.
- Revisión y correcciones aplicadas; 102 tests aprobados, incluidos dos con FFmpeg
  real. Límites de validación real documentados en la guía.
- Sin subida a YouTube ni cambios en Loopkits, Marca Personal o `main.py`.
  Cierre autorizado por el usuario; sin commit por instrucción explícita.

## Fase 5 — SEO seguro Type Beats ✅ COMPLETADA (2026-10-12, revisión aplicada)
- Consumidor del JSON de Notion generado con Claude Code, vidIQ y YouTube Analytics:
  validación estricta de versión, fecha, canal, tamaño, campos, tipos y rangos.
- Candidatos deterministas desde tags reales del beat y ficha manual del canal;
  el informe solo ordena coincidencias. Sin LLM ni texto libre del informe en SEO.
- Fallback a última ficha buena del mismo canal/huella manual (30 días), luego manual;
  snapshot reproducible e inmutable por reserva mediante CAS en estado de Beats.
- Lector Notion aislado con `BEAT_NOTION_*`, export JSON local, CLI `--seo-only`
  y `--dry-run`; documentación en `docs/TYPE_BEATS_SEO.md` y tests offline.
- Revisión local y correcciones aplicadas: UTF-8 estricto, plazo durante lectura
  de Notion, snapshots compactos compatibles y reemplazo de caché llena.
  Validación: 129 tests aprobados y 2 omitidos, incluidos casos de regresión
  e integración CLI offline. No se probaron Notion ni informes reales de Claude Code.
- Cierre autorizado por el usuario; sin commit por instrucción explícita.

## Fase 6 — Worker diario Type Beats ✅ COMPLETADA (2026-10-12, revisión aplicada)
- Worker y workflow independientes de Loopkits: catálogo público, buffer CAS,
  render y SEO de Fases 1–5 conectados con `core.youtube.upload`.
- Presupuesto global previo al intento, reserva exclusiva por job, journal de
  receipts/orphans y bloqueo de resultados ambiguos; resumen Telegram sanitizado.
- Matriz por canal, Environments con verificación de restricción a master,
  concurrency sin cancelación, acciones por SHA y permisos `contents: read`.
- Dry-run sin efectos remotos y smokes end-to-end con servicios falsos.
  Uso, conciliación y requisitos de GitHub: `docs/TYPE_BEATS_DAILY.md`.
- Revisión aplicada: ID persistido antes de miniatura mediante adaptador propio,
  selección visual compatible con tags de artistas/video sin géneros y guardas
  de fecha Buenos Aires durante CAS y antes del upload. Hallazgo de miniatura
  cerrado por revisión independiente de seguridad, sin regresiones confirmadas.
- Validación: 30 smokes end-to-end y 129 pruebas de regresión aprobadas;
  2 omitidas. Sintaxis Python y whitespace correctos.
- Sin servicios reales ni cambios al worker/workflow de Loopkits. Quedan como
  pendientes operativos Environments/secretos, dry-run en Actions y pruebas reales.
- Cierre autorizado por el usuario después de revisión y correcciones.
  Sin commit por instrucción explícita.

## Fase 7 — Ciclos y selección por rendimiento Type Beats ✅ COMPLETADA (2026-10-12, revisión aplicada)
- Cubrir el catálogo activo una vez por canal y por ciclo; las reservas cuentan
  como usadas. No repetir hasta 180 días desde la publicación anterior, usando
  el mayor de `slot` y `uploaded_at`; las reservas pendientes/ambiguas bloquean.
- Definición aprobada en esta sesión: score = 50% vistas + 30% CTR + 20%
  porcentaje visto, normalizados por rango percentil con promedio para empates.
  El informe vigente de Fase 5 aporta métricas por etiqueta; el score del beat
  es el promedio de sus etiquetas coincidentes. No se usa el `score` externo.
- Tres grupos por score (tercios, redondeo hacia arriba): mejores, intermedios,
  restantes. Tras la primera vuelta, cada bloque de diez decisiones solicita
  7/2/1 grupos con orden reproducible por seed. Si falta evidencia para algún
  beat activo o se agota el grupo solicitado, fallback LRU sin relajar el descanso.
- Repeticiones con imagen y combinación título/tags distintas de la última
  publicación del mismo beat/canal; si faltan alternativas o historial, bloquear.
- Revisión local con la skill Bugbot aplicada: corregida persistencia del snapshot
  visual (la validación devolvía una copia), planificación de canales ajenos sin
  sus informes, cancelación de inserts ambiguos y tags mal formados en métricas.
- Validación: 174 pruebas aprobadas y 2 omitidas; incluye repetición completa con
  render/SEO/upload falsos, persistencia tras respuesta perdida, cancelación de
  resultados desconocidos y aislamiento del buffer por canal. Sin servicios reales.
- Cierre autorizado por el usuario después de revisión y correcciones.
  Sin commit por instrucción explícita. Guía: `docs/TYPE_BEATS_ROTATION.md`.

## Fase 8 — Hardening y operación Type Beats ✅ COMPLETADA (2026-10-12)
- Revisión completa de catálogo, CAS/locks, cuota global, scheduler, HLS, imágenes/video,
  SEO, YouTube, Telegram, workflow de Actions y receipts/orphans. Alcance limitado a
  fallos reproducidos y procedimientos operativos; sin implementar otras fases.
- Corregidos estado ausente reconstruido como ledger vacío (incluida liberación de lock),
  pausa no observada tras render y slot/fecha Buenos Aires vencidos después de reservar.
  Dropbox de estado usa HTTPS sin redirects/proxies y lectura por chunks acotada.
- Verificación de cuenta OAuth contra `youtube_channel_id`; piloto de un job privado
  sin `publishAt`. Cron en dry-run hasta `BEAT_LIVE_ENABLED=true`, despachos seguros por
  defecto y suite de worker ampliada. No se habilitó producción ni se cambió Actions remoto.
- Recuperación con CLI de solo lectura por defecto, consulta autenticada de YouTube y
  aplicación explícita por CAS, sin reupload, devolución de intentos ni overwrite de IDs.
  Uploader compartido: únicamente cierre explícito de streams para cleanup en Windows.
- Validación final tras auditoría: 212 pruebas Type Beats aprobadas, sin omisiones,
  incluidas dos con FFmpeg
  real; smokes diarios (30) y de video/montaje (34) verdes; los 27 smokes de Loopkits y
  los cuatro de Beats manuales aprobados. actionlint, sintaxis Python y whitespace verdes.
- Lectura real en dry-run del catálogo configurado: 1138 tracks, segunda aplicación con
  1138 sin cambios en SQLite temporal. Cero uploads reales, descargas de audio o mensajes.
- Setup, dry-run, piloto, pausa, rollback, recuperación y límites documentados en
  `docs/TYPE_BEATS_OPERATIONS.md`. Credenciales BEAT_* y aceptación del worker remoto
  siguen pendientes del setup: no se afirma haber probado OAuth/Dropbox/Telegram/Actions reales.
- El commit de cierre conserva los cambios de Fase 7 que ya estaban pendientes al iniciar
  esta sesión, para versionar exactamente la base probada. `main.py`, `kit_*`, workflow y
  dependencias de Loopkits sin cambios; sin cambios funcionales al flujo manual de Beats.
- Revisión adicional de `1615c5f` antes de editar: corregidos logging con handlers previos,
  forks/eventos no confiables, Environment cruzado, destino OAuth cambiado durante la
  corrida, lease perdido antes del insert, backoff ilimitado, plazo total de YouTube
  y falso fallo tras confirmar el receipt remoto. Se suman 14 regresiones; 191 pruebas
  en modo worker verdes. Transporte Google exclusivo de Beats, sin modificar
  uploader compartido, Loopkits ni Marca personal durante esta revisión.
- Evidencia, severidades y nuevos campos de setup (`actions_slug`) documentados en
  `docs/TYPE_BEATS_OPERATIONS.md`. Sin hallazgos confirmados pendientes en código;
  cero uploads reales, mensajes o cambios remotos durante la revisión.

## Corrección postimplementación — Filtro de selección de beats por canal ✅ COMPLETADA (2026-10-12, revisión aplicada)

- Campo opcional `selection_tags` independiente por canal, editable como **Tags de selección**;
  `tags` conserva su función SEO y los géneros conservan su función visual. Un track activo
  es elegible si al menos un tag coincide exactamente tras `strip().casefold()`, sin coincidencias
  parciales ni etiquetas hardcodeadas. Campo ausente o vacío conserva el comportamiento anterior.
- Filtrado antes de planificar y reservar; también protege jobs antiguos pendientes y consumidores
  directos de SEO/render/publicación. Sin coincidencias: `no_matching_tracks` bloquea solo ese canal,
  sin jobs nuevos, consumo de cuota, render, uploads ni fallback al catálogo completo. Telegram
  recibe únicamente códigos fijos y contadores, sin títulos, URLs, tokens ni datos sensibles.
- `/review` con Bugbot aplicado: dos hallazgos medios reproducidos y corregidos. El filtro
  desactualizado durante escaneo/render ahora se verifica antes de cada transición y escritura CAS,
  incluidos reintentos. El bypass de jobs excluidos desde CLI/API ahora falla cerrado con guardas
  compartidas. Un intento ya confirmado conserva su ledger aunque se bloquee el insert.
- Validación: **241 pruebas Type Beats aprobadas, sin omisiones**, con FFmpeg real habilitado;
  incluye coincidencia exacta, rechazo de parciales, cuota intacta, aislamiento, compatibilidad,
  jobs anteriores, carreras y Telegram sanitizado. Sintaxis Python y whitespace correctos.
  Servicios externos falsos: cero uploads, mensajes o cambios remotos reales.
- Archivos nuevos `core/beat_selection.py` y `tests/test_beat_selection.py`; documentación operativa
  actualizada. Cierre y único commit autorizados por el usuario después de la revisión.
  Sin cambios en Loopkits, Marca Personal ni `main.py`; no se habilita producción.

## Fase 0 histórica — Limpieza del repo (registrada previamente)
La limpieza original de herramientas/configuración fue anotada como completada en una versión anterior del plan; se conserva
como antecedente y no cuenta como cierre de la Fase 0 de preparación de automatización definida arriba.
Incluía excluir `ffmpeg-8.0/` y `bin/ffmpeg.exe`, unificar PyQt en `requirements.txt` y evitar versionar configuración
con rutas personales usando `config/app_config.example.json`.

## Fase 1 histórica — Biblioteca local + historial (Sonnet) — la base ✅ COMPLETADA
- `core/library.py`: SQLite `library.db`. Tablas `beats` (id, nombre, ruta, hash, bpm, key, beatstars_url, notas, creado)
  y `uploads` (beat_id, canal, grupo, youtube_id, url, título, subido_en, estado).
- Importar beats copiando el audio a `library/` (dedupe por hash).
- Vista "Biblioteca" (nuevo diálogo) con columnas: nombre, BPM, key, "subido hace X" por canal, filtros
  (nunca subido / sin subir al canal X / >6 meses).
- Función `humanize_ago(fecha)` ("hace 3 meses").
- Enganchar en `_load_beats_from_files` y `_process_finished`.
Prompt: "Crea core/library.py con SQLite (tablas beats y uploads, esquema en PLAN). Implementa import_beat(path),
list_beats(filtros), record_upload(...), humanize_ago(). Luego agrega un diálogo library_dialog.py que liste beats y
permita seleccionarlos para el flujo existente de main.py (_load_beats_from_files, línea ~1178). Pregunta antes de
cambiar firmas existentes. Sin tocar la generación de video."

## Fase 2 — BPM/key + link BeatStars + plantilla de descripción (Sonnet; plantillas con Haiku) ✅ COMPLETADA
- `core/audio_analysis.py`: BPM y key con `librosa` (cargar solo ~60 s del audio para rapidez), corrigiendo
  doble/mitad de tempo. Resultado siempre editable.
- Ampliar `edit_beat_dialog.py` con campos BPM, key y link BeatStars (se guardan en la biblioteca).
- `core/description.py`: plantilla por canal (guardada en `app_config.json`) con variables
  `{name} {bpm} {key} {beatstars_url} {tags}` + redes/hashtags del canal.
Prompt: "Crea core/audio_analysis.py: analyze(path)->(bpm,key) con librosa sobre los primeros 60 s. Agrega campos bpm,
key y beatstars_url a edit_beat_dialog.py (pre-rellenados, editables) y guárdalos con core/library.py. Crea
core/description.py que renderiza una plantilla por canal con {name},{bpm},{key},{beatstars_url}. Muestra una vista
previa de la descripción en el diálogo."

## Fase 3 — Subida a YouTube, multi-cuenta (Sonnet; Opus solo si OAuth se complica) ✅ COMPLETADA
(Implementado: `core/youtube.py`, `core/upload_worker.py`, guía en `docs/YOUTUBE_SETUP.md`.
Pendiente del usuario: pasos de Google Cloud y prueba real F3 con un canal de prueba.)
Pasos manuales previos del usuario (documentar en la fase): crear proyecto en Google Cloud, activar YouTube Data API v3,
crear credenciales OAuth "Escritorio", pasar la app a "In production", agregar cada cuenta como usuario de prueba,
(más adelante) pedir auditoría de la API — hasta entonces los videos suben **privados** y se publican a mano en Studio.
- `core/youtube.py`: un token por canal en `tokens/<canal>.json` (no versionado); `connect_channel()`, `upload()`
  con título, descripción, tags, miniatura, `privacyStatus`/`publishAt`.
- Botón "Conectar canal" en `ChannelManager` y checkbox "Subir a YouTube al terminar" en `MainWindow`
  (`_process_finished`, L1905); registrar en `uploads`.
- Aviso si el beat ya fue subido a ese canal (usa Fase 1).
Prompt: "Implementa core/youtube.py con google-api-python-client: connect_channel(nombre) guarda token en
tokens/<nombre>.json, upload(video, título, descripción, tags, thumbnail, privacy). Agrega botón 'Conectar canal'
en ChannelManager (main.py L410) y la subida opcional en _process_finished (L1905), registrando en core/library.py.
Antes de subir, avisa si el beat ya está en ese canal. Verifica en la documentación oficial el costo actual de cuota."

## Fase 4 — Dropbox por API (Sonnet) ✅ COMPLETADA
(Implementado: `core/dropbox_client.py`, `dropbox_browser_dialog.py`, botón "Dropbox..." en la biblioteca, guía en `docs/DROPBOX_SETUP.md`. Pendiente del usuario: crear la app de Dropbox y prueba real F4.)
- `core/dropbox_client.py`: OAuth con PKCE (refresh token), `list_folder`, `download`.
- Diálogo navegador de carpetas Dropbox (solo audio: mp3/wav) con selección múltiple → descarga e importa a la
  biblioteca (Fase 1).
Prompt: "Implementa core/dropbox_client.py (SDK oficial, OAuth PKCE con refresh token) y dropbox_browser_dialog.py:
árbol de carpetas, filtrar mp3/wav, selección múltiple y botón 'Importar a biblioteca' que descarga y llama a
library.import_beat()."

## Fase 5 — Importar historial existente de YouTube (Haiku/Sonnet) ✅ COMPLETADA
`videos.list` por canal para importar títulos/fechas ya publicados a `uploads` y emparejar con beats por nombre;
refrescar vistas (cuota casi nula). Cierra el "hace cuánto" también para videos anteriores a la app.

## Fase 6 — Extras opcionales (según presupuesto de tokens)
Miniaturas automáticas (Pillow), carpeta vigilada (`watchdog`), modo CLI, aceleración GPU `h264_nvenc`,
versión vertical 9:16 para Shorts, partir `main.py` en módulos.

## Fase 7 — Título/descripción por canal, link BeatStars al importar, clip vertical y UI responsive (Sonnet) ✅ COMPLETADA
- `core/channel_templates.py`: `title_template` por canal en `app_config.json` (marcador `{name}`; fallback a la plantilla
  global `[Type] {name} | Free for Profit`). Separar título crudo (YouTube, conserva `|`) de nombre de archivo (sanitizado).
- Gestionar Canales (`ChannelManager`): panel con título y descripción del canal (cuadro grande, se estira), vista previa;
  se guarda con `save_config()` (único escritor). Quitar el editor de plantilla de `EditBeatNameDialog`.
- Importación manual (`_load_beats_from_files`): pedir el link de BeatStars por cada beat nuevo y guardarlo en
  `beats.beatstars_url`. No se pide en la carpeta vigilada ni en Dropbox.
- Clip vertical: campo de segundos (15-60) recordado en `app_config.json` (`vertical_seconds`).
- Layout responsive: sin alturas/anchos máximos fijos, listas con stretch, panel derecho con scroll, fuentes ≥12 px,
  mínimo usable en pantalla chica.
Verificación: importar un beat y cargar el link; guardar título/descripción en un canal y reabrir; generar y ver título
(con `|`) y descripción con el link en `{beatstars_url}`; cambiar los segundos del vertical; achicar/maximizar la ventana.

## Loop kits — Análisis de packs, solo lectura ✅ COMPLETADA
- `core/kit_analyze.py` + `scripts/analyze_kits.py` (`--pack`, `--max-loops`, `--show-names`): por pack, cantidad de loops,
  preview nombrada y su duración, preview de cada loop (`kit_trim.preview_end_sec` sobre copia temporal que se borra siempre),
  suma total y cuántos videos de 135-195 s salen sin repetir loops (previews largas partidas en tramos de ≤45 s).
  No sube ni escribe en Dropbox ni en `library.db`. Guarda `exported_videos/loop_kits/analysis.json` (ignorado por git).
- Smoke: `scripts/smoke_kit_analyze.py` (sin red).

## Loop kits — Estado y credenciales en la nube ✅ COMPLETADA
- `core/kit_cloud.py`: `read_json` / `read_json_rev` / `write_json` en Dropbox vía `dropbox_client._client()` (un solo commit
  por escritura, con `rev` opcional para detectar pisadas). `bootstrap_credentials(env)` arma `config/` y `tokens/` en un
  directorio temporal (0700/0600) desde variables `KIT_*`, sin imprimirlas; `credentials_dir(env)` hace `chdir` y lo borra.
- `core/kit_state.py`: `upsert_pack`, `record_run`, `selection_history`, `has_scheduled_run` con la firma de `kit_store` sobre
  un `state.json` en Dropbox (`KIT_STATE_PATH`), lock con vencimiento (`acquire_lock` / `release_lock` / `locked`) y ciclo
  por kit (`cycle_videos`, `rest_until`, `used_names`, `used_ref_images`).
- Todavía no está conectado a `run_kit_preview` ni a `kit_publish`: siguen usando `kit_store`.
- Smoke: `scripts/smoke_kit_state.py` (sin red, Dropbox falso en memoria).

## Loop kits — Worker semanal (Telegram + GitHub Actions) ✅ COMPLETADA
- `core/kit_notify.py` (Telegram por urllib: `send`, `summary` con links a YouTube Studio, `alert` sin datos privados),
  `scripts/run_kit_weekly.py` (lock, 3 slots lun/mié/vie 18:00 en hora de Buenos Aires con `tz` explícito, 3 kits distintos,
  estado en Dropbox, resumen y lock liberado en `finally`; `--dry-run` no renderiza ni sube),
  `.github/workflows/kit-weekly.yml` (solo `schedule` y `workflow_dispatch`, `contents: read`, acciones fijadas por SHA),
  `requirements-worker.txt`, `docs/KIT_WEEKLY.md`.
- Cambios aditivos en `run_preview` y `publish_preview`: parámetros opcionales `store`, `tz` y `exclude_paths`.
- Smoke: `scripts/smoke_kit_weekly.py` (sin red).

## Loop kits — Catálogo de kits y marcador `{link}` ✅ COMPLETADA
- `core/kit_catalog.py`: `load(path, genres=None)` valida `kits.json` (lista de `{folder, name, payhip_url, genre, active}`:
  link vacío permitido pero no elegible, link con valor debe ser https, género dentro de los configurados, carpetas sin repetir);
  `eligible(catalog, packs)` deja solo kits activos, con link https y carpeta presente en los packs de Dropbox.
  `configured_genres(app_config)` lee `kit_preview.genres`. Los errores nombran la entrada por número, nunca el nombre ni el link.
- `core/kit_publish.py`: `{link}` en la plantilla de descripción se reemplaza por `templates['link']` (vacío si falta);
  sin el marcador la descripción no cambia. Sin cambios de firma.
- Todavía no está conectado a `run_kit_weekly`.
- Smoke: `scripts/smoke_kit_catalog.py` (sin red).

## Loop kits — Audio por duración y ciclo de 3 videos por kit ✅ COMPLETADA
- `core/kit_audio.py`: `plan_audio(pack, used_before, rng, target_min=135, target_max=195)` devuelve tramos
  `{name, path, start, end}`. Con archivo preview toma el primer tramo libre y corta en el silencio más cercano al punto
  ideal (reparte el hueco en partes parejas), sin pisar tramos ya usados; sin silencio en la ventana corta directo con
  fundido y avisa. Sin preview (o con la preview agotada) suma previews de loops no usados en el ciclo y recién después
  repite, empezando por el que hace más que no suena. `cut_segments` escribe los wav; `downloader(tmp)` baja de Dropbox
  solo lo que se usa. Los avisos no llevan nombres de archivo ni de kit.
- **Kits chicos:** `scripts/analyze_kits.py` no dio datos (en esta PC `kit_preview.dropbox_root` no está configurado y
  reporta 0 loops), así que la regla es un default configurable: un loop nunca se repite dentro del mismo video; si el
  kit no llega a `target_min_s` sale un video más corto con warning siempre que supere `short_min_s` (60 s) y ese kit
  cierra el ciclo con ese único video; por debajo de `short_min_s` no se arma nada (`ok` False). Revisar `short_min_s`
  cuando haya un análisis real.
- `core/kit_cycle.py`: funciones puras sobre el estado de `kit_state.load()`. `advance` (al tercer video, o con `close`,
  el kit descansa 30 días), `current` / `status` (descanso cumplido = ciclo nuevo en 0; separación de 7 días),
  `eligible_packs`, `pick_week` (3 kits distintos con `kit_select.choose`, sin modificarlo) y `used_segments` (tramos del
  ciclo vigente desde `loops_json` de las corridas). Los plazos se cuentan por fecha de calendario para que la corrida
  semanal no falle por minutos.
- Config en `kit_preview`: `target_min_s`, `target_max_s`, `short_min_s`, `cycle_max_videos`, `cycle_rest_days`,
  `kit_min_gap_days`, `kits_per_week`.
- `core/kit_trim.py`: helper aditivo `silence_points(path)`; lo existente no cambia.
- Todavía no está conectado a `run_kit_preview` ni a `run_kit_weekly`: siguen con `choose` y `pack_cooldown_days`.
- Smokes: `scripts/smoke_kit_audio.py` y `scripts/smoke_kit_cycle.py` (sin red).

## Loop kits — Nombres de video por LLM y link con seguimiento ✅ COMPLETADA
- `core/kit_llm.py`: `call(system, user, cfg, key=None)` por urllib (API estilo chat/completions). `cfg` trae `base_url`
  (https), `model` y `key_file` (archivo con la clave, fuera del repo); opcionales `max_tokens`, `temperature`, `timeout`.
  La clave no se imprime ni aparece en los errores (solo el tipo de excepción).
- `core/kit_names.py`: `propose(kit, genre, used_names, n=5, llm_call=None, cfg=None, key=None)` devuelve hasta `n` nombres de
  1 o 2 palabras, sin vacíos, duplicados (sin distinguir mayúsculas ni tildes), usados ni el nombre del kit (modo manual: el
  usuario elige). `pick(...)` es el modo automático: la primera válida o `None`. `track_link(url, id)` agrega
  `utm_source=youtube&utm_content=<id>` conservando query y fragmento, una sola vez; `new_tracking_id()` da el id por video
  (se genera antes de subir porque el `youtube_id` aún no existe).
- `core/kit_state.py`: `record_run` acepta además `video_name` y `tracking_id` (cambio aditivo), guardados junto al kit y al
  `youtube_id`. Los nombres usados del ciclo siguen en `update_cycle(used_names=...)`.
- Config del LLM: `base_url`, `model`, `key_file`.
- **Conectado** al worker (vía `run_preview`): `kit_names.for_pack` pide el nombre con `kit_preview.names` (`genre` obligatorio,
  `enabled` opcional; clave de `KIT_LLM_API_KEY` o `key_file`) evitando los `used_names` del ciclo; `remember` lo guarda ahí
  tras subir. El nombre reemplaza al del pack en `{name}` (título y descripción) y en la portada. Con `names` activo se genera
  un `tracking_id` por video, el link del canal lleva `track_link`, y `video_name` / `tracking_id` quedan en el estado.
  Si el LLM falla se usa el nombre del pack y la subida sigue (solo se imprime el tipo de error). `CloudStore` expone
  `get_cycle` / `update_cycle`; el workflow pasa el secret `KIT_LLM_API_KEY`. Sin `kit_preview.names`, nada cambia.
- Pendiente: el género sale de `names.genre` (uno solo); por kit saldrá del catálogo cuando se conecte `kit_catalog`.
- Smoke de conexión: `scripts/smoke_kit_names_wiring.py` (LLM falso).
- Smoke: `scripts/smoke_kit_names.py` (sin red, `llm_call` falso).

## Loop kits — Portada del kit y cuadro 16:9 ✅ COMPLETADA
- `core/kit_cover.py`: `compose(background_path, title, out_path, template=None)` arma la portada 1500x1500: fondo recortado al
  centro, viñeta, grano, borde desgastado, título en mayúsculas condensado con desgaste (manchas, puntos y rayones), marca arriba,
  "LOOP KIT" abajo, sello y código de barras decorativos. El título elige líneas y cuerpo de letra para entrar en su caja.
  La misma semilla da la misma portada (por defecto se deriva del título).
- Todo está en `DEFAULT_TEMPLATE` (tamaño, fracciones de posición, colores, textos, fuentes, desgaste); `template` se mezcla
  encima y solo indica lo que cambia. Textos vacíos o `bars: 0` / `border.width: 0` apagan una pieza. El texto de marca por
  defecto es un placeholder (`BRAND NAME`): la marca real va en la plantilla, no en el código.
- `to_video_frame(cover, out_path, frame=None)`: cuadro 16:9 (1920x1080 por defecto, `FRAME_DEFAULTS`) con la portada centrada
  sobre una copia desenfocada y oscurecida de sí misma.
- Fuentes en `assets/kit_cover/`, ambas SIL OFL 1.1 con su licencia al lado: Oswald (título y "LOOP KIT") y Courier Prime Bold
  (marca, sello y código). Sin logos ni marcas de terceros.
- Smoke: `scripts/smoke_kit_cover.py` (sin red, fondo generado por código).
- **Conectado** en `scripts/run_kit_preview.py` (el worker semanal lo usa a través de `run_preview`): `kit_cover.for_video(cfg,
  fondo, título, tmp)` arma el cuadro 16:9 que recibe el render y una miniatura JPEG (la misma imagen) que va a `publish_preview`.
  El título de la portada es el nombre del pack (cuando se conecte `kit_names`, pasará el nombre del video). `image_path` del
  historial sigue siendo la imagen original.
- Config en `kit_preview.cover` (opcional): `{"template": {...}, "frame": {...}, "enabled": true}`. Sin la clave, o con
  `enabled: false`, nada cambia (imagen original y sin miniatura). Hay que poner la marca real en `template.brand.text`;
  el placeholder `BRAND NAME` es solo del código.
- Smoke: `scripts/smoke_kit_cover_wiring.py` (sin red, Dropbox y YouTube falsos).

## Loop kits — Fondo de portada con IA ✅ COMPLETADA
- `core/kit_art.py`: `background(kit, genre, refs, used, rng, client=None, *, cfg, out_dir, now, fetch, dbx, report)` devuelve
  la ruta local del PNG. `choose_refs` toma 1-2 referencias sin uso en `ref_cooldown_days` (30, por fecha de calendario); si
  no queda ninguna libre repite la más antigua con warning. `list_refs(refs_root, genre)` lee `<refs_root>/<genero>` de Dropbox.
- `api_client` llama a `<base_url>/images/edits` por urllib (multipart, referencias como entrada de edición): `base_url` https,
  `model`, `size`, `quality` y `key_file` configurables; clave de `KIT_IMAGE_API_KEY` o `key_file`, solo en el header. Un único
  pedido por video, sin reintentos. HTTP 400 → `KitArtRejected`; el resto → `KitArtError` (solo código o tipo de error).
- Las referencias se bajan a un temporal que se borra siempre y se envían achicadas, sin metadatos y con nombre genérico.
- `build_prompt`: texto fijo de solo estética (paleta, grano, bokeh, motivos), sin texto en la imagen, sin personas ni parecido
  de nadie. Paleta y motivos salen de `STYLES` por género o de `art.styles`; el nombre del kit nunca entra y los motivos que
  lo contengan (o una palabra de `art.banned_words`) se descartan.
- `for_video(...)`: con `kit_preview.cover_mode: auto` genera el fondo; ante rechazo o cualquier fallo ese video usa la imagen
  manual del pack, avisa por Telegram (sin nombres ni mensajes de error) y la corrida sigue. Sin la clave, o `manual`, nada cambia.
- Estado: cada corrida guarda `ref_images` (cambio aditivo en `kit_state.record_run` y `kit_publish.publish_preview`);
  `kit_art.used_refs(state)` arma el último uso por referencia y `CloudStore.ref_usage()` lo expone al worker.
- **Conectado** en `scripts/run_kit_preview.py`: el fondo generado reemplaza a la imagen del pack como entrada de `kit_cover`.
  En corridas locales (`kit_store`) no hay historial de referencias: la regla de 30 días solo aplica con el estado en la nube.
- Workflow: secret `KIT_IMAGE_API_KEY`. Config y detalles en `docs/KIT_WEEKLY.md`.
- Pendiente: el género sale de `art.genre` (o `names.genre`), uno solo; por kit saldrá del catálogo cuando se conecte.
  Falta la prueba real con 2-3 referencias antes de activar `auto`.
- Smoke: `scripts/smoke_kit_art.py` (sin red, cliente falso).

## Loop kits — Panel de configuración en la app ✅ COMPLETADA
- `loop_kit_panel.py` (PyQt5, independiente): canal y 3 horarios (hora de Buenos Aires), tabla editable de kits (carpeta,
  nombre, link, género, activo), géneros + carpeta de referencias (muestra la carpeta de cada género), modo de portada
  (manual/auto), estado de Telegram ("configurado", sin valores), "Probar dry-run" (`QProcess` sobre `run_kit_weekly.py
  --dry-run`) y "Ver último estado" (corridas sin nombres). Dropbox va en un `QThread`; guarda con `rev`, así que un cambio
  hecho desde otro lado da conflicto en vez de pisarse. Ninguna ventana tiene campos de clave.
- `core/kit_settings.py` (sin Qt): validación (https, sin usuario/clave en el link, género obligatorio y configurado, carpetas
  sin repetir, horarios en rango, refs obligatorias con `auto`) y `apply_to_config`, que solo toca `kit_preview.{channel, slots,
  genres, cover_mode}` y `kit_preview.art.refs_root`. `kits.json` en `/loop_kits/_automation/` (`KIT_CATALOG_PATH`). Si no
  hay config del worker en Dropbox, los kits se guardan igual y los ajustes no (no se crea una config a medias).
- Cambios aditivos: `kit_catalog.validate(data, genres)` (`load` lo reutiliza); `run_kit_weekly` usa `kit_preview.channel`
  como canal por defecto.
- `main.py` (+5 líneas): botón "Configuración de automatización", visible solo en Loop kits, abre el panel en un diálogo.
  El panel no se monta en el `QStackedWidget` porque Loop kits comparte la página de Beats.
- Pendiente: probar a mano en `run_app.bat` que Beats y Marca personal se ven igual.
- Smoke: `scripts/smoke_kit_panel.py` (offscreen, sin red; se corre con `.venv\Scripts\python.exe`, que es donde está PyQt5).

## Verificación por fase
- F0: `git status` limpio y la app abre (`python main.py`).
- F1: importar 2 beats, reabrir la app y ver que persisten; importar el mismo audio dos veces no duplica.
- F2: analizar un beat con BPM/key conocidos y comparar; ver la descripción renderizada con las variables.
- F3: conectar un canal de prueba, subir un video como privado, comprobar el registro en `uploads` y el aviso de duplicado.
- F4: conectar Dropbox, importar un lote y confirmar los archivos en `library/`.
- F5: el "hace cuánto" aparece también en beats anteriores a la app.

## Loop kits — Revisión completa de bugs ✅ COMPLETADA
- `core/kit_week.py` (nuevo) conecta lo que faltaba al worker: catálogo (`kits.json`, solo kits activos, con link y carpeta),
  ciclo (`kit_cycle`: 3 videos, descanso de 30 días, separación de 7), audio por duración (`kit_audio`), y link, nombre y
  género por kit. `scripts/run_kit_weekly.py` lo usa: un kit que no da un video se saltea, que falten kits es un aviso y
  los avisos van al resumen de Telegram. `run_preview` queda igual para el uso local.
- Arreglos: `numpy` en `requirements-worker.txt`; `SystemExit` e import fallido ahora avisan; credenciales locales y
  `--cloud-config` para el dry-run del panel; nombres de video sin repetir entre kits; `pick_week` prioriza el kit que hace
  más que no sale y sigue ante un kit sin audio; cortes a 44,1 kHz estéreo; el panel no pisa tras un conflicto ni se cae
  con un link mal formado; carpetas `_...` y kits sin audio o imágenes quedan afuera; aviso si una entrada del catálogo no
  tiene carpeta.
- Con rotación pareja, 12 kits, 3 videos por semana y 30 días de descanso puede salir una semana incompleta cada tanto
  (se avisa); se evita con más kits o `cycle_rest_days: 28`.
- Pendientes menores: si la miniatura falla por red el video queda sin registrar; el panel no edita la marca de la portada
  (`cover.template.brand.text`) ni más de 3 horarios; `smoke_clip_layouts.py` (Marca personal) ya fallaba y no se tocó.
- Smoke: `scripts/smoke_kit_simulation.py` (6 semanas, 12 kits y casos borde, sin red ni ffmpeg).

## Loop kits — Varios canales ✅ COMPLETADA
- `core/kit_channel.py` (solo librería estándar): `slug(canal)` estable y `paths(slug)` con config, catálogo y estado
  por canal en una subcarpeta `<slug>` de las carpetas actuales. El canal por defecto conserva sus rutas
  (`KIT_CONFIG_PATH`, `KIT_CATALOG_PATH` y `KIT_STATE_PATH` siguen mandando). Estado y lock independientes: un kit puede
  estar en varios canales y su ciclo, descanso, nombres y referencias se cuentan por canal. `check_owner` corta si la
  config o el token de YouTube son de otro canal.
- Cambios aditivos (sin el parámetro nuevo todo se llama igual que antes): `run_weekly(paths=, label=)`,
  `CloudStore(state_path=)`, `--automation` / `KIT_AUTOMATION` en `run_kit_weekly.py`, `kit_week.open_week(kits_path=)`,
  `kit_settings.load_all` / `save_kits` / `save_config(paths=)`.
- Telegram: un solo chat; cada resumen y cada alerta empieza con `[nombre del canal]` (también en el canal por defecto
  cuando corre desde `main()`).
- Workflow: cron diario, job `plan` sin secretos (`scripts/kit_plan.py` lee la variable `KIT_CHANNELS`, `slug[=dia]`,
  por defecto un canal por día desde el domingo) y job `weekly` en matriz con Environment y `concurrency`
  `kit-weekly<-slug>`. `workflow_dispatch` con `channel` y `dry_run`. Sin `KIT_CHANNELS` corre solo el canal por
  defecto los domingos, con el Environment `kit-weekly` de siempre.
- Panel: selector de canal arriba (carga y guarda la config, los kits y el estado de ese canal) y "Crear
  automatización…" (`core/kit_channel_setup.py`: config mínima e índice `channels.json`; no pisa una existente).
  `main.py` no se tocó.
- `scripts/kit_secrets_sync.py`: carga con `gh` los secretos de un Environment (compartidos desde archivos locales,
  entorno o prompt; token de YouTube del canal), siempre por stdin, y crea el Environment limitado a `master` si falta.
- Pendiente del usuario: probar el selector a mano en `run_app.bat`, y la primera corrida real de `kit_secrets_sync.py`
  y del workflow con dos canales (acá solo se probó con dobles de `gh`, Dropbox y YouTube).
- Smoke: `scripts/smoke_kit_multichannel.py` (sin red; la parte del panel necesita PyQt5).

## Loop kits — Carpeta de tienda, categorías y fin del preview nombrado ✅ COMPLETADA
- `core/kit_source.py`: `dropbox_root` es la tienda. Recorre las categorías de `kit_preview.scan_folders` en orden
  (default Individual Kits, Production Suites, Genre Bundles, free kits; `[]` = kits directo en la raíz). Un kit es una
  carpeta con loops en una subcarpeta de `loops_dirs` (nombre exacto, sin mayúsculas: "Drum Loops" no entra) o, si no
  la tiene, en su raíz. Ignora los nombres con las palabras de `ignore_names` (palabra suelta) y las subcarpetas de
  drums, midis, starters, vocals, phrases, stems y layers; mp3+wav del mismo loop cuentan una vez (queda el wav);
  `scan_max_depth` limita cuánto se entra en un bundle (ahí adentro el kit necesita su carpeta de loops).
- **Se quitó el modo "preview nombrado" entero:** `named_previews` y `_is_named_preview` (`kit_source`),
  `_pick_named_preview` y `prefer_named_preview` (`kit_select`), `_plan_preview`, el corte por silencios, los fundidos y
  `silences_fn` (`kit_audio`), `prefer_named_preview` y el hook `silences_fn` (`kit_week`), `--no-named-preview` y la rama
  sin corte (`run_kit_preview`), `preview_file` / `preview_sec` (`kit_analyze`, `analyze_kits`), el valor `named_preview`
  de `AUDIO_MODES` y la clave de `app_config.example.json`. El único `audio_mode` es `assembled`; las corridas viejas
  guardadas con el otro valor se siguen leyendo.
- Mínimo de loops (`min_loops_per_video`, 4): con menos loops sin usar el kit se saltea; con 4 o más que no llegan a
  `target_min_s` sale un video más corto con aviso. Ya no se repiten loops de videos anteriores del ciclo: el video
  corto, o el que deja al kit sin loops para otro, cierra el ciclo. `short_min_s` pasa a 0 (piso opcional).
- Con `cover_mode: auto` un kit sin imágenes es elegible (`kit_select.choose(require_image=)`,
  `kit_cycle.pick_week(require_images=)`); con `manual` sigue necesitando imágenes. Si el fondo no se genera, ese kit se
  saltea. `pick_week(keep_order=True)`: entre kits parejos manda el orden del recorrido.
- Panel: grupo "Carpeta de kits en Dropbox" (raíz, casillas de categorías leídas de Dropbox y reordenables, carpetas de
  loops, nombres a ignorar, profundidad) y botón "Detectar kits" (`core/kit_detect.py`): suma a la tabla los kits que
  falten, sin link ni género; una carpeta duplicada (nombre terminado en " (N)") llega con `active` en false. Todo se
  guarda en la config del canal (`kit_settings`); `main.py` no se tocó.
- Pendiente del usuario: en el panel, cargar la carpeta raíz, "Detectar kits", completar links y géneros y guardar;
  después un dry-run. Revisar a mano los kits que queden afuera por nombre de carpeta.
- Smokes: `scripts/smoke_kit_scan.py` (estructura falsa igual a la real) y los `smoke_kit_*` existentes actualizados.

## Loop kits — Portada por plantilla + fondo y tope de gasto ✅ COMPLETADA
- `core/kit_template_art.py` (nuevo): `cover_mode: template`. La API de imágenes (`images/edits`, vía
  `kit_art.api_client`) recibe la portada modelo del género y un fondo, en ese orden, más el prompt con el título, y
  devuelve la portada cuadrada completa. En Dropbox: `<refs_root>/<genero>/modelo.png` y `.../fondos/` (se listan
  también `.jfif`; todo se convierte a PNG achicado, sin metadatos y con nombre genérico). El fondo no se repite en 30
  días (misma regla y mismo estado `ref_images` que el modo auto); sin fondos libres se relaja con warning.
- Prompt en `kit_preview.art.prompt` con `{titulo}` (reemplazo literal, el título llega sin cambios); sin prompt se usa
  `DEFAULT_PROMPT`, que no nombra personas ni kits. Parámetros configurables: `model`, `size`, `quality`,
  `input_fidelity`, `n`.
- Verificación: `vision_client` (chat/completions con imagen) lee el título y `titles_match` lo compara sin mayúsculas ni
  espacios. Si no coincide, un único reintento; si vuelve a fallar se usa la imagen y Telegram avisa con la portada. Si
  la verificación no responde, se usa la imagen sin reintentar.
- Sin reintentos ante errores de la API: ese video cae a manual y avisa. `KitArtError.billable` marca qué fallos se
  cuentan como cobrados (timeout y 5xx sí; 4xx, rechazo y errores de config no).
- `core/kit_spend.py` (nuevo): gasto estimado por mes en el estado del canal (`state['spend'][YYYY-MM]`), `check` antes
  y `record` después de cada llamada, `Budget` por corrida con `monthly_cap_usd` (10), `max_images_per_run` (6),
  `image_cost_usd` (0.25, a verificar con la tarifa real) y `verify_cost_usd` (0.01) en `kit_preview.spend`. Al llegar a
  un tope no genera más, pasa a manual y avisa una vez por corrida; si el gasto no se puede leer o guardar, tampoco
  genera. `kit_state.get_spend` / `add_spend` y `CloudStore.spend_month` / `add_spend` (aditivos).
- Conexión: `kit_art.for_cover` (despacha por modo; `for_video` del modo auto no cambia), `kit_cover.frame_for_video`
  (cuadro 16:9 y miniatura de una portada ya terminada, sin `compose`), `kit_week.make_video(budget=)`,
  `run_kit_weekly` crea el `Budget` de la corrida y `run_kit_preview` usa el mismo camino. Con `template`, igual que con
  `auto`, un kit sin imágenes es elegible (`kit_art.generates`).
- Descripción por kit: `description` opcional (hasta 200 caracteres) en `kit_catalog` y `kit_settings`; `kit_names` la
  manda al LLM como contexto. Una entrada sin descripción queda igual que antes.
- Panel: modo "Plantilla + fondo", editor del prompt con botón para restaurar el de fábrica (igual al de fábrica no se
  guarda), tope mensual y máximo por corrida, columna "Descripción" y el gasto estimado del mes en "Ver último estado".
  `main.py` no se tocó.
- En corridas locales con `kit_store` no hay gasto guardado: solo cuenta el máximo por corrida.
- Pendiente del usuario: crédito prepago con recarga automática apagada, subir `modelo.png` y `fondos/` de cada género,
  ajustar `image_cost_usd` a la tarifa real y una corrida real de un solo video en modo `template`.
- Smokes: `scripts/smoke_kit_template_art.py` (nuevo, sin red) y los de `kit_art`, `kit_cover`, `kit_cover_wiring`,
  `kit_weekly` y `kit_panel` actualizados; el modo manual sigue igual.

## Loop kits — SEO de títulos y descripción, capítulos y cantidad de videos ✅ COMPLETADA
- `core/kit_seo.py` (nuevo, solo librería estándar): ficha por género en `kit_preview.seo.<genero>`
  (`{phrase, artists[], tags[], title_template, examples[]}`, hasta 40 artistas/etiquetas de 80 caracteres).
  `load` devuelve None sin ficha (el flujo sigue con la plantilla del canal) y `KitSeoError` si está mal formada.
- `build_title(seo, name, used_variants, rng, recent_titles)`: nombre real del kit, frase dentro de los primeros 40
  caracteres, máximo 100 (objetivo 90; recorta etiquetas, nunca el nombre ni la frase), sin `<>` ni espacios dobles,
  sin repetir los últimos 20 títulos del canal. Rota el artista principal y la mezcla de etiquetas sin repetir una
  variante del kit; determinístico con el rng. Si nada cumple las reglas devuelve `(None, None)` y se usa la plantilla
  del canal, con aviso.
- `chapters(segments)`: `0:00 Loop 1`… acumulando `end - start` (h:mm:ss si pasa la hora); con menos de 3 capítulos o
  alguno de menos de 10 s devuelve '' y un aviso. `hook(...)`: una llamada de texto (modelo de `kit_preview.names`),
  1-2 frases en inglés; se descarta con links o si nombra a un artista sin "inspired by" / "style of"; nunca corta el
  video.
- Cambios aditivos: `kit_publish` (`title`, `desc_vars` con `{hook}` / `{chapters}`, y `seo` para la corrida),
  `kit_state` (campo `seo` por corrida), `kit_spend` (`text_cost_usd`, 0.01, dentro del mismo tope mensual),
  `kit_names` (`one_word`). Sin esos argumentos todo queda igual.
- `kit_week.make_video`: con ficha usa `kit_seo`; `kit_names` solo corre con `names.vary_name` (default false) y
  entonces pide un nombre de una palabra. El gancho se pide después del render, para no pagar por un kit salteado.
- `run_kit_weekly`: la corrida arma `min(horarios configurados, 3)` videos (antes siempre 3).
- Panel y `kit_settings`: sección "SEO por género" (frase, artistas y etiquetas una por línea, plantilla y ejemplos) y
  casilla "Variar también el nombre". Además, tres filas con el mismo horario cuentan como un solo horario (era la
  única forma de cargar menos de 3 desde el panel). `main.py` no se tocó.
- Decisiones propias: `phrase` es una sola frase por género (para varias frases, un género por frase); la variante
  guardada incluye el título; las variantes usadas se miran en todo el historial del kit, no solo en el ciclo actual;
  `kit_week` siempre pasa `desc_vars`, así un `{hook}` sin ficha no queda escrito en la descripción.
- Pendiente del usuario: cargar la ficha de cada género en el panel, agregar `{hook}` y `{chapters}` a la descripción
  del canal, una corrida real con un solo horario y, a las 2-3 semanas, comparar vistas por variante.
- `scripts/run_kit_preview.py` (corrida local de un video) no usa la ficha: sigue con la plantilla del canal.
- **Chequeo de bugs y seguridad hecho** (`/code-review high` y revisión de seguridad): sin hallazgos de seguridad;
  los 8 de bugs quedaron aplicados. (1) Gancho y capítulos solo si la plantilla trae `{hook}` / `{chapters}`.
  (2) Un fallo al armar el SEO no descarta el video ya renderizado: sale con la plantilla del canal y avisa.
  (3) Sin frase no hay ficha: se guarda a medias y no se usa; una ficha huérfana y rota se descarta en vez de trabar
  el guardado. (4) La frase que no entra en 40 caracteres se rechaza al guardar; el panel avisa qué artistas no
  entran y `{artists}` se acorta para cumplir la regla. (5) El gancho se descarta con frases de autoría, cifras que
  no están en la descripción del kit o artistas sin la fórmula pegada al nombre. (6) `kit_names` pasa por el tope
  de gasto (también sin ficha: cada nombre generado suma `text_cost_usd`) y el tope que frena un texto se avisa.
  (7) Un loop de menos de 10 s comparte capítulo con el vecino y la suma se redondea. (8) `{link}`, `{hook}` y
  `{chapters}` se completan sin reinterpretar el nombre del kit ni tocar otros saltos de línea.
- Sin hacer: un contador propio de llamadas de texto en el gasto del mes (cambiaría el formato del estado que
  comparan los smokes de semana); el gasto de texto se suma al total en USD.
- Smoke: `scripts/smoke_kit_seo.py` (nuevo, sin red); `smoke_kit_panel.py` suma los casos del panel. Los demás smokes
  de kits pasan sin cambios.

## Loop kits — Tendencias semanales de SEO (vidIQ → Notion → worker) ✅ COMPLETADA (falta la prueba real)
- `core/kit_notion.py` (nuevo): lectura de solo lectura de una página de Notion (`KIT_NOTION_TOKEN`, `KIT_NOTION_PAGE_ID`),
  host fijo `api.notion.com`, sin seguir redirecciones, errores con un código fijo (sin URL, clave ni contenido).
- `core/kit_trends.py` (nuevo): valida el informe semanal (versión, fecha, largos, rangos, antigüedad), la IA elige solo entre
  opciones existentes (frase del informe que cabe en el título y no repite artista; etiquetas y artistas de la ficha) y el
  resultado se vuelve a validar con `kit_seo`. Sin informe, usa la última ficha buena de esa misma ficha del panel (huella
  y vencimiento por género) y, si no, la del panel. El panel nunca se modifica. Avisos por Telegram sin datos del informe.
- `scripts/run_kit_weekly.py`: aplica la ficha de la semana solo si hay un horario libre y kits para armar, y solo para los
  géneros de esos kits, dentro del bloque que libera el lock. Workflow, `kit_secrets_sync.py` y docs con los dos secretos.
- Tarea programada de Claude (domingo 20:00 UTC, antes del worker de las 23:00 UTC) con vidIQ y Notion; se crea desactivada
  y se activa tras una corrida manual de prueba. Smoke: `scripts/smoke_kit_trends.py` (nuevo, sin red).
- Revisión de bugs y seguridad: hallazgos corregidos (la ficha guardada no pisa cambios del panel, vencimiento por género,
  aviso sin IA, gasto acotado, enteros enormes, artistas cortos por palabra entera, bloques vacíos).

## Loop kits — Revisión de seguridad ⏳ INFORME ENTREGADO, FALTA LA PRIMERA CORRIDA REAL
- Revisión de solo lectura de todo lo agregado (workflow, worker, `core/kit_*`, panel).
- Sin secretos, links de venta ni nombre de canal en los archivos a commitear; acciones fijadas por SHA (verificadas
  contra sus tags); sin `pull_request`; `permissions: contents: read`; Beats y Marca personal sin cambios.
- Arreglado: (1) la config ya no decide a dónde va una clave ni de qué archivo sale: `kit_llm.check_base_url` exige https
  y un host permitido (`api.openai.com` más la variable `KIT_API_HOSTS`), y en la nube `key_file` no se lee;
  (2) `requirements-worker.txt` con versiones exactas y hashes (desde `requirements-worker.in`) e instalación con
  `--require-hashes`. Smoke: `scripts/smoke_kit_api_hosts.py`.
- También arreglado en el código: (5) en la nube el worker descarta `stderr` y registra como máscaras los valores
  sueltos de los secretos JSON; (6) `KIT_YT_CLIENT_SECRET_JSON` ya no se pide ni se escribe, y los secretos salen del
  entorno al arrancar para que ffmpeg no los herede. Smoke: `scripts/smoke_kit_hardening.py`.
- Preparado, falta tu parte (pasos en `docs/KIT_WEEKLY.md`): (3) app de Dropbox aparte tipo "App folder"
  (`scripts/kit_dropbox_auth.py`, `tokens/dropbox_worker.json`); (4) el job usa el Environment `kit-weekly` y solo corre
  en `master`, pero hay que restringir el Environment a `master` y mover ahí los secretos.
- Sigue abierto: el token de YouTube incluye `youtube.readonly` (está en `core/youtube.py`, módulo compartido).
- Falta para cerrar la fase: los pasos manuales de (3) y (4), dry-run en Actions revisando el log, una corrida real de
  un solo video y la primera semana completa.

## Setup del canal "ey mat" en la nube ✅ CÓDIGO COMPLETADO (2026-10-13), falta cargar GitHub y pilotar
- Reutiliza la app/token de Dropbox y el proyecto OAuth de Google de Loopkits (solo cambian los nombres `BEAT_*`).
- Límite por video de Dropbox 150 → 256 MiB (`MAX_VIDEO_BYTES` en `core/beat_assets.py`).
- Modo video + carpeta `dropbox_images` del género y miniatura `auto`: las imágenes rotan como miniaturas
  (misma rotación y anti-repetición que el modo imagen). Test nuevo en `tests/test_beat_montage.py`.
- Config del canal publicada en `/type-beats/config.json` y estado inicializado (instalación nueva); copia local
  en `tokens/beat_automation.local.json`. Dry-run real: 14 jobs planificados, 0 fallos.
- Beats usa el Environment `kit-weekly` (constante `ENVIRONMENT` en `core/beat_actions.py`): reutiliza `KIT_DROPBOX_*` y `KIT_TELEGRAM_*`; `scripts/beat_secrets_sync.py` solo sube `BEAT_CHANNEL_ID`, `BEAT_YT_TOKEN_JSON` y `BEAT_CHANNELS`. Un solo canal de Beats por Environment mientras se comparta; renombrar luego.
- Pendiente: push a master, correr el script, dry-run en Actions, piloto privado y `BEAT_LIVE_ENABLED=true`.

## Alta de otro canal de Beats y conexiones independientes ✅ CÓDIGO COMPLETADO (2026-10-14)
- Workflow exclusivo de Beats: Environment `type-beats-<slug>` y secretos BEAT_* por canal.
  Sustituye el setup compartido de Beats del 2026-10-13; antes de usarlo, migrar también
  el canal existente a su Environment propio. No se modifican secretos ni código de Loopkits.
- El verificador consulta el Environment del slug; el script de carga conserva los canales
  existentes y aborta si no puede leer la lista o falla la carga de credenciales.
- Nuevo modo visual alternate en módulos core/beat_* y en el panel de Beats: alternancia
  por slots entre semanas, formato congelado por job y soporte de imagen simple.
  Canales pausados permiten preparar carpetas de video pendientes sin activar publicaciones.
- mattwyyre agregado localmente, pausado: martes/jueves/sábados a las 10:00 Buenos Aires,
  perfil público compartido, filtro de 16 tags solicitado y variantes cercanas. Análisis real
  de 1.138 tracks: 132 elegibles. Simulación local de 6 slots futuros, sin reservar estado remoto.
- Validación: suite completa de 281 tests Beats, 279 aprobados y 2 omitidos; prueba adicional
  de la rama video/miniatura en alternate aprobada (4 tests de alternancia). git diff --check correcto.
- Guía: docs/TYPE_BEATS_CHANNELS.md. Configuración privada y reportes permanecen excluidos de Git.
- Pendiente operativo: imágenes/videos/miniatura Dropbox, ID real y OAuth de YouTube al final,
  preparar Environments (incluido canal actual), publicar configuración por CAS, dry-run y piloto.
  Sin push, escrituras remotas, uploads, habilitación de producción ni cambios en marca personal.

## Recursos de mattwyyre y soporte JFIF ✅ PREPARACIÓN LOCAL COMPLETADA (2026-10-14)
- Los links compartidos se resolvieron por files_list_folder(shared_link=...)
  con la conexión de Dropbox del escritorio; sharing_get_shared_link_metadata
  no estaba autorizado. No se cambió la autorización ni se modificó Dropbox.
- Rutas asignadas al canal local pausado: 28 imágenes para fondos/miniaturas
  y 4 videos, todos aceptados por extensión/tamaño. Configuración privada excluida de Git.
- Beats admite .jfif en su catálogo y selector. La decodificación mantiene
  validación de JPEG/PNG/WebP; no se modificaron módulos de Loopkits ni marca personal.
- Validación: prueba JFIF de catálogo → video → miniatura y las 22 pruebas de render aprobadas.
  No se descargaron ni decodificaron los medios reales en esta preparación;
  la comprobación remota fue de metadata. git diff --check correcto.
- Pendiente: OAuth/ID de YouTube de mattwyyre, conexión del worker a las mismas carpetas,
  preparación de Environments, configuración remota por CAS, dry-run y piloto antes de activar.

## Activación de mattwyyre: servicios existentes y secretos por slug ✅ CÓDIGO COMPLETADO (2026-10-14)
- Sustituye la propuesta de Environments por canal: Beats conserva kit-weekly y reutiliza
  KIT_DROPBOX_* / KIT_TELEGRAM_* sin modificar esos secretos ni el funcionamiento de Loopkits.
- Cada slug selecciona BEAT_CHANNEL_ID_<SLUG> y BEAT_YT_TOKEN_JSON_<SLUG> independientes.
  El worker mantiene la comprobación del ID real de YouTube y el bind del slug remoto.
- workflow_dispatch admite channel para limitar dry-run/piloto al canal nuevo. El cron
  sigue procesando todos los slugs; no se ejecuta un piloto extra en el canal actual.
- OAuth de mattwyyre verificado contra el handle y su ID; configuración publicada pausada
  por CAS en Dropbox, conservando ey mat activo, sus campos y todo el historial existente.
- Las 28 imágenes reales descargadas temporalmente fueron decodificadas y generaron
  frames/miniaturas de prueba correctamente. No se modificaron los originales remotos.
- Validación: 284 tests Beats, 282 aprobados y 2 omitidos, incluidas 6 pruebas de aislamiento
  y filtro de canal. Sin cambios en main.py, workflows/módulos de Loopkits o marca personal.
- Pendiente: autorización explícita para transferir tokens locales a los secretos de GitHub,
  publicar workflow, incorporar slug, dry-run, piloto privado y activación del canal.
  La revisión automática rechazó la primera transferencia por requerir aprobación del payload
  y destino; se solicitó confirmación. No se transfirieron tokens ni se publicaron videos.

## Plantillas guardadas del canal para la automatización de Beats ✅ CÓDIGO COMPLETADO (2026-10-14)
- core/beat_templates.py vincula los modelos de Gestionar canales al perfil SEO del worker
  mediante use_channel_templates=true, solo para mattwyyre. Se aplica al leer, validar y guardar.
  Conserva la descripción completa y adapta {beatstars_url} a {url}; el nombre se rellena por beat.
- Plantilla de título y descripción reales publicadas en la configuración remota con el canal
  pausado durante la corrección. La aplicación seguirá compilando los cambios guardados en el
  modelo al abrir/guardar el panel; la publicación remota continúa siendo explícita.
- core/beat_metadata.py renueva únicamente snapshots pendientes sin intentos; archiva el
  snapshot anterior y conserva IDs, cuotas, intentos, archivos visuales y subidas existentes.
  Rechaza cambios durante un render. Se archivó una ficha pendiente después de terminar el lote.
- Verificación: 290 tests Beats, 288 aprobados y 2 omitidos, incluidas 4 pruebas de plantillas
  y 2 de renovación sin alterar el ledger. Sin modificaciones en Loopkits ni marca personal.
- Estado operativo previo a esta corrección: piloto privado Emboscada exitoso y DECISIÓN
  subido/programado para 2026-10-17 10:00 Buenos Aires; otros cuatro jobs siguen pendientes.
- Pendiente externo: editar la metadata de esos dos videos ya subidos. El token actual solo
  tiene upload/readonly y videos.update devolvió 403 por scopes insuficientes, sin cambios.
  Computer Use no pudo verificar la URL del navegador y detuvo la sesión; no se editaron
  mediante UI. Las próximas subidas usarán el modelo corregido al reanudar.

## Automation Hub — Fase 1: shell UI Beats (pestañas) ✅ COMPLETADA (2026-10-15)
- Panel de Beats reorganizado en `QTabWidget`: Conexiones (placeholder), Canal, SEO y tendencias, Avanzado.
- Tags de selección y SEO movidos a su pestaña; guardado local, Dropbox, simulación, output y jobs en Avanzado.
- Sin cambios de handlers ni de Loop kits/`main.py`. Docs en `docs/TYPE_BEATS_PANEL.md` y smoke en `tests/test_beat_panel.py`.
## Automation Hub — Fase 2: módulo de conexiones + pestaña Conexiones ✅ COMPLETADA (2026-10-15)
- `core/automation_status.py` (sin Qt) y `core/beat_connections_form.py`: semáforos, Conectar YouTube, Guardar Notion (`tokens/beat_secrets.json`), sync por `QProcess` y checklist.
- `scripts/beat_secrets_sync.py` incluye `BEAT_NOTION_*`. Tests: `tests/test_automation_status.py`; smoke: `scripts/smoke_automation_status.py`.
- TODO manual: `gh auth login`. Sin commit; pendiente Bugbot y security-review.

## Automation Hub — Fase 3: shell + Conexiones Loop kits ✅ COMPLETADA (2026-10-15)
- `loop_kit_panel.py` con las mismas 4 pestañas (Portada en Canal; topes/IA, Dropbox y dry-run en Avanzado).
- `core/kit_connections_form.py` y extensiones de `automation_status`: Telegram (estado y prueba), wizard Dropbox, YouTube, Notion/LLM/Image en `tokens/kit_secrets.json`, sync `QProcess` a `kit_secrets_sync.py --no-prompt`.
- Smoke `scripts/smoke_kit_panel.py`; docs en `docs/KIT_WEEKLY.md`. Sin commit; pendiente Bugbot.
## Automation Hub — Fase 4: puente informe Claude Code (SEO) ✅ COMPLETADA (2026-10-15)
- `core/seo_report_status.py` (sin Qt, reusa `beat_seo_report`/`kit_trends`) y `core/seo_report_box.py`, cableado en la pestaña SEO de Beats y Loop kits: edad, origen, errores por código, import local a `tokens/seo_reports/`, copiar schema y sugerencias de solo lectura.
- Docs en `docs/CLAUDE_SEO_REPORT.md`; smoke `scripts/smoke_seo_report_status.py`. Sin commit; pendiente Bugbot.
## Automation Hub — Fase 5: guardado unificado + checklist piloto ✅ COMPLETADA (2026-10-15)
- `core/automation_save_bar.py`: barra inferior con **Guardar y publicar**, checklist `readiness_*` e indicador de piloto (conexiones + informe SEO válido).
- Beats: el CTA guarda local y publica `/type-beats/config.json` por CAS (recarga remota si hace falta); Avanzado conserva acciones sueltas. Loop kits: el mismo CTA publica solo en Dropbox (kits + config del worker).
- Tests: `test_beat_panel_cloud.py` (cadena y conflicto CAS); smokes `smoke_kit_panel.py` y `test_beat_panel.py`. Sin commit; pendiente Bugbot.

## Automation Hub — Fase 6: asistente de alta de canal + chips ✅ COMPLETADA (2026-10-15)
- `core/channel_wizard.py`: lógica sin Qt (5 pasos, gate de activación, chips) y diálogo no modal que reusa `automation_status`, OAuth de YouTube, sync por `QProcess` y guardar y publicar de la Fase 5. Flags de sesión (secretos, config en Dropbox, dry-run) marcados por los handlers existentes.
- **Activar** solo con el checklist final en verde (config en Dropbox, secretos GH, dry-run; en Beats el dry-run de Actions se confirma a mano). Chips en la lista de Beats y en el selector de Loop kits (color + tooltip; el texto del combo no cambia).
- Smoke: `scripts/smoke_channel_wizard.py`. TODO manual: `gh auth login` y sumar el slug a `KIT_CHANNELS` en kits. Sin commit; pendiente Bugbot.

## Automation Hub — Fase 7: copy + miniaturas (solo lectura) ✅ COMPLETADA (2026-10-16)
- CTAs unificados: barra inferior **Publicar al robot**; pruebas **Probar sin subir** (simulación Beats y dry-run kits). Avanzado conserva acciones sueltas (local, Dropbox, recargar).
- Labels alineados con `main.py`: **Automatizaciones de Beats**, diálogo kits **Configuración de automatización**, recarga **Recargar desde Dropbox**.
- `SeoReportBox`: bloque **Recomendaciones de miniaturas** vía `seo_report_status.thumbnail_recommendations` (`thumbnail_suggestions` / `suggestions` del informe local o nota fija); sin autoaplicar ni cambios de render.
- Asserts de labels en `tests/test_beat_panel.py` y `scripts/smoke_kit_panel.py`. Sin commit.

## Solo Dropbox — registro de canales y merge de 3 vías ✅ CÓDIGO COMPLETADO (2026-10-18), migración pendiente de autorización
- `core/channel_kind.py` (tipo beats|loops, `spec()` con documento/Environment/secretos/lista/workflow,
  `validate_registry`), `core/cloud_registry.py` (`/automatizacion/canales.json` y `ajustes.json`, CAS)
  y `core/cloud_merge.py` (merge por campo; listas por id/slug/clave/folder).
- Beats lee y publica solo Dropbox (config + registro); plantillas en la pestaña SEO; `ChannelManager`
  eliminado. Loop kits toma los canales del registro y guarda kits/config con merge.
  `sections.py` ya no asume Beats: sin `section` es error.
- `scripts/migrate_to_cloud.py` listo (dry-run por defecto); **no se ejecutó `--apply`**.
- Smokes: `smoke_channel_kind`, `smoke_cloud_merge`, `smoke_cloud_migration` (diff vacío del config de Beats).

## Solo nube — credenciales en el llavero y GitHub Secrets ✅ CÓDIGO COMPLETADO (2026-10-18), falta la prueba manual con `tokens/` renombrado
- `core/cloud_login.py` (Dropbox PKCE → llavero `video-type-beat-generator`, `client_secret` de Google en el llavero,
  `gh auth status`), `core/gh_status.py` (`gh secret list --json name,updatedAt` / `gh variable get`, caché 60 s,
  escritura solo por stdin), `core/cloud_login_box.py` («Esta PC» en las dos pestañas Conexiones).
- `local_transport` y `kit_cloud.client()` (escritorio) leen del llavero; nunca `tokens/`. YouTube: OAuth en memoria
  (`youtube.authorize`) y subida directa al secreto del slug. Telegram/Notion/claves van directo a Secrets
  (compartidos a `kit-weekly` y cada `kit-weekly-<slug>`); la UI muestra «cargado ✓ (fecha)».
- Sync scripts con `push_channel` en memoria; la CLI se conserva. `keyring` en `requirements.txt`.
- Archivos obsoletos de `tokens/` y `config/`: ver `docs/CLOUD_CREDENTIALS.md`. Smoke: `smoke_cloud_credentials`.

## Modo Manual local (pestaña «Manual») ✅ COMPLETADO (2026-10-22)
- Vuelve el flujo local que se había borrado con el paso a solo nube: arrastrar beats (archivos o carpetas)
  y generar los videos en esta PC, sin subir nada. Beats y Loop kits (nube) no cambian.
- `core/manual_render.py` (sin Qt): canales de `config/app_config.json` + carpetas `images/`, `videos/`,
  `miniaturas/<canal>/<grupo>`; fondo Imagen o Video stock (en loop), sin repetir dentro de la tanda.
  Deja `<título>.mp4`, `.jpg` (1280x720, título opcional encima) y `.txt` (título, descripción con BPM y tono
  sacados del nombre, tags) en `Escritorio/Type Beat Videos/<canal>/`. Cancelar corta FFmpeg y no deja `.part`.
- `core/manual_panel.py`: pestaña con arrastrar/soltar, canal/grupo, plantilla de título por canal y carpeta
  de salida; preferencias en `config/manual_mode.json` (ignorado por git).
- Velocidad: foto fija a 6 fps y video stock con preset `veryfast` (beat de 3:24: imagen 23 s, video ~100 s).
- Tests: `tests/test_manual_render.py` (incluye render real corto con FFmpeg).

## Modo local en bulk con perfiles por canal (plan aprobado 2026-10-22)
Objetivo: soltar beats en `entrada/<canal>/`, revisar títulos, «Generar todo» y recibir en el Escritorio
carpetas listas para subir a mano (sin API de YouTube). Perfiles y fondos en `<Dropbox>/TypeBeat Local/`
(carpeta sincronizada, leída como disco; separada de la automatización en la nube).
- **Fase A — Perfiles por canal** ✅ COMPLETADA (2026-10-22): `core/channel_profile.py` (perfil.json: fondo,
  título ≤100, descripción, redes, hashtags, tags ≤500, título en miniatura; fondos/ y miniaturas/; aviso de
  copias en conflicto y de archivos «solo en línea»), `core/dropbox_local.py` (info.json → ~/Dropbox),
  `core/profile_editor.py` (editor con «Duplicar como…»), `core/local_migration.py` +
  `scripts/migrate_local_channels.py` (21 canales; cada grupo ≠ Principal = canal propio; copia sin borrar).
  Pestaña Manual: carpeta de canales, Editar perfil, Nuevo canal, Importar canales anteriores.
  Pendiente del usuario: importar a su Dropbox real (botón o `--apply`). Tests: `tests/test_channel_profile.py`.
- **Fase B — Títulos limpios** ✅ COMPLETADA (2026-10-22): `core/beat_title.py` separa {name} {artist} {bpm} {key} {mood} del nombre del archivo (formato BeatStars y nombres simples); bloques opcionales `[[…]]` y atajos `{bpm} BPM` / `{artist} Type Beat` que desaparecen si falta el dato; limpieza de separadores. Campo `artistas` en el perfil (escritura correcta del artista). Tabla de revisión en la pestaña Manual (título editable por beat, solo para esa tanda; «Restablecer títulos»). Tests: `tests/test_beat_title.py`.
- **Fase C — Bulk** ✅ COMPLETADA (2026-10-22): `core/bulk_queue.py` (entrada/<canal>/ → cola; saltea archivos copiándose o «solo en línea»; hecho → `hechos/`, error → `errores.txt`; un canal con problemas no frena a los demás). Salida para subir a mano: `<salida>/<fecha>/<canal>/<título>/` con `<título>.mp4`, `<título> - miniatura.jpg` y `<título>.txt` (bloques TÍTULO/DESCRIPCIÓN/TAGS; el nombre del archivo es el título porque YouTube Studio lo usa como título inicial) + `<fecha>/pendientes.csv`. Pestaña Manual con subpestañas «Arrastrar» y «Tandas por canal» (`core/manual_tab.py`, `core/bulk_panel.py`: tabla canal/beat/título editable, «Generar todo»). Tests: `tests/test_bulk_queue.py`.
- **Fase D — Velocidad del video stock** ✅ COMPLETADA (2026-10-22): `core/stock_cache.py` convierte cada video stock una vez a 1080p30 (sin B-frames, keyframe cada 2 s) en `%LOCALAPPDATA%/TypeBeat/cache` (no en Dropbox; clave ruta+tamaño+fecha; tope `cache_max_gb` en `config/manual_mode.json`, 5 GB por defecto, borra lo menos usado). Cada beat repite la caché y copia el video sin recodificar; si la caché falla, vuelve al método anterior. Medido en la PC sin NVENC (libx264), 3 beats con stock 1440p: 153 s → 61 s la primera vez → 17 s con la caché armada (≈6 s por beat de 3:24 vs 58 s). Video vs audio: < 1 cuadro de diferencia, sin saltos en el loop. Falta medir en la PC con NVIDIA. Tests: `tests/test_stock_cache.py`.
- Fuera de alcance: subir a YouTube desde lo local, render en paralelo, Shorts, cambios en la nube.

## Fase E — UI simple: Inicio, modo local en 3 pasos y guía ✅ COMPLETADA (2026-10-22)
- `core/home_screen.py`: Inicio con una sola decisión — «Crear videos ahora» (local) o «Automatizar en la nube»
  (Beats y Loop kits quedan detrás, en `core/cloud_page.py`). Armadura en `core/app_shell.py` (← Inicio, ? Guía).
- `core/local_view.py`: canal → beats → generar en una pantalla; junta arrastrar/soltar y las carpetas de entrada
  (los beats de `entrada/<canal>/` aparecen solos con 📥; aviso + «Generar todos esos canales» para el resto).
  Lo poco usado (carpetas, importar, nuevo canal, caché) pasa a ⚙ Configuración (`core/local_settings.py`).
- `core/profile_editor.py`: estilos de título listos (o «Personalizado…»), artistas y miniatura a la vista;
  descripción/redes/hashtags/tags en «Más opciones».
- `core/guide_panel.py`: guía checklist por pantalla; los pasos se tildan solos y tienen «Llevarme ahí».
  Se abre sola la primera vez (`guide_seen` en `config/manual_mode.json`).
- Se quitaron `core/manual_tab.py` y `core/bulk_panel.py`; `core/manual_panel.py` queda con piezas compartidas.
  Tests: `tests/test_local_view.py`, `tests/test_main_shell.py`.

## Fase G — Asistente «Guiame paso a paso» (local) ✅ COMPLETADA (2026-10-22)
- Se hizo antes que la F porque arma la base reusable: `core/wizard.py` (una pantalla por paso, «Atrás» /
  «Siguiente», «Paso X de N»; «Siguiente» se habilita solo y abajo dice qué falta).
- `core/assistant.py`: «¿Qué querés lograr?» → caminos: videos para un canal (canal con vista previa de fondos →
  beats → títulos → generar → listo + cómo subir a YouTube), videos para varios canales (carpetas de entrada →
  títulos → generar → resumen) y crear un canal nuevo (nombre → copiar estilo → imagen/video → estilo de título →
  fondos, se tilda solo → «Hacer videos para este canal»). «Automatizar en la nube» lleva a la sección nube.
- Botón «🧭 Guiame paso a paso» en Inicio y en «Crear videos ahora». Reusa `LocalWorker`, perfiles y cola.
  Tests: `tests/test_assistant.py`.

## Fase F — Nube en modo asistente ✅ COMPLETADA (2026-10-22)
- `core/cloud_assistant.py`: camino «Automatizar un canal en la nube» del asistente (`core/wizard.py`): Beats o
  Loop kits → conectar esta PC (el mismo `CloudLoginBox`, adentro del asistente) → elegir el canal → credenciales
  del robot (YouTube, Dropbox worker, Telegram en kits) → «Publicar al robot». Cada paso con luces del checklist
  real (`readiness_beats` / `readiness_kits`, mismos requisitos que `automation_save_bar`); los botones llevan a la
  pestaña exacta con un aviso «← Volver al asistente» que retoma donde estaba.
- `core/cloud_page.py`: «Mostrar opciones avanzadas» (oculta «SEO y tendencias» y «Avanzado»; `cloud_advanced` en
  `config/manual_mode.json`), estado real (`readiness()`) y guía que se tilda sola.
- Conexiones de Beats con scroll (antes se aplastaba). Sin cambios en cómo trabaja el robot.
  Tests: `tests/test_cloud_page.py`.
- Pendiente del usuario para usar la nube: conectar Dropbox y GitHub (`gh auth login`) en esta PC y correr la
  migración `scripts/migrate_to_cloud.py --apply` (falta `/automatizacion/canales.json`).

## Fase H — Conexiones guiadas ✅ COMPLETADA (2026-10-22)
- `core/connections_view.py`: pantalla «🔌 Conexiones» (botón propio en Inicio) con tarjetas y luces: necesarias
  para la nube (Dropbox esta PC, GitHub, Google/YouTube, Dropbox del robot, Preparar la nube) y opcionales
  (Telegram —obligatorio solo para Loop kits—, Notion, IA). Para crear videos en esta PC no hace falta ninguna.
- `core/connection_steps.py`: un mini asistente por conexión (`core/wizard.py`) con links y explicación:
  Dropbox (App key → autorizar → código → llavero), GitHub (instalar GitHub CLI con winget previa confirmación,
  o link; abrir `gh auth login` en una consola; se tilda solo), Google (pasos de Google Cloud + importar el JSON;
  ofrece el `config/client_secret.json` viejo si existe), Dropbox del robot (código nuevo → GitHub Secrets),
  Telegram (con «Probar»), Notion, IA, y «Preparar la nube» (vista previa de `migrate_to_cloud.build` → aplicar).
  Guarda con lo existente (`cloud_login`, `automation_status`); los valores nunca van como argumento ni a disco.
- Tests: `tests/test_connections.py`.

## Fase I — Mis canales automatizados ✅ COMPLETADA (2026-10-22)
- `core/my_channels.py`: pantalla simple con una tarjeta por canal (botón azul de Inicio). Beats: interruptor
  Activa/Pausada, horario en palabras («Lun, Jue · 18:00») con «Cambiar horario» (días + hora), salud en frase
  («Faltan 4 de 5 pasos para publicar» / «✔ Listo») con «Arreglar» (abre el asistente de alta del canal), «Quitar»,
  «+ Agregar canal» y un solo «Guardar cambios» que usa el guardado del panel (`save_and_publish`: CAS + merge).
  Loop kits: salud y «Editar horario y estilo» (abre su pestaña en esa automatización; el robot de kits no tiene
  «pausa», así que no se muestra un interruptor que no haría nada). Sin Dropbox o sin «Preparar la nube», explica y
  lleva a Conexiones. Las pestañas técnicas quedan en «Modo avanzado».
- La ventana se mudó a `core/main_window.py` (`main.py` queda como punto de entrada, más chico).
- Tests: `tests/test_my_channels.py`.

## Mis canales — Loop kits editables y «Editar todo» ✅ (2026-10-23)
- `core/kit_manage.py`: activo/pausado y día de cada kit en la variable `KIT_CHANNELS` (lo que de verdad decide qué
  publica el robot); «Quitar» lo saca de esa lista y del índice `channels.json` (kits, config y secretos quedan:
  se puede recrear). El canal por defecto se puede pausar, no quitar.
- `core/kit_channel.parse_schedule`: `-` = ningún canal (antes no había forma de pausar todo).
- `core/my_channels.py`: tarjetas de kits con Activa/Pausada, día, Quitar (con Deshacer) y «Editar todo»; Beats con
  «Editar todo» (pestaña completa con el canal elegido). Todo se aplica con el mismo «Guardar cambios».
  Tests: `tests/test_kit_manage.py`.

## Fase J1 — Editor de estilo de video y miniatura (local) ✅ COMPLETADA (2026-10-23)
- `core/style.py`: estilo por canal en `perfil.json` → `estilo` (sin estilo, sale como antes). Video: encuadre
  (llenar / centrado con fondo difuminado), oscurecer, tinte, grano, título sobre el video (arriba/centro/abajo),
  logo (`canales/<canal>/logo.png`), zoom lento (imagen fija) y fundido. Miniatura: plantilla (solo imagen / franja /
  título grande / logo), fuente (Oswald y Courier Prime incluidas; Arial e Impact de Windows), color, tamaño,
  contorno y origen (fondo / carpeta miniaturas / cuadro del video). 5 estilos listos: Limpio, Franja oscura,
  Título grande, Neón, Cine.
- `core/manual_render.py` usa el estilo; video stock sin nada encima sigue con copia rápida; con capa (título,
  oscurecer, logo, fundido) se procesa (~14 s por minuto de beat). Caché de stock separa el encuadre difuminado.
- `core/style_editor.py`: editor con vista previa en vivo y «Probar con un beat (10 s)»; se abre desde el perfil del
  canal («🎨 Estilo de video y miniatura…»).
- Medido (60 s de beat, PC sin NVENC): imagen 3,5 s; + grano/tinte 4,4 s; + zoom 6,2 s; video stock 1,8 s;
  + título/oscurecer 14,5 s; difuminado: la primera vez arma su caché (~86 s con un stock 1440p de 3 min).
- Encuadre «Centrado con barras» ✅ (2026-10-24): foto recortada al alto completo entre dos barras de igual ancho
  (`barras` 8–32 % por lado, `barras_color`), igual en video y miniatura; oscurecer/tinte no tocan las barras; el
  zoom las vuelve a tapar; la caché de stock usa la clave `barras:<%>:<hex>`.
- Tests: `tests/test_style.py`. Siguen: J2 (mismo estilo en el robot de Beats) y J3 (portadas de Loop kits).

## Dropbox ordenado — todo en una carpeta ✅ COMPLETADA (2026-10-23)
- Todo lo de la app (datos que usa el robot + contenido del usuario) vive en `/Soft Projects/Type Beat Generator/`
  (`datos/`, `contenido/`, `_archivo/`). Rutas en `core/dropbox_layout.py`; detalle en `docs/DROPBOX_LAYOUT.md`.
- Se movieron `/automatizacion`, `/type-beats`, `/loop_kits/_automation`, `/loop_kits_state`, `/loop_kits/_referencias`,
  los fondos y miniaturas de «ey mat» y la copia vieja del código (a `_archivo/`).
- Rutas viejas guardadas dentro de los JSON se traducen al leer; quedan con la ruta nueva al volver a guardarse.
- Modo local: usa `<Dropbox>/Soft Projects/Type Beat Generator/contenido` si la PC lo sincroniza; si no, `TypeBeat Local`.
- Tests: `tests/test_dropbox_layout.py`.

## Distribución semanal — asistente de Beats ✅ COMPLETADA (2026-10-23)
- Guía de dos pasos desde Mis canales y el panel avanzado: proteger horarios
  existentes, elegir 1–7 videos semanales, recomendar según cantidad de canales,
  prioridad y capacidad, y revisar la carga de lunes a domingo antes de aplicar.
- Lógica pura en `core/beat_distribution.py`, UI en `core/beat_distribution_dialog.py`;
  equilibrio de carga y separación de días, calendario fijo/pausado intacto,
  rechazo de propuestas imposibles y de aplicación sobre un borrador cambiado.
- Aplicación solo al borrador, luego guardado CAS existente de Dropbox. Sin
  cambios en `main.py`, uploader, workflows ni producción. No reprograma jobs
  anteriores ni videos ya subidos. Reservas externas y tope son por propuesta,
  no coordinación automática entre workers ni nuevos límites persistidos.
- Verificación oficial de cuota: 100 llamadas diarias predeterminadas a insert
  por proyecto según Google; cuota efectiva pendiente de comprobar en Cloud.
  Se conserva el presupuesto local de seis intentos y se aclara su origen en UI.
  Guía incluye límites de contenido repetitivo/spam, sin promesas contra bloqueos.
- Nueve pruebas nuevas con 400 combinaciones contrastadas con un criterio de
  factibilidad independiente, cancelación, borrador obsoleto y round-trip CAS
  sobre Dropbox falso. UI renderizada y revisada con 15 canales; sintaxis y
  whitespace correctos. Regresión offline: 94 aprobadas (79 de planificación/UI
  y 15 del adaptador Dropbox), con GitHub/llavero aislados mediante dobles.
  Detalles y fuentes: `docs/TYPE_BEATS_DISTRIBUTION.md`.

## Revisión general de bugs y seguridad ✅ COMPLETADA (2026-10-23)
- Transporte HTTPS común para IA/Telegram de Loop kits: sin redirecciones/proxies,
  respuestas acotadas y descarga de imágenes por hosts permitidos, sin reenviar claves.
- Upload compartido conserva el ID si falla la miniatura; tandas locales sobreviven
  a fallos de archivo/CSV/log, protegen celdas CSV y manejan nombres reservados Windows.
- Validación finita de caché y gasto de IA; saldo corrupto bloquea nuevas llamadas;
  ffprobe con timeout. `tzdata` declarado para el escritorio y pruebas Qt excluidas
  de la suite del worker, verificada con PyQt prohibido.
- Recorrido de Inicio, local, Mis canales, Conexiones y asistente: corregidos textos
  cortados con guía abierta, tarjetas y scroll, también a 900 × 620.
- 19 regresiones nuevas, suite completa offline de 468 pruebas (466 aprobadas y
  dos checks optativos verificados por separado), 257 pruebas del worker con dos
  checks FFmpeg reales y 31 smokes compartidos/Loop kits aprobados. Sin servicios
  reales ni cambios de configuración/secretos remotos. `main.py` sin cambios.
- Hallazgos, verificación y límites: `docs/APP_REVIEW_2026_10_23.md`.
  Commit y push solicitados por el usuario para el cierre de esta fase.

## BeatStars en el modo manual local (2026-10-24)

Objetivo: sumar beats propios por tags y cantidad a la creación manual, con
historial global de esta instalación y enlace por video. Preview público;
historial desde esta función, sin reconstruir descargas previas ni tocar los
estados de automatización. Una fase por sesión. Migración SQL: no.

### Fase 1 — Motor, historial y archivos asociados ✅ COMPLETADA

- `core/manual_beatstars.py`: servicio sin Qt con búsqueda por tags exactos
  (cualquiera/todos), selección de 1–100 IDs, exclusión por miembro/track y
  repetición explícita; errores parciales y cancelación conservan éxitos previos.
- `core/manual_beatstars_store.py`: JSON local versionado y atómico, bloqueo del
  SO entre procesos y journal de publicación. Recupera paquetes completos sin
  volver a descargarlos; revierte incompletos; conflictos/corrupción frenan la
  operación sin reinicializar el historial ni borrar archivos modificados.
- `core/manual_beatstars_media.py`: validación y M4A/AAC local; AAC compatible se
  copia, otros codecs se convierten. FFmpeg solo recibe archivos locales y puede
  cancelarse. Cada audio tiene `.beatstars.json` y `.beatstars.txt`, con ID estable
  y URL pública; sin URLs HLS temporales. Publicación sin reemplazar archivos.
- Hooks opcionales de cancelación en catálogo, resolver y HTTP/HLS, manteniendo
  sus contratos predeterminados. Sin fallback a Dropbox, login ni dependencias
  nuevas. `main.py`, UI y render manual sin cambios funcionales en esta fase.
- 27 pruebas nuevas offline aprobadas, incluidas dos verificaciones reales con
  audio sintético y FFmpeg: HLS/AAC → M4A sin recodificar y WAV → M4A/AAC.
- Regresión conjunta: 378 pruebas ejecutadas, 376 aprobadas y dos omitidas,
  sin fallos (BeatStars, motor nuevo, render manual, bulk y vista local).
  GitHub/llavero aislados por prueba; TEMP/TMP dentro del workspace por permisos
  del sandbox. Sin pytest instalado: runner unittest con dobles de credenciales.
- Revisión local del diff: corregido fsync de archivos en Windows, fallos al
  revertir paquetes detienen la tanda, colisiones no reemplazan archivos ajenos,
  historial con versión inválida o demasiado grande falla explícitamente.
  Bugbot local no disponible; revisión propia, sin afirmar revisión independiente.
- Uso, API, recuperación y límites: `docs/MANUAL_BEATSTARS.md`. Prueba contra
  BeatStars real pendiente de autorización; no se descargaron beats reales.

### Fase 2 — Diálogo y conexión con la pantalla manual ✅ COMPLETADA (2026-10-24)

- Botón «Descargar desde BeatStars…» junto a las entradas actuales. Perfil y
  filtros recordados, cantidad 1–100 (10 inicial), cualquiera/todos, tabla con
  título/tags/enlace/estado y opción de incluir descargados.
- Worker Qt con progreso, cancelación y cierre seguro; capturar canal/destino,
  impedir cambios incompatibles y sumar únicamente paquetes completos a la
  entrada/tabla. No iniciar generación automáticamente. Pruebas Qt offscreen.
- `core/manual_beatstars_dialog.py` y `core/manual_beatstars_task.py`: selección
  hasta la cantidad pedida, resultados inválidos al cambiar filtros, progreso y
  errores traducidos. Perfil/filtros en `manual_mode.json`; perfil local inicial
  leído sin modificar automatizaciones. Apertura de enlaces solo por doble clic.
- Canal/destino congelados; controles incompatibles bloqueados. Cancelar conserva
  éxitos; Escape/cerrar difiere el cierre hasta que termine el hilo. `LocalView`
  y `core/main_window.py` coordinan también el cierre de la app sin destruir un
  worker activo. No se agrandó `main.py` ni se modificó el motor de la fase 1.
- Scroll vertical local y acciones en dos filas para conservar 900 × 620 con la
  guía abierta; capturas inspeccionadas, sin scroll horizontal. Formulario del
  diálogo legible también con resúmenes de error y en tamaño 650 × 500.
- 24 pruebas nuevas: Qt offscreen, selección/filtros, errores/cancelación/cierre,
  preferencias y canal capturado, más UI → motor real con HTTP y medios falsos,
  incorporación a la tabla y exclusión al reabrir. Regresión seleccionada: 114
  pruebas aprobadas, sin omisiones ni fallos (motor, UI, render manual, bulk,
  shell, layout, revisión general y asistente). GitHub/llavero aislados por prueba.
- Revisión propia: cierre diferido y sin reentrada al cerrar un diálogo inactivo,
  resultados tardíos descartados al cancelar búsquedas, errores sin detalles de
  excepciones internas, controles sin recortes al mostrar errores. Bugbot local
  no disponible; no se afirma revisión independiente.
- Migración SQL: no. Sin red real, credenciales ni publicación. La fase 3 sigue
  pendiente para el TXT final de videos y movimiento conjunto de sidecars.

### Fase 3 — Enlaces por video y movimiento de tandas ✅ COMPLETADA (2026-10-24)

- Leer metadata del audio para preservar título original y URL aunque se edite
  el título del video; habilitar `{beatstars_url}` y bloque BEATSTARS en TXT final.
- Mover sidecars junto al audio a `hechos`, conservando asociaciones ante
  colisiones. Audios sin metadata mantienen su comportamiento actual.
- Render sintético corto y validación integral de reinicio, repetición y enlaces;
  prueba live opcional autorizada. Actualizar documentación y cerrar con commit.
- `core/manual_beatstars_files.py`: lectura acotada y esquema/URL validados;
  tamaño/SHA-256 verificados por el worker de render. Metadata dañada o ajena
  produce error por beat, sin contaminar los demás. Vista previa sin hashing en Qt.
- Helpers manuales con metadata opcional: título original para nombre, artista,
  BPM, tono y tags del perfil, sin prefijos TK ni sufijos de archivo. Título editado
  conserva identidad y URL. `{beatstars_url}` rellena la descripción y un bloque
  BEATSTARS queda siempre en el TXT si hay enlace, sin editar perfiles existentes.
- Audio y archivos asociados se archivan con el mismo basename; colisiones de
  cualquiera de los tres componentes reservan un sufijo para todo el paquete.
  Movimientos sin sobrescritura, reversión ante errores y copia temporal segura
  si el destino está en otra unidad. Sin metadata, formato y flujo anteriores.
- Recuperación de historial pendiente también reconoce paquetes completos en
  `hechos`, incluyendo colisiones, sin volver a descargarlos. Archivos repartidos
  o modificados detienen la recuperación antes de borrar el audio original.
- 24 pruebas nuevas; prueba integral Qt con motor y FFmpeg reales, audio sintético
  y HTTP falso: descarga → título editado → MP4/miniatura/TXT con URL → archivado
  con colisión → reutilización → exclusión al reabrir desde otro canal.
  Perfil original intacto; CSV de pendientes, duración y miniatura comprobados.
- Regresión seleccionada: 178 pruebas aprobadas, sin fallos ni omisiones, incluyendo
  las fases anteriores, render/bulk/local, shell/layout/asistente, perfiles,
  estilos, caché y títulos. GitHub/llavero falsos por prueba y temporales aislados.
- Revisión propia del diff y escenarios de fallo; Bugbot local no disponible,
  sin revisión independiente. Migración SQL: no. `main.py` sin cambios. Las tres
  fases de código quedan completas; compatibilidad live de BeatStars pendiente
  de una prueba opcional autorizada, sin audios reales ni publicaciones en esta sesión.

### Revisión de bugs y descarga real ✅ COMPLETADA (2026-10-24)

- Prueba live autorizada por el usuario: catálogo `matwyre` de 1.139 beats y
  descarga pública real de `TK18425328` (New York). M4A/AAC de 161,724082 s y
  4.203.887 bytes, duración, SHA-256 y decodificación completa verificados.
- Reinicio del diálogo/servicio con otro canal e historial compartido de prueba:
  tag `BAD BUNNY` ofrece 58 candidatos; al incluir descargados, 59. El beat
  descargado solo reaparece con la opción explícita y una selección anterior se
  omite antes de volver a pedir el audio.
- Render manual del preview completo: MP4 H.264/AAC 1920 × 1080, miniatura
  1280 × 720 y TXT con enlace correcto pese al título editado. Movimiento a
  `hechos` y metadata/enlace/tamaño/hash comprobados. Historial, canal y artefactos
  de prueba aislados; no se alteró la configuración ni el historial habitual.
- Corregidos dos bugs reproducidos: limpieza de temporales que ocultaba un
  fallo fatal del historial y permitía continuar la tanda; límite de lectura
  de metadata insuficiente para Unicode válido (ahora 32 KiB, todavía acotado).
- Regresión amplia inicial: 426 pruebas, 424 aprobadas y 2 smokes opcionales
  omitidos. Tras corregir: 111 pruebas manuales aprobadas, sin omisiones,
  incluyendo tres nuevas de regresión. GitHub/llavero aislados por prueba.
- Revisión propia y `git diff --check`, sin Bugbot local ni revisión independiente.
  Migración SQL: no. Sin push ni publicaciones. Evidencia y límites en
  `docs/BEATSTARS_LIVE_REVIEW_2026_10_24.md`; compatibilidad real comprobada para
  este beat y el catálogo en esta fecha, sin garantizar todos los previews.

### Link corto, BPM/tono y un info.txt por tanda ✅ COMPLETADA (2026-10-24)

- Descarga: el JSON del beat suma short_url (bsta.rs, vía ShareLinks, sin frenar la descarga si falla), pm y key
  (del título). El .beatstars.txt guarda el link corto y el hash de recuperación usa ese texto; paquetes anteriores siguen válidos.
- Generación: videos y miniaturas de la tanda juntos en <salida>/<fecha>/<canal>/ y un único info.txt por tanda
  (archivo, BPM, tono, link, TÍTULO/DESCRIPCIÓN/TAGS). Etiquetas del beat (≤500 caracteres); sin metadata, las del perfil.
  
ender_beat(flat=True); sin lat conserva la carpeta por título (vista previa de estilos). main.py sin cambios.
- Guía: docs/MANUAL_BEATSTARS.md. Pruebas nuevas en 	est_manual_beatstars_files.py y flujo/render actualizados.

## Loop kits — Portada sin IA cuando falla la API de imágenes ✅ COMPLETADA (2026-10-31)

- Causa: con `cover_mode` `auto`/`template` los kits sin imágenes propias entran a la cola; si la API
  fallaba (sin saldo en OpenAI) no había imagen manual de respaldo y cada video terminaba en `KitSkip('cover')`.
- `kit_art.free_background`: imagen del género desenfocada (fondos de plantilla o referencias, con la misma
  rotación) y, si no hay, degradado con los colores del género. `for_cover` la usa cuando no hay portada.
- El aviso de Telegram por fallo de la IA sale una vez por corrida (antes, uno por video).
- Pruebas: `tests/test_kit_free_cover.py`; smokes de kit_art, plantilla, cableado, semanal y simulación OK.
- Pendiente del diagnóstico (próximas fases): motivo legible en Telegram de Beats, liberar el día de una
  subida fallida que no llegó a YouTube y aviso de token de YouTube vencido.
## Beats — Motivo legible de cada fallo en Telegram ✅ COMPLETADA (2026-10-31)

- Antes Telegram solo mandaba contadores (`failed: 1`) y los errores se tragaban sin rastro.
- `core/beat_reasons.py`: `classify` da un código fijo (token vencido, cuota, Dropbox, BeatStars,
  render, red, horario vencido, miniatura...) sin usar el texto del error; `note` los cuenta en
  `summary['reasons']` y `lines` arma la sección «Motivos» del mensaje.
- Cableado en `run_daily` (calendario, trabajos, corrida), `publish` (`on_error`: subida ambigua,
  recibo, miniatura) y el arranque de `beat_worker`.
- Pruebas: `tests/test_beat_reasons.py` y casos nuevos en `tests/test_beat_daily.py`.
- Pendiente: liberar el día de una subida fallida que no llegó a YouTube; aviso de token vencido.

## Beats — Liberar subidas perdidas ✅ COMPLETADA (2026-10-31)

- Antes una subida con resultado desconocido dejaba el día vacío y, por `repeat_ready`, el beat
  bloqueado para siempre (cada fallo achicaba el catálogo usable).
- `core/beat_lost.py` + `BeatState.release_lost`: con el calendario de YouTube, libera los trabajos
  con intento de más de 12 h, día libre, título ausente en el canal y lista que cubre el intento.
  Pasan a `cancelled` + `lost: true`; el esquema acepta otro trabajo en ese horario y el
  planificador lo vuelve a llenar. El cupo no se devuelve. Contador `released` en Telegram.
- Pruebas: `tests/test_beat_lost.py` (punta a punta, período de gracia, título y día ocupados,
  lista cortada, esquema).
- Pendiente: aviso de token de YouTube vencido.

## Beats y Loop kits — Aviso de permiso de YouTube vencido ✅ COMPLETADA (2026-10-31)

- `beat_reasons.ACTIONS` y `action_lines`: los motivos que piden intervención (token vencido o
  inválido, permiso de otro canal, 403) abren el mensaje con «ACCIÓN NECESARIA» y los pasos para
  reconectar (y el aviso de «En producción» si vence cada 7 días).
- `kit_notify.alert` suma los mismos pasos en las alertas de Loop kits.
- El mensaje de Beats lleva `[slug]` del canal (validado) para distinguir canales en un mismo chat.
- Pruebas en `tests/test_beat_reasons.py` y `tests/test_beat_daily.py`.
- Cierra los 4 puntos del diagnóstico del 2026-10-31. Queda proponer la fase de simplificación del flujo
  (canal → BeatStars → estilo → cronograma → automático).

## Beats — Canal sin config queda en pausa ✅ COMPLETADA (2026-10-31)

- Diagnóstico real: mattwyyre falla todos los días desde el 24/10 con `channel_missing_in_config`. Está en
  `BEAT_CHANNELS` y en el registro (pausado), pero la mudanza de Dropbox del 23/10 dejó la config de Beats
  solo con ey mat (sin días, carpetas ni ID de YouTube de mattwyyre).
- `beat_worker` y `run_daily`: un canal sin config cuenta como `blocked` (en pausa), la corrida sale en verde y
  Telegram abre con «ACCIÓN NECESARIA» y los pasos de Mis canales → «Arreglar».
- Pruebas en `tests/test_beat_daily.py`.
- Pendiente del usuario: reconfigurar mattwyyre desde Mis canales y probar sin subir antes de activarlo.

## Loop kits — Kits nuevos entran solos a la rueda ✅ COMPLETADA (2026-11-01)

- `core/kit_autoadd.py`: en cada corrida, las carpetas con loops de las categorías del canal que no están en su
  `kits.json` entran con el link del canal. Género: el único del canal, o el que se llama como la categoría; si no,
  queda afuera y Telegram avisa. Sin link en el canal no entra nadie. Copias ` (N)`, carpetas `_` y kits ya
  cargados (aunque estén apagados) no se tocan.
- `kit_week.open_week(channel_link=…)` los suma en memoria; `run_kit_weekly.save_new_kits` los anota en el
  `kits.json` del canal por CAS (relee, agrega solo lo que falta, reintenta). Si falla, salen igual y se reintenta
  la próxima corrida. `--dry-run` no escribe.
- Pruebas: `tests/test_kit_autoadd.py`. Doc: `docs/KIT_WEEKLY.md`.

## Beats — Reconfigurar y activar mattwyyre ✅ COMPLETADA (2026-11-02)

- Canal verificado por el handle público y su ID de YouTube; configuración remota reconstruida.
- Activación explícita del usuario: lunes, miércoles y viernes a las 10:00 Buenos Aires.
  Registro, config del worker y `BEAT_CHANNELS` habilitados; secretos existentes por slug conservados.
- `core/beat_latin_seo.py`: variación determinista por tags de Latin Trap, Reggaeton y Trap/R&B,
  con artistas del nicho solicitado y soporte Reggaeton R&B cuando el tag corresponda.
  Descripción aportada por el usuario, enlace del track, BPM/tono cuando estén en el nombre;
  sin enlaces ficticios de similares. Plantillas recompilables desde el panel.
- Catálogo público: 1.142 beats, 119 coincidencias; todos los snapshots generados y revalidados.
  18 imágenes JFIF del canal verificadas y copiadas a Dropbox para el worker, imagen fija sin texto.
- Cuatro reservas de octubre vencidas y sin intentos canceladas con respaldo previo; historial de
  las dos subidas anteriores, cuotas y demás canales preservados.
- Pruebas del worker: 315, OK local (2 omitidas); controles remotos pasaron en la segunda corrida.
  Se actualizaron dos expectativas antiguas para el aviso de inicio y las pruebas nuevas usan
  unittest, disponible en el worker. Normalización de ZWJ en títulos con emojis del catálogo real.
- CLI real `--dry-run` sobre Dropbox: planned=6; failed/expired/unknown/orphan/blocked=0.
  No se subieron videos en esta sesión; la autorización OAuth de subida se comprobará en la corrida real.
- Código y configuración publicados. Respaldos privados en `tokens/` (fuera de Git).

### mattwyyre — Primera programación real ✅ COMPLETADA (2026-11-02)

- Solicitud explícita: programar respetando los videos ya agendados.
- Corrida real `41546530152` verificada en verde: planned=1, uploaded=1;
  failed/unknown/orphan/calendar_unavailable/expired/thumbnail_failed=0.
- YouTube ya ocupaba los demás días del cronograma en la ventana de 14 días.
  Nuevo video: `(FREE) Mora x Omar Courtz - "REAL ONE" | Latin Trap Type Beat 2026`,
  `fhrwzRvXNaY`, programado para el lunes 16/11/2026 a las 10:00 Buenos Aires.
- OAuth y destino verificados por la corrida real. Se canceló únicamente nuestra corrida
  redundante pendiente `41546615491` al detectar la ejecución del mismo canal ya activa.
- Subida de la tanda completa habilitada temporalmente y después restaurada al escalonado
  normal; sin cambios en los videos previamente programados. Respaldos privados en tokens/.


## Beats y Loops — Diez intentos diarios compartidos ✅ COMPLETADA (2026-11-03)

- Autorizado por el usuario: subir el tope de seis a diez, compartido entre todas
  las automatizaciones de Beats y Loops; mantener calendarios y anticipación de subidas.
- `core/upload_budget.py`: contador en `datos/automatizacion/upload_budget.json`,
  reservas CAS antes de insertar, día del Pacífico, sin devolución ante fallos y sin
  reinicialización automática si falta o se corrompe. Reintentos de reserva idempotentes.
- Workers diario y semanal conectados al contador; fallback privado de kits consume
  otro intento. Límite del canal: pausa persistente de 24 horas y fin de su corrida;
  los demás canales pueden seguir. Pendientes y recibos anteriores se conservan.
- Esquema y UI de Beats pasan a diez conservando el historial. El contador histórico
  de Beats sigue usando Buenos Aires; su saldo visible no incluye los intentos de Loops.
- Integrados los cambios recientes de master, incluidos títulos y subidas escalonadas;
  sin cambios en main.py, horarios de canales, tokens ni cuota del proyecto Google.
- Contador remoto creado y leído de vuelta: límite diez. Por transición conservadora,
  el día de activación queda reservado; diez intentos nuevos desde 2026-11-04 05:00 Argentina.
- Validación específica: 25 pruebas offline aprobadas (contador y calendario de kits).
  Regresión de 166 pruebas: 165 aprobadas inicialmente; corregido el fixture del
  caso de subidas escalonadas y repetido su grupo (4 aprobadas). Sin fallos pendientes.
  Compilación y revisión de whitespace aprobadas. Guía: `docs/UPLOAD_BUDGET.md`.
- Sin videos subidos ni corridas de publicación iniciadas durante esta fase.


## Lovesickk — Corregir bloqueo por corazón en nombre del beat ✅ COMPLETADA (2026-11-03)

- Causa reproducida con el pendiente TK17125660: `Nevermind <3` fallaba con
  `seo_text_invalid` antes de renderizar o reservar un intento de subida.
- Normalización exclusiva del título del catálogo: `<3` → `♥`, limpieza de
  `<>{}` y ZWJ. Informes externos, tags y plantillas conservan su validación estricta.
- El pendiente se prepara como `(FREE) MELODIC R&B TYPE BEAT - "Nevermind ♥"`.
  Sin cambios de horarios, configuración remota, reservas ni historial.
- Telegram ahora explica los textos SEO inválidos. Pruebas de regresión cubren
  corazón, caracteres de marcado, replay del snapshot y rechazo de controles/vacíos.
- Validados los 90 beats elegibles del catálogo disponible (1.147 beats).
  Simulación con config/estado/imagenes reales: eligible=1, failed=0, uploaded=0;
  revisiones de config y estado remoto sin cambios. No se subieron videos.
- Control del worker sobre copia aislada de los cambios de esta fase: 329 pruebas,
  OK (2 omitidas). Los cambios en curso de otros canales no forman parte del arreglo.

## Canal sad melodic — Preparar automatización de imagen fija ✅ COMPLETADA (2026-11-08)

- Perfil local `docs/sad-melodic.channel.json`, en pausa, para el canal indicado por el usuario:
  `UCE-BtAOt98IH0hTc4ceuYsQ`. Clave interna provisional `sad-melodic`.
- Horario solicitado: todos los días a las 20:00 Argentina (UTC-3).
- Selección OR por tags exactos: juice wrld, iann dior, the kid laroi, sad beat;
  ignora mayúsculas y espacios externos, sin ampliar el filtro a géneros vecinos.
- Modo SEO `sad_melodic_v1`: artistas de los tags reales, prefijo Sad solo cuando corresponde,
  nombre limpio, descripción en inglés con enlace individual, BPM/tono disponibles y hashtags.
  Sin enlaces, datos de contacto ni créditos de terceros inventados. Compatible con snapshots,
  repetición del beat y compilación de plantillas del canal.
- Imagen fija completa sin texto, bandas negras según proporción; YouTube usa un cuadro del video
  como miniatura, sin carpeta ni diseño de portada separado. Reutiliza el render existente.
- Validación: 86 pruebas aprobadas (nuevo perfil/SEO, selección, snapshots, plantillas,
  composición, SEO melódico y planificación). main.py sin cambios.
- Guía: `docs/SAD_MELODIC_SETUP.md`. Pendiente para la siguiente fase: imágenes del usuario,
  registro/configuración remotos, conexión OAuth del canal, revisión del render y activación.
  No hubo descargas, cambios remotos ni subidas de videos en esta fase de preparación.

## Canal sad melodic — Incorporar imágenes del usuario ✅ COMPLETADA (2026-11-08)

- Recibidas 30 imágenes JFIF desde `C:\Users\matia\Downloads\fondos`.
- Todas decodifican y cumplen los límites del render; composición individual verificada.
- Copiadas sin alterar a la carpeta local sincronizada de Dropbox:
  `/Soft Projects/Type Beat Generator/contenido/canales/sad-melodic/fondos`.
  Integridad de las 30 copias verificada con SHA-256; originales preservados.
- Perfil actualizado con `dropbox_images.sad`; sigue en pausa, mismo canal y horario diario 20:00 Argentina.
- Vista previa real de 3 s con silencio, H.264 1920×1080 y JPG de la misma composición;
  sin texto añadido ni recorte. Algunos originales contienen iconos sociales incrustados.
- Validación: 11 pruebas aprobadas (perfil sad, JFIF y ajustes de imagen), más composición
  de las 30 imágenes y render FFmpeg; inspección visual de la hoja de contacto y composición.
- Medios y vista previa fuera de Git. No se subieron videos ni se activó la publicación.
- Pendiente: verificar sincronización remota, incorporar perfil al registro/worker,
  conectar y verificar OAuth de YouTube y simular el catálogo real antes de activar.

## Canal sad melodic — Franjas negras constantes ✅ COMPLETADA (2026-11-08)

- Pedido del usuario: conservar siempre el mismo ancho lateral y la imagen centrada.
- Perfil cambiado a `image_fit=fixed_bars`: 344 px negros a cada lado del cuadro 1920×1080,
  área central 1232×1080, escalado proporcional y recorte centrado sin deformar los originales.
- Mismo encuadre para fondo y miniatura; regenerada e inspeccionada la vista previa local.
- Validación: 10 pruebas aprobadas, incluyendo distintas proporciones, simetría del recorte
  y coincidencia de la composición del video con la miniatura. Render de prueba FFmpeg OK.
- Sin cambios remotos ni publicación; el canal continúa en pausa.

## wavybeatz — Activar automatización diaria ✅ COMPLETADA (2026-11-08)

- Autorización explícita del usuario para activar el canal. OAuth completado y verificado:
  wavybeatz, `UCE-BtAOt98IH0hTc4ceuYsQ`; clave interna `sad-melodic`.
- 30 JFIF cargados directamente al Dropbox visible para el worker y descargados de vuelta
  para comparar byte por byte. La copia sincronizada local no era visible para este cliente.
- Catálogo real: 1.151 beats, 549 elegibles por los cuatro tags OR exactos del usuario;
  549 snapshots SEO generados y revalidados sin fallos.
- Perfil y registro remotos activados; secretos propios en kit-weekly y slug agregado
  a BEAT_CHANNELS preservando los otros doce canales, sus credenciales y calendarios.
- Todos los días a las 20:00 Argentina, imagen fija con franjas constantes de 344 px por lado,
  sin miniatura separada. Escalonado de subidas 2–4 días y cupo compartido conservados.
- Validación: 398 pruebas del worker OK local (2 omitidas) y revisión remota aprobada;
  CLI real --dry-run --include-paused: planned=14, eligible=4, sin fallos.
- Primera corrida real `42492174737` completada con éxito: planned=14, uploaded=4;
  failed/unknown/orphan/expired/blocked/budget/calendar_unavailable/thumbnail_failed=0.
- Primeros videos programados a las 20:00 Argentina: 08/11 ZFZhrroc2jc,
  09/11 QOUQziC3YzQ, 10/11 IBhEfNGIks8 y 11/11 Quk0nAgYtz0 (2026).
  Otras diez reservas esperan su ventana de subida. Publicación diaria automática habilitada.
- Guía actualizada: docs/SAD_MELODIC_SETUP.md. Respaldos y reportes privados en tokens/,
  fuera de Git. El test de pausa ahora simula la pausa sin depender del estado activo del perfil.

## Beats y Loops — Quince intentos diarios compartidos y revisión de cronogramas ✅ COMPLETADA (2026-11-09)

- Pedido del usuario: subir el tope compartido de 10 a 15 y revisar los cronogramas de todos los canales.
  El contador llegó a 10/10 el 07/11 y el 08/11 (15 canales de Beats + 4 de Loops).
- `core/beat_schema.DAILY_UPLOAD_ATTEMPTS = 15`, única fuente para el esquema, la reserva propia de
  Beats, el worker diario, ajustes, panel y `core/upload_budget.LIMIT`. Config con 6 o 10 migra a 15.
  El contador remoto con `limit: 10` se acepta y pasa a 15 en su próxima escritura, sin tocar el historial.
- Bug de Loops: el cron de las 20:00 llega con 3-4 h de demora y `scripts/kit_plan.py` calculaba el día
  por la hora de arranque. El jueves 05/11 la corrida empezó el viernes 00:17 y no corrió wyreguitars.
  Ahora el día sale de la hora del disparo (resta 23 h, coincide con el cron); smoke con caso demorado.
- Revisión de Beats (estado real en Dropbox, solo lectura): todos los canales activos tienen sus próximos
  14 días planificados según su calendario; los huecos previos a cada activación son esperados.
  ey mat (09 y 12/11) y mattwyyre (09, 11 y 13/11) no tienen trabajo: el planificador saltea días ya
  ocupados en YouTube, como lo documentado para mattwyyre el 02/11. Falta confirmarlo en YouTube Studio.
- Pendientes del usuario: guitar-trap tiene la miniatura rechazada por YouTube (verificar el canal por
  teléfono) y un beat sin preview en BeatStars (`explicit_audio_association_required`).
- Validación: pruebas del contador, Beats diario, planificación, panel y calendario de kits actualizadas;
  prueba nueva de contador heredado con límite 10. Sin subidas ni cambios remotos en esta sesión.

## Beats y Loops — Cupo 25, recuperación diaria de Loops y reemplazo de beats sin audio ✅ COMPLETADA (2026-11-09)

- Qué no salió el lunes 09/11: Loops. La corrida del domingo de WyreSounds, WyreAfro y kiezsa loops
  arrancó con el cupo compartido lleno (10/10, gastado por Beats) y se aplazó; como Loops corre una vez
  por semana por canal, nadie lo reintentaba. Beats estaba al día: ey mat y mattwyyre no tienen trabajo
  esos días porque el worker ya lee el calendario de YouTube de cada canal y esos días tenían programación.
- Rescate con corridas manuales (`dry_run=false`): WyreSounds 09/11 y 11/11 (el 13/11 sin kit disponible),
  WyreAfro 10/11 y 13/11, kiezsa loops 09/11 (su primer video). 5 intentos del día del Pacífico.
- Cupo: `DAILY_UPLOAD_ATTEMPTS = 25` a pedido del usuario. Config con 6, 10 o 15 migra a 25; un
  contador remoto con `limit: 10` o `15` se acepta y pasa a 25 en su próxima escritura.
- Recuperación de Loops: la corrida diaria suma los canales cuyo día cayó en los últimos 6 días con
  `catch_up` (días de atraso). `run_kit_weekly.py --catch-up N` recalcula los horarios de esa semana y sube
  solo los que siguen sin video; si la semana está completa termina sin avisos, sin lock y sin cupo.
- Beats: si el audio de un beat falla antes de subir (`explicit_audio_association_required`,
  `audio_type_rejected`, `duration_mismatch`, `download_limit`), su trabajo pasa a `cancelled` con
  `swapped: true`, libera el horario y otro beat lo toma en la misma corrida (`core/beat_swap.py`,
  hasta 3 por corrida). Ese beat no se vuelve a elegir en el canal por 30 días. No gasta cupo.
- Decisiones del usuario: guitar-trap sigue sin verificación telefónica (miniatura rechazada, se acepta).
- Validación: tests de cupo actualizados, tests nuevos de recuperación de Loops y de reemplazo de beats,
  smoke multicanal de Loops. `smoke_kit_weekly.py` ya fallaba antes de este cambio (resumen de Telegram).

## Loops — Rueda de kits, 4 loops por video, nombre corto y fotos de kiezsa loops ✅ COMPLETADA (2026-11-09)

- Pedido del usuario: que ningún día quede sin video, que los kits giren en rueda (kit 1, 2, 3 y
  vuelta al 1), que cada video use una parte del kit, que el orden de los loops sea al azar, que el
  título lleve solo el nombre del kit y que kiezsa loops use fotos como sus otros videos.
- Causa de los huecos: cada kit cerraba su ciclo después de un video (el audio de 135-195 s se comía
  casi todos sus loops) y descansaba 30 días. El viernes 13/11 de WyreSounds quedó sin kit por eso.
- `core/kit_cycle.py`: por defecto sin descanso ni separación (`cycle_rest_days: 0`,
  `kit_min_gap_days: 0`, `cycle_max_videos: 99`). Sale primero el kit que hace más que no se usa;
  un descanso guardado con la regla vieja se acorta a la vigente. Las reglas viejas siguen por config.
- `core/kit_audio.py`: `loops_per_video` (por defecto 4): cada video lleva 4 loops al azar del kit
  sin importar la duración; 8 loops = 2 videos. Si quedan menos de 4 sin usar se completan con
  usados y el kit arranca una vuelta nueva con otro orden. `loops_per_video: 0` vuelve al modo por duración.
- `core/kit_names.short_name`: el título y la portada usan solo el nombre ("CYPRUS - ... (Production
  Suite)" → "CYPRUS"). Afectaba a WyreSounds, cuyo catálogo tiene los nombres completos de la tienda.
- kiezsa loops (config en Dropbox): `cover_mode: dropbox` con la carpeta nueva
  `contenido/loop_kits/referencias/kiezsa-loops` (copia de las 14 fotos de wyreguitars) en lugar de la
  portada con IA, que había elegido una referencia con una persona famosa. Copia de la config anterior
  guardada fuera del repo.
- Validación: smokes de ciclo, audio y simulación actualizados (rueda, 4 loops, descanso acortado);
  test nuevo `tests/test_kit_short_name.py`.

## Loops — Sin imágenes con IA ✅ COMPLETADA (2026-11-09)

- Pedido del usuario: no pagar por generar imágenes con la API de OpenAI; dejar el código para el futuro.
- `core/kit_art.AI_IMAGES_ENABLED = False`: en `for_cover` (único punto que llama a la IA) los modos
  `auto` y `template` se comportan como `dropbox`. El código de la IA (`kit_art.for_video`,
  `core/kit_template_art.py`) queda intacto; se vuelve a usar poniendo True.
- WyreSounds (config en Dropbox, copia de la anterior fuera del repo): `cover_mode: dropbox` y
  `refs_root` corregido a `contenido/loop_kits/referencias` (el anterior, `/loop_kits/_referencias`, no
  existía). Usa las fotos de `guitarras/fondos` (11) y `reggaeton_house/fondos` (28) según el género del kit.
- Los nombres de video con LLM (texto) no cambian; solo se apagaron las imágenes.
- Validación: test nuevo `tests/test_kit_no_ai_images.py` (auto y template nunca llaman a la API);
  los smokes del código de IA lo activan explícitamente para seguir cubriéndolo.

## Lovesickk — Títulos como los videos más vistos (`rnb_test_v2`) ✅ COMPLETADA (2026-11-11)
- Nuevo modo `rnb_test_v2` (código listo, sin activar): `(FREE) R&B TYPE BEAT - "name"` en
  ~60 % de los beats y `(FREE) MELODIC R&B TYPE BEAT - "name"` en ~30 %; detalle, cruce y
  artistas (solo con tags reales) comparten el ~10 % restante. TYPE BEAT en mayúsculas.
- Asignación estable por ID de beat; `rnb_test_v1` y snapshots existentes intactos.
- Activado el 2026-11-11: código publicado en master y `title_mode` de Lovesickk cambiado a `rnb_test_v2`
  en Dropbox por CAS y releído (afecta solo trabajos sin snapshot; 505 pruebas OK).

## Rediseño ey mat (canal de Juice WRLD) ✅ COMPLETADO (2026-11-19)
Objetivo: estética y títulos tipo Taigen / Taylee Rose con toque propio, y 4 videos por semana.
Cada fase se hace en un chat (sesión) distinto, en su propia rama. Si los tests y la verificación pasan:
commit, merge a `master` y push. Si no, no se mergea. Orden: 1 y 5 en paralelo; 3 → 2; 3 → 4; 6 al final.

- [x] **Fase 1 – Imágenes de miniaturas (unas 40, Pinterest).** ✅ COMPLETADA (2026-11-19). 5 búsquedas en Pinterest
  (con la sesión del usuario en Chrome) → 703 imágenes → 174 pasan filtros (≥1000 px, proporción 0,85–1,2, sin
  duplicados por SHA ni aHash contra las 9 previas) → 51 elegidas a ojo → aprobadas todas por el usuario.
  Las 12 viejas (`Beat-Miiniaturas*.jpg`) se movieron a `_archivo/ey mat/miniaturas_viejas` (content_hash verificado);
  las 60 nuevas (9 + 51) están en `contenido/canales/ey mat/miniaturas` como `ey_mat_01..60.jpg`, verificadas.
  `dropbox_images.melodic` del canal sigue apuntando ahí. Local (git-ignored): `tokens/ey_mat_pinterest_fase1/`.
- [x] **Fase 2 – Miniatura estilo Taigen.** ✅ COMPLETADA (2026-11-19, muestra aprobada). `image_fit: fixed_bars` como SSJ; nuevo `core/beat_thumb_badges.py`
  (Parental Advisory abajo a la izquierda, firma «ey mat» en cursiva arriba a la derecha, grano/viñeta), clave `thumbnail_badges`.
  - `thumbnail_badges: {advisory, signature, font, grain, vignette}` (por defecto `true`, `"ey mat"`, `great_vibes`, 0,035, 0,35),
    validada en `core/beat_visual.py`; se aplica después del logo en `core/beat_video.py` y se congela en
    `thumbnail_snapshot.badges` (el snapshot ya no exige `variant` si solo hay badges).
  - Parental Advisory oficial (pedido de Matías, en vez de uno dibujado): `assets/thumbnail/parental_advisory.png`, de
    Wikimedia Commons (dominio público), 12 % del ancho. Firma con la fuente del video (`FONTS` de `beat_title_overlay`).
    Grano con semilla fija y viñeta sobre la foto central; las franjas siguen negras. Tests: `tests/test_beat_thumb_badges.py`.
  - **Para la Fase 6:** fusionar `docs/ey-mat.thumbnail.json` con el `visual` de ey mat (claves de miniatura + `thumbnail_badges`).
- [x] **Fase 3 – Estética del video.** ✅ COMPLETADA (2026-11-19, muestra aprobada; los 2 videoclips ya están en `fondos`, subidos sin sobrescribir y verificados por tamaño).
  Subir los videoclips «Righteous» y «Empty Out Your Pockets» a `fondos`
  (mezcla con los de siempre, `source_trim_seconds`); `grade: dark` en `beat_film_overlay`; nombre del beat
  en cursiva todo el video (PNG con PIL superpuesto en la pasada final, fade 1 s); elegir fuente OFL entre 3 muestras.
  - Código (sin activar): `grade: none|dark` (`GRADES` en `core/beat_film_overlay.py`: eq + curves + vignette + noise
    con semilla fija); `core/beat_title_overlay.py` (`title_overlay: {font, size, y}`, `y` en px o `"center"`, fuentes `great_vibes`,
    `dancing_script`, `kaushan_script` en `assets/fonts/` con su OFL). `render_montage(..., title=)` recibe
    `clean_name(track['title'])`; con intro, el título entra al terminar la intro; fundido de salida en el último segundo.
  - Clips: «Righteous» (228 s, créditos a los 4-8 s y desde ~207 s) y «Empty Out Your Pockets» (140,6 s, 1920x818,
    texto final desde ~119 s) → `source_trim_seconds: 22` (es simétrico y vale para toda la carpeta; el fondo de siempre
    `videos stock juice wrld.mp4`, de 213 MB y 239 s, no se ve afectado). Muestra local: «Powers», 167,87 s, OK.
  - Bloque para la Fase 6 (fusionar con el `visual` actual de ey mat, sin tocar el resto):
    `"source_trim_seconds": 22, "grade": "dark", "title_overlay": {"font": "great_vibes", "size": 120, "y": "center"}`
    (fuente y posición elegidas por Matías el 2026-11-19: Great Vibes, centrada en el medio del cuadro).
- [x] **Fase 4 – Partes del beat.** ✅ COMPLETADA (2026-11-19, capítulos de 2 beats reales aprobados por Matías).
  `core/beat_sections.py` (energía por compás con BPM de BeatStars): Intro,
  Pre-chorus, Chorus, Verse, Outro → token `{chapters}` en la descripción y cambio de clip al inicio de cada parte.
  - Detección: FFmpeg → mono 11025 Hz; RMS por compás (240/BPM, sin BPM ventanas de 2 s), grilla desde el primer
    sonido; frase = mediana de 4 compases. Chorus = frases a ≤2,5 dB del percentil 90 (contraste ≥1,5 dB o sin
    capítulos). Intro/Verse/Outro = lo bajo antes/entre/después; Pre-Chorus solo si la cola antes del chorus difiere
    ≥1,5 dB. Reglas YouTube: 0:00, ≥3, cada uno ≥10 s; si no, `[]`. Límite: hook y verso con igual energía se juntan.
  - `beat_video` calcula `media['sections']` solo si `seo.description` tiene `{chapters}` o `visual.section_cuts`;
    `beat_daily` pasa `chapters_text(...)` a `fill_chapters` (el snapshot guardado conserva el token).
  - Montaje: `visual.section_cuts: true` → `section_plan` corta exactamente en cada parte, clips rotando fuentes
    (nunca la misma dos veces seguidas); sin secciones, largos al azar en bucle como antes.
  - **Para la Fase 6:** agregar `"section_cuts": true` al `visual` de ey mat (los capítulos salen solos con la `seo` de la Fase 5).
  - Tests: `tests/test_beat_sections.py` (audio sintético) + montage/video/daily/ey_mat_seo.
- [x] **Fase 5 – Títulos y año.** ✅ COMPLETADA (2026-11-19). `core/beat_year.py` (`years_for`: nov–dic año actual + siguiente; desde el 1/1 solo
  el actual) y modo `ey_mat_v1`: rota `[FREE] Juice WRLD x Melodic Type Beat {año} "{name}"` y
  `[FREE] Juice WRLD Type Beat {año} - "{name}"`, tags con año; `{music_info}` (BPM/Key) en la descripción.
  Hecho: `core/beat_ey_mat_seo.py` (índice = días desde `test_start`, día de Buenos Aires; slots pares formato propio
  `title_template`, impares competencia `alt_title_template`; en nov–dic propio/Y, competencia/Y+1, propio/Y+1,
  competencia/Y). Los años de los tags del canal se reescriben al año del título y se agregan
  `juice wrld type beat {año}`, `free juice wrld type beat {año}`, `type beat {año}` (≤450). Descripción con
  `{year}`, `{title}`, `{music_info}` y `{chapters}`: este último queda en el snapshot y `beat_daily` lo resuelve
  con `beat_seo.fill_chapters` junto a `{url}` (sin la Fase 4 se quita limpio; la Fase 4 le pasa los capítulos).
  `experiment` guarda formato, año, años válidos, slot y día. Tests: `tests/test_beat_year.py`, `tests/test_beat_ey_mat_seo.py`.
  **Para la Fase 6:** el bloque `seo` listo está en `docs/ey-mat.seo.json` (reemplaza `channels[id="ey mat"].seo`);
  poner `test_start` = primer día de publicación. Los 6 tests de `tests/test_beat_ssj_seo.py` que fallaban (el doc de SSJ pasó a
  `test_start` 2026-11-19) ahora fijan su propio inicio 2026-12-01 en el canal de prueba.
- [x] **Fase 6 – Horario y activación.** ✅ COMPLETADA (2026-11-19, activo en vivo).
  `tokens/ey_mat_activate.py` (git-ignored; `--check` / `--apply` / `--restore <copia>`): copia local de config, state y
  registro (`tokens/ey_mat_*_before.json`), CAS solo sobre `channels[id="ey mat"]`, los otros 16 canales verificados iguales.
  - `slots`: martes, jueves, sábado y domingo 20:00 (weekday 1/3/5/6); `seo` = `docs/ey-mat.seo.json` con
    `test_start: 2026-11-21` (primer día con formato nuevo); `visual` += Fase 3 (`source_trim_seconds: 22`, `grade: dark`,
    `title_overlay` Great Vibes 120 centrado) + `docs/ey-mat.thumbnail.json` + `section_cuts: true`.
  - Prueba previa: `build_snapshot`/`validate_snapshot` con los 465 beats Juice WRLD × 10 días (ambos formatos, años 2026/2027).
  - State: se cancelaron los 2 trabajos de lunes sin intento (23 y 30/11); el del jueves 26 quedó. Registro: `title_template` nuevo.
  - Render local enviado a Matías («Propect», 130 BPM: grade, título, cortes por parte, miniatura con badges, capítulos).
  - Actions: dry-run `44637223274` verde (7 planificados, 1 elegible); piloto privado `44639752605` falló por
    `request_failed` (BeatStars no respondió, antes de planificar: sin cambios); reintento `44640979838` verde → «Jackboy»
    `QE8u5lu0q88` privado (turno del sáb 21, `private_pilot`; publicarlo a mano en Studio). Agenda: 22, 24, 26, 28, 29/11, 1 y 3/12.
  - Queda mirar la primera semana (títulos A/B, capítulos y miniaturas en YouTube Studio).

## Seen 3AM — Canal plugg / pluggnb / new jazz / west coast (2026-11-20)

Canal nuevo de Matías: Seen 3AM, `UCe3utrcuj3-rrn75BINHiMQ` (se confirma con el OAuth), clave `seen3am`.
Competencia de referencia: Gerome Beatz (`(FREE) plugg x suei type beat - "nombre"`, foto vertical con franjas negras).

- [x] **Preparación** ✅ COMPLETADA (2026-11-20). Modo `seen3am_v1` (`core/beat_seen3am_seo.py`): título fijo
  `(FREE) plugg x suei type beat {year} - "{name}"`, nombre en minúscula, año más nuevo válido el día de publicación
  (`beat_year`: nov–dic → año siguiente). Descripción del usuario con `{url}`, `{music}` (BPM/KEY de BeatStars),
  `Prod. by {producers}` (seen3am + colaboradores de la ficha, nunca MatWyre) y el bloque de tags (142 palabras, 3372 car.).
  `beat_seo.SLOT_MODES` reúne los modos que dependen del turno (SSJ, ey mat, Seen 3AM).
  Perfil `docs/seen3am.channel.json` en pausa: todos los días 10:00 Argentina, selección OR por tags exactos
  (plugg, pluggnb, plugnb, new jazz, west coast y sus «type beat»), excluido «Destino» (`TK26644857`, subido a mano).
  Catálogo real: 10 beats elegibles. Imagen fija `contain` (foto entera, franjas negras), miniatura = cuadro del video.
  51 fotos de `Downloads\plugg` (sin el logo `descargar.jfif` ni `plugg_ref_26`, casi igual a la 23) subidas a
  `/Soft Projects/Type Beat Generator/contenido/canales/seen3am/fondos` y verificadas byte por byte.
  Tests: `tests/test_beat_seen3am_seo.py`; suite completa 966 OK.
- [x] **Conexión y activación** ✅ COMPLETADA (2026-11-20, activo en vivo). Perfil agregado en pausa a config y registro
  remotos (17 canales de config y 21 del registro verificados iguales). OAuth: Seen 3AM, `UCe3utrcuj3-rrn75BINHiMQ`;
  secretos `BEAT_CHANNEL_ID_SEEN3AM` / `BEAT_YT_TOKEN_JSON_SEEN3AM` en kit-weekly; `seen3am` agregado a BEAT_CHANNELS
  (los otros 17 conservados). Dry-run `44796624449` verde: planned=10, eligible=3, failed=0.
  Activado en config y registro (`tokens/seen3am_activate.py`, copia previa en `tokens/seen3am_activation_before.json`).
  La corrida diaria de las 19:00 sube por anticipado (escalonado 2–4 días) para publicar a las 10:00.
- Ojo: con 10 beats alcanza para 10 días; los beats nuevos tienen que llevar en BeatStars alguno de esos tags.

## WyreSounds — Videos que venden: descripción, títulos, guitarras, duración y estética (plan 2026-11-30)

Objetivo: que cada video lleve a **comprar el kit** (primero) o a **bajar los loops gratis** (segundo).
Planificó Opus; cada fase se ejecuta en un chat distinto con **Sonnet** (o **Haiku** donde se indica), en su
propia rama. Tests y verificación en verde → commit, merge a `master` y push; si no, no se mergea.
Orden: 1, 2 y 6 pueden ir en paralelo (no tocan los mismos archivos); 3 → 4 → 5 una por vez (pueden tocar `core/kit_week.py`);
7 al final; 8 a las 4 semanas.

Datos de partida (revisados el 2026-11-30, solo lectura):
- Config real en Dropbox `/Soft Projects/Type Beat Generator/datos/loop_kits/config.json`, canal `WyreSounds`,
  slots lunes/miércoles/viernes 18:00, `loops_per_video` por defecto 4 (`core/kit_audio.py`).
- Últimos 8 videos: 4 loops, 59–151 s (mediana ~95 s). Los 6 más vistos del canal duran 2:02–3:06.
- Descripción actual: `{hook}` + `{chapters}` arriba; compra en la línea ~10; el link gratis repetido 2 veces;
  8 links compitiendo; licencia de 7 líneas.
- Catálogo `kits.json`: 22 kits (6 guitarras, 16 reggaeton house); activos 4 + 4. **Pocos kits de guitarras**:
  con más videos de guitarras y más largos, los loops se repiten rápido (ver Fase 6).
- Ficha SEO `guitarras`: `phrase: "Guitar Loop Kit"`, artistas Juice WRLD/Iann Dior/Kid LAROI/NBA YoungBoy.
- Imagen del video: hoy entra tal cual con franjas negras (`core/kit_render.py`, `force_original_aspect_ratio`
  + `pad`), así que cada video tiene otro tamaño. `kit_preview.cover` no está configurado en WyreSounds.
- Fondos `contenido/loop_kits/referencias/guitarras/fondos`: 11 → **41** (2026-11-30: 30 imágenes anime de
  Juice WRLD del Pinterest del usuario, `juice_pin_01..30`, subidas sin pisar nada).

Pendiente del usuario antes de las fases marcadas:
- Fase 3: resuelto (2026-11-30): el diseño lo describió el usuario y el logo se tomó de su Dropbox por la API.

- [x] **Fase 1 – Descripción nueva (Haiku, solo config). COMPLETADA (2026-11-30).** Guardada por CAS en
  `channels.WyreSounds.description_template` (rev `0166182c…`); resto de la config verificado igual en valores.
  Render de prueba con MIDNIGHT: 833 caracteres, `{link}` = `payhip_url`, capítulos al final desde 0:00.
  Copia previa: `tokens/wyresounds_config_before_f1.json` (git-ignored).
  Plan original: reemplazar `description_template` del canal en Dropbox
  por CAS (copia previa local en `tokens/`, git-ignored). Orden: compra → gratis → `{hook}` → aviso de licencia en
  una línea → extras → `{chapters}` al final → hashtags → ignore tags. Sin formulario VIP ni
  "how to sell beats". Texto acordado:
  ```
  🛒 GET THE FULL KIT "{name}" (Royalty-Free, HQ WAVs + Stems): {link}
  🆓 FREE starter loops + weekly loops by email: https://free.wyresounds.com/starter

  {hook}

  ⚠️ Each kit has its own license terms: please read them before using the loops.

  ━━━━━━━━━━
  🎸 Custom loops (Fiverr): https://www.fiverr.com/s/7YRVPvW
  💻 Store: https://wyresounds.com/
  📸 IG: https://instagram.com/matwyreoff
  📩 contact@wyresounds.com

  ⏱️ Loops in this video:
  {chapters}

  #WyreSounds #LoopKit #GuitarLoops

  Ignore Tags: (las de hoy, sin cambios)
  ```
  Verificar con `kit_publish` renderizando la descripción de un kit real (link por kit vía `payhip_url`,
  capítulos reconocibles al final, ≤5000 caracteres). Mostrar el texto final al usuario antes de guardar.
- [x] **Fase 2 – Títulos de guitarras con patrón fijo (Sonnet). COMPLETADA (2026-11-30).** `phrases` rota y
  queda en la variante; campo nuevo `fixed_tags` (Guitar y Sample Pack siempre, en orden variable: muestra de 12
  títulos aprobada). Sin esos campos los títulos salen igual que antes. Las tendencias semanales no tocan fichas
  con `phrases`; el panel suma "Frases que rotan" y "Etiquetas fijas". Ficha a aplicar en la Fase 7:
  `docs/wyresounds.seo.json` (tiene que reemplazar entera a la actual, sin artistas).
  Plan original: `core/kit_seo.py`: campo nuevo `phrases`
  (lista) que rota igual que hoy rotan artista y etiquetas, guardado en la variante del estado. Ficha `guitarras`:
  plantilla sin `{artist}`: `[FREE] {phrase} - "{name}" | ({tags})` con
  `phrases`: `Juice WRLD Loop Kit`, `Guitar Juice WRLD Loop Kit`, `Juice WRLD Guitar Loop Kit`,
  `(GUITAR) Juice WRLD Loop Kit`; `tags` en orden variable de: Guitar, Emotional, Dark, Sad, Melodic, Sample Pack
  (siempre Guitar y Sample Pack). Reglas actuales intactas (frase en los primeros 40 caracteres, ≤100, no repetir
  los últimos 20 títulos). Reggaeton house no cambia. Tests de rotación y largo; muestra de 12 títulos al usuario.
- [x] **Fase 3 – Cuadro uniforme, nombre del kit y logo (Sonnet). COMPLETADA (2026-11-30).**
  **Resultado (muestra aprobada por el usuario, sin imagen de referencia: la describió):** `core/kit_frame.py`,
  activado solo con `kit_preview.frame` (sin la clave nada cambia). Imagen cuadrada de 972 px centrada, costados
  difuminados, nombre corto en Great Vibes abajo sobre la imagen, logo (`assets/wyresounds_logo.png`) arriba a la
  derecha y aviso de Términos de Uso en Poppins sobre la imagen, por encima de la barra de YouTube (pedido
  nuevo; la miniatura sale sin el aviso). En modo `dropbox` el cuadro recibe la imagen original (sin el recorte
  centrado previo). Recorte `crop_top` 0.3 con excepciones por archivo (5 imágenes muy altas): un fondo nuevo con
  el personaje muy abajo puede necesitar la suya. Bloque a aplicar en la Fase 7: `docs/wyresounds.frame.json`.
  Plan original:
  Modo nuevo de cuadro sin la portada vieja (sin sello ni código de barras): imagen recortada a cuadrado
  (centrada; en verticales, recorte hacia arriba para no cortar la cara), siempre del mismo tamaño en el centro,
  costados = la misma imagen agrandada, difuminada y oscurecida (base: `kit_cover.to_video_frame`).
  Encima: nombre del kit en Great Vibes (`core/beat_title_overlay.py`, misma fuente que ey mat; con nombres largos
  se achica o pasa a una fuente legible) y logo WyreSounds chico en una esquina (`assets/`). La miniatura sale del
  mismo cuadro. Activable por config (`kit_preview.frame` o similar) para no afectar a kiezsa loops / WyreAfro.
  Aprobación: hoja con los 41 fondos de guitarras + 28 de reggaeton renderizados.
- [x] **Fase 4 – Reparto por género (Sonnet). COMPLETADA (2026-12-01).**
  **Resultado:** la regla quedó **por horario**, no por semana: `kit_preview.slots[].genres`, apagada sin la clave
  (`core/kit_slots.py`). El horario toma, de sus géneros, el kit que hace más que no sale; si no queda ninguno usa
  otro con aviso en el log y en Telegram. El panel valida el campo y lo conserva al guardar (`core/kit_settings.py`).
  Día elegido por el usuario: **miércoles** para reggaeton house / afro R&B; lunes y viernes, guitarras. Bloque a
  aplicar en la Fase 7: `docs/wyresounds.slots.json` (reemplaza `kit_preview.slots`; no se tocó Dropbox).
  - Para la Fase 5: lo que sea por horario va en el mismo slot (`kit_slots.spec_for` devuelve el slot de cada fecha
    y el panel conserva cualquier clave que no sea día u hora).
  - Simulación de 8 semanas con el worker real sobre el catálogo, las carpetas y el estado reales (solo lectura; los
    3 kits afro R&B contados como activos; `tokens/f4_sim.py` del worktree): 24 de 24 videos, 2 guitarras + 1 del
    otro grupo cada semana, sin avisos de plan B. Cada kit de guitarras sale cada 2 semanas.
  - Pruebas: `tests/test_kit_slots.py`; suite pytest 1222 OK (4 salteadas). `smoke_kit_weekly.py` arreglado (no
    esperaba el aviso de inicio ni la IA apagada). Fallan igual que antes de esta fase, sin tocar:
    `smoke_cloud_credentials.py` y `smoke_cloud_migration.py`.
  Plan original: Regla por canal en `kit_preview` (p. ej.
  `genre_per_week: {"reggaeton house": 1}`): reggaeton/afro house sale como mucho 1 vez por semana, el resto
  guitarras. Se quedan los **3 slots** (lunes, miércoles y viernes): 2 guitarras + 1 reggaeton house (decidido 2026-11-30). **Actualizado (Fase 6):** el "1 por semana" abarca
  los dos géneros: 1 slot entre reggaeton house y guitarras afro R&B (`guitarras afro rnb`); las 2 guitarras son Juice WRLD. Si no hay kit de
  guitarras disponible, el slot usa reggaeton antes que quedar vacío (con aviso). Tests en `kit_week`/`kit_select`.
- [x] **Fase 5 – Formato corto y largo (Sonnet). COMPLETADA (2026-12-01).**
  **Resultado:** `kit_preview.slots[].format: short|long`, apagado sin la clave (`core/kit_format.py`). Corto = 4
  loops; largo = 6–8 loops, suma desde 6 hasta llegar a 2 min. Un kit sin 6 loops utilizables sale corto, con aviso
  en el log y en Telegram. Cada corrida con formato guarda en el estado `format` (el que salió), `loop_count` y
  `duration_s`. Combinación elegida por el usuario: **lunes corto, miércoles y viernes largos** (bloque listo en
  `docs/wyresounds.slots.json`, con géneros y formato; no se tocó Dropbox).
  - Simulación de 8 semanas con el worker real (catálogo y estado reales del 01/12, 3 afro R&B activos, 40 pasadas
    desde el 13/12; `tokens/f5_sim.py` del worktree): sin horarios vacíos. Veces que sale cada loop, promedio /
    máximo: Take Me Back 2,7/4 y Lucid Dreams 2,3/4 (igual que todo corto), MIDNIGHT 3,0/4 (todo corto: 2,0/2),
    999 0,7/1 (0,5/1). En reggaeton/afro solo Cold Summer llega a repetir (2).
  - Largos: mediana ~2:55, pero casi la mitad pasa de 3 min (1 de cada 10, de ~3:45) porque muchos loops duran ~30 s
    y el mínimo es 6. Las duraciones de loops que nunca salieron (todos los afro R&B) son estimadas.
  - **Para la Fase 7:** qué kits caen el viernes depende del orden de la rotación al activar (con el estado del 01/12:
    MIDNIGHT y 999). Revisarlo con un dry-run o la simulación; si caen Take Me Back y Lucid Dreams (quedarían en
    4,0/4 y 3,4/4), pasar `long` al lunes y `short` al viernes.
  Plan original: cantidad de loops por slot (`slots[].loops` o `slots[].format: short|long`): corto = 4 loops
  (~1–1:30), largo = 6–8 loops (~2–3 min, el largo de los mejores videos). Guardar el formato en cada `run` para
  comparar después. Kits con pocos loops: solo corto. Tests y simulación de 8 semanas con la Fase 4.
- [x] **Fase 6 – Catálogo y rotación (Haiku).** ✅ COMPLETADA (2026-11-30). Corregir géneros mal cargados en `kits.json` (2026-11-30: `SAUCO`
  y `Yourself` son de guitarras y figuran como `reggaeton house`; los `FREE LOOP KIT - …` también, pero son gratis e
  inactivos: no se venden, quedan afuera). El nombre del kit es lo que va antes del primer " - " (ya lo hace el nombre
  corto: "CYPRUS - … (Production Suite)" → "CYPRUS"); vale para el título y para el texto del video (Fase 3).
  Revisar en Dropbox qué kits de guitarras existen y no están en
  `kits.json` (o están inactivos), y proponer al usuario cuáles activar. Simular 8 semanas con los slots y formatos
  nuevos: ningún slot vacío y cuántas veces se repite un loop. Si las guitarras no alcanzan, decidir con el usuario
  (más kits, o más formato corto).
  **Resultado (2026-11-30):**
  - Catálogo: respaldo `tokens/wyresounds_kits_before_f6.json` (22 kits, rev `01660cdf707aada0000000261681830`).
    Cold Summer, SAUCO, Yourself y R&B AFRO Guitars Bundle Pack pasan a género **`guitarras afro rnb`** (nuevo, en
    `kit_preview.genres` de la config; copia previa `tokens/wyresounds_config_before_genre.json`). Los 4 quedan
    inactivos hasta que `referencias/guitarras_afro_rnb/fondos` tenga imágenes (ya tiene 20; activación en la Fase 7).
    `999 - … (Production Suite) (1)` (112 loops, sin link) se ignora por pedido del usuario. Los `FREE LOOP KIT` y
    `FREE Bloody Valentine` son gratis: fuera. Ficha de títulos del género nuevo aprobada por el usuario (2026-11-30) y lista en `docs/wyresounds.seo.json`: `[FREE] {phrase} - "{name}" | ({tags})`, frases `Tems Loop Kit`, `Afro R&B Guitar Loop Kit`, `Tems x WizKid Loop Kit`, `(GUITAR) Afro R&B Loop Kit`; fijas Guitar y Sample Pack.
  - Guitarras Juice WRLD activas (género `guitarras`): 999 (34 loops), MIDNIGHT (8), Lucid Dreams (7), Take Me Back (6).
  - Simulación 8 semanas (`tokens/f6_sim.py`, `kit_cycle.pick_week` real; 3 slots por semana: 2 Juice WRLD + 1 entre
    reggaeton house y guitarras afro R&B, con los 3 afro contados como activos): **sin slots vacíos** en ninguno de los
    dos escenarios. Juice WRLD: cada kit cada 2 semanas (4 usos en 8 semanas). Afro/reggaeton: 8 usos en 7 kits (SOLA 2,
    el resto 1). Repetición de loops (rotación aproximada, sin audio): Lucid, MIDNIGHT y Take Me Back de 2 a 4 usos por
    loop en 8 semanas; 999 (34 loops), 0 o 1. Escenario largo (mitad de los JW con 7 loops): MIDNIGHT sube de 2 a 3–4 usos
    por loop; el resto casi igual. No modela el descanso de ciclo (`cycle_max_videos` 99 por defecto) ni el audio real
    (`kit_audio.plan_audio`).
  - Conclusión: las guitarras Juice WRLD son el cuello de botella: 4 kits alcanzan para 8 semanas, pero cada uno vuelve
    cada 2 semanas. Más kits o más formato corto (Fase 5) lo alivian.
- [x] **Fase 7 – Activación (Sonnet). COMPLETADA (2026-12-01, activo en vivo; video del piloto aprobado).**
  **Resultado:**
  - Aplicado por CAS solo sobre WyreSounds: fichas `guitarras` y `guitarras afro rnb`, `kit_preview.frame` y
    `slots`; activos Cold Summer, SAUCO y Yourself. La descripción (F1) ya estaba. Resto de config y catálogo igual
    en valores (releído y comparado con la copia). Config rev `016618328248e080000000261681830` →
    `0166191b504f1aa0000000261681830`; kits `0166183293c1f620000000261681830` → `0166191b52421e90000000261681830`.
  - Copia previa: `tokens/wyresounds_f7_backup_20261201_093134` (git-ignored, también en el repo principal). Volver:
    `python tokens/wyresounds_f7_activate.py --restore <esa carpeta>`.
  - Cambio elegido por el usuario sobre la Fase 5: **lunes y miércoles largos, viernes corto** (con la rotación, los
    viernes caen Take Me Back y Lucid Dreams).
  - Los videos del 02, 04 y 07/12 ya estaban programados con el formato anterior: lo nuevo sale desde el miércoles
    09/12 (corrida del domingo 06/12). Previsualización local: mié 09 Cold Summer, vie 11 Take Me Back, lun 14 999.
  - Los 2 smokes de nube eran pruebas viejas (Telegram global; tope de 25 intentos): corregidos. Smokes de kits y nube
    verdes (los relacionados se repitieron con el piloto); pytest 1248 OK (4 salteadas).
  - Dry-run de Actions `46647051649` verde (los 3 horarios de esa semana ya ocupados: no elige kit).
  - Piloto: modo nuevo `--pilot` (`core/kit_pilot.py`, ver `docs/KIT_WEEKLY.md`). Corrida `46650943191` verde: video
    privado sin fecha `k1a2BWLAPj8` (Cold Summer, largo, 6 loops, 121 s); estado sin cambios; recibo en
    `datos/loop_kits/estado/piloto/20261201_095602`.
  - Pendientes anteriores a esta fase, sin tocar: la descripción sale sin la frase de `{hook}` (tampoco en los videos
    del 20 al 30/11); una recuperación diaria demorada puede programar un video de la semana siguiente (corrida
    `46637999383`, 07/12); 3 kits de Dropbox sin género reconocible quedan afuera.
  Plan original: config en Dropbox por CAS (copia previa en `tokens/`): descripción (F1),
  fichas `guitarras` y `guitarras afro rnb` (`docs/wyresounds.seo.json`), cuadro (F3), reparto y slots (F4, `docs/wyresounds.slots.json`), formatos (F5), kits activos (F6). Verificar que los
  otros canales quedan iguales. Dry-run de Actions, piloto privado, mostrar el video al usuario y marcar el plan.
- [ ] ~~**Fase 8 – Medición a las 4 semanas (Opus).**~~ ❌ CANCELADA por el usuario (2026-12-01). Comparar por formato (corto/largo) y por variante de título:
  vistas, retención y clics. Opcional: links de compra etiquetados por video para saber cuál vende (antes,
  verificar si la tienda lo permite).

## Watchdog — aviso por Telegram si una automatización no corrió ✅ COMPLETADA (2026-12-02)

Ver `docs/WATCHDOG.md`. Redisparo automático implementado pero apagado (`WATCHDOG_DISPATCH`).
Además, `timeout-minutes: 15` en el paso "Dependencies" de `type-beats-daily`.

## Melodic Saint — Fase 1: pipeline independiente (2026-12-04)

- [x] Implementación y simulación local: perfil `config/melodic_saint.json`, módulos `core/melodic_saint*.py`, CLI y smoke. Dropbox de origen confirmado: seis MP3 con nombres válidos y 30 fondos; catálogo dinámico, 30 frases, 10 efectos telefónicos originales de 9 s, imagen cuadrada centrada con 420 px negros por lado. Rotación de 60 días simulada, CAS de reserva de subida y piloto sin fecha ni estado. 73 pruebas aprobadas, 1 omitida (suite acotada de Melodic Saint/WyreScapes).
- [ ] Fase de verificación real: credencial Dropbox worker no disponible en el ejecutor, FFmpeg instalado pero inaccesible, cliente OAuth Google ausente y gh sin sesión válida. Falta render real y piloto privado, conexión del canal, metadata definitiva y autorización de derechos comerciales de beats/fondos. Workflow `melodic-saint-daily` preparado pero bloqueado por variable y gates del perfil. No publicar ni activar hasta completar. Guía: `docs/MELODIC_SAINT.md`.

- [x] Plantilla SEO Melodic Saint (2026-12-04): títulos con nombre en Unicode cursivo, descripción en inglés sin IG/email, compra Payhip, timestamps reales 0:00/0:09, BPM/key de nombre y tags. Contrato dinámico `payhip_links.json` junto a los MP3; no se publica sin enlace exacto válido y no se comparten productos entre archivos. 14 pruebas smoke aprobadas. Pendiente recibir enlaces reales y confirmar permisos/metadata. Sin cambios remotos.

- [x] Ajustes aprobados del piloto Melodic Saint (2026-12-04): transición visual de negro a fondo durante 3 s a partir de 0:09; audio intacto. Calendario anclado al 05/12/2026 cada 3 días a las 10:00 AR (13:00 UTC), revisión a las 07:17 AR con buffer de 2 días; las corridas en días no elegibles no publican. Perfil local autorizado. Las fichas Payhip con metadata explícitamente discordante se excluyen. 80 pruebas aprobadas, 1 omitida. Pendiente conexión OAuth al canal, despliegue GitHub y prueba real FFmpeg/workflow antes de activar el cron remoto.

- [x] Conexión y despliegue (2026-12-04): OAuth del canal Melodic Saint verificado; token y channel ID en el environment `kit-weekly`; workflow corregido para usar `KIT_DROPBOX_*`; render real con FFmpeg y fade verificado. Dry-run remoto y piloto privado (https://youtu.be/gw_m84CQUGw) OK; un primer piloto falló con `KitCloudError` antes de subir y el reintento pasó. Activado el 2026-12-04 (`MELODIC_SAINT_ENABLED=true`, variable de repo): primer video programado para el 05/12 10:00 AR (https://youtu.be/67kmSszG8-g). Fase completa; el canal ya está en el watchdog. Falta confirmar que el primer video salga público.
- [x] Frecuencia cambiada a un beat por día a las 10:00 AR (`publish_every_days: 1`), a pedido del usuario (2026-12-04).
- [x] Never Coming Back: la ficha pública de Payhip ya muestra 130 BPM / G Major; se actualizó su entrada en `payhip_links.json`. Los 7 beats quedan en rotación (2026-12-04).
- [x] Etiquetas y hashtags rotativos por fecha (`core/melodic_saint_tags.py`), a pedido del usuario (2026-12-04).
- [x] Título: rota solo la palabra «Love» (Love, Sad, Lost, Pain, Dark, Emo); el resto igual. Aprobado por el usuario (2026-12-04).
- [ ] PAUSADO (2026-12-04): el usuario rehace los beats. Variable en `false` y workflow desactivado. Reactivar solo cuando lo pida (pasos en `docs/MELODIC_SAINT.md`).
- [x] Beats nuevos: catálogo en `AI Beats - Pro` (una subcarpeta por beat). Sigue pausado hasta tener los links de Payhip.
- [x] REACTIVADO (2026-12-05): 6 beats nuevos, videos del 05, 06 y 07/12 programados. Pendiente corregir en Payhip el BPM de Still Here (140 → 136).
- [x] Miniaturas (2026-12-05): aplicadas a los 3 videos programados; reintento automático si YouTube rechaza una.

## Loop kits — Estructura nueva de la tienda y 4 kits nuevos ✅ COMPLETADA (2026-12-06)
- La tienda (`B_PRODUCTOS_TIENDA (WYRESOUNDS)`) pasó a `00 - Pending Approval`, `01 - Loop Kits`, `02 - Production Kits`,
  `03 - Free Kits`, `04 - Bundles`, `05 - Drum Kits`, `06 - Templates` y `99 - Archive`. Con los nombres viejos el robot
  detectaba 0 kits en los 4 canales (una categoría que no existe se saltea sin error).
- `kit_preview.scan_folders` de default, wyreafro, wyreguitars y kiezsa-loops: `["01 - Loop Kits", "02 - Production Kits"]`.
  Pending Approval, Free, Bundles, Drum Kits, Templates y Archive no se leen. Detecta 17 kits (15 + 2 Production Suites).
- Estado de cada canal: rutas `individual kits/` y `production suites/` migradas a `01 - loop kits/` y `02 - production kits/`
  (solo las que existen en la ruta nueva) para no perder ciclo ni descanso. Las 3 entradas de `free kits/` quedaron como estaban.
  Config y estado guardados con CAS y releídos; copia previa fuera del repo.
- Kits nuevos cargados en los catálogos (nombre completo en default, corto en los demás; link de wyresounds.com salvo kiezsa):
  SIGNALS LOST (default `guitarras`, wyreguitars, kiezsa-loops con link Rekonise https://rkns.link/z9ose),
  DOS EXTRAÑOS (default `guitarras afro rnb`), A LAS TRES y AFTER HOURS (default y wyreafro, `reggaeton house`).
- Kit `rich, but no friends`: su carpeta en `01 - Loop Kits` solo tenía un PREVIEW (ignorado) y no se detectaba. Se copió el pack
  de `A_ENVIOS_VIP/LOOPS-STARTERS/2026/MAY/...Week 2` (WAV -> `LOOPS/`, `MP3/`, `TERMS OF USE + TAG/`; originales intactos): 5 loops, sale en
  video corto. Cargado activo, `guitarras`, en default y wyreguitars (https://wyresounds.com/b/YKxO7) y en kiezsa-loops (https://rkns.link/293b2).
  Ahora se detectan 18 kits.
- Dry-run de los 4 canales sin errores; no se renderizó ni subió nada. DOS EXTRAÑOS sumado a WyreAfro (2026-12-06, género `reggaeton house`, el único del canal). Kit 999 de kiezsa con link corto (https://rkns.link/nlkc8); sin pendientes.

## Loop kits — 6 kits Juice WRLD + promo NEW20 ✅ COMPLETADA (2026-12-09)
- Kits nuevos en `01 - Loop Kits`: NO SIGNAL, LOVE DAMAGE, NEVER SOBER, STILL HURTS, UNSENT LETTERS y TEENAGE GHOST. Cargados activos, género `guitarras`, con su link de Payhip, en WyreSounds (nombre completo), WyreGuitars y kiezsa loops (nombre corto). Las carpetas `NO SIGNAL - Extended` y `LOVE DAMAGE - Extended` quedaron como entradas inactivas (comparten melodías; evita que la autoalta las sume). No se hizo contenido del Extended NEVER SOBER + STILL HURTS.
- Prioridad: no hizo falta código; un kit nunca usado sale primero y cada kit descansa entre usos, así los 6 rotan antes que el resto.
- Promo (`core/kit_promo.py`, `config/kit_promo.json`): 20% con NEW20, del 09/12 al 31/12/2026 inclusive, solo estos 6 kits. Se evalúa con el día de **publicación** del video: dentro de la ventana la descripción empieza con 🔥 END OF YEAR SALE, 🎸 producto, 📦 Complete Collection (`payhip.com/b/aEmvJ`) y «Offer ends December 31, 2026.»; desde el 01/01/2027 el bloque desaparece solo. La línea 🎁 Free Demo se omite hasta cargar `free_url` por kit. Estos kits siempre llevan la aclaración «NOT royalty-free» (y en WyreSounds se quita «Royalty-Free» de la plantilla). En kiezsa «Download for free» pasa a «Get the Full Loop Kit» solo en estos kits pagos.
- Cierre (2026-12-09): `scripts/kit_promo_sync.py` + `.github/workflows/kit-promo-sync.yml` (diario 04:00 UTC, un job por canal) agregan el bloque a videos ya subidos de estos kits que salen dentro de la ventana y lo quitan desde el 01/01/2027; los demás videos no se tocan. Hoy ningún video programado es de estos kits, así que el primer sync no cambia nada.
- Licencias por producto: en estos kits pagos se quitan los términos 50/50 (kiezsa, y la sección FREE / DEMO de WyreGuitars) y «Royalty-Free» (WyreSounds); los kits gratis y el resto del catálogo no cambian. Kiezsa: título sin «(FREE)» solo en estos kits.
- Prioridad: `kit_promo.prioritize` pone los 6 kits primero en la cola mientras la campaña esté vigente (rotan por el que hace más que no sale); sin cambiar horarios ni cancelar nada.
- Prueba real local sin subir (ffmpeg + copia local de Dropbox): los 3 canales armaron el video (1080p, 110 s) y la descripción correcta; 7 links de Payhip verificados en el navegador. Free Demo es una variante de la misma página del producto (sin link aparte).
- No se tocaron frecuencias ni Payhip.

## BLACKWIRE (Travis Scott x Don Toliver), aprobado 2026-12-23
Análisis, propuesta y criterios del test: `docs/blackwire.investigacion.md`. Una fase por chat.
- [x] Fase 1: 60-80 imágenes de Pinterest, hoja aprobada y en Dropbox (2026-12-23: 77, estilo VOID / Room X).
- [x] Fase 2: ~30 clips de Pinterest (recorte 1232x1080), aprobados y en Dropbox (2026-12-23: 30 en B/N con grano, mezcla planos de película + rayos, fuego y mar; fuentes en `docs/blackwire.clips.md`).
- [x] Fase 3 (2026-12-23): `core/beat_blackwire_seo.py` (modo `blackwire_v1`, `channel_seo()` para la ficha) y `core/beat_blackwire_names.py` (banco de nombres congelado en `job['beat_name']`), con tests `unittest`. Sin acento rojo ni cable (decisión del usuario).
  Para la Fase 4: cada beat ya subido a mano va al historial como job `uploaded` con `beat_name` (su nombre original en mayúsculas) y `visual_snapshot` (ruta de imagen de Dropbox; sin eso la repetición falla con `previous_image_unknown`), y la ficha define `repeat_rest_days` (por defecto son 180).
- [x] Fase 4 (2026-12-23): ficha `docs/blackwire.channel.json` en pausa (`alternate`, cada 3 días desde el 24/12 08:00 AR) en la config y el
  registro; OAuth verificado (secretos y `BEAT_CHANNELS`); historial de los 26 publicados en el canal (`manual_upload`, sin imagen
  previa: no se inventa ruta). AFTERMATH, OBLIVION, BLACKOUT y NIGHTMARE no están en el canal: salen primero, con su nombre.
  Código: `manual_upload` permite repetir sin imagen previa; `alternate` funciona con calendario cada N días. Tests `test_beat*` 644 OK
  (4 salteadas); dry-run `51393184445` verde (5 planificados, 1 elegible). Para la Fase 5: el usuario deja de subir a mano.
- [x] Fase 5 (2026-12-23): pilotos aprobados, canal activo y subida manual cortada. Cortes de 1,5-2 s (`spread_clips`) y foto con `image_focus_y`. Primer video 24/12 08:00 AR; ver `docs/BLACKWIRE.md`.
- [ ] Fase 6: medir imagen vs. video a día 7 y 28.

BLACKWIRE, cambio del 2026-12-23: los 30 beats ya se subieron a mano. El canal los repite con un nombre
nuevo de `docs/blackwire.nombres.txt` (sin repetir nombre), imagen nueva y el link de BeatStars del mismo beat.

## luvflight (young nudy x lucki), aprobado 2026-12-23
Análisis y propuesta: `docs/luvflight.investigacion.md`; banco: `docs/luvflight.nombres.txt`. Una fase por chat, de a una.
- [x] Fase 1 (2026-12-23): 60 fotos en Dropbox (`contenido/canales/luvflight/fondos`), aprobadas por el usuario: 30 suyas y 30 parecidas. Estética: cuerpo entero con el auto visible, estacionamientos y estaciones de servicio de noche.
- [x] Fase 2 (2026-12-23): `core/beat_luvflight_seo.py` (modo `luvflight_v1`, `channel_seo()` para la ficha), banco de nombres compartido (`core/beat_blackwire_names.py`, `LUVFLIGHT`) y `image_fit: "square"`, con tests `unittest`.
  Para la Fase 3: la ficha usa `image_fit: "square"` + `plain_image: true` y define `repeat_rest_days` (por defecto 180; la vuelta es de 30 días); cada beat ya subido va al historial como job `uploaded` con `beat_name` (nombre original en minúsculas). Mirar el recorte cuadrado con fotos reales en el dry-run (`image_focus_y` sube o baja el encuadre).
- [x] Fase 3 (2026-12-23): ficha `docs/luvflight.channel.json` en pausa (diario 20:00 AR, `image_focus_y: 0.35`) en la config y el
  registro; 30 subidos como `manual_upload`; OAuth verificado (secretos y `BEAT_CHANNELS`); dry-run `51414017458` verde. Ver `docs/LUVFLIGHT.md`.
  Para la Fase 4: sumar al historial lo subido a mano después del 22/12.
- [x] Fase 4 (2026-12-23): piloto aprobado y canal activo (diario, 20:00 AR); primer programado «really paid» 24/12 (`uV4DiI27Aew`), corrida `51416320482` y verificación `51417784476` en verde.

## Melodic Saint — catálogo completo y banco de nombres ✅ COMPLETADA (2026-12-23)
- [x] Cargados en `payhip_links.json` September Ache, Nobody Calls Anymore, Last Call Again y Moonlit Voicemail (fichas públicas verificadas): 24 de 24 MP3 vendibles.
- [x] Banco de 335 nombres (`core/melodic_saint_names.py`): la primera publicación usa el nombre del beat; las repeticiones, un nombre sin usar (`title_name` en el estado) y la descripción conserva el nombre original. Tests y dry-run del 27/12 verdes. No se tocó ningún video ya programado.
- [x] Descanso entre repeticiones: un beat no vuelve hasta que salga medio catálogo (2026-12-23).

## Alabama (@DIRTBOY-i6x) — canal automático de los 12 beats ✅ COMPLETADA (2026-12-23)
Investigación: `docs/research/alabama-competencia.md`. Pipeline aparte, sobre la base de Melodic Saint; una fase por chat.
- [x] Fase 1 (2026-12-23): `core/alabama*.py`, `config/alabama.json`, workflow diario, tests `unittest`, OAuth del canal y dry-run
  verificado. Canal en pausa: no se publica nada sin OK del usuario. Audio copiado tal cual; imagen vertical centrada sobre negro, sin texto.
- [x] Fase 2 (2026-12-23): canal activo y en el watchdog; programados 24/12 y 26/12 18:00 AR.

## Dark Saint Beats (dark trap) — canal automático de los Dark Beats

Propuesta y detalle: `docs/research/dark-trap-competencia.md`.

- Fase 0 — investigación, propuesta y video de prueba ✅ COMPLETADA (2026-12-24)
- Fase 1 — datos, `core/darktrap*.py`, `config/darktrap.json` (en pausa) y tests ✅ COMPLETADA (2026-12-24)
- Fase 2 — reusar la corrida de Alabama con un parámetro de canal ✅ COMPLETADA (2026-12-24): `run(..., channel=DARKTRAP)` (`core/darktrap_run.py`); al corte sale `darktrap.Finished`, la fase 3 la tiene que atrapar; handle `@darksaintbeats` sin confirmar
- Fase 3 — conexión YouTube, workflow y piloto privado ✅ COMPLETADA (2026-12-24): handle `@darksaintbeats` confirmado (`UC7LDt-3jIHFN_lnrtz3x0sA`), piloto privado `t-td0h5W8dQ` (miniatura propia rechazada), `DARKTRAP_ENABLED=false`; detalle en `docs/DARKTRAP.md`
- Fase 4 — activación con OK explícito, watchdog y corte a las 16 publicaciones ✅ COMPLETADA (2026-12-24): activo; primer video el 27/12 15:00 AR, el 16.º el 10/02/2027

## 18 canales de BeatStars — nombres e imágenes nuevas para los beats repetidos

Objetivo: segundas vueltas de los beats que ya hay (más vistas y ventas) sin repetir nombre ni imagen.
Canales: ey-mat, lovesickk, matwyresoul, mattwyyre, ravewavebeatz, poppyvibes, kiezah, mat-produced-this-one,
afrowyre, matwyrebeats, wyrelatinbeatz, guitar-trap, sad-melodic, islabeatz, emotional-house, murraybeats,
prodbyssjbeatzz, seen3am.
No se tocan: blackwire, luvflight, Melodic Saint, Alabama, Dark Saint. Sin beats nuevos; el audio no se modifica.
Loops quedan fuera.

Forma de trabajo: investigación **por canal** (dos canales del mismo nicho pueden tener otro ángulo, otras
imágenes y otros títulos). Una fase por chat. Opus piensa, Sonnet ejecuta, Haiku lee.
Regla del usuario: canal por canal, frenando en cada paso para mostrar; no se avanza sin su OK.

- [ ] Fase 0 (Opus): diseño del banco de nombres para los 18 (hoy `NAME_BANKS` en `core/beat_seo_store.py` solo
  cubre blackwire y luvflight), orden de canales elegido por el usuario (sin ranking de vistas), política actual de YouTube sobre
  contenido repetitivo y checklist por canal.
- [ ] Fase 1 (Sonnet): banco de nombres con tests `unittest`.
- [ ] Fase 2 en adelante: un chat por canal, de a uno: revisar el canal en el navegador del usuario cuando lo pida, competencia (si no aparece, la pasa él), títulos propios del canal,
  banco de nombres, imágenes (hoja de contacto para aprobar), configuración, dry-run.

seen3am (2026-12-24): banco de 200 nombres aprobado (`docs/seen3am.nombres.txt`) y 45 fondos nuevos subidos (96 en total).
✅ COMPLETADA (2026-12-24): banco en el código (repeticiones) y título sin año, activados con OK del usuario.

poppyvibes (2026-12-24): banco de 200 nombres (`docs/poppyvibes.nombres.txt`) y 45 fondos nuevos (76 en total).
✅ COMPLETADA (2026-12-24): formato de título propio y crédito de coproductores, activado con OK del usuario.

murraybeats (2026-12-24): banco de 200 nombres (`docs/murraybeats.nombres.txt`) y 38 fondos nuevos (61 en total).
✅ COMPLETADA (2026-12-24): banco en el código (repeticiones), mismo título; activado con OK del usuario.

## Sundown Silk (Afro x R&B) — canal automático de los 12 beats Afro

Detalle en `docs/SUNDOWN.md`.

- [x] Fase 1 (2026-12-24): modo propio (`core/sundown*.py`, `scripts/sundown_run.py`, `sundown-daily.yml` apagado),
  capítulos por beat, ficha en pausa, tests, dry run y piloto local.
- [ ] Fase 2: productos de Payhip visibles y verificados, conectar YouTube y activar con OK del usuario.

## lowseason (variante B Afro x R&B) — en pausa ✅ CÓDIGO COMPLETADO (2026-12-24)

Mismos beats, video en bucle (`core/lowseason*.py`). Falta conectar YouTube, piloto privado y OK. Ver `docs/LOWSEASON.md`.

## Segunda vuelta: afrowyre (2026-12-24)
Título con artista (`Rema x {style}`, modo `afro_v2`), banco de 200 nombres (`docs/afrowyre.nombres.txt`) y 34 fondos nuevos (62 en total).
✅ COMPLETADA (2026-12-24): activado con OK del usuario.

## Segunda vuelta: wavybeatz (2026-12-24)
Beats repetidos con nombre nuevo del banco (`docs/sad-melodic.nombres.txt`, 200); título igual. Fondos: 6 apartados y 22 nuevos (46).
✅ COMPLETADA (2026-12-24): activado con OK del usuario.

## Segunda vuelta: ravewavebeatz (2026-12-24)
Beats repetidos con nombre nuevo del banco (`docs/ravewavebeatz.nombres.txt`, 200), en título y descripción; título igual.
Cortes de 1,8 a 2,2 s repartidos entre 44 clips (6 de antes y 38 nuevos). 68 miniaturas nuevas sin texto y con franjas
negras; las 10 anteriores quedan en `_archivo/ravewavebeatz-miniaturas-2026-12-24` de Dropbox.
✅ COMPLETADA (2026-12-24): activado con OK del usuario.

## Segunda vuelta: matwyresoul (2026-12-25)
Cuatro títulos que rotan uno por video (modo `soul_v1`, con medición a 7 y 28 días) y banco de 200 nombres
(`docs/matwyresoul.nombres.txt`) para las repeticiones. 97 miniaturas nuevas (154 en total) y sin "2022" en descripción y tags.
✅ COMPLETADA (2026-12-25): activado con OK del usuario.

## Segunda vuelta: lovesickk (2026-12-25)
El título de siempre alterna con el mismo terminado en `| Smooth R&B Instrumental` (modo `rnb_test_v3`, medición a 7
y 28 días) y banco de 200 nombres (`docs/lovesickk.nombres.txt`) para las repeticiones. 40 miniaturas nuevas
(20 con luz roja y 20 cálidas; 55 en total).
✅ COMPLETADA (2026-12-25): activado con OK del usuario.

## Segunda vuelta: Kiezah (2026-12-25)
El título actual alterna con el clásico `(FREE) Club x {estilo} Type Beat - "X" | Melodic Latin House Instrumental`
(modo `club_v3`, medición a 7 y 28 días) y banco de 200 nombres (`docs/kiezah.nombres.txt`) para las repeticiones.
✅ COMPLETADA (2026-12-25): activado con OK del usuario.

## Segunda vuelta: emotional-house (2026-12-26)
El título queda igual (`emotional_house_v2`); las repeticiones toman nombre nuevo de `docs/emotional-house.nombres.txt`
(200 nombres).
✅ COMPLETADA (2026-12-26): activado con OK del usuario. Videos: 17 clips nuevos en Dropbox (9→26).

## Segunda vuelta: mattwyyre (2026-12-26)
Modo `latin_v3`: alterna `(FREE) {dupla} - "NOMBRE" | {estilo} Type Beat {año}` y `{artista} Type Beat - "NOMBRE" | {estilo} Type Beat`;
suma Roa; las repeticiones toman nombre de `docs/mattwyyre.nombres.txt` (200).
✅ COMPLETADA (2026-12-26): activado con OK del usuario. 30 fondos nuevos en Dropbox (18→48).

## Segunda vuelta: islabeatz (2026-12-26)
Título sin cambios (`latin_dysmo_v3`); las repeticiones toman nombre de `docs/islabeatz.nombres.txt` (200).
✅ COMPLETADA (2026-12-26): activado con OK del usuario. 30 fondos nuevos en Dropbox (17→47).

## Segunda vuelta: wyrelatinbeatz (2026-12-26)
Modo `wyrelatin_v2`: el título de antes con `(FREE)` adelante; las repeticiones toman nombre de `docs/wyrelatinbeatz.nombres.txt` (200).
12 beats que se habían subido a mano quedaron en el historial (`manual_upload`; las dos "Aventura" marcadas, hay un solo video).
✅ COMPLETADA (2026-12-26): activado con OK del usuario. 30 fotos nuevas en Dropbox (16→46). Simulación remota 51993513315 OK.

## Segunda vuelta: ey mat (2026-12-26)
Título sin cambios (`ey_mat_v1`); las repeticiones toman nombre de `docs/ey-mat.nombres.txt` (200, tomados de Taigen),
también en el texto sobre el video. Imágenes sin cambios (60 miniaturas). Hay beats sin publicar para unos 2 años.
✅ COMPLETADA (2026-12-26): activado con OK del usuario. Sin cambios de configuración en Dropbox.

## Segunda vuelta: matwyrebeats (2026-12-26)
Nicho nuevo, modo `matwyre_v2` (selección `matwyre:v2`): duplas solo entre Khea, 3AM, Seven Kayne y Milo J, sin beats de trap.
Mismo formato de título. `matwyre_v1` queda para lo ya publicado y para los 6 programados hasta el 08/01/2027.
Sin banco de nombres todavía (350 sin publicar; la primera repetición cae cerca de abril de 2029). Imágenes: 45 (se sumaron 21 ilustraciones de Pinterest el 2026-12-26, aprobadas por el usuario; son de terceros).
✅ COMPLETADA (2026-12-26): activado con OK del usuario; cambia el modo del canal en Dropbox (con backup).
El 30/12 estaba programado un beat de trap que quedó fuera de la selección: se reemplazó por uno del nicho (backup del estado hecho).

## Segunda vuelta: guitar-trap (2026-12-27)
Formato visual nuevo: franjas negras anchas (`video_fit: square`), cortes de 2 s repartidos entre 31 videoclips
oficiales (`spread_clips`), carpeta `guitar-trap/clips-2s` en Dropbox. `fondos` queda igual (la usa mat-produced-this-one).
Los videoclips son de terceros. Título sin cambios (`koena_v1`) y sin banco de nombres todavía: hace falta antes de la
primera repetición (cerca de julio de 2028) o las repeticiones fallan con `repeat_seo_unchanged`.
✅ COMPLETADA (2026-12-27): activado con OK del usuario (configuración en Dropbox, con backup). Simulación local con los videos de Dropbox OK.
Actualización 2026-12-27: banco de 200 nombres conectado (`docs/guitar-trap.nombres.txt`); título sin cambios.
Arreglado el nombre tomado del año o de ")" (53 beats) desde la publicación del 31/12 (`CLEAN_NAMES_FROM`); los
guardados antes no se tocan porque se validan recalculándolos. Quedan dos videos subidos así: 14/12 (`")"`) y 29/12 (`"2022"`).

## Segunda vuelta: mat-produced-this-one (2026-12-27)
El canal pasa a solo fotos (`visual.mode: image`, cambiado en Dropbox con respaldo): los montajes rendían menos
(mediana 14 vistas contra 31). Título sin cambios (`melodic_fixed_v1`); las repeticiones toman nombre de
`docs/mat-produced-this-one.nombres.txt` (200), en título y descripción. Primera repetición cerca del 26/05/2028.
✅ COMPLETADA (2026-12-27): banco activado con OK del usuario.
Imágenes: 94 fotos. El usuario pidió fotos de los artistas etiquetados (Fattmack y TopOppGen) y unas 100 por canal:
se sumaron 79 (elegidas por la etiqueta de Pinterest) y 20 viejas que parecían no ser de ellos pasaron a
`_archivo/mat-produced-this-one-fondos-2026-12-27` en Dropbox.

## Encuadre de fotos: mat-produced-this-one (2026-12-28)
Las fotos verticales salían con la cabeza cortada (recorte siempre al centro). `visual.image_focus_by_file` fija la altura
de cada una de las 94 fotos y `image_focus_y: 0.2` cubre las nuevas. Los ya subidos (28 al 31/12) quedan como están.
✅ COMPLETADA (2026-12-28): aplica desde el video del 01/01/2027.

## Loop kits — Links de demo y de emails ✅ COMPLETADA (2026-12-29)
- Cada kit con versión demo (`config/kit_free_links.json`, por código del link pago) la muestra debajo del link de pago; sin demo queda solo el de pago. Ningún demo es royalty-free.
- Link para juntar correos: https://wyresounds-hlcela.subscribepage.io (reemplaza free.wyresounds.com/starter; plantillas de Dropbox cambiadas por CAS, copia en `tokens/`).
- `scripts/kit_links_sync.py` corre en `kit-promo-sync` (diario, 4 canales) y actualiza los videos ya subidos, hasta 30 por canal por corrida (cuida el cupo de YouTube).
- Rekonise fuera: kiezsa loops y WyreGuitars usan los links de PayHip (`config/kit_link_replacements.json`); en los kits pagos se quita «gratis» y los términos 50/50.
- «(FREE)» va siempre en los títulos, también en kits pagos (decisión del usuario, marketing).
- Al vencer una promo, el link del kit que solo estaba en el bloque se conserva.
