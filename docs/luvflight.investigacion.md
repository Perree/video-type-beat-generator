# luvflight: investigación y propuesta (23/12/2026)

Estado: **propuesta aprobada (23/12/2026)**, incluidas las ~90 fotos de Pinterest. Fases en `PLAN_AUTOMATIZACION.md`.

Canal: [@luvflight-d9d](https://www.youtube.com/@luvflight-d9d) (`UCd5m4tpxl9r0mfMz9LoQZeQ`), 6 subs, 30 videos.

## Qué se miró

Las 1.304 miniaturas de los seis canales (tuyo y referencias) y la ficha de unos 6 videos por canal.

| Canal | Subs | Videos | Ritmo | Hora AR | Título |
|---|---|---|---|---|---|
| ayohighflyer | 13,2 mil | 197 | cada 3–4 días | 15:00 | `[FREE] young nudy x lucki type beat – "name"` |
| yungflavour | 43,6 mil | 714 | cada 4–6 días | 22:00 | `(FREE) Young Nudy x Lucki Type Beat 'Name'` |
| prodwrongturn | 1 mil | 63 | diario | 20:00 | `[FREE] young nudy x lucki type beat - name` |
| prod.idontworry | 32,3 mil | 279 | cada 3–4 días | 14:30 | `[free] young nudy x lucki type beat - "name"` |
| Jaywillturnitup | 111 | 21 | cada 2–7 días | ~15:00 | `[FREE] young nudy x lucki type beat - name` |
| luvflight | 6 | 30 | diario | 20:00 | `[FREE] young nudy x lucki type beat – name` |

- **Imágenes actuales de las referencias**: foto nocturna con flash, chica o chico posando con autos de
  lujo, abanicos de billetes, cadenas, estacionamientos. Las tuyas ya son de ese estilo.
- **Encuadre**: las referencias usan la foto **cuadrada** con franjas negras; las tuyas salen verticales.
- **prodwrongturn** es la referencia alcanzable: 1 mil subs, diario, entre 1 y 50 mil vistas.
- **Tu canal**: mediana de ~46 vistas. Los tags incluyen `ayohighflyer` (copiados) y años viejos (2025).
  Título y fotos ya coinciden, así que no explican solos la falta de vistas; el canal tiene un mes.

## Catálogo

`matwyre` (1.218 tracks): **30 beats** con `young nudy` / `lucki`, y los 30 ya están subidos. Se repiten
todos, cada uno con nombre del banco `docs/luvflight.nombres.txt` (199) e imagen nueva. Los beats
nuevos con esos tags entran solos, primero y con su nombre de BeatStars.

## Propuesta

- **Ritmo**: diario, 20:00 AR (el de hoy). Vuelta de 30 días.
- **Título**: `[FREE] young nudy x lucki type beat – name`
- **Imagen y miniatura**: foto cuadrada centrada, franjas negras, sin texto. 60 fotos de Pinterest (30 elegidas por el usuario y 30 parecidas), cuerpo entero y auto visible.
- **Descripción**:

```
💎 purchase: {url}

📌 free for non-profit use only – must credit (prod. matwyre)
📌 for non-exclusive leased beats, the use of Content ID or any similar system is strictly prohibited

[FREE] young nudy x lucki type beat – {name}
🥁 bpm: {bpm}
🎼 key: {key}

🌐 website: https://beatstars.com/matwyre
📸 instagram: @matwyreoff
📩 email: contact@matwyre.com
loop email: matwyreloops@gmail.com

#youngnudytypebeat #luckitypebeat #freeyoungnudytypebeat

{los mismos tags, separados por coma}
```

  `bpm` y `key` solo si BeatStars los tiene. El crédito pasa de `prod. luvflight` a `prod. matwyre`
  (regla común). Se saca «BUY 2 GET 1 FREE»: era de ayohighflyer y falta confirmar tu oferta.

- **Tags**: young nudy type beat, lucki type beat, young nudy x lucki type beat, lucki x young nudy type
  beat, lucki type beat chill, lucki type beat free, young nudy type beat free, free lucki type beat,
  free young nudy type beat, young nudy type beat 2026, lucki type beat 2026, young nudy type beat 2027,
  pierre bourne type beat, dark pluggnb type beat, young nudy type beats, lucki type beats, nudy type
  beat, type beat, free type beat, luvflight (hasta el límite de 500 caracteres).

## 30 títulos de muestra

Con los primeros 30 nombres del banco: really paid, dollar talk, bank roll, black card, blue hunnids,
rubber bands, money counter, front row, valet, penthouse, night shift, red bottoms, wrist check,
ice tray, drip season, double cup, backseat, tinted, push start, launch control, drop top,
suicide doors, star roof, red interior, widebody kit, hellcat talk, redeye, trackhawk, scatpack, urus.

## Riesgos

- Son los mismos 30 audios repetidos a diario: YouTube puede tratarlo como contenido repetitivo. Más
  beats con esos tags lo reducen.
- Pinterest no otorga licencia sobre las fotos.

## Plan de código (tras el OK)

1. `core/beat_luvflight_seo.py` y banco de nombres compartido con Blackwire; encuadre cuadrado.
2. Ficha `docs/luvflight.channel.json` en pausa, con los 30 subidos como historial.
3. Imágenes a Dropbox, OAuth, dry-run y piloto. Activar solo con OK.

Esperar a que cierre la fase 4 de Blackwire: toca los mismos archivos compartidos.
