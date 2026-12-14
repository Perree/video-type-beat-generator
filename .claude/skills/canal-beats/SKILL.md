---
name: canal-beats
description: Alta o ajuste de un canal de YouTube de type beats (beats de BeatStars o beats propios con IA) en la automatización del proyecto. Usar cuando el usuario diga que creó o quiere crear, conectar, automatizar o rediseñar un canal de beats.
---

# Canal de type beats

Leer primero [../reglas-canales.md](../reglas-canales.md). **Canal nuevo: arrancar por
[../investigacion-canal.md](../investigacion-canal.md)** (competencia, títulos, descripción, tags
e imágenes de Pinterest a Dropbox) y recién después los pasos de abajo.

Referencia técnica:
`docs/TYPE_BEATS_CHANNELS.md`, `docs/TYPE_BEATS_OPERATIONS.md`.

## Preguntar (solo lo que falte, todo junto)

1. Nombre del canal.
2. Género o estilo (de ahí salen los tags de selección).
3. Links de la competencia (ver la investigación).
4. Imágenes o clips: los buscamos en Pinterest (por defecto) o los pasa él.

Título, descripción y tags salen de la investigación; no preguntarlos.

## Valores por defecto

| Campo | Valor |
|---|---|
| Cuenta BeatStars | `matwyre` |
| Frecuencia | según elegibles: cientos → diario; cerca de 100 → lun, mié y vie; 30 o menos → cada 3 días |
| Hora (Argentina) | 18:00 (cambiarla si pisa un nicho parecido) |
| Repetición | `repeat_rest_days: 14`, rueda sin fin |
| Subida adelantada | `upload_spread` 2–4 días, búfer de 14 |
| Prioridad | 10 |
| Visual | imagen fija, `plain_image: true`, `thumbnail_source: auto` (la miniatura es el cuadro) |
| Encuadre | `fixed_bars` (centro 1232×1080, franjas negras de 344 px); `contain` si la referencia muestra la foto entera |

Cada cada-N-días va como `interval_schedule: {days, anchor}` con `slots: []`; el resto como `slots`
(`weekday` 0 = lunes).

## Selección de beats

Tags exactos en OR, incluyendo variantes y «<tag> type beat». No sumar géneros vecinos. Antes de
configurar, contar contra el catálogo público y **decirle cuántos beats entran**. Un marcador como
`afro*` cubre toda una familia.

## Título y descripción

- Base: `(FREE) {style} Type Beat - "{name}"`. Variantes: con artista (solo si está en los tags, o
  los que él indique, rotando), con año, con `| {detalle}`.
- Descripción: link de compra del beat (`{url}`), BPM y tono si existen, coproductores de la ficha,
  «FREE FOR NON-PROFIT USE ONLY», lease para publicar, crédito `(prod. matwyre)`, contacto,
  Instagram, web y hashtags del género. Copiar contacto y términos de la ficha de un canal vigente
  (`docs/*.channel.json`), no escribirlos de memoria.
- Mirar primero los modos existentes (`core/beat_seo.py`). Solo crear `core/beat_<canal>_seo.py`
  si ninguno sirve. Mostrar 5–10 títulos de muestra con beats reales.

## Variantes

- **Imagen** (la común).
- **Video**: `mode: video`, clips en `contenido/canales/<slug>/fondos` o `clips/`, `fixed_bars`,
  `custom_thumbnail: true`. Videoclips oficiales: cortes de 6–8 s como máximo, nunca el mismo dos
  veces seguidas (`source_trim_seconds` para saltear créditos). Ejemplos: ravewavebeatz, ey mat.
- **Alternado** imagen/video: `mode: alternate` (mat produced this one).
- **Con identidad propia**: logo en intro y miniatura (prodbySSJBeatzz), firma, Parental Advisory y
  nombre del beat en cursiva (ey mat).
- **Beats propios con IA (Melodic Saint)**: no usa BeatStars. Pipeline aparte `core/melodic_saint*`,
  links de Payhip verificados, debajo del link de compra «Free Demo Download», declaración de IA sin
  mencionarlo en la descripción. Ver `docs/MELODIC_SAINT.md`.

## Pasos

1. Contar elegibles. Las imágenes quedan en `contenido/canales/<slug>/fondos` (`--tipo beats`).
2. Ficha `docs/<slug>.channel.json` en pausa (copiar la del canal más parecido).
3. Cargarla por CAS en la config de Beats y en el registro `automatizacion/canales.json`
   (`core/channel_kind.py` valida el slug; después no se puede cambiar).
4. Conectar YouTube: `scripts/beat_secrets_sync.py --channel "<nombre>" --slug <slug>` (abre el
   navegador; aprueba él). Carga los secretos y suma el slug a `BEAT_CHANNELS`.
5. `gh workflow run type-beats-daily.yml -f channel=<slug> -f dry_run=true -f include_paused=true`.
6. Piloto: render local con un beat real y mostrárselo. (El piloto en Actions, `private_pilot=true`,
   exige el canal ya activo.)
7. Con su OK: `active: true` en la config y `activo: true` en el registro, corrida real
   (`-f dry_run=false -f private_pilot=false -f channel=<slug>`) y pasarle días, hora y links.
8. Cierre según las reglas comunes.
