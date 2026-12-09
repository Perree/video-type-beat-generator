"""Promoción por fechas de los kits nuevos (core/kit_promo.py, config/kit_promo.json)."""
from datetime import date

from core import kit_promo, kit_publish

KIT = 'NO SIGNAL - Sad & Emotional Guitars'
LINK = 'https://payhip.com/b/C5d7D'
BUNDLE = 'https://payhip.com/b/aEmvJ'
CAMPAIGNS = kit_promo.load()

SOUNDS = {'description_template': 'GET THE FULL KIT "{name}" (Royalty-Free, HQ WAVs + Stems): {link}\n\nrest'}
KIEZSA = {'description_template': '🆓 Download for free: {link}\n\nIG: @matwyreoff\n\n50/50'}


def render(templates, name='NO SIGNAL'):
    return kit_publish._metadata('x', name, {**templates, 'link': LINK})[1]


def apply(templates, channel, day, folder=KIT):
    return kit_promo.apply({**templates, 'link': LINK}, channel, folder, LINK, day, CAMPAIGNS)


def test_block_first_with_all_lines_during_promo():
    body = render(apply(SOUNDS, 'WyreSounds', date(2026, 12, 9)))
    lines = body.split('\n')
    assert lines[0] == '🔥 END OF YEAR SALE — GET 20% OFF WITH CODE NEW20'
    assert lines[1] == f'🎸 Get the Full Loop Kit: {LINK}'
    assert lines[2] == f'📦 Get the Complete Collection: {BUNDLE}'
    assert lines[3] == 'Offer ends December 31, 2026.'
    assert 'NOT royalty-free' in body


def test_free_demo_line_only_when_link_exists():
    assert '🎁' not in render(apply(SOUNDS, 'WyreSounds', date(2026, 12, 10)))
    campaigns = [{**CAMPAIGNS[0], 'kits': {KIT: {'free_url': 'https://payhip.com/b/free1'}}}]
    out = kit_promo.apply(SOUNDS, 'WyreSounds', KIT, LINK, date(2026, 12, 10), campaigns)
    assert '🎁 Download Free Loops: https://payhip.com/b/free1' in out['description_template']


def test_last_day_inclusive_and_first_day_after_expires():
    assert '🔥' in render(apply(SOUNDS, 'WyreSounds', date(2026, 12, 31)))
    after = render(apply(SOUNDS, 'WyreSounds', date(2027, 1, 1)))
    assert '🔥' not in after and 'CODE' not in after and BUNDLE not in after
    assert 'NOT royalty-free' in after


def test_before_start_has_no_block():
    assert '🔥' not in render(apply(SOUNDS, 'WyreSounds', date(2026, 12, 8)))


def test_royalty_free_claim_removed_for_promo_kits_only():
    body = render(apply(SOUNDS, 'WyreSounds', date(2026, 12, 10)))
    assert '(HQ WAVs + Stems)' in body and 'Royalty-Free' not in body
    other = apply(SOUNDS, 'WyreSounds', date(2026, 12, 10), folder='SIGNALS LOST - Emotional Guitars (Loop Kit)')
    assert other['description_template'] == SOUNDS['description_template']


def test_other_kit_and_other_channel_untouched():
    templates = {**SOUNDS, 'link': LINK}
    assert kit_promo.apply(templates, 'WyreSounds', 'MIDNIGHT - Emotional Guitars (Loop Kit)',
                           LINK, date(2026, 12, 10), CAMPAIGNS) is templates
    assert kit_promo.apply(templates, 'Otro Canal', KIT, LINK, date(2026, 12, 10), CAMPAIGNS) is templates


def test_kiezsa_paid_label_during_and_after_promo():
    during = render(apply(KIEZSA, 'kiezsa loops', date(2026, 12, 14)))
    assert 'Download for free' not in during
    assert during.count('Get the Full Loop Kit') == 1  # sin línea de producto repetida
    after = render(apply(KIEZSA, 'kiezsa loops', date(2027, 1, 5)))
    assert f'🎸 Get the Full Loop Kit: {LINK}' in after
    assert 'Download for free' not in after and '🔥' not in after
    assert 'IG: @matwyreoff' in after and '50/50' in after


def test_kiezsa_free_kit_keeps_current_behaviour():
    free = apply(KIEZSA, 'kiezsa loops', date(2026, 12, 14), folder='MIDNIGHT - Emotional Guitars (Loop Kit)')
    assert render(free) == '🆓 Download for free: ' + LINK + '\n\nIG: @matwyreoff\n\n50/50'


