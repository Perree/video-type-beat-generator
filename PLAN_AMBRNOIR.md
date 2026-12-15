# Plan: automatizar el canal ambrnoir

**COMPLETADO el 2026-12-08.** Canal conectado, workflow `ambrnoir-daily` activo, primeros videos subidos
(08/12 14:59 y 10/12 12:00 AR). Commits 5d51d93 y 43ab29a.

Autocontenido. No hace falta leer el chat anterior. Identidad del canal (descripción, tags, estética): `canal_nuevo_identidad.md`.

## Decisiones del usuario (2026-12-08)
- Videos de **menos de 15 minutos** (el canal no se va a verificar con teléfono). Tope: 885 s. Verificar la duración final antes de subir.
- **Un video cada 2 días**, contando desde la fecha del primero. El primero se quiere subir **hoy**.
- Misma música que Allusion, **variando** qué pistas entran y en qué orden.
- Arrancar con las 9 imágenes que hay; más adelante genera otras.
- Cuando esté listo, **pedirle que conecte el YouTube** y dejar todo automatizado.

## Material
- Pistas: las de `contenido/canales/wyrescapes/tracks` en Dropbox (no duplicar). 16 WAV: originales 186–249 s, `_slowed` 240–317 s. Entran 3 o 4 por video.
- Imágenes: `C:\Users\matia\Desktop\ambrnoir\imagenes\ambrnoir_01..09.png` → copiar a `E:\Dropbox\Soft Projects\Type Beat Generator\contenido\canales\ambrnoir\imagenes`.
- `07_garage` y `09_hotel` tienen insignias y patentes inventadas: estado inicial de imágenes con `cycle_used` = esas dos, así recién salen en la segunda vuelta.

## Diseño
No tocar el flujo de Allusion. Módulos chicos nuevos en `core/ambrnoir*.py` + `scripts/ambrnoir_run.py`, reusando:
- `mixtape.plan_mixtape(..., max_seconds=885)` (ya prioriza las menos usadas y baraja) y `mixtape.record_use`
- `image_rotation.pick_image`, `mixtape_render.render`, `wyrescapes_upload.make_thumbnail`
- `wyrescapes_cloud.list_folder/download`, `kit_cloud.read_json_rev/write_json` (CAS)
- `wyrescapes_cloud_save.add_published/apply_tracks/apply_image` (ojo: `add_published` arma nombres `wyrescapes_AAAAMMDD.mp4` para días perdidos)
- `youtube.upload(..., synthetic_media=True)`, `wyrescapes_daily.slot_for` (12:00 AR; si ya pasó, ahora + 15 min)
- Modelo a imitar: `core/wyrescapes_cloud_run.py`, `scripts/wyrescapes_cloud_run.py`, `core/wyrescapes_buffer.py`

Estados en Dropbox `datos/ambrnoir/{state,images,published}.json` (crearlos; si faltan en una corrida, error).
Banco de títulos en el repo: `config/ambrnoir_titles.json` (sin banco mensual).
Día de publicación: `(día - inicio).days % 2 == 0`. Búfer: hoy + 3 días (máximo 2 subidas por corrida).
Antes de subir, verificar que el token sea del canal guardado en `config/ambrnoir.json`. Nunca subir a otro canal.
La miniatura personalizada va a fallar sin verificación: `youtube.upload` ya lo atrapa. Como el video es una imagen fija, la miniatura automática es la imagen.

## Descripción de cada video
```
{línea en minúscula que continúa el título}

put this on, set one goal, and don't get up until it's done.

visuals created with AI. all music is original, made without AI.

#deepfocus #ambient #flowstate
```
Tags: los de `canal_nuevo_identidad.md`. Sin link de Spotify.

## Títulos (análisis nuevo)
Revisados hoy @lucent-100 y @3ternal_2. @SansSylvna no se volvió a revisar (dato anterior: "so I decided to build it myself", 338k).

