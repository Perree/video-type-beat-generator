"""Juice WRLD channels (kissxcurse, vltnights): which beats each one gets and in what order.

``docs/juicewrld.ranking.txt`` lists the eligible beats from most to least played; the two
channels take alternate positions, so they never share an audio. A beat added later is not in
the file: it goes to one channel by the parity of its id and is used before the ranked ones.
"""
import re
from functools import lru_cache
from pathlib import Path

PREFIX = 'juicewrld:v1:'
SELECTIONS = (PREFIX + '0', PREFIX + '1')
RANKING = Path(__file__).resolve().parent.parent / 'docs' / 'juicewrld.ranking.txt'
TAGS = ('juice wrld', 'juicewrld')
# Beats carrying the tag that are another genre.
OTHER_GENRE = re.compile(r'\b(house|khea|duki|bad bunny|reggaeton|regueton|afrobeats?)\b', re.I)
MIN_SECONDS, MAX_SECONDS = 150, 180


@lru_cache(maxsize=1)
def ranking():
    """``{track_id: position}``, 0 = most played."""
    lines = RANKING.read_text(encoding='utf-8').split()
    return {tid: index for index, tid in enumerate(lines)}


def part(wanted):
    """0 or 1 for a channel's casefolded selection tags; ``None`` for other channels."""
    for index, tag in enumerate(SELECTIONS):
        if tag in wanted:
            return index
    return None


def playable(track):
    tags, seconds = track.get('tags'), track.get('duration')
    return (type(tags) is list
            and any(name in tag.casefold() for tag in tags if type(tag) is str for name in TAGS)
            and type(seconds) in (int, float) and MIN_SECONDS <= round(seconds) <= MAX_SECONDS
            and not OTHER_GENRE.search(str(track.get('title', ''))))


def matches(track, index):
    tid = str(track.get('id', ''))
    position = ranking().get(tid)
    if position is None:
        if not tid[2:].isdigit():
            return False
        position = int(tid[2:])
    return position % 2 == index and playable(track)


def order_key(tid):
    """Sort key among beats never used: new ones first, then most played."""
    position = ranking().get(tid)
    return '0' + tid if position is None else f'1{position:06d}'
