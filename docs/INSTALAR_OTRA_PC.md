# Instalar en otra computadora (Windows)

Guía para que Claude Code deje el proyecto listo en una PC nueva. Pedido típico:
«Cloná https://github.com/Perree/video-type-beat-generator y seguí docs/INSTALAR_OTRA_PC.md».

## Para Claude: qué instalar

Comprobá primero qué ya está instalado y saltealo. Comandos en PowerShell.

1. Programas:

   ```powershell
   winget install --id Git.Git -e
   winget install --id GitHub.cli -e
   winget install --id Python.Python.3.12 -e
   winget install --id Gyan.FFmpeg -e
   ```

   Después hay que abrir una terminal nueva (o reiniciar Claude Code) para que se vean en el `PATH`.

2. Proyecto (si todavía no está clonado):

   ```powershell
   git clone https://github.com/Perree/video-type-beat-generator.git
   ```

3. Dentro de la carpeta:

   ```powershell
   py -3.12 -m venv .venv
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   if (-not (Test-Path config\app_config.json)) { Copy-Item config\app_config.example.json config\app_config.json }
   ```

4. Comprobación:

   ```powershell
   ffmpeg -version
   .venv\Scripts\python.exe scripts\smoke_cloud_credentials.py
   .venv\Scripts\python.exe main.py
   ```

## Para el usuario: lo que Claude no hace por vos

Son inicios de sesión y claves. Hacelos vos, sin pegar ninguna clave en el chat.

1. `gh auth login` con la cuenta `Perree`.
2. En la app: Conexiones → «Esta PC» → autorizar **Dropbox**.
3. En la misma pantalla: «Importar client_secret.json…» (de Google). Pasalo en un pendrive, nunca por el repo.

Los canales **no hay que reconectarlos**: sus tokens ya están en GitHub y las automatizaciones siguen
corriendo sin ninguna PC. Solo un canal nuevo necesita autorizar YouTube. Más detalle en
[CLOUD_CREDENTIALS.md](CLOUD_CREDENTIALS.md).

## Lo que no viaja con el repo

El repo es público, así que esto queda afuera a propósito y, si lo necesitás, se copia a mano:

- `config/app_config.json` (tus canales y rutas de la app).
- Las carpetas `beats/`, `images/`, `videos/`, `library/` y `contenido/`.
- `tokens/` no hace falta copiarla: no la copies.

## Notas de investigación (privadas)

Las notas de competencia no van al repo, que es público. Están en Dropbox, en
`Soft Projects/Type Beat Generator/notas-investigacion/`. Antes de crear o rediseñar un canal,
leé ahí las que correspondan. Las notas nuevas guardalas en esa misma carpeta, sin commitearlas.

## Para trabajar entre dos PC

- Antes de dejar una: pedí «commiteá y subí los cambios».
- Al sentarte en la otra: «traé lo último» (`git pull`).
- Crear o cambiar un canal: pedilo normal; las guías están en `.claude/skills/`.
