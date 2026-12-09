"""Un solo Telegram por corrida de Type Beats: cada canal deja su resumen y un job final lo junta.

Solo viajan slugs válidos, contadores enteros y códigos fijos de ``core.beat_reasons``;
los archivos descargados se tratan como datos no confiables y se vuelven a limpiar.
"""
import json
import os
import re
from pathlib import Path
from core import beat_stock
from core.beat_notify import COUNTERS, Telegram
from core.beat_reasons import action_lines, codes

SLUG = re.compile('[a-z][a-z0-9-]{0,39}')
DEFAULT_DIR = 'exported_videos/type_beats/summary'
LIMIT = 4000  # Telegram corta en 4096.
_MAX_FILE = 65536
# Contadores que, si son > 0, merecen mención junto al canal.
_FLAGS = (('failed', 'fallidos'), ('blocked', 'bloqueados'), ('expired', 'vencidos'),
          ('orphan', 'huérfanos'), ('unknown', 'desconocidos'), ('budget', 'sin cupo'),
          ('calendar_unavailable', 'sin calendario'), ('thumbnail_failed', 'miniaturas falladas'))


def clean(summary, slug):
    """Copia mínima y segura del resumen de un canal."""
    src = summary if isinstance(summary, dict) else {}
    out = {'slug': slug}
    for key in (*COUNTERS, beat_stock.KEY):
        value = src.get(key, 0)
        if type(value) is int and 0 <= value <= 10 ** 6:
            out[key] = value
    for key in ('dry_run', 'private_pilot'):
        if src.get(key) is True:
            out[key] = True
    notice = src.get(beat_stock.NOTICE)
    if isinstance(notice, str) and notice in beat_stock.NOTICES:
        out[beat_stock.NOTICE] = notice
    images = src.get(beat_stock.IMAGES_KEY)
    if (src.get(beat_stock.IMAGES_NOTICE) in beat_stock.IMAGES_NOTICES
            and type(images) is int and 0 <= images <= 10 ** 6):
        out[beat_stock.IMAGES_KEY] = images
        out[beat_stock.IMAGES_NOTICE] = src[beat_stock.IMAGES_NOTICE]
    reasons = src.get('reasons')
    valid = codes(src)
    if valid:
        out['reasons'] = {code: reasons[code] for code in valid}
    return out


def write_summary(summary, slug, folder=DEFAULT_DIR):
    if not isinstance(slug, str) or not SLUG.fullmatch(slug):
        raise ValueError('invalid_slug')
    path = Path(folder)
    path.mkdir(parents=True, exist_ok=True)
    (path / f'{slug}.json').write_text(json.dumps(clean(summary, slug), sort_keys=True), encoding='utf-8')


def read_summaries(folder):
    found = {}
    for path in sorted(Path(folder).glob('*.json')):
        try:
            if path.stat().st_size > _MAX_FILE or not SLUG.fullmatch(path.stem):
                continue
            data = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict):
            found[path.stem] = clean(data, path.stem)
    return found


def expected_channels(raw):
    try:
        rows = json.loads(raw or '[]')
    except ValueError:
        return []
    names = [row.get('channel') if isinstance(row, dict) else row for row in rows] \
        if isinstance(rows, list) else []
    out = []
    for name in names:
        if isinstance(name, str) and SLUG.fullmatch(name) and name not in out:
            out.append(name)
    return out


def _channel_line(slug, summary):
    if summary is None:
        return f'{slug}: sin resumen (cancelado o colgado)'
    parts = [f"subidos {summary.get('uploaded', 0)}"]
    parts += [f'{label} {summary[key]}' for key, label in _FLAGS if summary.get(key, 0) > 0]
    return f'{slug}: ' + ', '.join(parts)


def _actions(summaries):
    titles, steps = [], []
    for slug, summary in summaries:
        for line in action_lines(codes(summary), panel='Beats')[1:]:
            if line.startswith('- '):
                titles.append(f'{line} [{slug}]')
            elif line not in steps:
                steps.append(line)
    return ['ACCIÓN NECESARIA:', *titles, *steps] if titles else []


def _stock(summaries):
    rows = [f"- {slug}: {beat_stock.NOTICES[summary[beat_stock.NOTICE]]} "
            f"(nuevos: {summary.get(beat_stock.KEY, 0)})"
            for slug, summary in summaries if beat_stock.NOTICE in summary]
    rows += [f"- {slug}: {beat_stock.IMAGES_NOTICES[summary[beat_stock.IMAGES_NOTICE]]} "
             f"(hay {summary[beat_stock.IMAGES_KEY]})"
             for slug, summary in summaries if beat_stock.IMAGES_NOTICE in summary]
    return ['AVISO DE BEATS:', *rows] if rows else []


def build(summaries, expected):
    """Mensaje único. ``summaries``: {slug: resumen limpio}; ``expected``: slugs esperados."""
    slugs = list(expected) + [s for s in sorted(summaries) if s not in expected]
    present = [(s, summaries[s]) for s in slugs if s in summaries]
    pilot = any(summary.get('private_pilot') for _, summary in present)
    prefix = 'Type Beats PRIVATE PILOT' if pilot else 'Type Beats daily'
    uploaded = sum(summary.get('uploaded', 0) for _, summary in present)
    failed = sum(summary.get('failed', 0) for _, summary in present)
    missing = len(slugs) - len(present)
    head = f'{prefix} — {len(slugs)} canales, {uploaded} subidos, {failed} fallidos'
    if missing:
        head += f', {missing} sin resumen'
    rows = [_channel_line(slug, summaries.get(slug)) for slug in slugs]
    top = _actions(present)
    stock = _stock(present)
    top += ([''] if top and stock else []) + stock
    fixed = '\n'.join(top + [''] if top else []) + ('\n' if top else '') + head
    text = fixed + '\n' + '\n'.join(rows)
    dropped = 0
    while len(text) > LIMIT and rows:
        rows.pop()
        dropped += 1
        text = fixed + '\n' + '\n'.join(rows + [f'... y {dropped} canales más'])
    return text if len(text) <= LIMIT else text[:LIMIT - 1] + '…'


def main(env=None):
    env = os.environ if env is None else env
    telegram = Telegram(env.get('BEAT_TELEGRAM_TOKEN'), env.get('BEAT_TELEGRAM_CHAT_ID'))
    folder = env.get('BEAT_SUMMARY_DIR') or DEFAULT_DIR
    text = build(read_summaries(folder), expected_channels(env.get('BEAT_EXPECTED_MATRIX')))
    telegram.send_text(text)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