Lo que más funcionó: `lock the f*** in.` 2,4M · `you have to make it.` 1,2M · `You're only One step away from This` 1,1M · `youre closer than you think.` 669k · `the quiet side of winning` 631k · `get rich and disapear.` 552k · `songs to retire your parents to.` 514k · `pressure creates diamonds.` 497k.

Conclusiones:
- Gana lo corto y directo: orden, promesa de cercanía o recompensa. Los títulos propuestos antes eran más poéticos y menos directos.
- Repiten sus títulos ganadores muchas veces.
- lucent agrega `(playlist)`; se recomienda hacerlo para que se entienda que es música.
- Los virales son de meses atrás y de 1 a 5 horas; sus videos recientes hacen cientos o pocos miles. Con videos de 14 min no esperar lo mismo.

Formato: minúscula, punto final, ` (playlist)`. Variantes propias, no copias. Reemplazan la lista de 30 de `canal_nuevo_identidad.md` (actualizarla). Orden de publicación:

1. lock in. nobody is coming. (playlist)
2. you're closer than it feels. (playlist)
3. you have to make this work. (playlist)
4. pov: the bet on yourself paid off. (playlist)
5. the quiet side of getting there. (playlist)
6. songs to buy your mom a house to. (playlist)
7. disappear and come back rich. (playlist)
8. one more night like this and you're there. (playlist)
9. pov: this is your view next year. (playlist)
10. stay locked in. (playlist)
11. nobody claps until you win. (playlist)
12. work until the old life is gone. (playlist)
13. pov: you didn't quit in december. (playlist)
14. the reward for working in silence. (playlist)
15. you can't stop now. (playlist)
16. pov: you finally stopped checking the price. (playlist)
17. build it while they sleep. (playlist)
18. this is closer than you think it is. (playlist)
19. pov: your parents never work again. (playlist)
20. be impossible to ignore. (playlist)
21. the life you keep picturing. (playlist)
22. no days off from your own dream. (playlist)
23. pov: the first morning with nothing to prove. (playlist)
24. music to take over quietly to. (playlist)
25. finish what you started. (playlist)
26. pressure means you're in it. (playlist)
27. pov: it started on a night like this. (playlist)
28. earn the silence. (playlist)
29. they will call it luck. (playlist)
30. make this the year it changes. (playlist)

## Conectar YouTube (lo hace el usuario)
1. El usuario crea el canal "ambrnoir" (nombre, foto, descripción de la identidad).
2. Script de conexión: `youtube.authorize()` abre el navegador, muestra título e id del canal y pide confirmar; guarda el id en `config/ambrnoir.json`.
3. Subir el token como secreto `AMBRNOIR_YT_TOKEN_JSON` al environment `wyrescapes` (`gh secret set ... --env wyrescapes`, por stdin, sin mostrarlo). Ahí ya están los secretos de Dropbox.

El usuario aprueba el acceso de Google en el navegador; no ingresar credenciales por él.

## Workflow
`.github/workflows/ambrnoir-daily.yml`, calcado de `wyrescapes-daily.yml` (mismo environment, crons, respaldo por `workflow_run` de `type-beats-daily`, inputs `dry_run` y `private_pilot`). Repo público `Perree/video-type-beat-generator`: nada sensible en logs.

## Orden de trabajo
1. Módulos + tests (tope de 885 s, variación de pistas, cada 2 días, canal correcto, no duplicar).
2. Copiar imágenes a Dropbox, crear estados, correr dry-run local y mirar el video.
3. Commit, merge a master y push (costumbre del proyecto cuando está en verde).
4. Pedirle que conecte el canal; subir el secreto.
5. Dry-run en Actions, después corrida real y confirmar el link y la hora del primer video.

## Avisarle
La misma música en dos canales puede contar como contenido reutilizado al pedir monetización. Conviene sumar pistas propias de ambrnoir.
