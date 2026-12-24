# -*- coding: utf-8 -*-
"""Vigilancia de las automatizaciones: reglas puras, sin red (ver docs/WATCHDOG.md).

Una corrida es «real» si salió del horario, o si fue manual y completa: los workflows lo
anotan en su ``run-name`` como ``[live]`` (la API de GitHub no muestra los inputs).
Simulaciones, pilotos y corridas de un solo canal no cuentan.
"""
import re
from collections import namedtuple
from datetime import datetime, timedelta

# hours: antigüedad máxima del último éxito real. Los crons de GitHub llegan hasta ~12 h
# tarde, así que dos éxitos sanos pueden quedar a más de 30 h entre sí.
# events: además de ``workflow_dispatch [live]``, qué eventos son corridas reales.
# inputs: con qué se puede redisparar sola; None = nunca (kit-weekly manual hace un canal).
Watch = namedtuple('Watch', 'name hours events inputs')

WATCHES = (
    Watch('type-beats-daily', 34, ('schedule',),
          {'channel': '', 'dry_run': 'false', 'private_pilot': 'false',
           'include_paused': 'false', 'verify_metadata': 'false'}),
    Watch('kit-weekly', 34, ('schedule',), None),
    # workflow_run: el respaldo de cada corrida programada de beats; las manuales se saltean.
    Watch('wyrescapes-daily', 30, ('schedule', 'workflow_run'),
          {'dry_run': 'false', 'private_pilot': 'false', 'date': '', 'ahead': '3'}),
    # Publica cada 2 días pero corre a diario; los días ya subidos se saltean.
    Watch('ambrnoir-daily', 30, ('schedule', 'workflow_run'),
          {'dry_run': 'false', 'private_pilot': 'false', 'date': '', 'ahead': '3'}),
    # Revisa a diario aunque publique cada 3 días; repetir una corrida no duplica la subida.
    Watch('melodic-saint-daily', 34, ('schedule',), {'mode': 'live', 'date': ''}),
    Watch('alabama-daily', 34, ('schedule',), {'mode': 'live', 'date': ''}),
    Watch('darktrap-daily', 34, ('schedule',), {'mode': 'live', 'date': ''}),
    Watch('sundown-daily', 34, ('schedule',), {'mode': 'live', 'date': ''}),
    Watch('lowseason-daily', 34, ('schedule',), {'mode': 'live', 'date': ''}),
)

REMIND_HOURS = 12      # no repetir el mismo aviso antes de esto
ACTIVE_HOURS = 12      # una corrida real en curso más nueva que esto todavía puede terminar
REDISPATCH_HOURS = 20  # como mucho un redisparo automático por período

ISSUE_PREFIX = 'Watchdog: '
_MARK = re.compile(r'<!-- alerted: (\S+) -->')

Verdict = namedtuple('Verdict', 'stale missing last_success last_run')


def when(text):
    return datetime.fromisoformat(text.replace('Z', '+00:00'))


def is_real(watch, run):
    if run.get('conclusion') == 'skipped':
        return False
    if run.get('event') == 'workflow_dispatch':
        return str(run.get('display_title', '')).endswith('[live]')
    return run.get('event') in watch.events


def judge(watch, runs, now):
    """``runs``: corridas de la API. ``missing``: ni siquiera arrancó una real a tiempo."""
    limit = timedelta(hours=watch.hours)
    real = [run for run in runs if is_real(watch, run)]
    success = max((when(r['updated_at']) for r in real if r.get('conclusion') == 'success'),
                  default=None)
    last = max(real, key=lambda r: when(r['created_at']), default=None)
    stale = success is None or now - success > limit
    if stale and last is not None and last.get('status') != 'completed':
        stale = now - when(last['created_at']) > timedelta(hours=ACTIVE_HOURS)
    missing = stale and (last is None or now - when(last['created_at']) > limit)
    return Verdict(stale, missing, success, last)


def may_dispatch(watch, verdict, runs, now):
    """Solo si faltó (no si falló), no hay nada en curso y no se redisparó hace poco."""
    if watch.inputs is None or not verdict.missing:
        return False
    if any(run.get('status') != 'completed' for run in runs):
        return False
    since = now - timedelta(hours=REDISPATCH_HOURS)
    return not any(run.get('event') == 'workflow_dispatch' and is_real(watch, run)
                   and when(run['created_at']) > since for run in runs)


def issue_title(watch):
    return f'{ISSUE_PREFIX}{watch.name} sin corrida real'


def issue_body(text, now):
    return f'{text}\n\nLo mantiene el workflow `watchdog`.\n<!-- alerted: {now.isoformat()} -->'


def due(body, now):
    """True si no se avisó nunca o el último aviso ya es viejo."""
    found = _MARK.search(body or '')
    if not found:
        return True
    try:
        return now - when(found.group(1)) >= timedelta(hours=REMIND_HOURS)
    except (ValueError, TypeError):
        return True


def _age(moment, now):
    hours = int((now - moment).total_seconds() // 3600)
    return f'hace {hours} h ({moment:%d/%m %H:%M} UTC)'


def message(watch, verdict, now, dispatched=False):
    lines = [f'⚠️ {watch.name}: sin corrida real con éxito en las últimas {watch.hours} h.']
    lines.append('Último éxito: ' + (_age(verdict.last_success, now)
                                     if verdict.last_success else 'ninguno registrado.'))
    last = verdict.last_run
    if verdict.missing:
        lines.append('No arrancó ninguna corrida a tiempo (GitHub no disparó el cron).')
    elif last is not None:
        state = last.get('conclusion') or last.get('status')
        lines.append(f'La corrida sí arrancó pero quedó en «{state}»: revisar en Actions.')
    if dispatched:
        lines.append('La disparé de nuevo en modo real.')
    return '\n'.join(lines)


SAMPLE = ('🧪 Watchdog: mensaje de ejemplo, no pasa nada.\n'
          '⚠️ type-beats-daily: sin corrida real con éxito en las últimas 34 h.\n'
          'Así se va a ver el aviso cuando una automatización no corra.')
