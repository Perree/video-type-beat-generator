# -*- coding: utf-8 -*-
"""WyreScapes: aviso de banco bajo como issue de GitHub (sin Telegram).

La corrida anota cuántos títulos quedan (``titles_left``) en un JSON; el paso del workflow
(``scripts/wyrescapes_bank_alert.py``) decide acá qué hacer con el issue abierto:
≤ LOW_TITLES → abrir o actualizar (nunca dos); > LOW_TITLES → cerrar el que hubiera.
Sin dependencias: el paso corre sin instalar nada.
"""
import json

TITLE = 'WyreScapes: recargar banco de títulos'
LOW_TITLES = 7  # avisar cuando en el banco quedan estos o menos


class AlertError(ValueError):
    pass


def read_status(text):
    """``{titles_left, month}`` del JSON que escribe la corrida; error si no tiene la forma."""
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise AlertError('el estado del banco no es JSON') from exc
    left, month = (data.get('titles_left') if isinstance(data, dict) else None,
                   data.get('month') if isinstance(data, dict) else None)
    if not isinstance(left, int) or isinstance(left, bool) or left < 0:
        raise AlertError('titles_left tiene que ser un entero ≥ 0')
    if not isinstance(month, str) or not month:
        raise AlertError('falta el mes del banco')
    return {'titles_left': left, 'month': month}


def issue_body(left, month):
    """Texto del issue; sin datos privados (solo cuenta y mes)."""
    what = ('no quedan títulos' if left == 0 else f'quedan {left} título(s)')
    return '\n'.join([
        f'El banco de títulos de WyreScapes ({month}) está bajo: {what}.',
        '',
        'La corrida de la nube sube a las 12:00 (AR) y se corta cuando no hay título sin usar.',
        '',
        '**Cómo recargar** (una vez por mes, o antes de quedarse sin títulos):',
        '1. En un chat con Sonnet: «banco de títulos WyreScapes de <mes>» (con el mes que sigue).',
        '2. Guardar la respuesta como `config/wyrescapes_bank_AAAA-MM.json` (esquema del banco de '
        'diciembre: `month` + `items` con `title`, `description_body`, `question`, `hashtags`).',
        '3. Desde la PC: `python scripts/wyrescapes_bank.py check` y después '
        '`python scripts/wyrescapes_bank.py upload`.',
        '4. Cerrar este issue (o se cierra solo en la próxima corrida con más de '
        f'{LOW_TITLES} títulos).',
        '',
        'Este issue lo mantiene el workflow `wyrescapes-daily`: no abrir uno nuevo a mano.',
    ])


def decide(status, open_numbers):
    """Qué hacer con el issue de banco bajo.

    Args:
        status: ``read_status`` o None (la corrida no llegó a saber cuántos quedan).
        open_numbers: números de los issues abiertos con ``TITLE``, en orden.

    Returns:
        ``{'action': 'none'|'create'|'update'|'close', 'number': n|None, 'body': str}``.
    """
    if status is None:
        return {'action': 'none', 'number': None, 'body': ''}
    left, month = status['titles_left'], status['month']
    current = open_numbers[0] if open_numbers else None
    if left <= LOW_TITLES:
        body = issue_body(left, month)
        if current is None:
            return {'action': 'create', 'number': None, 'body': body}
        return {'action': 'update', 'number': current, 'body': body}
    if current is None:
        return {'action': 'none', 'number': None, 'body': ''}
    body = f'Banco recargado: quedan {left} títulos en {month}. Cierro este aviso.'
    return {'action': 'close', 'number': current, 'body': body}
