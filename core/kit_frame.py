# -*- coding: utf-8 -*-
"""Cuadro 16:9 uniforme para los videos de loop kits (``kit_preview.frame``).

La imagen se recorta a cuadrado y va siempre del mismo tamaño al centro; los costados son la
misma imagen agrandada, difuminada y oscurecida (``kit_cover.to_video_frame``). Encima van el
nombre del kit, el logo del canal y, si se configura, un aviso (p. ej. los Términos de
Uso). La miniatura sale del mismo cuadro, sin el aviso. Sin la clave en la config no se usa
nada de este módulo.
"""
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from core import kit_cover
from core.beat_title_overlay import FONT_DIR, FONTS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIDTH, HEIGHT = 1920, 1080
FONT_FILES = {**{key: str(FONT_DIR / name) for key, name in FONTS.items()},
              'oswald': os.path.join(kit_cover.FONTS_DIR, 'Oswald.ttf'),
              'poppins': str(FONT_DIR / 'Poppins-Medium.ttf')}

# Ubicaciones del nombre. ``square`` y ``square_top`` en píxeles; ``name_y`` es el centro
# vertical del texto en el cuadro, ``max_width`` su ancho tope y ``max_size`` (opcional) el
# cuerpo de letra máximo para que no pise la imagen.
POSITIONS = {
    'center': {'square': 972, 'square_top': 54, 'name_y': 540, 'max_width': 900, 'fade': 0.0},
    'bottom': {'square': 972, 'square_top': 54, 'name_y': 880, 'max_width': 900, 'fade': 0.65},
    'below': {'square': 790, 'square_top': 32, 'name_y': 953, 'max_width': 1600, 'fade': 0.0,
              'max_size': 170},
}

# Con aviso, el nombre sube para dejarle lugar. El aviso queda sobre la parte baja de la
# imagen, bien arriba de la barra de reproducción de YouTube (que tapa el borde inferior).
NOTICE_PLACES = {
    'center': {},
    'bottom': {'name_y': 772, 'fade': 0.8, 'max_size': 170},
    'below': {'square': 700, 'square_top': 30, 'name_y': 800},
}

DEFAULTS = {
    'enabled': True,
    'position': 'bottom',
    'crop_top': 0.3,           # en verticales: parte del sobrante que se recorta arriba (0..1)
    'crop_by_file': {},        # excepciones por nombre de la imagen: {"foto.jpg": 0.7}
    'blur_radius': 0.04,
    'brightness': 0.45,
    'shadow_opacity': 0.55,
    'name': {
        'enabled': True,
        'font': 'great_vibes',
        'fallback_font': 'oswald',  # si el nombre no entra ni en dos líneas
        'size': 200,
        'min_size': 120,
        'color': '#ffffff',
        'weight': 2,                # px que se engrosa el trazo, para que se lea
        'outline': 3,               # px de contorno oscuro
        'glow_opacity': 0.8,
    },
    'logo': {'path': '', 'height': 150, 'opacity': 0.75, 'corner': 'top_right', 'margin': 40},
    # Aviso: ``text`` vacío = sin aviso. ``\n`` corta la línea; ``y`` es su centro en el cuadro.
    # ``thumbnail``: si el aviso también va en la miniatura.
    'notice': {'text': '', 'font': 'poppins', 'size': 30, 'color': '#ffffff', 'opacity': 0.95,
               'y': 912, 'thumbnail': False},
}


class KitFrameError(Exception):
    """Config del cuadro mal formada o falta un archivo."""


def settings(raw):
    """Config completa del cuadro, o None si ``raw`` falta o tiene ``enabled`` falso."""
    if raw is None or raw is False:
        return None
    if not isinstance(raw, dict):
        raise KitFrameError('kit_preview.frame tiene que ser un objeto')
    if raw.get('enabled', True) is False:
        return None
    cfg = kit_cover._merge(DEFAULTS, raw)
    if cfg['position'] not in POSITIONS:
        raise KitFrameError('kit_preview.frame.position desconocida')
    if any(cfg['name'][key] not in FONT_FILES for key in ('font', 'fallback_font')):
        raise KitFrameError('kit_preview.frame.name: fuente desconocida')
    if cfg['notice']['font'] not in FONT_FILES or not isinstance(cfg['notice']['text'], str):
        raise KitFrameError('kit_preview.frame.notice mal formado')
    if cfg['logo']['corner'] not in ('top_left', 'top_right', 'bottom_left', 'bottom_right'):
        raise KitFrameError('kit_preview.frame.logo.corner desconocida')
    return cfg


