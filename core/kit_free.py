# -*- coding: utf-8 -*-
"""Kit gratis de cada loop kit (``config/kit_free_links.json``).

Cada kit gratis es un producto aparte de la tienda. Se identifica por el código del link pago
(el último tramo), que es el mismo en ``payhip.com`` y en ``wyresounds.com``. Un link de otra
tienda (Rekonise, etc.) o sin kit gratis deja la plantilla como está.
"""
import json
import os
from urllib.parse import urlparse

from core import kit_publish

CONFIG_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           'config', 'kit_free_links.json')
_HOSTS = ('payhip.com', 'www.payhip.com', 'wyresounds.com', 'www.wyresounds.com')
LINE = '🎁 Free demo version (NOT royalty-free): {url}'


def free_url(product_link, path=None):
    """Link del kit gratis que corresponde a ``product_link``, o None."""
    parsed = urlparse(str(product_link or '').strip())
    if parsed.netloc.lower() not in _HOSTS or not parsed.path.startswith('/b/'):
        return None
    try:
        with open(path or CONFIG_FILE, encoding='utf-8') as f:
            kits = json.load(f)['kits']
    except (OSError, ValueError, KeyError):
        return None
    entry = kits.get(parsed.path[3:].strip('/')) or {}
    return entry.get('free_url') or None


def apply(templates, product_link, path=None):
    """``templates`` con la línea del kit gratis debajo de la línea de ``{link}``.

    No modifica el dict recibido. Sin kit gratis, sin línea del link del kit o con el link
    gratis ya puesto, lo devuelve sin cambios.
    """
    url = free_url(product_link, path)
    if not url:
        return templates
    template = kit_publish.description_template(templates)
    if url in template:
        return templates
    lines = template.split('\n')
    for i, line in enumerate(lines):
        # La promo puede haber dejado el link ya escrito en lugar de {link}.
        if '{link}' in line or str(product_link).strip() in line:
            lines.insert(i + 1, LINE.format(url=url))
            return {**templates, 'description_template': '\n'.join(lines)}
    return templates
