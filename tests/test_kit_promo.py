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
