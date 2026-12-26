"""WyreLatinBeatz v2: the v1 title with ``(FREE)`` first; repeats take a name from its bank."""
from core import beat_latin_seo_v2 as latin
from core.beat_names import clean_name

MODE = 'wyrelatin_v2'
TOKENS = latin.TOKENS
PREFIX = '(FREE) '


def variants(track, profile, name=None):
    style, _, _ = latin.context(track)
    genre = style if style.startswith('Latin ') else 'Latin ' + style
    template = profile['title_template'].replace('{style}', 'Bad Bunny x Feid')
    template = template.replace('{detail}', ' | ' + genre + ' Type Beat')
    if not template.startswith(PREFIX):
        template = PREFIX + template
    budget = 100 - len(template.replace('{name}', ''))
    if budget < 1:
        raise ValueError('seo_title_too_long')
    quoted = clean_name(name or track['title']).upper()
    title = template.replace('{name}', quoted[:budget].rstrip())
    return [dict(option, title=title) for option in latin.variants(track, profile)]


def description(profile, track, option):
    return latin.description(profile, track, option)
