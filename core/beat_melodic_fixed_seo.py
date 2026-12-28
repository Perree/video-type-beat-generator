"""Fixed channel title; retain the existing per-track tags and description."""
from core import beat_melodic_seo
from core.beat_names import clean_name

MODE = 'melodic_fixed_v1'
TOKENS = beat_melodic_seo.TOKENS


def _title(profile, track, name):
    template = profile['title_template'].replace('{style}', beat_melodic_seo.style(track))
    budget = 100 - len(template.replace('{name}', ''))
    if budget < 1:
        raise ValueError('seo_title_too_long')
    return template.replace('{name}', name[:budget].rstrip())


def variants(track, profile, beat_name=None):
    """A repeated beat takes its bank name; a first upload keeps the title it always had."""
    option = beat_melodic_seo.variants(track, profile)[0]
    title, tags = option['title'], option['tags']
    # A first upload freezes the BeatStars name itself: only a different one comes from the bank.
    if beat_name and beat_name != clean_name(track['title']):
        title = _title(profile, track, beat_name)
    return [dict(title=title, tags=tags[i:] + tags[:i])
            for i in range(max(1, len(tags)))]


def description(profile, track, option):
    value = beat_melodic_seo.description(profile, track, option)
    if option.get('title') in (None, _title(profile, track, clean_name(track['title']))):
        return value
    # The bank name is the one quoted in the title.
    template = profile['title_template'].replace('{style}', beat_melodic_seo.style(track))
    head, tail = template.split('{name}')
    return value.replace('{name}', option['title'][len(head):len(option['title']) - len(tail)])
