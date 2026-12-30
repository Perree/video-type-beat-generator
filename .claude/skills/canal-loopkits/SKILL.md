---
name: canal-loopkits
description: Alta o ajuste de un canal de YouTube de loop kits (guitarras, reggaetón house, afro R&B) y carga de kits nuevos en los canales existentes. Usar cuando el usuario quiera crear, conectar o cambiar un canal de loops, o diga que agregó loop kits nuevos o pase links de kits.
---

# Canal de loop kits

Leer primero [../reglas-canales.md](../reglas-canales.md). **Canal nuevo: arrancar por
[../investigacion-canal.md](../investigacion-canal.md)** (competencia, títulos, descripción, tags
e imágenes de Pinterest a Dropbox) y recién después los pasos de abajo.

Referencia técnica: `docs/KIT_WEEKLY.md`.

## Variantes que ya existen (copiar la más parecida)

| Canal | Qué sube | Días (AR) | Título | Particularidad |
|---|---|---|---|---|
| WyreSounds (principal) | todo | lun 18 largo guitarras · mié 18 largo reggaetón house o afro R&B · vie 18 corto guitarras | frase rotativa + nombre + (etiquetas) | cuadro con nombre en Great Vibes, logo y aviso de términos |
| WyreGuitars | guitarras | mar y jue 10:00 | el de su config | |
| kiezsa loops | guitarras | lun 18:00 (1 por semana) | `(FREE) Guitar Sample Pack "{name}" ({loop_count} loops)` | catálogo cerrado, links de Rekonise, términos 50/50 |
| WyreAfro | solo reggaetón y house | mar 12:17 y vie 16:43 | `[FREE] "{name}" - REGGAETON HOUSE LOOP KIT (Melodic, Reggaeton, House)` | filtra por palabras reggaeton/house |

Los horarios y textos vigentes mandan: releer la config del canal en Dropbox antes de proponer.

## Preguntar (solo lo que falte, todo junto)

1. Nombre del canal.
2. Género: guitarras, reggaetón house o afro R&B (o mezcla).
3. Links: ¿los de la tienda, Payhip o Rekonise propios? ¿Kits gratis o pagos?
4. Links de la competencia (ver la investigación).

Las imágenes van a `contenido/loop_kits/referencias/<slug>/fondos` (`--tipo kits`).

## Valores por defecto

- Kits desde la tienda en Dropbox, solo `01 - Loop Kits` y `02 - Production Kits`. Nunca Pending
  Approval, Free, Bundles, Drum Kits, Templates ni Archive.
- 1 o 2 videos por semana en días que no choquen con otro canal del mismo género.
- Rueda sin fin; sale primero el que hace más que no suena. 4 loops al azar (corto) o 6–8 (largo,
  2–3 min). Mínimo 4 loops por kit.
- Título y video con el **nombre corto real** del kit (lo anterior al primer « - »). Sin nombres
  inventados por IA.
- `cover_mode: dropbox`, fondos en `contenido/loop_kits/referencias/<slug>/fondos`. Sin imágenes IA.
- Licencia en una línea («cada kit tiene sus reglas, leerlas antes de usar»). No mezclar kits
  royalty-free con los que piden split.
- «(FREE)» / «[FREE]» va siempre en el título, también si el kit es pago (marketing).
- `{link}` es el link propio de cada kit, sin seguimiento (`track_links: false`). Sin link general:
  un kit sin link no se publica.
- Para filtrar por género mirar el nombre y la carpeta: hay kits mal etiquetados.

## Alta de canal

1. App: *Loop kits > Configuración de automatización > Crear automatización…*
   (`core/kit_channel_setup.create`). Config, catálogo y estado propios en `datos/loop_kits/<slug>/`.
2. Ajustar por CAS géneros, horarios, plantillas, tags y `kits.json` (ficha de ejemplo:
   `docs/kiezsa-loops.channel.json`). Mostrarle 3–4 títulos y una descripción renderizada.
3. Conectar YouTube desde la pestaña Conexiones (aprueba él). Queda en el Environment
   `kit-weekly-<slug>`, solo `master`. Verificar Dropbox y Telegram en ese Environment.
4. `gh workflow run kit-weekly.yml -f channel=<slug> -f dry_run=true`.
5. Piloto privado: `-f dry_run=false -f pilot=true`. Mostrárselo.
6. Con su OK: leer `gh variable get KIT_CHANNELS`, **agregar** `<slug>=<día>` (0 = lunes; es el día
   de preparación, 20:00) sin quitar los otros, y marcar el canal activo en el registro.
7. Cierre según las reglas comunes.

## Kits nuevos (lo más frecuente)

1. Confirmar que la carpeta está en Dropbox y tiene loops (un PREVIEW solo no cuenta).
2. Repartir sin preguntar y avisar: WyreSounds recibe todos; guitarras además a WyreGuitars y kiezsa
   loops; reggaetón/house además a WyreAfro.
3. Cargar en cada `kits.json` (nombre completo en WyreSounds, corto en los demás) con el link que él
   pase. Si dio un link para kits puntuales, no usarlo en otros.
4. Versiones que comparten melodías (`- Extended`): dejarlas inactivas.
5. Promos o descuentos: `config/kit_promo.json`, con fecha de inicio y fin para que se quiten solos.
6. Dry-run de los canales tocados y decirle cuándo sale cada kit nuevo.
