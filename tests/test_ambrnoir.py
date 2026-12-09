"""ambrnoir: tope de duración, variación de temas, cada 2 días, canal correcto y no duplicar."""
import json
import os
import random
from datetime import date, datetime, timedelta, timezone

import pytest

from core import ambrnoir, mixtape
from core import ambrnoir_cloud as cloud
from core import ambrnoir_run as runner
from core import wyrescapes_cloud as wc
from core import wyrescapes_cloud_save as wsave
from core import wyrescapes_upload as wu
from scripts import ambrnoir_run as cli
from scripts import ambrnoir_setup as setup
from test_wyrescapes_cloud import FakeDropbox

pytest.importorskip('dropbox')

DAY = date(2026, 12, 8)
CHANNEL = 'UCambrnoir'
ORIGINALS = [186, 190, 200, 210, 220, 230, 240, 249]
DURATIONS = {f'Track_{i:02d}.wav': s for i, s in enumerate(ORIGINALS, 1)}
DURATIONS.update({f'Track_{i:02d}_slowed.wav': 240 + 11 * (i - 1) for i in range(1, 9)})


def _clock(hour=9, day=DAY):
    now = datetime(day.year, day.month, day.day, hour, tzinfo=wu.ARGENTINA)
    return lambda: now.astimezone(timezone.utc)


@pytest.fixture
def dbx(tmp_path):
    fake = FakeDropbox(tmp_path)
    for name in DURATIONS:
        fake.put(f'{cloud.TRACKS_DIR}/{name}', name.encode())
    for number in (1, 2, 3, 7, 9):
        suffix = {7: 'garage', 9: 'hotel'}.get(number, 'x')
        name = f'ambrnoir_0{number}_{suffix}.png'
        fake.put(f'{cloud.IMAGES_DIR}/{name}', name.encode())
    cloud.create_missing_states(fake)
    fake.writes.clear()
    return fake


class World:
    def __init__(self, channel=CHANNEL, seconds=None):
        self.channel, self.seconds = channel, seconds
        self.uploads, self.logs, self.rendered = [], [], {}

    def renderer(self, paths, image, out, seconds):
        self.rendered[out] = seconds
        with open(out, 'wb') as fh:
            fh.write(b'mp4')

    def probe(self, path):
        if path.endswith('.mp4'):
            return self.seconds or self.rendered[path] + 1
        return DURATIONS[os.path.basename(path)]

    def uploader(self, channel, video, title, description, **kwargs):
        number = len(self.uploads)
        self.uploads.append(dict(kwargs, channel=channel, title=title, description=description))
        return {'youtube_id': f'id{number}', 'url': f'https://youtu.be/id{number}',
                'thumbnail_error': ''}

    def options(self):
        def thumb(image, out):
            with open(out, 'wb') as fh:
                fh.write(b'jpg')
            return out
        return {'renderer': self.renderer, 'probe': self.probe, 'thumb_maker': thumb,
                'can_open': lambda p: True, 'log': self.logs.append, 'sleep': lambda s: None,
                'channel_id': CHANNEL, 'rng': random.Random(1),
                'upload_options': {'uploader': self.uploader,
                                   'channel_check': lambda tokens: self.channel}}


def _published(dbx):
    return cloud.read_state('published', dbx)[0]


def test_titles_file_is_valid():
    titles = ambrnoir.load_titles()
    assert len(titles) == 30
    assert titles[0]['title'] == 'lock in. nobody is coming.'
    meta = ambrnoir.build_metadata(titles[0])
    assert ambrnoir.AI_NOTE in meta['description']
    assert meta['description'].splitlines()[0] == titles[0]['line']
    assert 'http' not in meta['description']


def test_tracks_stay_under_cap_and_rotate():
    state, rng, used, orders = mixtape.empty_state(), random.Random(3), set(), []
    for _ in range(12):
        order = ambrnoir.plan_tracks(DURATIONS, state, rng=rng)
        assert 3 <= len(order) <= 4
        assert sum(DURATIONS[n] for n in order) <= ambrnoir.PLAN_SECONDS
        state = mixtape.record_use(state, order)
        used |= set(order)
        orders.append(tuple(order))
    assert used == set(DURATIONS)
    assert all(a != b for a, b in zip(orders, orders[1:]))


def test_every_two_days_from_first_video():
    log = [{'day': '2026-12-08'}]
    assert ambrnoir.is_publish_day(DAY, [])
    assert not ambrnoir.is_publish_day(date(2026, 12, 9), log)
    assert ambrnoir.is_publish_day(date(2026, 12, 10), log)
    assert ambrnoir.is_publish_day(date(2027, 1, 1), log)  # 24 días después


def test_buffer_uploads_two_and_never_duplicates(dbx):
    world = World()
    options = world.options()
    first = runner.run_ahead(dbx, None, 3, clock=_clock(), **options)
    assert [r['status'] for r in first] == ['uploaded', 'skip', 'uploaded', 'skip']
    again = runner.run_ahead(dbx, None, 3, clock=_clock(), **options)
    assert [r['status'] for r in again] == ['already', 'skip', 'already', 'skip']
    assert len(world.uploads) == 2
    log = _published(dbx)
    assert [e['day'] for e in log] == ['2026-12-08', '2026-12-10']
    assert log[0]['title'] != log[1]['title']
    assert log[0]['image'] != log[1]['image']
    assert not {e['image'] for e in log} & set(cloud.HELD_IMAGES)
    assert cloud.read_state('state', dbx)[0]['videos'] == 2
    assert world.uploads[0]['publish_at'] == '2026-12-08T15:00:00Z'
    assert world.uploads[0]['synthetic_media'] is True
    assert not any(p.startswith(wc.DATA_DIR) for p in dbx.writes)  # no toca WyreScapes


