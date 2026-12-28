"""Per-channel visual options and bounded local/Dropbox resource acquisition."""
import math
from pathlib import Path
from core.beat_assets import IMAGE_SUFFIXES, MAX_VIDEO_BYTES, select_image
from core.beat_download import dropbox_path
from core.beat_http import BeatError
from core.beat_rotation import changed_image

VIDEO_SUFFIXES = {'.mp4', '.mov', '.mkv', '.webm'}


def options(channel):
    raw = channel.get('visual', {})
    if not isinstance(raw, dict):
        raise ValueError('invalid_visual_options')
    result = dict(mode='image', video_source='local', videos_folder='',
                  clip_min_seconds=3, clip_max_seconds=6,
                  thumbnail_source='auto', thumbnail_path='')
    result.update(raw)
    # fixed_bars: cada clip recortado al centro a 1232x1080 entre franjas negras de 344 px.
    if result.get('video_fit', 'cover') not in ('cover', 'contain', 'square', 'fixed_bars'):
        raise ValueError('invalid_video_fit')
    if 'intro' in result:
        from core.beat_intro import intro_options
        result['intro'] = intro_options(result['intro'])
    if 'thumbnail_logo' in result:
        from core.beat_thumb_logo import logo_options
        result['thumbnail_logo'] = logo_options(result['thumbnail_logo'])
    if 'thumbnail_badges' in result:
        from core.beat_thumb_badges import badge_options
        result['thumbnail_badges'] = badge_options(result['thumbnail_badges'])
    if 'chat_bubble' in result:
        from core.beat_chat_bubble import bubble_options
        result['chat_bubble'] = bubble_options(result['chat_bubble'])
    if result.get('film_overlay', 'none') not in ('none', 'film_gate_red_v1'):
        raise ValueError('invalid_film_overlay')
    from core.beat_film_overlay import GRADES
    if type(result.get('grade', 'none')) is not str or result.get('grade', 'none') not in GRADES:
        raise ValueError('invalid_grade')
    if 'title_overlay' in result:
        from core.beat_title_overlay import title_options
        result['title_overlay'] = title_options(result['title_overlay'])
    if 'video_groups' in result:
        from core.beat_video_groups import validate
        validate(result['video_groups'])
        if result['mode'] != 'video':
            raise ValueError('video_groups_require_interval_video')
        if result['video_source'] == 'dropbox':
            for group in result['video_groups']:
                dropbox_path(group['folder'])
    # section_cuts: el montaje cambia de clip al empezar cada parte del beat (Fase 4 ey mat).
    if type(result.get('section_cuts', False)) is not bool:
        raise ValueError('invalid_section_cuts')
    if type(result.get('plain_image', False)) is not bool:
        raise ValueError('invalid_plain_image')
    # spread_clips: cortes cortos repartidos entre todos los clips, sin bucle (BLACKWIRE).
    if type(result.get('spread_clips', False)) is not bool:
        raise ValueError('invalid_spread_clips')
    # image_focus_y: qué altura de la foto conservan fixed_bars y square (0 arriba, .5 centro).
    focus = result.get('image_focus_y', .5)
    if type(focus) not in (int, float) or not 0 <= focus <= 1:
        raise ValueError('invalid_image_focus')
    # image_focus_by_file: altura propia de cada foto (por nombre de archivo) para no cortar caras.
    by_file = result.get('image_focus_by_file', {})
    if (type(by_file) is not dict or len(by_file) > 1000
            or any(type(y) not in (int, float) or not 0 <= y <= 1 for y in by_file.values())):
        raise ValueError('invalid_image_focus')
    # image_focus_x_by_file: lo mismo en horizontal (0 izquierda, 1 derecha).
    across = result.get('image_focus_x_by_file', {})
    if (type(across) is not dict or len(across) > 1000
            or any(type(x) not in (int, float) or not 0 <= x <= 1 for x in across.values())):
        raise ValueError('invalid_image_focus')
    # custom_thumbnail: False → no se sube miniatura; YouTube usa un cuadro del video
    # (canales sin verificación por teléfono, donde thumbnails.set falla siempre).
    if type(result.get('custom_thumbnail', True)) is not bool:
        raise ValueError('invalid_custom_thumbnail')
    # fixed_bars y square recortan al mismo rectángulo central en todas las fotos.
    if result.get('image_fit', 'cover') not in ('cover', 'contain', 'fixed_bars', 'square'):
        raise ValueError('invalid_image_fit')
    if (result['mode'] not in ('image', 'video', 'alternate')
            or result['video_source'] not in ('local', 'dropbox')
            or result['thumbnail_source'] not in ('auto', 'local', 'dropbox')):
        raise ValueError('invalid_visual_mode')
    for key in ('videos_folder', 'thumbnail_path'):
        if not isinstance(result[key], str) or len(result[key]) > 1000 or any(ord(c) < 32 for c in result[key]):
            raise ValueError('invalid_visual_path')
    for key in ('clip_min_seconds', 'clip_max_seconds'):
        value = result[key]
        if (isinstance(value, bool) or not isinstance(value, (int, float))
                or not math.isfinite(value) or not .5 <= value <= 30):
            raise ValueError('invalid_clip_duration')
    if result['clip_min_seconds'] > result['clip_max_seconds']:
        raise ValueError('invalid_clip_duration')
    margin = result.get('source_trim_seconds', 0)
    if (type(margin) not in (int, float) or not math.isfinite(margin) or not 0 <= margin <= 60):
        raise ValueError('invalid_source_trim')
    if math.ceil(result['clip_min_seconds'] * 30) > math.floor(result['clip_max_seconds'] * 30):
        raise ValueError('El rango de fragmentos debe contener al menos un cuadro a 30 FPS.')
    if result['video_source'] == 'dropbox' and result['videos_folder']:
        dropbox_path(result['videos_folder'])
    if result['thumbnail_source'] == 'dropbox' and result['thumbnail_path']:
        dropbox_path(result['thumbnail_path'])
    return result


