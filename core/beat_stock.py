"""Aviso de stock: cuántos beats sin usar le quedan a un canal.

Después de planificar, un beat «nuevo» es el que no tiene ningún trabajo vigente en el canal.
Solo viajan códigos fijos y un entero (``fresh_beats``).
"""
LOW = 5
KEY = 'fresh_beats'
# Aparte de ``reasons``: eso cuenta fallos de la corrida y esto es solo un aviso.
NOTICE = 'stock'
LOW_CODE = 'beats_running_low'
REPEAT_CODE = 'beats_repeating'
OUT_CODE = 'beats_exhausted'
NOTICES = {
    LOW_CODE: 'quedan pocos beats nuevos: subí más a BeatStars',
    REPEAT_CODE: 'sin beats nuevos, está repitiendo: subí más a BeatStars',
    OUT_CODE: 'sin beats nuevos, deja de publicar: subí más a BeatStars',
}


def warn(summary, channel, track_ids, state):
    """Deja el aviso y ``fresh_beats`` en el resumen si quedan ``LOW`` beats nuevos o menos."""
    used = {job['track_id'] for job in state['jobs'].values()
            if job['channel'] == channel['id'] and job['status'] != 'cancelled'}
    if not used:
        return
    fresh = len(set(track_ids) - used)
    if fresh > LOW:
        return
    summary[KEY] = fresh
    if fresh:
        summary[NOTICE] = LOW_CODE
    else:
        summary[NOTICE] = REPEAT_CODE if channel.get('repeat_rest_days') else OUT_CODE
