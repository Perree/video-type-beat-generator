---
name: canal-musica
description: Alta o ajuste de un canal de YouTube de música propia ambient/playlist (mixtapes), como WyreScapes (AllusionBeatz) y ambrnoir. Usar cuando el usuario quiera un canal de música para dormir, calmarse, estudiar o concentrarse, que no vende beats ni loops.
---

# Canal de música (mixtapes)

Leer primero [../reglas-canales.md](../reglas-canales.md). **Canal nuevo: arrancar por
[../investigacion-canal.md](../investigacion-canal.md)** (competencia, títulos, descripción, tags
e imágenes de Pinterest a Dropbox) y recién después los pasos de abajo.

Modelos: `PLAN_AMBRNOIR.md`,
`canal_nuevo_identidad.md`, `core/ambrnoir*.py`, `.github/workflows/ambrnoir-daily.yml`.

## Preguntar (solo lo que falte, todo junto)

1. Nicho y links de los canales a los que aspira (la competencia).
2. Nombre (si no tiene, proponer 3 con handle libre).
3. ¿Canal verificado con teléfono? Sin verificar, videos de menos de 15 min.
4. ¿Link en la descripción? (cuál)

Proponer vos: descripción del canal, palabras clave, tags, estética y títulos.

## Valores por defecto

- Música: la de `contenido/canales/wyrescapes/tracks` (no duplicar). Máximo 8 temas por video (con sus `_slowed`), turnándose si hay más; cada track **una sola vez** por
  video, orden al azar distinto en cada uno; primero los originales y después los `_slowed`. La
  duración es la suma (tope de unas 2 h).
- Una imagen fija por video, sin repetir hasta usarlas todas.
- Identidad visual constante (mismo tipo de escena, personaje y colores). Imágenes de Pinterest a
  `contenido/canales/<slug>/imagenes` (`--tipo musica`); variaciones con IA solo si las pide. Sin
  texto, logos ni patentes.
- Títulos: minúscula, cortos y directos, punto final, en inglés. En primera persona de compañía o
  de meta personal; nada de consejos («breathe as slowly as the sea»). Mirar los ganadores de las
  referencias y escribir variantes propias, no copias.
- Banco de títulos escrito por adelantado (sin API de Claude en la corrida); si se acaba, repite el
  más viejo.
- Publicación 12:00 AR, con hoy + 3 días ya subidos y programados.
- Si alguna imagen es de IA, declararlo y decirlo en la descripción; la música es original, sin IA.
- Un día perdido no se recupera: nunca dos videos el mismo día.

## Pasos

1. Hacer la investigación y sumar identidad, descripción del canal y palabras clave.
2. Módulos propios `core/<canal>*.py` reusando mixtape, render y subida; sin tocar los otros
   canales. Tope de duración verificado antes de subir.
3. Imágenes y estados (`datos/<canal>/{state,images,published}.json`) en Dropbox. Dry-run y
   revisar el video.
4. Conectar YouTube (aprueba él, con la cuenta de Google que él indique) y cargar el token como
   secreto. Verificar que el ID del canal coincida antes de cada subida.
5. Workflow calcado de `ambrnoir-daily.yml`, sumado al watchdog. Dry-run en Actions, piloto
   privado y, con su OK, activar.
6. Cierre según las reglas comunes.

Avisarle una vez: la misma música en varios canales puede contar como contenido reutilizado al pedir
monetización; conviene sumar pistas propias por canal.