def image_focus(spec, path):
    """Altura de recorte de una foto: la suya en image_focus_by_file o image_focus_y."""
    name = str(path).replace('\\', '/').rsplit('/', 1)[-1].casefold()
    by_file = {key.casefold(): y for key, y in spec.get('image_focus_by_file', {}).items()}
    return by_file.get(name, spec.get('image_focus_y', .5))


def image_focus_x(spec, path):
    """Posición horizontal del recorte de una foto (image_focus_x_by_file o el centro)."""
    name = str(path).replace('\\', '/').rsplit('/', 1)[-1].casefold()
    by_file = {key.casefold(): x for key, x in spec.get('image_focus_x_by_file', {}).items()}
    return by_file.get(name, .5)


def local_catalog(folder, suffixes, limit):
    root = Path(folder)
    if not folder or not root.is_dir():
        raise BeatError('resource_folder_missing')
    result = []
    for index, path in enumerate(root.iterdir()):
        if index >= 5000:
            raise BeatError('resource_catalog_limit')
        if path.is_symlink() or not path.is_file() or path.suffix.lower() not in suffixes:
            continue
        size = path.stat().st_size
        if 0 < size <= limit:
            result.append({'path': str(path.resolve()), 'size': size, 'source': 'local'})
    return sorted(result, key=lambda row: row['path'])


def video_catalog(spec, dropbox):
    if spec['video_source'] == 'local':
        rows = local_catalog(spec['videos_folder'], VIDEO_SUFFIXES, MAX_VIDEO_BYTES)
    else:
        rows = [dict(row, source='dropbox') for row in dropbox.list_videos(spec['videos_folder'])]
    if not rows:
        raise BeatError('video_catalog_empty')
    return rows


def fetch(row, target, limit, dropbox):
    if row.get('source', 'dropbox') == 'dropbox':
        dropbox.download(row['path'], target, limit, rev=row.get('rev'))
        return
    source = Path(row['path'])
    if source.is_symlink():
        raise BeatError('local_resource_changed')
    size = 0
    with source.open('rb') as incoming, target.open('wb') as outgoing:
        while True:
            chunk = incoming.read(65536)
            if not chunk:
                break
            size += len(chunk)
            if size > limit:
                raise BeatError('download_limit')
            outgoing.write(chunk)
    if size != row['size']:
        raise BeatError('local_resource_changed')


def image_resource(channel, genre, state, job, dropbox, exclude=()):
    # Preserve the existing Dropbox catalog when configured for this genre.
    if genre in channel.get('dropbox_images', {}):
        return select_image(channel, genre, state, job, dropbox, exclude)
    if channel.get('images_folder'):
        rows = [row for row in local_catalog(channel['images_folder'], IMAGE_SUFFIXES, 20 * 1024 * 1024)
                if row['path'] not in exclude]
        if not rows:
            raise BeatError('image_catalog_empty')
        reserved = job.get('visual_snapshot')
        if reserved:
            selected = next((row for row in rows if row['path'] == reserved['path']), None)
            if selected is None:
                raise BeatError('reserved_image_missing')
            return selected
        rows = changed_image(rows, state, job)
        return rows[(job['cycle'] - 1) % len(rows)]
    return select_image(channel, genre, state, job, dropbox, exclude)


def thumbnail_resource(spec):
    if spec['thumbnail_source'] == 'auto':
        return None
    path = spec['thumbnail_path']
    if not path:
        raise BeatError('thumbnail_required')
    if spec['thumbnail_source'] == 'dropbox':
        dropbox_path(path)
        return {'path': path, 'source': 'dropbox'}
    local = Path(path)
    if not local.is_file() or local.is_symlink() or not 0 < local.stat().st_size <= 20 * 1024 * 1024:
        raise BeatError('thumbnail_rejected')
    return {'path': str(local.resolve()), 'size': local.stat().st_size, 'source': 'local'}
