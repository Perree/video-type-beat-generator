# -*- coding: utf-8 -*-
"""Promoción por fechas de loop kits (``config/kit_promo.json``).

Una campaña tiene código, porcentaje, fechas (``start``/``end`` inclusive), el link del bundle
y los kits a los que aplica (por nombre de carpeta, con un ``free_url`` opcional). Cada canal
que participa figura en ``channels`` con reglas opcionales sobre su plantilla de descripción.

``apply`` antepone el bloque de oferta a la descripción solo si el día de **publicación** del
video cae en la ventana. Fuera de la ventana el bloque no sale, pero la aclaración de licencia
(no royalty-free) y las reglas de plantilla de los kits de la campaña se mantienen, porque
describen el producto y no la oferta. Sin archivo o sin campañas no cambia nada.
"""
import json
import os
import re
from datetime import date

CONFIG_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           'config', 'kit_promo.json')

_MONTHS = ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
           'September', 'October', 'November', 'December')

LICENSE_LINE = ("⚠️ These loops are NOT royalty-free. They are licensed under the terms "
                "included with the kit: please respect the credits and license conditions.")

# Primera y última línea del bloque, para quitarlo de una descripción ya publicada.
_SALE_RE = re.compile(r'^🔥 [^\n]*GET \d+% OFF WITH CODE [^\n]*\n(?:[^\n]*\n)*?Offer ends [^\n]*\n*',
                      re.MULTILINE)
_PRODUCT_RE = re.compile(r'🎸 Get the Full Loop Kit: (\S+)')


def _norm(value):
    return ' '.join(str(value or '').split()).casefold()


def load(path=None):
    """Campañas del archivo (lista de dicts); vacío si no existe o está mal formado."""
    try:
        with open(path or CONFIG_FILE, encoding='utf-8') as f:
            data = json.load(f)
    except (OSError, ValueError):
        return []
    campaigns = data.get('campaigns') if isinstance(data, dict) else None
    return [c for c in campaigns or [] if isinstance(c, dict)]


def _day(value):
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def is_active(campaign, day):
    """True si ``day`` (date) está entre ``start`` y ``end`` inclusive."""
    start, end = _day(campaign.get('start')), _day(campaign.get('end'))
    return bool(start and end and start <= day <= end)


def _english_date(day):
    return f'{_MONTHS[day.month - 1]} {day.day}, {day.year}'


def _find(campaigns, channel, folder):
    """``(campaña, reglas_del_canal, datos_del_kit)`` o None."""
    for campaign in campaigns:
        rules = {_norm(k): v for k, v in (campaign.get('channels') or {}).items()}
        kits = {_norm(k): v for k, v in (campaign.get('kits') or {}).items()}
        if _norm(channel) in rules and _norm(folder) in kits:
            return campaign, rules[_norm(channel)] or {}, kits[_norm(folder)] or {}
    return None


def block(campaign, kit, product_link):
    """Texto del bloque de oferta. Las líneas sin link se omiten."""
    end = _day(campaign.get('end'))
    lines = [f"🔥 END OF YEAR SALE — GET {campaign['percent']}% OFF WITH CODE {campaign['code']}"]
    if product_link:
        lines.append(f"🎸 Get the Full Loop Kit: {product_link}")
    if kit.get('free_url'):
        lines.append(f"🎁 Download Free Loops: {kit['free_url']}")
    if campaign.get('bundle_url'):
        lines.append(f"📦 Get the Complete Collection: {campaign['bundle_url']}")
    lines.append(f"Offer ends {_english_date(end)}.")
    return '\n'.join(lines)


def _rewrite(template, rules, active, link=None):
    """Reglas de plantilla del canal: reemplazos de texto y líneas completas.

    Con ``link`` (texto ya armado, no una plantilla) el ``{link}`` de una línea nueva se completa.
    """
    for old, new in rules.get('replace') or []:
        template = template.replace(old, new)
    lines = template.split('\n')
    out = []
    for line in lines:
        for rule in rules.get('line_rules') or []:
            if rule.get('only_active') and not active:
                continue
            if rule['contains'] in line:
                line = rule.get('line')
                if line is None:
                    break
        if line is not None and link is not None:
            line = line.replace('{link}', link)
        if line is None:
            # Línea descartada: también el hueco en blanco que dejaba.
            if out and not out[-1].strip():
                out.pop()
            continue
        out.append(line)
    return '\n'.join(out).lstrip('\n')


