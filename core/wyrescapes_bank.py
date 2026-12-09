# -*- coding: utf-8 -*-
"""WyreScapes en la nube: banco mensual de títulos escrito por adelantado (sin API de Claude).

``{"month": "AAAA-MM", "items": [{"title", "description_body", "question", "hashtags": [...]}]}``

``published`` es siempre la lista del registro de subidas (``wyrescapes_upload.load_log``).
"""
import json
import re

from core import dropbox_layout
from core import wyrescapes_daily as wd

HASHTAGS_MIN, HASHTAGS_MAX = 3, 5
DROPBOX_DIR = dropbox_layout.DATA + '/wyrescapes/titulos'
_MONTH = re.compile(r'^\d{4}-(0[1-9]|1[0-2])$')
_HASHTAG = re.compile(r'^#\w+$')
_TEXT_FIELDS = ('title', 'description_body', 'question')


class BankError(RuntimeError):
    pass


def dropbox_path(month):
    """Ruta en Dropbox del banco de ``month`` (``AAAA-MM``)."""
    if not _MONTH.match(str(month)):
        raise BankError(f'mes inválido: {month!r} (se espera AAAA-MM)')
    return f'{DROPBOX_DIR}/banco_{month}.json'


def build_metadata(entry):
    """``{title, description, tags}`` de una entrada.

    Sin el link de Spotify: lo antepone ``wyrescapes_upload.validate_meta`` al validar.
    """
    description = '\n\n'.join([entry['description_body'].strip(), entry['question'].strip(),
                               ' '.join(entry['hashtags'])])
    return {'title': entry['title'].strip(), 'description': description,
            'tags': list(wd.BASE_TAGS)}


def _entry_problems(item):
    if not isinstance(item, dict):
        return ['tiene que ser un objeto']
    problems = [f'falta {f}' for f in _TEXT_FIELDS
                if not isinstance(item.get(f), str) or not item[f].strip()]
    tags = item.get('hashtags')
    if not isinstance(tags, list) or not HASHTAGS_MIN <= len(tags) <= HASHTAGS_MAX:
        problems.append(f'hashtags: se esperan {HASHTAGS_MIN} a {HASHTAGS_MAX}')
    elif not all(isinstance(t, str) and _HASHTAG.match(t) for t in tags):
        problems.append('hashtags: cada uno es #palabra, sin espacios')
    elif len({t.lower() for t in tags}) != len(tags):
        problems.append('hashtags repetidos')
    if problems:
        return problems
    meta = build_metadata(item)
    if '<' in meta['description'] or '>' in meta['description']:
        return ['la descripción no puede tener < >']
    try:
        wd.validate_metadata(meta)
    except wd.DailyError as exc:
        return [str(exc)]
    return []


def validate_bank(bank):
    """Devuelve el banco si cumple todo; si no, BankError con todos los problemas.

    No mira el registro de publicados: un banco a medio usar sigue siendo válido.
    """
    if not isinstance(bank, dict):
        raise BankError('el banco tiene que ser un objeto JSON')
    problems = []
    if not _MONTH.match(str(bank.get('month') or '')):
        problems.append('month tiene que ser AAAA-MM')
    items = bank.get('items')
    if not isinstance(items, list) or not items:
        raise BankError('; '.join(problems + ['items tiene que ser una lista con entradas']))
    seen = set()
    for number, item in enumerate(items, 1):
        found = _entry_problems(item)
        title = item.get('title') if isinstance(item, dict) else None
        if isinstance(title, str) and title.strip():
            key = title.strip().lower()
            if key in seen:
                found.append('título repetido en el banco')
            seen.add(key)
        problems += [f'entrada {number}: {p}' for p in found]
    if problems:
        raise BankError('banco inválido: ' + '; '.join(problems))
    return bank


def load_bank(path):
    """Lee y valida un banco local."""
    try:
        with open(path, 'r', encoding='utf-8') as fh:
            bank = json.load(fh)
    except (OSError, ValueError) as exc:
        raise BankError(f'no se pudo leer {path}: {exc}') from exc
    return validate_bank(bank)


def _unused(bank, published):
    used = wd.used_titles(published)  # registro + MANUAL_TITLES
    return [e for e in bank['items'] if e['title'].strip().lower() not in used]


def next_entry(bank, published):
    """Primera entrada con título sin publicar, o None si el banco se terminó."""
    return next(iter(_unused(bank, published)), None)


def recycled_entry(bank, published):
    """Con el banco agotado: la entrada que salió hace más tiempo (la rueda no se frena).

    Solo entradas que están en el registro de subidas; ``None`` si no hay ninguna.
    """
    last = {}
    for index, item in enumerate(published):
        last[str(item.get('title') or '').strip().lower()] = (str(item.get('day') or ''), index)
    known = [e for e in bank['items'] if e['title'].strip().lower() in last]
    return min(known, key=lambda e: last[e['title'].strip().lower()], default=None)


def remaining(bank, published):
    """Cuántas entradas quedan sin usar."""
    return len(_unused(bank, published))
