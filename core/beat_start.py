"""Optional ``upload_from`` of a channel: active, but nothing is planned or uploaded before it."""
from core.beat_schema import instant


def waiting(channel, now):
    """True while ``upload_from`` (ISO date-time with offset) is still ahead."""
    value = channel.get('upload_from')
    return value is not None and instant(now) < instant(value)