def square_crop(img, size, crop_top):
    """Recorte cuadrado a ``size``: centrado a lo ancho y, en verticales, hacia arriba."""
    side = min(img.size)
    left = (img.width - side) // 2
    top = int(round((img.height - side) * min(max(crop_top, 0.0), 1.0)))
    return img.crop((left, top, left + side, top + side)).resize((size, size), Image.LANCZOS)


def crop_for(cfg, image_path):
    """``crop_top`` de la imagen: su excepción en ``crop_by_file`` o el general."""
    by_file = {str(k).casefold(): v for k, v in cfg['crop_by_file'].items()}
    return by_file.get(os.path.basename(image_path).casefold(), cfg['crop_top'])


def display_text(name):
    """Las palabras en mayúsculas pasan a capitalizadas: en cursiva no se leen todas altas."""
    words = []
    for word in str(name or '').split():
        letters = [c for c in word if c.isalpha()]
        words.append(word.capitalize() if len(letters) > 2 and word.isupper() else word)
    return ' '.join(words)


def _font(key, size):
    font = ImageFont.truetype(FONT_FILES[key], size)
    if key == 'oswald':
        try:
            font.set_variation_by_axes([600])
        except Exception:  # FreeType sin variaciones: se usa el peso por defecto
            pass
    return font


def _two_lines(words, font):
    """Corte en dos líneas con la más ancha lo más angosta posible."""
    options = [[' '.join(words[:i]), ' '.join(words[i:])] for i in range(1, len(words))]
    return min(options, key=lambda lines: max(font.getlength(s) for s in lines))


def fit_name(text, cfg, max_width):
    """``(líneas, fuente, clave de fuente)``: una línea, dos, o la fuente de respaldo."""
    words = text.split()
    for count in (1, 2):
        if count > len(words):
            break
        for size in range(cfg['size'], cfg['min_size'] - 1, -4):
            font = _font(cfg['font'], size)
            lines = [text] if count == 1 else _two_lines(words, font)
            if max(font.getlength(s) for s in lines) <= max_width:
                return lines, font, cfg['font']
    key = cfg['fallback_font']
    size = cfg['min_size']
    while True:
        font = _font(key, size)
        lines = [text] if len(words) < 2 else _two_lines(words, font)
        if max(font.getlength(s) for s in lines) <= max_width or size <= 24:
            return lines, font, key
        size -= 4


