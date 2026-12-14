"""Imágenes de fondo de un canal nuevo: bajar de Pinterest, revisar y subir a Dropbox.

``bajar`` deja los archivos en ``tokens/<slug>_pinterest`` (fuera de git) y ``hoja`` arma una
grilla numerada para que el usuario apruebe. ``subir`` nunca pisa ni borra lo que ya está.
"""
import hashlib
import io
import urllib.parse
import urllib.request
from pathlib import Path

from core import dropbox_layout as L

HOST = 'i.pinimg.com'
EXTS = ('.jpg', '.jpeg', '.png', '.webp')
MAX_BYTES = 20 * 1024 * 1024
MIN_SIDE = 700
KINDS = ('beats', 'kits', 'musica')


class ImageError(Exception):
    pass


def check_slug(slug):
    if not slug.strip() or slug != slug.strip() or any(c in slug for c in '/\\:') or '..' in slug:
        raise ImageError(f'slug inválido: {slug!r}')
    return slug


def remote_folder(kind, slug):
    check_slug(slug)
    if kind == 'beats':
        return f'{L.CHANNELS_DIR}/{slug}/fondos'
    if kind == 'kits':
        return f'{L.KITS_REFS_DIR}/{slug}/fondos'
    if kind == 'musica':
        return f'{L.CHANNELS_DIR}/{slug}/imagenes'
    raise ImageError(f'tipo desconocido: {kind!r}')


def _check_url(url):
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != 'https' or parts.hostname != HOST or not parts.path.lower().endswith(EXTS):
        raise ImageError(f'no es una imagen de Pinterest: {url}')


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(request, timeout=30) as response:
        _check_url(response.geturl())
        return response.read(MAX_BYTES + 1)


def _size(raw):
    from PIL import Image
    with Image.open(io.BytesIO(raw)) as image:
        image.verify()
        return image.size


def download(urls, folder, get=fetch, min_side=MIN_SIDE):
    """``(nombres bajados, [(url, motivo)])``. Saltea repetidas, chicas y lo que no sea imagen."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    seen = {hashlib.sha256(p.read_bytes()).digest() for p in images(folder)}
    saved, skipped = [], []
    for url in dict.fromkeys(u.strip() for u in urls if u.strip()):
        try:
            _check_url(url)
            raw = get(url)
            if len(raw) > MAX_BYTES:
                raise ImageError('demasiado grande')
            width, height = _size(raw)
            if min(width, height) < min_side:
                raise ImageError(f'chica ({width}x{height})')
            digest = hashlib.sha256(raw).digest()
            if digest in seen:
                raise ImageError('repetida')
        except Exception as error:  # una imagen mala no frena a las demás
            skipped.append((url, str(error)))
            continue
        seen.add(digest)
        name = urllib.parse.urlsplit(url).path.rsplit('/', 1)[-1]
        (folder / name).write_bytes(raw)
        saved.append(name)
    return saved, skipped


def images(folder):
    """Orden estable: el número de la hoja es la posición en esta lista (desde 1)."""
    return sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in EXTS)


def sheet(folder, target, columns=6, cell=300):
    from PIL import Image, ImageDraw, ImageOps
    paths = images(folder)
    if not paths:
        raise ImageError('no hay imágenes para mostrar')
    rows = (len(paths) + columns - 1) // columns
    canvas = Image.new('RGB', (columns * cell, rows * cell), 'black')
    draw = ImageDraw.Draw(canvas)
    for index, path in enumerate(paths):
        x, y = (index % columns) * cell, (index // columns) * cell
        with Image.open(path) as image:
            thumb = ImageOps.contain(image.convert('RGB'), (cell - 6, cell - 6))
        canvas.paste(thumb, (x + (cell - thumb.width) // 2, y + (cell - thumb.height) // 2))
        draw.rectangle((x + 3, y + 3, x + 40, y + 20), fill='black')
        draw.text((x + 8, y + 6), str(index + 1), fill='white')
    canvas.save(target, quality=85)
    return len(paths)


def content_hash(raw):
    """El ``content_hash`` de Dropbox: sha256 de los sha256 de cada bloque de 4 MB."""
    step = 4 * 1024 * 1024
    blocks = [hashlib.sha256(raw[i:i + step]).digest() for i in range(0, len(raw), step)]
    return hashlib.sha256(b''.join(blocks)).hexdigest()


def _listing(dbx, folder):
    import dropbox
    try:
        result = dbx.files_list_folder(folder)
    except dropbox.exceptions.ApiError as error:
        if error.error.is_path() and error.error.get_path().is_not_found():
            return []  # canal nuevo: la carpeta la crea la primera subida
        raise
    entries = list(result.entries)
    while result.has_more:
        result = dbx.files_list_folder_continue(result.cursor)
        entries += result.entries
    return entries


def upload(folder, remote, dbx, skip=()):
    """Sube lo que falta (``skip``: números de la hoja vetados). Devuelve ``(subidas, ya_estaban)``."""
    from dropbox.files import WriteMode
    paths = images(folder)
    bad = [n for n in skip if not 1 <= n <= len(paths)]
    if bad:
        raise ImageError(f'números fuera de la hoja: {bad}')
    have = {getattr(e, 'content_hash', None) for e in _listing(dbx, remote)}
    uploaded, present = [], []
    for number, path in enumerate(paths, 1):
        if number in skip:
            continue
        raw = path.read_bytes()
        expected = content_hash(raw)
        if expected in have:
            present.append(path.name)
            continue
        meta = dbx.files_upload(raw, f'{remote}/{path.name}', mode=WriteMode.add, autorename=False)
        if meta.content_hash != expected:
            raise ImageError(f'la subida no coincide: {path.name}')
        have.add(expected)
        uploaded.append(path.name)
    return uploaded, present
