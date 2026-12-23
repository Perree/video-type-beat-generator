# BLACKWIRE: investigación y propuesta (23/12/2026)

Estado: **propuesta aprobada (23/12/2026)**, incluidas las imágenes y videos de Pinterest. El plan de
fases de abajo está aprobado (23/12/2026). Todavía no hay código, ficha ni imágenes.

Canal: `UCAplrp1Vak4kD1ta442KhVQ`. Referencias: `@prodbyRoomX`, `@voidxstation`.

## Datos

| | BLACKWIRE | Room X | VOID* |
|---|---|---|---|
| Subs | 14 | 4.420 | 1.310 |
| Vistas totales | ~1.000 | 2,25 M | 275 k |
| Ritmo | casi diario, 20:00 AR | cada 4–13 días, 07:30 AR | cada 2–4 días, 08:00 o 16:30 AR |
| Mediana por video | ~40 | miles | ~1.500 |
| Mejores | MURF 252, Party With The Boys 188, VOIDMAN 156 | SKYNWALKER 1,24 M, VILLAIN 99 k, RUN 98 k | TICKETS 152 k, JACKBØYS 45 k, TRAFFIC 21 k |

- Las tres miniaturas son cuadradas, blanco y negro, con grano y franjas negras. Las referencias
  repiten miradas/ojos brillantes, primeros planos y personajes reconocibles (Batman).
- La descripción de BLACKWIRE lleva el mismo bloque de tags que Room X; el campo de tags de YouTube
  está vacío y no hay hashtags.
- Catálogo (perfil `matwyre`, 1218 tracks): **30 beats** con tag don toliver / travis scott
  (30 don toliver, 27 travis, 21 dark; BPM 128–192, mediana 146). Quedan ~4 sin subir.
- Keywords (volumen/competencia): don toliver type beat 96/34, travis scott type beat 92/45,
  travis scott x don toliver type beat 81/45 (+57 %), don toliver x travis scott type beat 81/32.

## Propuesta

- **Identidad**: B/N con grano y cuadrado, más un acento rojo y un cable que cruza la tapa. Primer
  plano anónimo con mirada visible, antenas, cámaras de seguridad, autopistas de noche.
- **Ritmo**: cada 3 días, 08:00 AR. Primero los ~4 nuevos, después la rueda (vuelta de ~90 días).
- **Catálogo**: etiquetar en BeatStars más beats que de verdad suenen a Don Toliver / Travis Scott.
- **Test 1, imagen fija vs. recopilación de video**: 12 videos por brazo (~72 días), mismo título,
  descripción, hora y estilo de tapa; repetidos en pares parejos y sorteados. Mediana de vistas a
  día 7 y 28; retención a 30 s a mano en Studio. Gana si rinde 1,5 veces o más a día 7 y sigue
  arriba a día 28; si no, imagen fija. Orientativo, no concluyente.
- **Test 2**: tapa con mirada vs. sin mirada.
- **Metadata**: mismo título; completar el campo de tags; sumar `#TravisScott #DonToliver #TypeBeat`.

## Cambios del 23/12/2026 (mandan sobre lo de arriba)

- **Imágenes como las de Room X y VOID**: personajes de cine y cómic (Batman, Joker, John Wick y
  similares), criaturas y ojos en primer plano; B/N, grano y fondo oscuro. Se descarta la estética de
  figuras anónimas. El acento rojo con cable quedó descartado en la fase 3: sin acento.
- **Una fase por vez.** No se corren en paralelo.
- Pinterest se usa desde el Chrome del usuario.

## Riesgos

- Pinterest no otorga licencia; los clips de películas o videoclips pueden traer reclamos.
- El bloque largo de tags en la descripción puede contar como metadata engañosa para YouTube.

## Plan de implementación (una fase por chat)

Al aprobarse, pasarlo a `PLAN_AUTOMATIZACION.md`. Cada fase cierra con commit, merge y push solo si
está en verde.

| Fase | Modelo | Qué hace | Listo cuando | Depende de |
|---|---|---|---|---|
| 1. Imágenes | Sonnet | 60–80 imágenes de Pinterest (B/N, grano, mirada visible), hoja numerada, `channel_images.py subir blackwire --tipo beats` | el usuario aprobó la hoja y están en Dropbox | — |
| 2. Videos | Sonnet | ~30 clips de Pinterest que aguanten el recorte 1232×1080; guardar la URL de origen de cada uno | aprobados, en `contenido/canales/blackwire/clips` y en Dropbox | — |
| 3. Identidad y SEO | Sonnet | `core/beat_blackwire_seo.py` (título igual, descripción, campo de tags, hashtags) y acento rojo con cable en tapa y video; tests `unittest` | tests en verde y muestra aprobada | — |
| 4. Alta del canal | Sonnet | ficha en pausa (modo `alternate`, cada 3 días, 08:00 AR), historial con los 26 ya publicados, conectar YouTube, dry-run | el dry-run elige un beat sin publicar | 1, 2, 3 |
| 5. Piloto y activación | Sonnet | un render imagen y uno video; frenar el sistema que sube hoy; activar | primer video programado y verificado | 4 |
| 6. Medición | Haiku | reporte imagen vs. video a día 7 y 28 | decisión del test (~100 días) | 5 |

Las fases 1, 2 y 3 pueden correr a la vez.

## Abierto

- Quién o qué sube hoy BLACKWIRE (no figura en el repo): hay que frenarlo antes de activar.