def test_description_with_braces_in_template_still_renders():
    body = render(apply({'description_template': '{name} {hook}\n{link}'}, 'WyreGuitars', date(2026, 12, 12)))
    assert body.startswith('🔥') and 'NO SIGNAL' in body


def test_strip_block_removes_promo_and_is_idempotent():
    body = render(apply(SOUNDS, 'WyreSounds', date(2026, 12, 12)))
    clean = kit_promo.strip_block(body)
    assert '🔥' not in clean and 'Offer ends' not in clean and BUNDLE not in clean
    assert clean.startswith('⚠️ These loops are NOT royalty-free')
    assert kit_promo.strip_block(clean) == clean


def test_config_has_six_kits_and_three_channels():
    campaign = CAMPAIGNS[0]
    assert len(campaign['kits']) == 6
    assert set(campaign['channels']) == {'WyreSounds', 'WyreGuitars', 'kiezsa loops'}
    assert (campaign['code'], campaign['percent'], campaign['end']) == ('NEW20', 20, '2026-12-31')


# --- reglas de licencia y título por canal ---

def test_kiezsa_title_loses_free_only_for_promo_kits():
    templates = {**KIEZSA, 'title_template': '(FREE) Guitar Sample Pack "{name}" ({loop_count} loops)'}
    assert apply(templates, 'kiezsa loops', date(2026, 12, 15))['title_template'] == \
        'Guitar Sample Pack "{name}" ({loop_count} loops)'
    other = apply(templates, 'kiezsa loops', date(2026, 12, 15), folder='MIDNIGHT - Emotional Guitars (Loop Kit)')
    assert other['title_template'].startswith('(FREE)')


def test_paid_kits_do_not_carry_the_50_50_split_terms():
    text = ('🆓 Download for free: {link}\n\nIG: @x\n\n❗If you use this loops❗\n\n-You have to add me as a '
            'collaborator on beatstars (50/50). @matwyre\n\n-The terms are 50/50 co producer split '
            '(Major\nLabel or not, this still applies).\n\nIgnore tags: x')
    body = render(apply({'description_template': text}, 'kiezsa loops', date(2027, 1, 5)))
    assert '50/50' not in body and 'collaborator' not in body and 'Label or not' not in body
    assert 'NOT royalty-free' in body and 'Ignore tags: x' in body


def test_wyreguitars_paid_kits_drop_free_demo_split_section():
    template = ('{link}\n\n1️⃣ FREE / DEMO LOOPS:\nIf you use the free version of these loops:\n'
                '• COLLABORATION: You MUST add me (50/50 split).\n👉 BeatStars Username: "matwyre"\n'
                '• PUBLISHING: 50/50 split on publishing\n• CREDIT: Must credit "MatWyre"\n\n'
                '2️⃣ PAID LICENSE:\n• Please refer to the PDF')
    paid = render(apply({'description_template': template}, 'WyreGuitars', date(2026, 12, 15)))
    assert '50/50' not in paid and 'PDF' in paid
    free = apply({'description_template': template}, 'WyreGuitars', date(2026, 12, 15),
                 folder='FREE Bloody Valentine  - Emotional Guitars (Loop Kit)')
    assert '50/50' in free['description_template']


# --- sync de videos ya subidos ---

TITLE = '(FREE) Guitar Sample Pack "NO SIGNAL" (4 loops)'


def sync(desc, publish, today, channel='kiezsa loops', folder=KIT, title=TITLE):
    return kit_promo.sync_text(CAMPAIGNS, channel, folder, title, desc, publish, today, LINK)


def test_sync_adds_block_to_scheduled_promo_video_and_drops_free():
    title, desc = sync('🆓 Download for free: ' + LINK + '\n\nIG: @x\n\n-The terms are 50/50', date(2026, 12, 14), date(2026, 12, 10))
    assert desc.startswith('🔥 END OF YEAR SALE') and 'NOT royalty-free' in desc
    assert 'Download for free' not in desc and '50/50' not in desc
    assert desc.count('Get the Full Loop Kit') == 1 and title.startswith('Guitar Sample Pack')


