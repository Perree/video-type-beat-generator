"""mattwyyre: two title formats that alternate between publications.

A: ``(FREE) Omar Courtz x Mora - "NAME" | Trap/R&B Type Beat 2027`` (year of the slot).
B: ``Bad Bunny Type Beat - "NAME" | Reggaeton Type Beat``.
A repeated beat takes a new name from ``docs/mattwyyre.nombres.txt``.
"""
import hashlib
import re
from datetime import date

from core import beat_latin_seo as v1
from core.beat_names import clean_name
from core.beat_schema import instant
from core.beat_title import parse_track

MODE = 'latin_v3'
TOKENS = v1.TOKENS
REQUIRED = ()
EXTRA_FIELDS = ()
TITLE_A = '(FREE) {artists} - "{name}" | {style} Type Beat {year}'
TITLE_B = '{artists} Type Beat - "{name}" | {style} Type Beat'
TITLE_LIMIT = 100
POOL = ('Omar Courtz', 'Mora', 'Bad Bunny', 'Feid', 'Roa')
PAIRS = ('Omar Courtz x Mora', 'Bad Bunny x Mora', 'Omar Courtz x Roa', 'Feid x Omar Courtz',
         'Bad Bunny x Omar Courtz', 'Mora x Feid')
_START = date(2027, 1, 11)  # Monday of the first week not yet prepared when this mode was added.


def validate(profile):
    """Nothing beyond the shared checks."""


def format_a(slot):
    """Three publications a week (Mon, Wed, Fri): count them so the formats strictly alternate."""
    day = instant(slot).date()
    return ((day - _START).days // 7 * 3 + day.weekday() // 2) % 2 == 0


def _rotate(items, seed):
    start = seed % len(items)
    return list(items[start:]) + list(items[:start])


def _styles(track):
    if any('afro' in v1.normalized(tag) for tag in track['tags']):
        return ['Afro Reggaeton']
    return list(dict.fromkeys(style for _, style in v1.contexts(track)))


def _pairs(track):
    tags = {v1.normalized(tag) for tag in track['tags']}
    tagged = [a for a in POOL if {v1.normalized(a), v1.normalized(a) + ' type beat'} & tags]
    if len(tagged) > 1:
        return [' x '.join(tagged[:2])]
    pairs = [f'{tagged[0]} x {a}' for a in POOL if a != tagged[0]] if tagged else list(PAIRS)
    return _rotate(pairs, int(hashlib.sha256(track['id'].encode()).hexdigest()[:8], 16))


def variants(track, profile, slot, name=None):
    a = format_a(slot)
    quoted = clean_name(name or track['title']).upper()
    result, seen = [], set()
    for style in _styles(track):
        for pair in _pairs(track):
            singles = pair.split(' x ')
            artists = pair if a else ('Bad Bunny' if 'Bad Bunny' in singles else singles[0])
            head = (TITLE_A if a else TITLE_B).replace('{artists}', artists).replace('{style}', style)
            head = head.replace('{year}', str(instant(slot).year))
            budget = TITLE_LIMIT - len(head.replace('{name}', ''))
            title = head.replace('{name}', quoted[:budget].rstrip())
            if title in seen:
                continue
            seen.add(title)
            tags = list(dict.fromkeys([f'{style.lower()} type beat']
                                      + [f'{x.lower()} type beat' for x in artists.split(' x ')] + profile['tags']))
            bounded = []
            for tag in tags:
                if len(','.join(bounded + [tag])) <= 450:
                    bounded.append(tag)
            result.append({'title': title, 'tags': bounded})
    return result


def experiment(track, profile, slot):
    return {'version': MODE, 'format': 'A' if format_a(slot) else 'B', 'source_tags': list(track['tags'])}


def description(profile, track, option):
    """Artists, style and name come from the chosen title, so both texts always agree."""
    title = option['title']
    match = (re.match(r'\(FREE\) (?P<artists>.+?) - "(?P<name>.*)" \| (?P<style>.+) Type Beat \d{4}$', title)
             or re.match(r'(?P<artists>.+?) Type Beat - "(?P<name>.*)" \| (?P<style>.+) Type Beat$', title))
    info = parse_track(track)
    values = dict(match.groupdict(), bpm=info['bpm'], key=info['key'])
    lines = []
    for line in profile['description'].split('\n'):
        if any('{' + key + '}' in line and not values[key] for key in ('bpm', 'key')):
            continue
        for key, value in values.items():
            line = line.replace('{' + key + '}', value)
        lines.append(line)
    return '\n'.join(lines)