def apply(templates, channel, folder, product_link, publish_day, campaigns=None):
    """Plantillas con la promoción aplicada al kit ``folder`` del canal ``channel``.

    Args:
        templates: dict del canal (con ``description_template``); no se modifica.
        product_link: link del producto ya armado (el mismo de ``{link}``).
        publish_day: ``date`` en que sale el video.
        campaigns: lista de campañas (default: ``load()``).

    Returns:
        ``templates`` sin cambios si el kit no participa; si no, una copia con la descripción
        reescrita. El kit que participa siempre lleva la aclaración de licencia.
    """
    found = _find(load() if campaigns is None else campaigns, channel, folder)
    if not found:
        return templates
    campaign, rules, kit = found
    active = is_active(campaign, publish_day)
    from core import kit_publish
    template = _rewrite(kit_publish.description_template(templates), rules, active)
    head = [LICENSE_LINE]
    if active:
        head.insert(0, block(campaign, kit, product_link))
    # La descripción pasa por str.format: las llaves del texto agregado se escapan.
    text = '\n\n'.join(head).replace('{', '{{').replace('}', '}}')
    out = {**templates, 'description_template': text + '\n\n' + template}
    title = _retitle(templates.get('title_template'), rules)
    if title is not None:
        out['title_template'] = title
    return out


def _retitle(title, rules):
    """Título con las reglas ``title_replace`` del canal (p. ej. sin «(FREE)» en un kit pago)."""
    for old, new in rules.get('title_replace') or []:
        title = (title or '').replace(old, new) if title else title
    return title


def strip_block(description):
    """Descripción sin el bloque de oferta (para videos ya publicados). Idempotente.

    Si el link del kit (y su demo) solo estaban dentro del bloque, quedan arriba.
    """
    text = description or ''
    found = _SALE_RE.search(text)
    if not found:
        return text
    rest = text[:found.start()] + text[found.end():]
    lines = found.group(0).split('\n')
    for i, line in enumerate(lines):
        product = _PRODUCT_RE.match(line)
        if product and product.group(1) not in rest:
            keep = [line] + [x for x in lines[i + 1:i + 2] if x.startswith('🎁')]
            return '\n'.join(keep) + '\n\n' + rest
    return rest


def sync_text(campaigns, channel, folder, title, description, publish_day, today, link):
    """Título y descripción que debería tener un video ya subido de un kit de la campaña.

    Quita el bloque de oferta cuando ya no corresponde (hoy pasó ``end``) y lo agrega, con la
    aclaración de licencia y las reglas del canal, cuando el video sale dentro de la ventana y
    todavía no lo tiene.

    Returns:
        ``(título, descripción)`` nuevos, o None si el kit no participa o no hay nada que cambiar.
    """
    found = _find(campaigns, channel, folder)
    if not found:
        return None
    campaign, rules, kit = found
    end = _day(campaign.get('end'))
    want = is_active(campaign, publish_day) and bool(end) and today <= end
    has = bool(_SALE_RE.search(description or ''))
    if has and not want:
        return title, strip_block(description)
    if want and not has:
        body = _rewrite(description, rules, True, link=link)
        if LICENSE_LINE not in body:
            body = LICENSE_LINE + '\n\n' + body
        return _retitle(title, rules), block(campaign, kit, link) + '\n\n' + body
    return None


def prioritize(selections, channel, day, campaigns=None):
    """Cola con los kits de la campaña vigente primero; el resto del orden no cambia.

    Es un orden estable: entre los kits de la campaña sigue mandando el que hace más que no sale,
    así rotan en lugar de repetirse. Fuera de la ventana (o sin campaña) devuelve la cola igual.
    """
    campaigns = load() if campaigns is None else campaigns
    live = [c for c in campaigns if is_active(c, day)]

    def rank(selection):
        found = _find(live, channel, selection['pack']['name'])
        return 0 if found else 1
    return sorted(selections, key=rank)
