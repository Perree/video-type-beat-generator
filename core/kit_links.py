# -*- coding: utf-8 -*-
"""Links de descripciones ya publicadas de loop kits.

Pasa los links de Rekonise a PayHip, pone el link actual para juntar correos y, debajo del
link de pago de cada kit, su versión demo (``core/kit_free``). Un kit pago deja de decir que es
gratis. Idempotente.
"""
import json
import os
import re

from core import kit_free, kit_publish

REPLACEMENTS_FILE = os.path.join(os.path.dirname(kit_free.CONFIG_FILE),
                                 'kit_link_replacements.json')
_FREE_LABEL = 'Download for free:'
_PAID_LABEL = 'Get the Full Loop Kit:'
# Líneas de la plantilla de kiezsa que solo valen para kits gratis.
_FREE_TERMS = ('If you use this loops', '-You have to add me as a collaborator',
               '-The terms are 50/50', 'Label or not, this still applies')

EMAIL_URL = 'https://wyresounds-hlcela.subscribepage.io'
# YouTube no admite descripciones más largas.
MAX_DESCRIPTION = 5000
_OLD_EMAIL_RE = re.compile(r'(?:https?://)?free\.wyresounds\.com(?:/starter\b)?/?')
_PAID_RE = re.compile(r'https://(?:www\.)?(?:payhip|wyresounds)\.com/b/[A-Za-z0-9]+')


def _replacements():
    with open(REPLACEMENTS_FILE, encoding='utf-8') as f:
        return json.load(f)


def _is_paid(link, free):
    return bool(_PAID_RE.fullmatch(link)) and link not in free


def _without_free_wording(text):
    """Sin los términos de kit gratis y sin el hueco en blanco que dejan."""
    out = []
    text = text.replace('🆓 ' + _FREE_LABEL, '🎸 ' + _PAID_LABEL)
    for line in text.replace(_FREE_LABEL, _PAID_LABEL).split('\n'):
        if any(term in line for term in _FREE_TERMS):
            if out and not out[-1].strip():
                out.pop()
            continue
        out.append(line)
    return '\n'.join(out)


def paid_templates(templates, product_link):
    """Plantillas de un kit pago sin «gratis»; solo cambia las que decían ``Download for free``."""
    template = kit_publish.description_template(templates)
    if _FREE_LABEL not in template or not _is_paid(str(product_link), _replacements()['free']):
        return templates
    # El título conserva «(FREE)»: es decisión de marketing del usuario.
    return {**templates, 'description_template': _without_free_wording(template)}


def update_title(title):
    """Repone «(FREE)» en los títulos de kiezsa que salieron sin él."""
    if (title or '').startswith('Guitar Sample Pack "'):
        restored = '(FREE) ' + title
        if len(restored) <= 100:
            return restored
    return title


def update_description(description):
    """Descripción con los links vigentes; igual a la recibida si no hay nada que cambiar."""
    original = description or ''
    config = _replacements()
    text = original
    for old, new in config['replace'].items():
        text = re.sub(re.escape(old) + r'(?![A-Za-z0-9])', new, text)
    sold = re.search(re.escape(_FREE_LABEL) + r'[ \t]*(' + _PAID_RE.pattern + ')', text)
    if sold and _is_paid(sold.group(1), config['free']):
        text = _without_free_wording(text)
    text = _OLD_EMAIL_RE.sub(EMAIL_URL, text)
    lines = text.split('\n')
    for i, line in enumerate(lines):
        for link in _PAID_RE.findall(line):
            url = kit_free.free_url(link)
            if url and url not in text:
                lines.insert(i + 1, kit_free.LINE.format(url=url))
                text = '\n'.join(lines)
                return text if len(text) <= MAX_DESCRIPTION else original
    return text if len(text) <= MAX_DESCRIPTION else original
