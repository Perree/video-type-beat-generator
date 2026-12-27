"""User-selected Koena title families, independent of catalog selection tags."""
import hashlib
from core import beat_guitar_seo
from core.beat_names import clean_name
from core.beat_title import parse

MODE = 'koena_v1'
# Earlier slots keep the name from beat_title.parse (it can be a year or ")"): saved snapshots
# are validated by building them again, so their titles must not change.
CLEAN_NAMES_FROM = '2026-12-31'
TOKENS = beat_guitar_seo.TOKENS
STYLES = ('Guitar x Hurricane Wisdom x Nino Paid', 'Guitar x Nino Paid x FattMack')


def variants(track, profile, beat_name=None, slot=None):
    """A repeated beat takes its bank name; a first upload keeps the title it always had."""
    # Stable allocation: the main reference family appears on three of four hashes.
    bucket = int(hashlib.sha256(track['id'].encode()).hexdigest()[:8], 16) % 4
    style = STYLES[1 if bucket == 0 else 0]
    template = profile['title_template'].replace('{style}', style)
    budget = 100 - len(template.replace('{name}', ''))
    if budget < 1:
        raise ValueError('seo_title_too_long')
    # A first upload freezes the BeatStars name itself: only a different one comes from the bank.
    name = clean_name(track['title'])
    if beat_name and beat_name != name:
        name = beat_name
    elif slot and slot[:10] < CLEAN_NAMES_FROM:
        name = clean_name(parse(track['title'])['name'])
    title = template.replace('{name}', name[:budget].rstrip())
    return [dict(option, title=title) for option in beat_guitar_seo.variants(track, profile)]


description = beat_guitar_seo.description
