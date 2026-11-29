"""WyreScapes en la nube Fase 1: banco mensual de títulos (Dropbox simulado)."""
import copy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from core import wyrescapes_bank as wb
from core import wyrescapes_daily as wd
from core import wyrescapes_upload as wu
from scripts import wyrescapes_bank as cli

DECEMBER = Path(__file__).resolve().parents[1] / 'config' / 'wyrescapes_bank_2026-12.json'
# Publicados hasta el 2026-11-29 (el registro local no está en git).
ALREADY_PUBLISHED = (
    'someone is still beside you.', 'you were never walking alone.',
    'the moon is keeping you company.', 'the tide stays with you tonight.',
    "you're never sitting here alone.", "i'll watch the sea with you tonight.",
    'the waves keep their rhythm while you rest.', "close your eyes, i'm still here.",
    'the night wind is here with you.')


def _entry(title='the sea is quiet now.', **changes):
    entry = {'title': title, 'description_body': 'rest for a while.',
             'question': 'how are you tonight?',
             'hashtags': ['#sleepmusic', '#ambientmusic', '#calmmusic']}
    entry.update(changes)
    return entry


def _bank(*entries):
    return {'month': '2026-12', 'items': list(entries) or [_entry()]}


class FakeDropbox:
    def __init__(self):
        self.files = {}

    def files_upload(self, payload, path, mode=None, mute=False):
        self.files[path] = payload
        return SimpleNamespace(rev='1')

    def files_download(self, path):
        if path not in self.files:
            raise RuntimeError('not_found')
        return SimpleNamespace(rev='1'), SimpleNamespace(content=self.files[path])


def test_december_bank():
    bank = wb.load_bank(str(DECEMBER))
    assert bank['month'] == '2026-12'
    assert len(bank['items']) == 35
    published = [{'title': t} for t in ALREADY_PUBLISHED]
    assert wb.remaining(bank, published) == 35
    for entry in bank['items']:
        meta = wb.build_metadata(entry)
        clean = wd.validate_metadata(meta, published)
        assert clean['description'].startswith(wu.SPOTIFY_URL)
        assert entry['question'].endswith('?')
        text = (meta['title'] + meta['description']).lower()
        assert 'nowayout' not in text and 'minutes' not in text


def test_build_metadata():
    meta = wb.build_metadata(_entry())
    assert meta == {
        'title': 'the sea is quiet now.',
        'description': 'rest for a while.\n\nhow are you tonight?\n\n'
                       '#sleepmusic #ambientmusic #calmmusic',
        'tags': wd.BASE_TAGS}
    assert wu.SPOTIFY_URL not in meta['description']
    assert meta['tags'] is not wd.BASE_TAGS
    once = wd.validate_metadata(meta)
    assert wd.validate_metadata(once)['description'].count(wu.SPOTIFY_URL) == 1


@pytest.mark.parametrize('changes, message', [
    ({'title': 'The sea.'}, 'minúscula'),
    ({'title': 'the sea'}, 'punto'),
    ({'title': 'a' * 100 + '.'}, 'caracteres'),
    ({'title': 'someone is still beside you.'}, 'ya usado'),
    ({'title': 'the <sea>.'}, '< >'),
    ({'description_body': 'from nowayout.'}, 'otros canales'),
    ({'description_body': ' '}, 'falta description_body'),
    ({'description_body': 'a > b'}, '< >'),
    ({'question': None}, 'falta question'),
    ({'hashtags': ['#a', '#b']}, '3 a 5'),
    ({'hashtags': ['#a', '#b', '#c', '#d', '#e', '#f']}, '3 a 5'),
    ({'hashtags': ['#a', '#b', 'c d']}, '#palabra'),
    ({'hashtags': ['#a', '#b', '#B']}, 'repetidos'),
])
def test_validate_bank_rejects(changes, message):
    with pytest.raises(wb.BankError, match=message):
        wb.validate_bank(_bank(_entry(**changes)))


@pytest.mark.parametrize('bank', [
    [], {'month': '2026-13', 'items': [_entry()]}, {'month': '2026-12', 'items': []},
    {'month': '2026-12', 'items': ['x']},
])
def test_validate_bank_bad_shape(bank):
    with pytest.raises(wb.BankError):
        wb.validate_bank(bank)


def test_validate_bank_duplicate_titles():
    with pytest.raises(wb.BankError, match='entrada 2: título repetido'):
        wb.validate_bank(_bank(_entry(), _entry()))


def test_next_entry_skips_published_and_manual():
    bank = _bank(_entry('someone is still beside you.'), _entry('one.'), _entry('two.'))
    original = copy.deepcopy(bank)
    assert wb.next_entry(bank, [])['title'] == 'one.'
    log = [{'title': ' ONE. ', 'youtube_id': 'x'}, {'day': '2026-12-02', 'missed': True}]
    assert wb.next_entry(bank, log)['title'] == 'two.'
    assert wb.remaining(bank, log) == 1
    log.append({'title': 'two.'})
    assert wb.next_entry(bank, log) is None
    assert wb.remaining(bank, log) == 0
    assert bank == original


def test_load_bank_unreadable(tmp_path):
    path = tmp_path / 'bank.json'
    with pytest.raises(wb.BankError):
        wb.load_bank(str(path))
    path.write_text('{', encoding='utf-8')
    with pytest.raises(wb.BankError):
        wb.load_bank(str(path))


def test_dropbox_path():
    assert wb.dropbox_path('2026-12') == (
        '/Soft Projects/Type Beat Generator/datos/wyrescapes/titulos/banco_2026-12.json')
    with pytest.raises(wb.BankError):
        wb.dropbox_path('../x')


def test_cli_check_and_upload(tmp_path, capsys):
    pytest.importorskip('dropbox')
    path = tmp_path / 'wyrescapes_bank_2026-12.json'
    path.write_text(json.dumps(_bank(_entry('one.'), _entry('two.'))), encoding='utf-8')
    log = tmp_path / 'published.json'
    log.write_text(json.dumps([{'title': 'one.'}]), encoding='utf-8')
    dbx = FakeDropbox()
    args = ['--file', str(path), '--log', str(log)]

    assert cli.main(['check', *args], client_factory=lambda: pytest.fail('sin red')) == 0
    assert 'Sin usar: 1 de 2' in capsys.readouterr().out
    assert cli.main(['upload', *args], client_factory=lambda: dbx) == 0
    stored = json.loads(dbx.files[wb.dropbox_path('2026-12')])
    assert stored == json.loads(path.read_text(encoding='utf-8'))
    assert cli.latest_bank(tmp_path) == str(path)


def test_cli_invalid_bank_is_not_uploaded(tmp_path, capsys):
    path = tmp_path / 'bad.json'
    path.write_text(json.dumps(_bank(_entry('Bad'))), encoding='utf-8')
    assert cli.main(['upload', '--file', str(path)],
                    client_factory=lambda: pytest.fail('no debe conectar')) == 1
    assert 'Error:' in capsys.readouterr().out


def test_cli_client_prefers_env(monkeypatch):
    monkeypatch.setattr(cli.kit_cloud, 'client', lambda: 'desktop')
    assert cli.dropbox_client({}) == 'desktop'
    dropbox = pytest.importorskip('dropbox')
    monkeypatch.setattr(dropbox, 'Dropbox', lambda **kw: kw)
    env = {'BEAT_DROPBOX_APP_KEY': 'k', 'BEAT_DROPBOX_REFRESH_TOKEN': 't'}
    assert cli.dropbox_client(env) == {'app_key': 'k', 'oauth2_refresh_token': 't'}
