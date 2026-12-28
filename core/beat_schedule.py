"""Pure slot/buffer planning, one assignment per channel per priority round."""
from copy import deepcopy
from datetime import timedelta
import hashlib
from core import human_schedule, beat_interval
from core.beat_schema import identity, instant, migrate
from core.beat_rotation import repeat_ready, publication_time, rest_days, REST
from core.beat_performance import performance, choose
from core.beat_selection import eligible_tracks
from core.beat_swap import unusable_tracks
from core import juice_beats
from core.beat_matwyre import SELECTION as MATWYRE, balanced
from core.beat_matwyre_niche import SELECTION as NICHE


def slots(channel, now):
    if beat_interval.settings(channel) is not None:
        return beat_interval.slots(channel, now)
    start = instant(now)
    end = start + timedelta(days=14)
    specs = human_schedule.annotate(channel["slots"], channel.get("human_schedule"))
    pad = max(int(s["vary_days"]) for s in specs) + 1
    result = []
    for offset in range(-pad, 15 + pad):
        day = start.date() + timedelta(days=offset)
        for spec in specs:
            if day.weekday() == spec["weekday"]:
                base = start.replace(year=day.year, month=day.month, day=day.day,
                                     hour=spec["hour"], minute=spec["minute"], second=0, microsecond=0)
                # Variación estable por canal y fecha: replanificar da el mismo horario.
                value = instant(human_schedule.vary(base, spec, channel["id"]))
                if start < value <= end:
                    result.append(value)
    return sorted(set(result))


def _one_per_day(channel, queue, jobs):
    """Con variación, un video por día y canal (también frente a trabajos ya planificados)."""
    cfg = human_schedule.settings(channel.get("human_schedule"))
    if not cfg["minutes"] and not cfg["days"]:
        return queue
    days = {instant(j["slot"]).date() for j in jobs
            if j["channel"] == channel["id"] and not j.get("lost") and j["status"] != "cancelled"}
    kept = []
    for value in queue:
        if value.date() not in days:
            days.add(value.date())
            kept.append(value)
    return kept


def plan(config, state, tracks, now, *, seed=None, reports=None, occupied_days=()):
    """Planifica trabajos futuros omitiendo fechas ocupadas.

    Recibe configuración, estado, catálogo, fecha actual y opciones de selección.
    Devuelve trabajos nuevos sin modificar los argumentos recibidos.
    """
    if seed is not None and type(seed) not in (int, str):
        raise ValueError('invalid_selection_seed')
    config, state = migrate(config, "config"), migrate(state, "state")
    tracks = list(tracks)
    if any(not isinstance(t, dict) or not isinstance(t.get("id"), str) or not t["id"]
           or type(t.get("active", True)) is not bool for t in tracks):
        raise ValueError("invalid_track_id")
    channels = sorted((ch for ch in config["channels"] if ch["active"]),
                      key=lambda ch: (-ch["priority"], ch["id"]))
    # Un beat reemplazado por no tener audio descansa en ese canal (core.beat_swap).
    unusable = unusable_tracks(state, now)
    pools = {ch['id']: [t for t in eligible_tracks(ch, tracks) if (ch['id'], t['id']) not in unusable]
             for ch in channels}
    catalog_ids = {cid: sorted({track['id'] for track in pool}) for cid, pool in pools.items()}
    # Las subidas perdidas (``lost``) y los beats reemplazados (``swapped``) no ocupan su horario.
    occupied = {(j["channel"], instant(j["slot"])) for j in state["jobs"].values()
                if not j.get("lost") and not j.get("swapped")}
    existing_ids = set(state["jobs"])
    occupied_days = set(occupied_days)
    queues = {ch["id"]: [s for s in slots(ch, now)
                         if pools[ch['id']] and (ch["id"], s) not in occupied
                         # Se compara la fecha porque cualquier hora ocupada bloquea todo el día local.
                         and instant(s).date() not in occupied_days]
              for ch in channels}
    queues = {ch["id"]: _one_per_day(ch, queues[ch["id"]], state["jobs"].values()) for ch in channels}
    jobs = list(state["jobs"].values())
    attempted_ids = {entry['job_id'] for entries in state['attempts'].values()
                     for entry in entries.values()}
    metrics = {ch['id']: performance((reports or {}).get(ch['id']), ch['id'],
                                    pools[ch['id']], instant(now)) for ch in channels}
    additions = []
    while any(queues.values()):
        for ch in channels:
            cid = ch["id"]
            if not queues[cid]:
                continue
            ids = catalog_ids[cid]
            history = [j for j in jobs if j["channel"] == cid]
            cycle = max((j["cycle"] for j in history), default=1)
            used = {j["track_id"] for j in history if j["cycle"] == cycle and j["status"] != "cancelled"}
            available = [tid for tid in ids if tid not in used]
            if not available:
                cycle += 1
                available = ids
            slot = queues[cid].pop(0).isoformat()
            days = rest_days(ch)
            rest = REST if days is None else timedelta(days=days)
            available = [tid for tid in available if repeat_ready(history, tid, slot, attempted_ids, rest)
                         # Nunca el mismo id que una subida perdida en ese horario.
                         and identity(tid, cid, cycle, slot) not in existing_ids]
            if not available:
                continue
            if {MATWYRE, NICHE} & {t.casefold() for t in ch.get('selection_tags', [])}:
                available = balanced(available, {t['id']: t for t in pools[cid]}, history)
            # Missing performance data: oldest public use first, stable ID ties.
            def lru(tid):
                dates = [publication_time(j) for j in history
                         if j['track_id'] == tid and j['status'] == 'uploaded']
                if juice_beats.part({t.casefold() for t in ch.get('selection_tags', [])}) is not None:
                    # Most played first (new beats before them).
                    tie = juice_beats.order_key(tid)
                else:
                    tie = tid if seed is None else hashlib.sha256(
                        repr((seed, cid, cycle, slot, tid)).encode()).hexdigest()
                return (max(dates) if dates else instant(now) - timedelta(days=100000), tie, tid)
            tid, bucket = min(available, key=lru), 'lru'
            scores, report_hash = metrics[cid]
            if cycle > 1:
                tid, bucket = choose(available, ids, scores, history, cid, seed, lru)
            job = dict(track_id=tid, channel=cid, cycle=cycle, slot=slot, status="planned")
            if days is not None:
                job['repeat_rest_days'] = days
                # Ya salió en este canal.
                if any(j['track_id'] == tid and j['status'] == 'uploaded' for j in history):
                    job['repeat'] = True
            if cycle > 1:
                job['selection'] = {'bucket': bucket, 'score': scores.get(tid),
                                    'report_hash': report_hash}
            job["id"] = identity(job["track_id"], cid, cycle, slot)
            jobs.append(job)
            additions.append(job)
    return additions


def apply_plan(state, additions):
    for job in additions:
        state["jobs"].setdefault(job["id"], deepcopy(job))
