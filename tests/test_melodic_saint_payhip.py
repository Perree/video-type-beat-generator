import pytest
from core import melodic_saint_payhip as p


def test_links_never_reuse_other_beat_or_unapproved_draft(monkeypatch):
    identity = 'a' * 64
    other = 'b' * 64
    entry = {'content_hash': identity, 'commercial_rights_confirmed': True,
             'status': 'ready', 'visibility': 'publicly_accessible', 'sale_link_verified': True,
             'verification_method': 'manual_seller', 'product_url': 'https://payhip.com/b/AbCd1'}
    beats = [{'id': identity, 'name': 'right'}, {'id': other, 'name': 'other'}]
    data = {'version': 2, 'store': p.STORE, 'products': {identity: entry}}
    monkeypatch.setattr(p.kit_cloud, 'read_json_rev', lambda path, dbx: (data, 'r1'))
    assert p.with_links(beats, None, required=True) == [dict(beats[0], payhip_url=entry['product_url'])]
    assert p.with_links(beats, None)[1]['payhip_url'] is None
    entry['status'] = 'draft'
    assert p.with_links(beats, None, required=True) == []
    entry['status'] = 'ready'
    entry['commercial_rights_confirmed'] = False
    assert p.sale_link(beats[0], data['products']) is None
    entry['commercial_rights_confirmed'] = True
    entry['verification_method'] = None
    assert p.sale_link(beats[0], data['products']) is None
    entry['verification_method'] = 'automated_public'
    entry['product_url'] = 'https://payhip.com/MelodicSaint'
    assert p.sale_link(beats[0], data['products']) is None
    entry['product_url'] = 'https://payhip.com/b/AbCd1'
    data['products'][other] = dict(entry, content_hash=other)
    with pytest.raises(ValueError, match='duplicate'):
        p.with_links(beats, None, required=True)


def test_missing_catalog(monkeypatch):
    monkeypatch.setattr(p.kit_cloud, 'read_json_rev', lambda path, dbx: (None, None))
    assert p.with_links([{'id': 'a' * 64}], None, required=True) == []
