"""WyreScapes en la nube Fase 2: material y estados en Dropbox (transporte simulado)."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
from types import SimpleNamespace

import pytest

from core import kit_cloud
from core import wyrescapes_bank as wb
from core import wyrescapes_cloud as wc
from scripts import wyrescapes_sync as cli

pytest.importorskip('dropbox')


class _Response:
    def __init__(self, content):
        self.content = content

    def iter_content(self, size):
        return (self.content[i:i + size] for i in range(0, len(self.content), size))

    def close(self):
        pass


class FakeDropbox:
    """Lo que usa el módulo del SDK, con revs, modos de escritura y sesiones de subida."""

    def __init__(self, tmp_path, page=2):
        self.files = {}  # ruta → (bytes, rev)
        self.sessions = {}
        self.writes = []
        self.page = page
        self._rev = 0
        self._tmp = tmp_path / 'hash.bin'

    def put(self, path, payload):
        self._rev += 1
        self.files[path] = (payload, f'{self._rev:09x}')  # el SDK exige ≥9 caracteres
        return self._meta(path)

    def _meta(self, path):
        payload, rev = self.files[path]
        self._tmp.write_bytes(payload)
        return SimpleNamespace(name=PurePosixPath(path).name, path_lower=path.lower(), rev=rev,
                               size=len(payload), content_hash=wc.content_hash(self._tmp))

    def files_upload(self, payload, path, mode=None, mute=False):
        current = self.files.get(path)
        if mode is not None and mode.is_add() and current and current[0] != payload:
            raise RuntimeError('path/conflict/file')
        if mode is not None and mode.is_update() and (not current or current[1] != mode.get_update()):
            raise RuntimeError('path/conflict/file')
        self.writes.append(path)
        return self.put(path, payload)

    def files_upload_session_start(self, data):
        session = f's{len(self.sessions)}'
        self.sessions[session] = bytearray(data)
        return SimpleNamespace(session_id=session)

    def files_upload_session_append_v2(self, data, cursor):
        assert cursor.offset == len(self.sessions[cursor.session_id])
        self.sessions[cursor.session_id] += data

    def files_upload_session_finish(self, data, cursor, commit):
        self.files_upload_session_append_v2(data, cursor)
        self.writes.append(commit.path)
        return self.put(commit.path, bytes(self.sessions[cursor.session_id]))

    def files_download(self, path, rev=None):
        if path not in self.files:
            raise RuntimeError('path/not_found')
        return self._meta(path), _Response(self.files[path][0])

    def files_get_metadata(self, path):
        return self._meta(path)

    def files_list_folder(self, folder):
        children = [p for p in sorted(self.files) if str(PurePosixPath(p).parent) == folder]
        if not children:
            raise RuntimeError('path/not_found')
        entries = [self._meta(p) for p in children]
        entries.append(SimpleNamespace(name='Refes'))  # carpeta: sin size
        self._pages = [entries[i:i + self.page] for i in range(0, len(entries), self.page)]
        return self._next(0)

    def files_list_folder_continue(self, cursor):
        return self._next(cursor)

    def _next(self, index):
        return SimpleNamespace(entries=self._pages[index], cursor=index + 1,
                               has_more=index + 1 < len(self._pages))


@pytest.fixture
def dbx(tmp_path):
    return FakeDropbox(tmp_path)


def _seed_state(dbx, name, data):
    dbx.put(wc.state_path(name), json.dumps(data).encode('utf-8'))


def _bank(month):
    return {'month': month, 'items': [{
        'title': 'the sea is quiet now.', 'description_body': 'rest for a while.',
        'question': 'how are you tonight?',
        'hashtags': ['#sleepmusic', '#ambientmusic', '#calmmusic']}]}


def test_paths():
    root = '/Soft Projects/Type Beat Generator'
    assert wc.TRACKS_DIR == root + '/contenido/canales/wyrescapes/tracks'
    assert wc.IMAGES_DIR == root + '/contenido/canales/wyrescapes/imagenes'
    for name in ('state', 'images', 'published'):
        assert wc.state_path(name) == f'{root}/datos/wyrescapes/{name}.json'
    assert wb.dropbox_path('2026-12').startswith(wc.DATA_DIR + '/titulos/')
    with pytest.raises(wc.WyreCloudError):
        wc.state_path('otro')


def test_state_read_write_cas(dbx):
    with pytest.raises(wc.WyreCloudError, match='falta'):
        wc.read_state('published', dbx)
    wc.write_state('published', [], kit_cloud.NEW, dbx)
    data, rev = wc.read_state('published', dbx)
    assert data == []
    wc.write_state('published', [{'title': 'a.'}], rev, dbx)
    with pytest.raises(kit_cloud.KitCloudConflict):
        wc.write_state('published', [], rev, dbx)
    with pytest.raises(wc.WyreCloudError, match='rev'):
        wc.write_state('published', [], None, dbx)
    with pytest.raises(wc.WyreCloudError, match='list'):
        wc.write_state('published', {}, kit_cloud.NEW, dbx)


def test_read_state_wrong_type(dbx):
    _seed_state(dbx, 'state', [])
    with pytest.raises(wc.WyreCloudError, match='dict'):
        wc.read_state('state', dbx)


def test_update_state_retries_on_conflict(dbx):
    _seed_state(dbx, 'published', [])
    calls = []

    def change(data):
        calls.append(list(data))
        if len(calls) == 1:  # otro escribe entre la lectura y la escritura
            _seed_state(dbx, 'published', [{'title': 'ajeno.'}])
        return data + [{'title': 'propio.'}]

    result = wc.update_state('published', change, dbx)
    assert [e['title'] for e in result] == ['ajeno.', 'propio.']
    assert wc.read_state('published', dbx)[0] == result
    assert len(calls) == 2


def test_update_state_gives_up(dbx):
    _seed_state(dbx, 'state', {'videos': 0})

    def change(data):
        _seed_state(dbx, 'state', {'videos': data['videos'] + 1})
        return data

    with pytest.raises(kit_cloud.KitCloudConflict):
        wc.update_state('state', change, dbx, attempts=2)
    assert wc.read_state('state', dbx)[0] == {'videos': 2}


@pytest.mark.parametrize('month, previous', [('2026-12', '2026-11'), ('2027-01', '2026-12')])
def test_previous_month(month, previous):
    assert wc.previous_month(month) == previous


def test_read_bank_uses_the_nearest_available_month(dbx):
    dbx.put(wb.dropbox_path('2026-12'), json.dumps(_bank('2026-12')).encode('utf-8'))
    assert wc.read_bank('2026-12', dbx)['month'] == '2026-12'
    assert wc.read_bank('2027-01', dbx)['month'] == '2026-12'  # el anterior
    assert wc.read_bank('2026-11', dbx)['month'] == '2026-12'  # hueco del 30/11: el siguiente
    assert wc.read_bank('2027-02', dbx)['month'] == '2026-12'  # el más cercano que haya


def test_read_bank_without_any_bank(dbx):
    with pytest.raises(wc.WyreCloudError, match='no hay banco'):
        wc.read_bank('2026-11', dbx)


def test_read_bank_prefers_a_bank_with_titles_left(dbx):
    dbx.put(wb.dropbox_path('2026-10'), json.dumps(_bank('2026-10')).encode('utf-8'))
    fresh = _bank('2026-12')
    fresh['items'][0]['title'] = 'the moon is quiet now.'
    dbx.put(wb.dropbox_path('2026-12'), json.dumps(fresh).encode('utf-8'))
    old_titles = [{'title': 'the sea is quiet now.', 'video': 'x', 'youtube_id': 'x'}]
    # Octubre está agotado (su único título ya se usó): a igual distancia gana diciembre.
    assert wc.read_bank('2026-11', dbx, old_titles)['month'] == '2026-12'
    assert wc.read_bank('2026-11', dbx)['month'] == '2026-10'  # sin registro: el anterior


def test_bank_order_and_months():
    assert wc.bank_order('2026-11', ['2026-10', '2026-12']) == ['2026-10', '2026-12']
    assert wc.bank_order('2026-11', ['2026-12', '2027-03']) == ['2026-12', '2027-03']
    assert wc.previous_month('2027-01') == '2026-12'


def test_available_banks_ignores_other_files(dbx):
    dbx.put(wb.dropbox_path('2026-12'), json.dumps(_bank('2026-12')).encode('utf-8'))
    dbx.put(wc.DATA_DIR + '/titulos/notas.txt', b'x')
    dbx.put(wc.DATA_DIR + '/titulos/banco_2026-13.json', b'{}')
    assert wc.available_banks(dbx) == ['2026-12']


def test_read_bank_invalid_does_not_fall_back(dbx):
    dbx.put(wb.dropbox_path('2026-12'), json.dumps(_bank('2026-12')).encode('utf-8'))
    dbx.put(wb.dropbox_path('2027-01'), b'{"month": "2027-01", "items": []}')
    with pytest.raises(wb.BankError):
        wc.read_bank('2027-01', dbx)


def test_listing_and_download(dbx):
    assert wc.list_tracks(dbx) == []
    for name in ('b.wav', 'a.MP3', 'a.wav.asd', 'c.wav'):
        dbx.put(f'{wc.TRACKS_DIR}/{name}', name.encode())
    for name in ('Mi ayer.jfif', '🌊.jfif', 'x.gif'):
        dbx.put(f'{wc.IMAGES_DIR}/{name}', name.encode('utf-8'))
    assert [f['name'] for f in wc.list_tracks(dbx)] == ['a.MP3', 'b.wav', 'c.wav']
    assert [f['name'] for f in wc.list_images(dbx)] == ['Mi ayer.jfif', '🌊.jfif']
    with wc.downloaded_media(dbx) as (folder, tracks, images):
        assert [Path(p).name for p in tracks] == ['a.MP3', 'b.wav', 'c.wav']
        with open(images[1], 'rb') as fh:
            assert fh.read() == '🌊.jfif'.encode('utf-8')
    assert not os.path.exists(folder)


def test_downloaded_media_needs_both(dbx):
    dbx.put(f'{wc.TRACKS_DIR}/a.wav', b'a')
    with pytest.raises(wc.WyreCloudError, match='incompleto'):
        with wc.downloaded_media(dbx):
            pass


def test_download_rejects_path_names(dbx, tmp_path):
    entry = {'name': '../x.wav', 'path': '/x.wav', 'rev': '1', 'size': 1}
    with pytest.raises(wc.WyreCloudError, match='inválido'):
        wc.download([entry], tmp_path / 'out', dbx, 10)


def test_content_hash(tmp_path):
    path = tmp_path / 'f'
    data = b'x' * (wc.HASH_BLOCK + 5)
    path.write_bytes(data)
    blocks = hashlib.sha256(data[:wc.HASH_BLOCK]).digest() + hashlib.sha256(b'x' * 5).digest()
    assert wc.content_hash(path) == hashlib.sha256(blocks).hexdigest()


@pytest.mark.parametrize('size', [0, 4, 5, 8, 9, 23])
def test_upload_file_by_chunks(dbx, tmp_path, size):
    path = tmp_path / 'big.wav'
    data = bytes(range(size))
    path.write_bytes(data)
    wc.upload_file(path, '/x/big.wav', dbx, chunk=4)
    assert dbx.files['/x/big.wav'][0] == data
    assert bool(dbx.sessions) == (size > 4)


def test_upload_file_error(tmp_path):
    path = tmp_path / 'f'
    path.write_bytes(b'x')
    with pytest.raises(wc.WyreCloudError, match='no se pudo subir'):
        wc.upload_file(path, '/f', SimpleNamespace())


@pytest.fixture
def local(tmp_path):
    source, config = tmp_path / 'WyreScapes', tmp_path / 'config'
    (source / 'Tracks').mkdir(parents=True)
    (source / 'Imagenes' / 'Refes').mkdir(parents=True)
    config.mkdir()
    (source / 'Tracks' / 'Track_01.wav').write_bytes(b'one')
    (source / 'Tracks' / 'Track_01.wav.asd').write_bytes(b'asd')
    (source / 'Imagenes' / 'Mi ayer.jfif').write_bytes(b'img')
    (source / 'Imagenes' / 'anim.gif').write_bytes(b'gif')
    (source / 'Imagenes' / 'Refes' / 'ref.jpg').write_bytes(b'ref')
    for name, data in (('wyrescapes_state', {'videos': 9}), ('wyrescapes_images', {'cycles': 1}),
                       ('wyrescapes_published', [{'title': 'a.'}])):
        (config / f'{name}.json').write_text(json.dumps(data), encoding='utf-8')
    return source, config, ['--source', str(source), '--config', str(config)]


def test_sync_dry_run_writes_nothing(dbx, local, capsys):
    assert cli.main(['--dry-run', *local[2]], client_factory=lambda: dbx) == 0
    assert dbx.files == {}
    assert 'por subir: 1' in capsys.readouterr().out


def test_sync_uploads_once(dbx, local):
    source, config, args = local
    assert cli.main(args, client_factory=lambda: dbx) == 0
    assert sorted(dbx.files) == sorted([
        f'{wc.TRACKS_DIR}/Track_01.wav', f'{wc.IMAGES_DIR}/Mi ayer.jfif',
        wc.state_path('state'), wc.state_path('images'), wc.state_path('published')])
    dbx.writes.clear()
    assert cli.main(args, client_factory=lambda: dbx) == 0
    assert dbx.writes == []
    # mismo tamaño, otro contenido → se reemplaza
    (source / 'Tracks' / 'Track_01.wav').write_bytes(b'two')
    assert cli.main(args, client_factory=lambda: dbx) == 0
    assert dbx.writes == [f'{wc.TRACKS_DIR}/Track_01.wav']


def test_sync_keeps_remote_state_unless_forced(dbx, local, capsys):
    args = local[2]
    _seed_state(dbx, 'published', [{'title': 'de la nube.'}])
    assert cli.main(args, client_factory=lambda: dbx) == 0
    assert wc.read_state('published', dbx)[0] == [{'title': 'de la nube.'}]
    assert '--force' in capsys.readouterr().out
    assert cli.main(['--dry-run', '--force', *args], client_factory=lambda: dbx) == 0
    assert wc.read_state('published', dbx)[0] == [{'title': 'de la nube.'}]
    assert cli.main(['--force', *args], client_factory=lambda: dbx) == 0
    assert wc.read_state('published', dbx)[0] == [{'title': 'a.'}]


@pytest.mark.parametrize('broken', [None, '{', '{}'])
def test_sync_bad_local_state_uploads_nothing(local, broken):
    path = local[1] / 'wyrescapes_published.json'
    path.unlink() if broken is None else path.write_text(broken, encoding='utf-8')
    assert cli.main(local[2], client_factory=lambda: pytest.fail('no debe conectar')) == 1


def test_sync_empty_source(tmp_path):
    assert cli.main(['--source', str(tmp_path)],
                    client_factory=lambda: pytest.fail('no debe conectar')) == 1