def test_late_run_publishes_soon(dbx):
    world = World()
    result = runner.run(dbx, clock=_clock(14), **world.options())
    slot = datetime.fromisoformat(result['publish_at'])
    assert timedelta(minutes=15) <= slot - _clock(14)() <= timedelta(minutes=17)


@pytest.mark.parametrize('world', [World(channel=wu.CHANNEL_ID), World(seconds=886)])
def test_wrong_channel_or_long_video_uploads_nothing(dbx, world):
    with pytest.raises(ambrnoir.AmbrnoirError):
        runner.run(dbx, clock=_clock(), **world.options())
    assert world.uploads == [] and dbx.writes == []


@pytest.mark.parametrize('mode', ['dry_run', 'private_pilot'])
def test_test_modes_do_not_write_states(dbx, mode, tmp_path):
    world = World()
    results = runner.run_ahead(dbx, None, 3, clock=_clock(), keep_dir=str(tmp_path / 'keep'),
                               **{mode: True}, **world.options())
    assert len(results) == 1 and dbx.writes == []
    if mode == 'private_pilot':
        assert world.uploads[0]['publish_at'] is None
    else:
        assert world.uploads == [] and (tmp_path / 'keep' / 'ambrnoir_20261208.mp4').is_file()


def test_missing_states_is_an_error(tmp_path):
    with pytest.raises(wc.WyreCloudError):
        runner.run(FakeDropbox(tmp_path), clock=_clock(), **World().options())


def test_seed_does_not_overwrite_states(dbx):
    cloud.kit_cloud.write_json(cloud.state_path('published'), [{'day': 'x'}], dbx=dbx)
    assert cloud.create_missing_states(dbx) == []
    assert _published(dbx) == [{'day': 'x'}]


def test_state_save_error_keeps_url(dbx, monkeypatch):
    def fail(*args, **kwargs):
        raise cloud.kit_cloud.KitCloudError('sin red')
    monkeypatch.setattr(cloud.kit_cloud, 'write_json', fail)
    with pytest.raises(wsave.StateSaveError) as error:
        runner.run(dbx, clock=_clock(), **World().options())
    assert 'youtu.be' in cli.failure_text(error.value)


def test_cli_does_nothing_until_connected(capsys):
    def no_client(env=None):
        raise AssertionError('no tiene que conectarse')
    assert cli.main([], env={}, channel_id='', client_factory=no_client) == 0
    assert 'no está conectado' in capsys.readouterr().out


def test_connect_saves_only_confirmed_channel(tmp_path):
    path, secrets = tmp_path / 'ambrnoir.json', []
    auth = lambda: ('{"t": 1}', 'ambrnoir', CHANNEL)
    assert not setup.connect(auth, lambda q: 'no', secrets.append, path)
    assert not path.exists() and secrets == []
    with pytest.raises(ambrnoir.AmbrnoirError):
        setup.connect(lambda: ('{}', 'Allusion', wu.CHANNEL_ID), lambda q: 'si',
                      secrets.append, path)
    assert setup.connect(auth, lambda q: 'si', secrets.append, path)
    assert json.loads(path.read_text(encoding='utf-8')) == {'channel_id': CHANNEL}
    assert secrets == ['{"t": 1}']


def test_connect_expect_requires_same_name(tmp_path):
    path, secrets = tmp_path / 'ambrnoir.json', []
    auth = lambda: ('{}', 'Otro canal', CHANNEL)
    assert not setup.connect(auth, save_secret=secrets.append, config_path=path,
                             expect='ambrnoir')
    assert secrets == [] and not path.exists()
    auth = lambda: ('{}', 'AmbrNoir', CHANNEL)
    assert setup.connect(auth, save_secret=secrets.append, config_path=path, expect='ambrnoir')


def test_titles_recycle_oldest_when_all_used():
    titles = [{'title': 'a.', 'line': 'a'}, {'title': 'b.', 'line': 'b'}, {'title': 'c.', 'line': 'c'}]
    published = [{'title': 'b.', 'day': '2026-12-01'}, {'title': 'a.', 'day': '2026-12-03'},
                 {'title': 'c.', 'day': '2026-12-05'}]
    entry, left = ambrnoir.next_title(titles, published[:2])
    assert (entry['title'], left) == ('c.', 1)
    entry, left = ambrnoir.next_title(titles, published)
    assert (entry['title'], left) == ('b.', 0)


def test_few_images_warn_but_still_upload(dbx, monkeypatch):
    monkeypatch.setattr('core.image_stock.LOW', 50)
    world = World()
    messages = []
    result = runner.run(dbx, None, clock=_clock(), notify=messages.append, **world.options())
    assert result['status'] == 'uploaded'
    assert any('pocas imágenes de fondo' in m and 'ambrnoir' in m for m in messages)


def test_enough_images_do_not_warn(dbx, monkeypatch):
    monkeypatch.setattr('core.image_stock.LOW', 0)
    world = World()
    messages = []
    runner.run(dbx, None, clock=_clock(), notify=messages.append, **world.options())
    assert messages == []
