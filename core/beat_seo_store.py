"""Immutable per-reservation SEO, committed through the existing Dropbox CAS."""
from copy import deepcopy
from core.beat_seo import build_snapshot, validate_snapshot
from core.beat_video import reserved_job
from core.beat_seo_report import validate_report, moment, fields
from core.beat_rotation import previous_publication
from core import beat_blackwire_names, beat_blackwire_seo, beat_luvflight_seo, beat_seen3am_seo
from core import beat_ey_mat_seo, beat_afrowyre_seo, beat_murray_seo, beat_poppyvibes_seo
from core import beat_juice_seo, beat_koena_seo, beat_melodic_fixed_seo, beat_latin_dysmo_afro_seo, beat_latin_seo_v3, beat_club_seo_v3, beat_emotional_house_seo_v2, beat_house_seo, beat_rnb_seo_v3, beat_sad_seo, beat_soul_seo, beat_wyrelatin_seo_v2

# Title modes that rename repeated beats, with the bank each one draws from.
NAME_BANKS = {beat_juice_seo.MODE: beat_blackwire_names.JUICE,
              beat_blackwire_seo.MODE: {}, beat_melodic_fixed_seo.MODE: beat_blackwire_names.MAT_PRODUCED,
              beat_koena_seo.MODE: beat_blackwire_names.GUITAR_TRAP,
              beat_luvflight_seo.MODE: beat_blackwire_names.LUVFLIGHT,
              beat_seen3am_seo.MODE: beat_blackwire_names.SEEN3AM,
              beat_poppyvibes_seo.MODE: beat_blackwire_names.POPPYVIBES,
              beat_murray_seo.EXPIRING_MODE: beat_blackwire_names.MURRAY,
              beat_afrowyre_seo.MODE: beat_blackwire_names.AFROWYRE,
              beat_sad_seo.MODE: beat_blackwire_names.SAD_MELODIC,
              beat_house_seo.MODE: beat_blackwire_names.RAVEWAVE,
              beat_ey_mat_seo.MODE: beat_blackwire_names.EY_MAT,
              beat_soul_seo.MODE: beat_blackwire_names.MATWYRESOUL,
              beat_rnb_seo_v3.MODE: beat_blackwire_names.LOVESICKK,
              beat_wyrelatin_seo_v2.MODE: beat_blackwire_names.WYRELATIN,
              beat_latin_seo_v3.MODE: beat_blackwire_names.MATTWYYRE,
              beat_latin_dysmo_afro_seo.MODE: beat_blackwire_names.ISLABEATZ,
              beat_club_seo_v3.MODE: beat_blackwire_names.KIEZAH,
              beat_emotional_house_seo_v2.MODE: beat_blackwire_names.EMOTIONAL_HOUSE}


def _cache_date(row, channel, now):
    try:
        fields(row, ('manual_hash', 'report'))
        validate_report(row['report'], channel, now, max_age_days=30)
        return moment(row['report']['generated_at']).timestamp()
    except Exception:
        return float('-inf')


def prepare_seo(cloud, job_id, track, channel, now, *, report_loader=None, dry_run=False, on_warning=None):
    state, _ = cloud.read('state')
    _, job = reserved_job(state, job_id, track, channel)
    publication = previous_publication(state, job)
    bank = NAME_BANKS.get(channel.get('seo', {}).get('title_mode'))
    renames = bank is not None
    # Hand uploads have no snapshot; a new name from the bank already makes the title differ.
    if publication is not None and not publication.get('seo_snapshot') and not renames:
        raise ValueError('previous_seo_unknown')
    previous_selected = (publication.get('seo_snapshot') or {}).get('selected') if publication else None
    if 'seo_snapshot' in job:
        snapshot = validate_snapshot(job['seo_snapshot'], job)
        if previous_selected and (snapshot['selected']['title'], snapshot['selected']['tags']) == (
                previous_selected['title'], previous_selected['tags']):
            raise ValueError('repeat_seo_unchanged')
        return snapshot
    name = exhausted = None
    if renames and not job.get('beat_name'):
        name, exhausted = beat_blackwire_names.choose(state, job, track, **bank)
    named = dict(job, beat_name=name) if name else job
    if exhausted and on_warning is not None:
        on_warning(beat_blackwire_names.EXHAUSTED)
    payload = None
    if report_loader is not None:
        try:
            payload = report_loader()
        except Exception:
            pass
    caches = state.get('seo_last_good', {})
    cached = caches.get(channel['id']) if type(caches) is dict and len(caches) <= 100 else None
    snapshot, cache = build_snapshot(named, track, channel, now, payload, cached,
                                     previous_selected=previous_selected)
    if dry_run:
        return snapshot

    def record(document):
        _, current = reserved_job(document, job_id, track, channel)
        if previous_publication(document, current) != publication:
            raise ValueError('seo_history_changed')
        if 'seo_snapshot' in current:
            result = validate_snapshot(current['seo_snapshot'], current)
            if previous_selected and (result['selected']['title'], result['selected']['tags']) == (
                    previous_selected['title'], previous_selected['tags']):
                raise ValueError('repeat_seo_unchanged')
            return result
        if current != job:
            raise ValueError('seo_reservation_changed')
        if name:
            # Another job may have taken the name since it was read.
            if beat_blackwire_names.choose(document, current, track, **bank)[0] != name:
                raise ValueError('seo_history_changed')
            document['jobs'][job_id]['beat_name'] = name
        document['jobs'][job_id]['seo_snapshot'] = deepcopy(snapshot)
        if cache is not None:
            caches = document.get('seo_last_good')
            if type(caches) is not dict or len(caches) > 100:
                caches = document['seo_last_good'] = {}
            if channel['id'] not in caches and len(caches) >= 100:
                # Removed channels must not permanently exhaust cache capacity.
                # Prefer invalid/expired entries, otherwise evict the oldest report.
                oldest = min(caches, key=lambda cid: (_cache_date(caches[cid], cid, now), cid))
                del caches[oldest]
            previous = caches.get(channel['id'])
            # A late writer must not roll a newer valid cache backwards.
            try:
                validate_report(previous['report'], channel['id'], now, max_age_days=30)
                newer = (previous['manual_hash'] == cache['manual_hash'] and
                         moment(previous['report']['generated_at']) > moment(cache['report']['generated_at']))
            except Exception:
                newer = False
            if not newer:
                caches[channel['id']] = deepcopy(cache)
        return deepcopy(snapshot)

    return cloud.update('state', record)
