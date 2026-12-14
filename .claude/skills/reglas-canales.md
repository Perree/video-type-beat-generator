# Reglas comunes a todos los canales

Las usan las skills `canal-beats`, `canal-loopkits` y `canal-musica`. Son decisiones del usuario:
no volver a preguntarlas.

## Cómo trabajar

- Responder en español rioplatense, corto y sin tecnicismos de más.
- Preguntar **solo** lo que la skill marca como «preguntar», todo junto y una sola vez. Lo demás sale
  de los valores por defecto. Si el usuario ya lo dijo en el mensaje, no repreguntar.
- Hacer todo lo posible sin pedir permiso paso a paso. En un canal nuevo, frenar en tres momentos:
  aprobar la propuesta (`investigacion-canal.md`), conectar YouTube (lo aprueba él en el navegador)
  y antes de activar (mostrarle el piloto).
- Antes de escribir código, plan de 5 líneas máximo. Código nuevo en `core/`, sin agrandar `main.py`.

## Contenido

- **El canal nunca frena.** Al terminar beats, kits, tracks, títulos o imágenes, la rueda vuelve a
  empezar. Lo nuevo entra solo y con prioridad.
- Aviso por Telegram si queda poco material (menos de 50 imágenes; 5 beats nuevos o menos).
- Cada canal tiene su estética, títulos, descripción y tags propios, aunque el audio sea el mismo.
- Los títulos varían para que no se vea repetitivo, sin cambiar la estructura aprobada.
- Imagen siempre centrada y con la misma dimensión en todos los videos del canal.
- Las imágenes salen de Pinterest o las pasa él. No generar con IA
  ni gastar créditos salvo pedido explícito. Avisar una vez el riesgo de copyright, no insistir.
- No inventar artistas, créditos, links, BPM ni tonalidad. Año: en nov y dic vale el actual y el
  siguiente; desde enero solo el actual (`core/beat_year.py`).
- Si hay contenido hecho con IA, declararlo a YouTube (`containsSyntheticMedia`).
- Sin comentarios automáticos ni fijados.
- Links cortos (`rkns.link`, `payhip.com/b/…`, `wyresounds.com/b/…`), sin `utm_*`.

## Seguridad

- No tocar otros canales. Toda escritura en Dropbox es con CAS: copia previa en `tokens/`,
  releer después y verificar que los demás quedaron iguales.
- El repo es público: nada de tokens, correos de cuentas ni datos privados en git o en logs.
- Secretos solo por stdin a GitHub Secrets. Nunca imprimirlos.
- Canal nuevo siempre **en pausa** hasta aprobar el piloto. Verificar que el OAuth devolvió el canal
  correcto (nombre, handle e ID) antes de guardar nada.
- Tests con `unittest` (el runner no tiene `pytest`: rompería la corrida de todos los canales).
- Usar `.venv\Scripts\python.exe` (el Python del sistema no tiene `dropbox`).

## Nube

- Todo corre en GitHub Actions, sin la PC prendida. Los crons llegan tarde: dejar videos
  programados por adelantado y no depender de la hora exacta.
- Cupo compartido de 25 subidas por día (`docs/UPLOAD_BUDGET.md`).
- Un workflow nuevo se suma al watchdog (`core/watchdog.py`).

## Cierre

Verificar links y horario del primer video, anotar en `docs/<CANAL>.md` y en
`PLAN_AUTOMATIZACION.md`, commit, merge a `master` y push solo si está todo en verde. Si el usuario
cambió o agregó una regla general en el proceso, sumarla a la skill que corresponda.
