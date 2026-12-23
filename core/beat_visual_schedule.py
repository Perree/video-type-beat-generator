"""Stable per-slot visual alternation for Type Beats only."""
from core import beat_interval
from core.beat_schema import instant
from core.beat_visual import options
from datetime import date, timedelta


def job_options(channel, job):
    spec = options(channel)
    from core.beat_video_groups import for_job
    spec = for_job(spec, channel, job)
    if spec['mode'] != 'alternate':
        return spec
    stored = job.get('visual_mode_snapshot')
    if stored is not None:
        if stored not in ('image', 'video'):
            raise ValueError('invalid_visual_mode_snapshot')
        spec['mode'] = stored
        return spec
    slot = instant(job['slot'])
    interval = beat_interval.settings(channel)
    if interval is not None:
        # Every-N-days calendar: image and video take turns, one slot each.
        days, anchor = interval
        spec['mode'] = 'image' if (slot - anchor) // timedelta(days=days) % 2 == 0 else 'video'
        return spec
    slots = sorted((s['weekday'], s['hour'], s['minute']) for s in channel['slots'])
    position = slots.index((slot.weekday(), slot.hour, slot.minute))
    week = (slot.date().toordinal() - slot.weekday() - date(1970, 1, 5).toordinal()) // 7
    spec['mode'] = 'image' if (week * len(slots) + position) % 2 == 0 else 'video'
    return spec
