"""Promo rotativa de la descripción: un paso del ciclo por día de publicación."""
from datetime import date


def pick(profile, day):
    """Texto de la promo de ese día, o None (sin configurar, antes del inicio o día sin promo)."""
    promos = profile.get('promos')
    if not promos or not day:
        return None
    offset = (date.fromisoformat(day) - date.fromisoformat(promos['start'])).days
    if offset < 0:
        return None
    key = promos['cycle'][offset // profile.get('publish_every_days', 1) % len(promos['cycle'])]
    return promos['texts'][key] if key else None