def _draw_name(frame, name, cfg, place):
    text = display_text(name)
    if not text:
        return
    size = min(cfg['size'], place.get('max_size', cfg['size']))
    lines, font, _ = fit_name(text, {**cfg, 'size': size,
                                     'min_size': min(cfg['min_size'], size)},
                              place['max_width'])
    boxes = [font.getbbox(line, anchor='ls') for line in lines]
    step = int(font.size * 0.95)
    top = boxes[0][1]
    bottom = step * (len(lines) - 1) + boxes[-1][3]
    # El bloque (con sus ascendentes y descendentes reales) queda centrado en name_y,
    # sin salirse del cuadro.
    base = place['name_y'] - (top + bottom) // 2
    base = min(base, HEIGHT - 20 - bottom)
    weight, outline = cfg['weight'], cfg['outline']

    def draw(layer, fill, stroke, stroke_fill, dy=0):
        pen = ImageDraw.Draw(layer)
        for i, line in enumerate(lines):
            pen.text((WIDTH // 2, base + i * step + dy), line, font=font, fill=fill,
                     anchor='ms', stroke_width=stroke, stroke_fill=stroke_fill)

    dark = (0, 0, 0, int(255 * cfg['glow_opacity']))
    glow = Image.new('RGBA', frame.size, (0, 0, 0, 0))
    draw(glow, dark, weight + int(font.size * 0.07), dark, dy=4)
    glow = glow.filter(ImageFilter.GaussianBlur(font.size * 0.09))
    frame.alpha_composite(glow)
    if outline > 0:
        edge = Image.new('RGBA', frame.size, (0, 0, 0, 0))
        draw(edge, (0, 0, 0, 190), weight + outline, (0, 0, 0, 190))
        frame.alpha_composite(edge.filter(ImageFilter.GaussianBlur(1.2)))
    draw(frame, cfg['color'], weight, cfg['color'])


def _fade_bottom(frame, place):
    """Degradado oscuro en la parte baja de la imagen, detrás del nombre."""
    side, top = place['square'], place['square_top']
    height = int(side * 0.42)
    ramp = Image.new('L', (1, height))
    ramp.putdata([int(255 * place['fade'] * (y / (height - 1)) ** 1.4) for y in range(height)])
    shade = Image.new('RGBA', (side, height), (0, 0, 0, 0))
    shade.putalpha(ramp.resize((side, height)))
    frame.alpha_composite(shade, ((WIDTH - side) // 2, top + side - height))


def _draw_logo(frame, cfg):
    if not cfg['path']:
        return
    path = cfg['path'] if os.path.isabs(cfg['path']) else os.path.join(ROOT, cfg['path'])
    if not os.path.isfile(path):
        raise KitFrameError('No está el archivo del logo')
    logo = Image.open(path).convert('RGBA')
    height = int(cfg['height'])
    logo = logo.resize((max(1, round(logo.width * height / logo.height)), height), Image.LANCZOS)
    opacity = min(max(cfg['opacity'], 0.0), 1.0)
    logo.putalpha(logo.getchannel('A').point(lambda v: int(v * opacity)))
    margin = int(cfg['margin'])
    vertical, horizontal = cfg['corner'].split('_')
    x = margin if horizontal == 'left' else WIDTH - margin - logo.width
    y = margin if vertical == 'top' else HEIGHT - margin - logo.height
    frame.alpha_composite(logo, (x, y))


def layout(cfg):
    """Medidas de la ubicación elegida; con aviso, las que le dejan lugar."""
    place = dict(POSITIONS[cfg['position']])
    if cfg['notice']['text'].strip():
        place.update(NOTICE_PLACES[cfg['position']])
    return place


def _draw_notice(frame, cfg, max_width):
    lines = [' '.join(line.split()) for line in cfg['text'].split('\n') if line.strip()]
    if not lines:
        return
    size = cfg['size']
    font = _font(cfg['font'], size)
    while size > 14 and max(font.getlength(line) for line in lines) > max_width:
        size -= 1
        font = _font(cfg['font'], size)
    step = round(size * 1.36)
    first = cfg['y'] - step * (len(lines) - 1) / 2

    def draw(layer, fill, stroke=0, dy=0):
        pen = ImageDraw.Draw(layer)
        for i, line in enumerate(lines):
            pen.text((WIDTH // 2, first + i * step + dy), line, font=font, fill=fill,
                     anchor='mm', stroke_width=stroke, stroke_fill=fill)

    # Sombra ancha y contorno corto: se lee aunque la imagen sea blanca.
    for stroke, blur, alpha in ((6, 7, 210), (2, 1.5, 200)):
        shadow = Image.new('RGBA', frame.size, (0, 0, 0, 0))
        draw(shadow, (0, 0, 0, alpha), stroke=stroke, dy=2)
        frame.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(blur)))
    text = Image.new('RGBA', frame.size, (0, 0, 0, 0))
    draw(text, cfg['color'])
    opacity = min(max(cfg['opacity'], 0.0), 1.0)
    text.putalpha(text.getchannel('A').point(lambda v: int(v * opacity)))
    frame.alpha_composite(text)


def compose(image_path, name, out_path, cfg, show_notice=True):
    """Escribe el cuadro 1920x1080 en ``out_path``. ``cfg`` es lo que devuelve ``settings``.

    Con ``show_notice`` falso la disposición no cambia: solo no se escribe el aviso.
    """
    place = layout(cfg)
    side, top = place['square'], place['square_top']
    work = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(work, exist_ok=True)
    with Image.open(image_path) as source:
        square = square_crop(ImageOps.exif_transpose(source).convert('RGB'), side,
                             crop_for(cfg, image_path))
    square_path = os.path.join(work, 'kit_square.png')
    square.save(square_path)
    kit_cover.to_video_frame(square_path, out_path, {
        'size': [WIDTH, HEIGHT], 'cover_height': side / HEIGHT,
        'blur_radius': cfg['blur_radius'], 'brightness': cfg['brightness'],
        'shadow_opacity': cfg['shadow_opacity'], 'cover_top': top})
    with Image.open(out_path) as base:
        frame = base.convert('RGBA')
    if place['fade'] > 0 and (cfg['name']['enabled'] or cfg['notice']['text'].strip()):
        _fade_bottom(frame, place)
    if cfg['name']['enabled']:
        _draw_name(frame, name, cfg['name'], place)
    _draw_logo(frame, cfg['logo'])
    if show_notice:
        _draw_notice(frame, cfg['notice'], side - 40)
    frame.convert('RGB').save(out_path)
    return out_path


def for_video(raw, image_path, name, work_dir):
    """``(cuadro, miniatura)`` según ``kit_preview.frame``, o None si el modo está apagado."""
    cfg = settings(raw)
    if cfg is None:
        return None
    frame = compose(image_path, name, os.path.join(work_dir, 'kit_frame.png'), cfg)
    source = frame
    if cfg['notice']['text'].strip() and not cfg['notice']['thumbnail']:
        source = compose(image_path, name, os.path.join(work_dir, 'kit_thumb_frame.png'), cfg,
                         show_notice=False)
    thumb = os.path.join(work_dir, 'kit_thumb.jpg')
    with Image.open(source) as image:
        image.save(thumb, quality=88)
    return frame, thumb
