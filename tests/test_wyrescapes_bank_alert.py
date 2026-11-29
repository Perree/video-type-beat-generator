"""WyreScapes: aviso de banco bajo (issue de GitHub). Decisión pura y paso con ``gh`` falso."""
import json

import pytest

from core import wyrescapes_bank_alert as alert
from scripts import wyrescapes_bank_alert as cli


def status(left, month='2026-12'):
    return {'titles_left': left, 'month': month}


@pytest.mark.parametrize('left, open_numbers, action', [
    (7, [], 'create'),
    (1, [], 'create'),
    (0, [], 'create'),
    (7, [12], 'update'),
    (3, [12, 15], 'update'),          # nunca dos issues: se actualiza el primero
    (8, [], 'none'),
    (30, [12], 'close'),
])
def test_decide_actions(left, open_numbers, action):
    plan = alert.decide(status(left), open_numbers)
    assert plan['action'] == action
    if action in ('update', 'close'):
        assert plan['number'] == open_numbers[0]
    if action in ('create', 'update'):
        assert str(left) in plan['body'] or (left == 0 and 'no quedan' in plan['body'])


def test_decide_without_status_does_nothing():
    assert alert.decide(None, [12])['action'] == 'none'


def test_issue_body_has_no_channel_data_and_the_steps():
    body = alert.issue_body(7, '2026-12')
    assert '2026-12' in body and 'quedan 7' in body
    assert 'wyrescapes_bank.py upload' in body and 'banco de títulos WyreScapes' in body
    assert 'https://' not in body and 'UC' not in body


def test_read_status_validates_the_shape():
    assert alert.read_status(json.dumps(status(7))) == status(7)
    for bad in ('no json', '{"titles_left": "7", "month": "2026-12"}',
                '{"titles_left": true, "month": "2026-12"}', '{"titles_left": -1, "month": "x"}',
                '{"titles_left": 3}', '[]'):
        with pytest.raises(alert.AlertError):
            alert.read_status(bad)


class FakeGh:
    """Registra los llamados a ``gh``; ``issues`` es la lista que devuelve ``issue list``."""

    def __init__(self, issues=()):
        self.issues = list(issues)
        self.calls = []

    def __call__(self, args, text=None):
        self.calls.append((args, text))
        if args[:2] == ['issue', 'list']:
            return json.dumps(self.issues)
        return ''


def _run(tmp_path, fake, monkeypatch, payload):
    monkeypatch.setattr(cli, 'gh', fake)
    path = tmp_path / 'status.json'
    if payload is not None:
        path.write_text(json.dumps(payload), encoding='utf-8')
    return cli.main(['--status', str(path)])


def test_creates_one_issue_when_low(tmp_path, monkeypatch):
    fake = FakeGh(issues=[{'number': 3, 'title': 'otra cosa'}])
    assert _run(tmp_path, fake, monkeypatch, status(5)) == 0
    created = [c for c in fake.calls if c[0][:2] == ['issue', 'create']]
    assert len(created) == 1
    assert created[0][0][3] == alert.TITLE and '--body-file' in created[0][0]
    assert 'quedan 5' in created[0][1]


def test_updates_the_open_issue_instead_of_duplicating(tmp_path, monkeypatch):
    fake = FakeGh(issues=[{'number': 9, 'title': alert.TITLE}])
    assert _run(tmp_path, fake, monkeypatch, status(0)) == 0
    assert not [c for c in fake.calls if c[0][:2] == ['issue', 'create']]
    edits = [c for c in fake.calls if c[0][:2] == ['issue', 'edit']]
    assert edits[0][0][2] == '9' and 'no quedan' in edits[0][1]


def test_closes_the_issue_after_a_reload(tmp_path, monkeypatch):
    fake = FakeGh(issues=[{'number': 9, 'title': alert.TITLE}])
    assert _run(tmp_path, fake, monkeypatch, status(35)) == 0
    verbs = [c[0][:2] for c in fake.calls]
    assert ['issue', 'comment'] in verbs and ['issue', 'close'] in verbs


def test_nothing_to_do_when_fine_and_no_issue(tmp_path, monkeypatch):
    fake = FakeGh()
    assert _run(tmp_path, fake, monkeypatch, status(20)) == 0
    assert [c[0][:2] for c in fake.calls] == [['issue', 'list']]


def test_no_status_file_is_a_no_op(tmp_path, monkeypatch):
    fake = FakeGh()
    assert _run(tmp_path, fake, monkeypatch, None) == 0
    assert fake.calls == []


def test_status_path_from_environment(tmp_path, monkeypatch):
    fake = FakeGh()
    monkeypatch.setattr(cli, 'gh', fake)
    path = tmp_path / 's.json'
    path.write_text(json.dumps(status(2)), encoding='utf-8')
    assert cli.main([], env={'WYRESCAPES_BANK_STATUS': str(path)}) == 0
    assert any(c[0][:2] == ['issue', 'create'] for c in fake.calls)
