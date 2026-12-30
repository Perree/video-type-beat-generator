# -*- coding: utf-8 -*-
"""Links de descripciones ya publicadas de loop kits.

Pone el link actual para juntar correos y, debajo del link de pago de cada kit, su versión
demo (``core/kit_free``). Idempotente y sin efectos sobre texto que no sea de esos links.
"""
import re

from core import kit_free

EMAIL_URL = 'https://wyresounds-hlcela.subscribepage.io'
# YouTube no admite descripciones más largas.
MAX_DESCRIPTION = 5000
_OLD_EMAIL_RE = re.compile(r'(?:https?://)?free\.wyresounds\.com(?:/starter\b)?/?')
_PAID_RE = re.compile(r'https://(?:www\.)?(?:payhip|wyresounds)\.com/b/[A-Za-z0-9]+')


def update_description(description):
    """Descripción con los links vigentes; igual a la recibida si no hay nada que cambiar."""
    original = description or ''
    text = _OLD_EMAIL_RE.sub(EMAIL_URL, original)
    lines = text.split('\n')
    for i, line in enumerate(lines):
        for link in _PAID_RE.findall(line):
            url = kit_free.free_url(link)
            if url and url not in text:
                lines.insert(i + 1, kit_free.LINE.format(url=url))
                text = '\n'.join(lines)
                return text if len(text) <= MAX_DESCRIPTION else original
    return text if len(text) <= MAX_DESCRIPTION else original