def test_sync_is_idempotent_and_skips_videos_outside_the_window():
    _, desc = sync('hola', date(2026, 12, 14), date(2026, 12, 10), channel='WyreSounds')
    assert kit_promo.sync_text(CAMPAIGNS, 'WyreSounds', KIT, TITLE, desc, date(2026, 12, 14), date(2026, 12, 11), LINK) is None
    assert sync('hola', date(2027, 1, 7), date(2026, 12, 20), channel='WyreSounds') is None  # sale después del 31/12
    assert sync('hola', date(2026, 12, 8), date(2026, 12, 10), channel='WyreSounds') is None  # salió antes


def test_sync_removes_block_after_expiry():
    _, desc = sync('hola', date(2026, 12, 14), date(2026, 12, 10), channel='WyreSounds')
    _, clean = sync(desc, date(2026, 12, 14), date(2027, 1, 1), channel='WyreSounds')
    assert '🔥' not in clean and 'Offer ends' not in clean and 'hola' in clean
    assert sync(clean, date(2026, 12, 14), date(2027, 1, 2), channel='WyreSounds') is None


def test_sync_ignores_kits_that_do_not_participate():
    assert sync('x', date(2026, 12, 14), date(2026, 12, 10), folder='MIDNIGHT - Emotional Guitars (Loop Kit)') is None


class _Req:
    def __init__(self, value): self.value = value
    def execute(self): return self.value


class FakeYT:
    def __init__(self, snippet, status):
        self.item, self.updated = {'snippet': snippet, 'status': status}, []
    def videos(self): return self
    def list(self, part, id): return _Req({'items': [self.item]})
    def update(self, part, body): self.updated.append(body); return _Req({})


def test_sync_updates_only_participating_videos_and_keeps_other_snippet_fields():
    from importlib import import_module
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'scripts'))
    script = import_module('kit_promo_sync')
    state = {'packs': {'/x/01 - loop kits/no signal - sad & emotional guitars': {'id': 1},
                       '/x/01 - loop kits/midnight - emotional guitars (loop kit)': {'id': 2}},
             'runs': [{'pack_id': '1', 'youtube_id': 'AAA'}, {'pack_id': '2', 'youtube_id': 'BBB'}]}
    catalog = [{'folder': KIT, 'payhip_url': LINK}]
    runs = script.participating_runs(state, catalog, 'WyreSounds', CAMPAIGNS)
    assert runs == [('AAA', 'no signal - sad & emotional guitars', LINK)]
    yt = FakeYT({'title': 'T', 'description': 'hola', 'categoryId': '10', 'tags': ['a'],
                 'publishedAt': 'x', 'thumbnails': {}},
                {'publishAt': '2026-12-14T21:00:00Z'})
    assert script.sync('WyreSounds', runs, CAMPAIGNS, date(2026, 12, 10), yt=yt) == 1
    body = yt.updated[0]['snippet']
    assert body['description'].startswith('🔥') and body['categoryId'] == '10' and body['tags'] == ['a']
    assert 'thumbnails' not in body
    dry = FakeYT({'title': 'T', 'description': 'hola', 'categoryId': '10'}, {'publishAt': '2026-12-14T21:00:00Z'})
    assert script.sync('WyreSounds', runs, CAMPAIGNS, date(2026, 12, 10), dry_run=True, yt=dry) == 1
    assert dry.updated == []


# --- prioridad en la cola ---

def _sel(name):
    return {'pack': {'name': name}}


def test_prioritize_puts_campaign_kits_first_keeping_relative_order():
    queue = [_sel('OTRO A'), _sel('NEVER SOBER - Melodic Trap & Emo Guitars'), _sel('OTRO B'),
             _sel(KIT), _sel('LOVE DAMAGE - Emo Trap Guitars')]
    names = [s['pack']['name'] for s in kit_promo.prioritize(queue, 'WyreGuitars', date(2026, 12, 10), CAMPAIGNS)]
    assert names == ['NEVER SOBER - Melodic Trap & Emo Guitars', KIT, 'LOVE DAMAGE - Emo Trap Guitars',
                     'OTRO A', 'OTRO B']


def test_prioritize_does_nothing_after_the_campaign_or_in_other_channels():
    queue = [_sel('OTRO A'), _sel(KIT)]
    assert kit_promo.prioritize(queue, 'WyreGuitars', date(2027, 1, 1), CAMPAIGNS) == queue
    assert kit_promo.prioritize(queue, 'Otro Canal', date(2026, 12, 10), CAMPAIGNS) == queue
