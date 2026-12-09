"""WyreScapes en la nube Fase 3: la corrida diaria (Dropbox, YouTube y ffmpeg simulados)."""
import json
import os
from datetime import date, datetime, timezone

import pytest

from core import wyrescapes_buffer as buffer
from core import wyrescapes_cloud as wc
from core import wyrescapes_cloud_run as runner
from core import wyrescapes_cloud_save as save
from core import wyrescapes_daily as wd
from core import wyrescapes_upload as wu
from core import youtube
from scripts import wyrescapes_cloud_run as cli
from test_wyrescapes_cloud import FakeDropbox

pytest.importorskip('dropbox')

DAY = date(2026, 12, 5)
TOKEN = '{"refresh_token": "fake-refresh", "client_id": "fake-id"}'


def _clock(hour=9, day=DAY):
    """Reloj fijo a ``hour``:00 de Argentina."""
    now = datetime(day.year, day.month, day.day, hour, tzinfo=wu.ARGENTINA)
    return lambda: now.astimezone(timezone.utc)


def _title(number):
    return f'the sea is quiet, night {"i" * number}.'


def _bank(month='2026-12', count=20):
    return {'month': month, 'items': [{
        'title': _title(n), 'description_body': 'rest for a while.',
        'question': 'how are you tonight?',
        'hashtags': ['#sleepmusic', '#ambientmusic', '#calmmusic']}
        for n in range(1, count + 1)]}


def _published(day='20261204', title='the moon is here.', youtube_id='old'):
    return {'video': f'wyrescapes_{day}.mp4', 'title': title, 'youtube_id': youtube_id,
            'url': f'https://youtu.be/{youtube_id}'}


def _put(dbx, path, data):
    dbx.put(path, json.dumps(data).encode('utf-8'))


def _stored(dbx, name):
    return wc.read_state(name, dbx)[0]


@pytest.fixture
def dbx(tmp_path):
    fake = FakeDropbox(tmp_path)
    for name in ('a.wav', 'b.wav', 'c.mp3'):
        fake.put(f'{wc.TRACKS_DIR}/{name}', b'audio ' + name.encode())
    for name in ('sea.jpg', 'moon.png'):
        fake.put(f'{wc.IMAGES_DIR}/{name}', b'image ' + name.encode())
    _put(fake, wc.state_path('state'), {'last_order': [], 'counts': {}, 'videos': 0})
    _put(fake, wc.state_path('images'), {'cycle_used': [], 'last': None, 'cycles': 0})
    _put(fake, wc.state_path('published'), [_published()])
    _put(fake, wc.bank_mod.dropbox_path('2026-12'), _bank())
    fake.writes.clear()
    return fake


class World:
    """YouTube y ffmpeg falsos; anota lo que se les pide."""

    def __init__(self, upload_error=None, render_error=None, channel=wu.CHANNEL_ID,
                 on_render=None):
        self.uploads, self.renders, self.messages, self.logs = [], [], [], []
        self.upload_error, self.render_error = upload_error, render_error
        self.channel, self.on_render = channel, on_render

    def renderer(self, paths, image, out, seconds):
        if self.render_error:
            raise self.render_error
        assert all(os.path.isfile(p) for p in paths) and os.path.isfile(image)
        self.renders.append((paths, image, out, seconds))
        with open(out, 'wb') as fh:
            fh.write(b'mp4')
        if self.on_render:
            self.on_render()

    def uploader(self, channel, video, title, description, **kwargs):
        if self.upload_error:
            raise self.upload_error
        assert os.path.isfile(video)
        youtube_id = f'new{123 + len(self.uploads)}'  # cada subida, un id distinto
        self.uploads.append(dict(kwargs, channel=channel, title=title, description=description))
        return {'youtube_id': youtube_id, 'url': f'https://youtu.be/{youtube_id}',
                'thumbnail_error': ''}

    def options(self):
        def thumb(image, out):
            with open(out, 'wb') as fh:
                fh.write(b'jpg')
            return out
        return {'renderer': self.renderer, 'probe': lambda path: 100.0,
                'can_open': lambda path: True, 'log': self.logs.append,
                'upload_options': {'uploader': self.uploader, 'thumb_maker': thumb,
                                   'channel_check': lambda tokens: self.channel}}


@pytest.fixture
def tokens(tmp_path):
    folder = tmp_path / 'tokens'
    folder.mkdir()
    (folder / 'wyrescapes.json').write_text(TOKEN, encoding='utf-8')
    return str(folder)


@pytest.fixture(autouse=True)
def _enough_images(monkeypatch):
    """Los mundos de prueba tienen pocas imágenes: el aviso se prueba aparte."""
    monkeypatch.setattr('core.image_stock.LOW', 0)


def test_few_images_warn_by_telegram_and_log(dbx, tokens, monkeypatch):
    monkeypatch.setattr('core.image_stock.LOW', 50)
    world = World()
    result = _run(dbx, world, tokens)
    assert result['status'] == 'uploaded'  # solo avisa: no frena
    assert any('pocas imágenes de fondo' in m and 'WyreScapes' in m for m in world.messages)


def _run(dbx, world, tokens, day=None, clock=None, **kwargs):
    return runner.run(dbx, day, tokens_dir=tokens, clock=clock or _clock(),
                      notify=world.messages.append, sleep=lambda s: None,
                      **world.options(), **kwargs)


def test_uploads_and_saves_the_three_states(dbx, tokens):
    world = World()
    result = _run(dbx, world, tokens)
    assert result['status'] == 'uploaded' and result['url'] == 'https://youtu.be/new123'
    (upload,) = world.uploads
    assert upload['privacy'] == 'private' and upload['publish_at'] == '2026-12-05T15:00:00Z'
    assert upload['title'] == _title(1)
    assert upload['synthetic_media'] is True and wu.AI_NOTE in upload['description']
    assert upload['description'].startswith(wu.SPOTIFY_URL)
    log = _stored(dbx, 'published')
    assert log[-1]['video'] == 'wyrescapes_20261205.mp4' and log[-1]['youtube_id'] == 'new123'
    assert len(log) == 2  # sin días perdidos: ayer estaba subido
    state = _stored(dbx, 'state')
    assert state['videos'] == 1 and state['last_order'] == result['tracks']
    assert sorted(result['tracks']) == ['a.wav', 'b.wav', 'c.mp3']
    assert result['seconds'] == 300.0
    assert _stored(dbx, 'images')['cycle_used'] == [result['image']]
    assert world.messages == [] and result['titles_left'] == 19
    assert not os.path.exists(world.renders[0][2])  # temporales borrados


def test_already_uploaded_today_does_nothing(dbx, tokens):
    _put(dbx, wc.state_path('published'), [_published('20261205')])
    dbx.writes.clear()
    dbx.files_list_folder = None  # no tiene que listar ni bajar nada
    world = World()
    result = _run(dbx, world, tokens)
    assert result['status'] == 'already' and result['url'] == 'https://youtu.be/old'
    assert not world.renders and not world.uploads and not dbx.writes and not world.messages


def test_today_is_the_argentine_date(dbx, tokens):
    # 01:00 UTC del 6 todavía es el 5 en Argentina.
    _put(dbx, wc.state_path('published'), [_published('20261205')])
    clock = lambda: datetime(2026, 12, 6, 1, tzinfo=timezone.utc)
    assert _run(dbx, World(), tokens, clock=clock)['status'] == 'already'


def test_missed_days_are_noted_with_the_upload(dbx, tokens):
    _put(dbx, wc.state_path('published'), [_published('20261202')])
    _run(dbx, World(), tokens)
    log = _stored(dbx, 'published')
    assert [e.get('day') for e in log if e.get('missed')] == ['2026-12-03', '2026-12-04']


def test_explicit_date_does_not_note_missed_days(dbx, tokens):
    _put(dbx, wc.state_path('published'), [_published('20261202')])
    _run(dbx, World(), tokens, day=DAY)
    assert not [e for e in _stored(dbx, 'published') if e.get('missed')]


def test_after_noon_publishes_soon(dbx, tokens):
    world = World()
    _run(dbx, world, tokens, clock=_clock(14))
    assert world.uploads[0]['publish_at'] == '2026-12-05T17:16:00Z'


def test_past_day_fails_before_downloading(dbx, tokens):
    world = World()
    with pytest.raises(wd.DailyError, match='ya pasó'):
        _run(dbx, world, tokens, day=date(2026, 12, 3))
    assert not world.renders and not dbx.writes


def test_no_titles_left_repeats_the_oldest_and_keeps_uploading(dbx, tokens):
    log = [_published()] + [_published('20261101', title, 'x') for title in
                            (_title(1), _title(2))]
    _put(dbx, wc.state_path('published'), log)
    _put(dbx, wc.bank_mod.dropbox_path('2026-12'), _bank(count=2))
    world = World()
    _run(dbx, world, tokens)
    assert world.renders and world.uploads
    assert any('agotado' in line and _title(1) in line for line in world.logs)


def test_missing_bank_falls_back_to_previous_month(dbx, tokens):
    world = World()
    day = date(2027, 1, 1)
    result = _run(dbx, world, tokens, day=day, clock=_clock(9, day))
    assert result['bank'] == '2026-12'
    assert any('falta el banco de 2027-01' in line for line in world.logs)


@pytest.mark.parametrize('count,warns', [(8, True), (9, False)])
def test_low_titles_warning(dbx, tokens, count, warns):
    _put(dbx, wc.bank_mod.dropbox_path('2026-12'), _bank(count=count))
    world = World()
    result = _run(dbx, world, tokens)
    assert result['titles_left'] == count - 1
    assert bool(world.messages) is warns
    if warns:
        assert 'quedan 7 título(s)' in world.messages[0]


def test_bank_report_gets_the_count_and_zero_before_failing(dbx, tokens):
    _put(dbx, wc.bank_mod.dropbox_path('2026-12'), _bank(count=8))
    reports = []
    _run(dbx, World(), tokens, bank_report=lambda left, month: reports.append((left, month)))
    assert reports == [(7, '2026-12')]

    log = [_published()] + [_published('20261101', _title(n), 'x') for n in (1, 2)]
    _put(dbx, wc.state_path('published'), log)
    _put(dbx, wc.bank_mod.dropbox_path('2026-12'), _bank(count=2))
    reports.clear()
    _run(dbx, World(), tokens, bank_report=lambda left, month: reports.append((left, month)))
    assert reports[0] == (0, '2026-12') and reports[-1] == (0, '2026-12')


def test_bank_report_failure_does_not_fail_the_run(dbx, tokens):
    _put(dbx, wc.bank_mod.dropbox_path('2026-12'), _bank(count=8))

    def broken(left, month):
        raise OSError('disco lleno')

    assert _run(dbx, World(), tokens, bank_report=broken)['status'] == 'uploaded'


def test_failing_notification_does_not_fail_the_run(dbx, tokens):
    _put(dbx, wc.bank_mod.dropbox_path('2026-12'), _bank(count=2))
    world = World()

    def broken(text):
        raise OSError('sin red')

    result = runner.run(dbx, tokens_dir=tokens, clock=_clock(), notify=broken, **world.options())
    assert result['status'] == 'uploaded'


@pytest.mark.parametrize('world,step', [
    (World(upload_error=youtube.YouTubeError('quota')), 'subida'),
    (World(upload_error=ConnectionError('red')), 'subida'),
    (World(channel='UC-otro'), 'subida'),
    (World(render_error=RuntimeError('ffmpeg')), 'render'),
])
def test_failure_writes_no_state(dbx, tokens, world, step):
    _put(dbx, wc.state_path('published'), [_published('20261202')])  # con días perdidos
    dbx.writes.clear()
    with pytest.raises(Exception) as caught:
        _run(dbx, world, tokens)
    assert caught.value.step == step
    assert not dbx.writes and not world.uploads
    assert step in runner.failure_text(caught.value)


def test_day_uploaded_while_rendering_is_not_uploaded_twice(dbx, tokens):
    world = World(on_render=lambda: _put(dbx, wc.state_path('published'),
                                         [_published('20261205')]))
    assert _run(dbx, world, tokens)['status'] == 'already'
    assert not world.uploads and not dbx.writes


def test_dry_run_neither_uploads_nor_writes(dbx):
    _put(dbx, wc.bank_mod.dropbox_path('2026-12'), _bank(count=2))
    dbx.writes.clear()
    world = World()
    result = runner.run(dbx, dry_run=True, clock=_clock(), notify=world.messages.append,
                        **world.options())
    assert result['status'] == 'dry-run' and len(world.renders) == 1
    assert result['metadata']['title'] == _title(1) and result['video_bytes'] == 3
    assert result['publish_at'] == '2026-12-05T15:00:00Z' and result['titles_left'] == 2
    assert not world.uploads and not dbx.writes and not world.messages


def test_private_pilot_is_private_and_not_recorded(dbx, tokens):
    world = World()
    result = _run(dbx, world, tokens, private_pilot=True)
    assert result['status'] == 'pilot' and result['publish_at'] is None
    (upload,) = world.uploads
    assert upload['privacy'] == 'private' and upload['publish_at'] is None
    assert not dbx.writes


def test_save_conflict_rereads_and_reapplies(dbx, tokens):
    original = dbx.files_upload
    raced = []

    def racing(payload, path, mode=None, mute=False):
        if path == wc.state_path('published') and not raced:
            raced.append(True)
            _put(dbx, path, [_published(), _published('20261101', 'other.', 'manual')])
        return original(payload, path, mode=mode, mute=mute)

    dbx.files_upload = racing
    _run(dbx, World(), tokens)
    assert [e['youtube_id'] for e in _stored(dbx, 'published')] == ['old', 'manual', 'new123']


def test_save_failure_reports_the_uploaded_video(dbx, tokens):
    original = dbx.files_upload

    def broken(payload, path, mode=None, mute=False):
        if path == wc.state_path('published'):
            raise RuntimeError('internal_error')
        return original(payload, path, mode=mode, mute=mute)

    dbx.files_upload = broken
    with pytest.raises(save.StateSaveError) as caught:
        _run(dbx, World(), tokens)
    assert caught.value.failed == ['published.json']
    assert _stored(dbx, 'state')['videos'] == 1  # los otros sí se guardan
    text = runner.failure_text(caught.value)
    assert 'https://youtu.be/new123' in text and 'subirlo de nuevo' in text


def test_lost_write_response_does_not_duplicate(dbx, tokens):
    original = dbx.files_upload
    lost = set()

    def flaky(payload, path, mode=None, mute=False):
        meta = original(payload, path, mode=mode, mute=mute)
        if path not in lost:
            lost.add(path)
            raise RuntimeError('connection reset')  # se escribió igual
        return meta

    dbx.files_upload = flaky
    result = _run(dbx, World(), tokens)
    assert len(_stored(dbx, 'published')) == 2
    assert _stored(dbx, 'state')['counts'] == {name: 1 for name in result['tracks']}
    assert _stored(dbx, 'images')['cycle_used'] == [result['image']]


def test_apply_image_over_a_concurrent_change():
    base = {'cycle_used': ['a'], 'last': 'a', 'cycles': 1}
    new = {'cycle_used': ['a', 'b'], 'last': 'b', 'cycles': 1}
    assert save.apply_image(base, base, new, 'b') == new
    other = {'cycle_used': ['a', 'c'], 'last': 'c', 'cycles': 1}
    assert save.apply_image(other, base, new, 'b') == {
        'cycle_used': ['a', 'c', 'b'], 'last': 'b', 'cycles': 1}
    used = {'cycle_used': ['a', 'b', 'c'], 'last': 'c', 'cycles': 1}
    assert save.apply_image(used, base, new, 'b') == {
        'cycle_used': ['b'], 'last': 'b', 'cycles': 2}


# --- búfer de días por adelantado -------------------------------------------

def _ahead(dbx, world, tokens, ahead=3, day=None, clock=None, **kwargs):
    return buffer.run_ahead(dbx, day, ahead, tokens_dir=tokens, clock=clock or _clock(),
                            notify=world.messages.append, sleep=lambda s: None,
                            **world.options(), **kwargs)


def _uploaded_days(dbx):
    return [e['video'][len('wyrescapes_'):-len('.mp4')]
            for e in _stored(dbx, 'published') if e.get('youtube_id')]


def test_ahead_fills_the_buffer_in_order(dbx, tokens):
    for name in ('night.jpg', 'tide.png'):
        dbx.put(f'{wc.IMAGES_DIR}/{name}', b'image ' + name.encode())
    world, seen = World(), []
    results = _ahead(dbx, world, tokens,
                     on_result=lambda r: seen.append((r['day'], len(world.uploads))))
    days = ['2026-12-05', '2026-12-06', '2026-12-07', '2026-12-08']
    assert [r['day'] for r in results] == days
    assert [r['status'] for r in results] == ['uploaded'] * 4
    assert seen == list(zip(days, (1, 2, 3, 4)))  # cada día se informa antes del siguiente
    assert [u['publish_at'] for u in world.uploads] == [f'{d}T15:00:00Z' for d in days]
    assert [u['title'] for u in world.uploads] == [_title(n) for n in (1, 2, 3, 4)]
    assert len({r['image'] for r in results}) == 4
    assert _uploaded_days(dbx) == ['20261204', '20261205', '20261206', '20261207', '20261208']
    assert _stored(dbx, 'state')['videos'] == 4
    assert sorted(_stored(dbx, 'images')['cycle_used']) == sorted(r['image'] for r in results)
    assert not [e for e in _stored(dbx, 'published') if e.get('missed')]


def test_ahead_skips_published_days(dbx, tokens):
    _put(dbx, wc.state_path('published'),
         [_published('20261205', youtube_id='today'), _published('20261207', 'x.', 'later')])
    world = World()
    results = _ahead(dbx, world, tokens)
    assert [r['status'] for r in results] == ['already', 'uploaded', 'already', 'uploaded']
    assert [u['publish_at'] for u in world.uploads] == [
        '2026-12-06T15:00:00Z', '2026-12-08T15:00:00Z']
    assert len(world.renders) == 2


def test_ahead_with_a_full_buffer_does_nothing(dbx, tokens):
    _ahead(dbx, World(), tokens)
    dbx.writes.clear()
    world = World()
    assert [r['status'] for r in _ahead(dbx, world, tokens)] == ['already'] * 4
    assert not world.renders and not world.uploads and not dbx.writes


def test_ahead_stops_at_the_first_failure_and_keeps_earlier_days(dbx, tokens):
    world = World()

    def third_fails():
        if len(world.renders) == 3:
            world.upload_error = youtube.YouTubeError('quota')

    world.on_render = third_fails
    with pytest.raises(wu.UploadError) as caught:
        _ahead(dbx, world, tokens)
    assert caught.value.step == 'subida' and caught.value.day == '2026-12-07'
    assert len(world.renders) == 3 and len(world.uploads) == 2  # el cuarto día ni se intenta
    assert _uploaded_days(dbx) == ['20261204', '20261205', '20261206']
    assert _stored(dbx, 'state')['videos'] == 2


def test_ahead_stops_when_published_cannot_be_saved(dbx, tokens):
    original = dbx.files_upload

    def broken(payload, path, mode=None, mute=False):
        if path == wc.state_path('published'):
            raise RuntimeError('internal_error')
        return original(payload, path, mode=mode, mute=mute)

    dbx.files_upload = broken
    world = World()
    with pytest.raises(save.StateSaveError):
        _ahead(dbx, world, tokens)
    assert len(world.uploads) == 1


def test_ahead_zero_is_a_single_run(dbx, tokens):
    _put(dbx, wc.state_path('published'), [_published('20261202')])
    world = World()
    (result,) = _ahead(dbx, world, tokens, ahead=0)
    assert result['day'] == '2026-12-05' and len(world.uploads) == 1
    assert [e.get('day') for e in _stored(dbx, 'published') if e.get('missed')] == [
        '2026-12-03', '2026-12-04']


def test_ahead_notes_missed_days_only_once(dbx, tokens):
    _put(dbx, wc.state_path('published'), [_published('20261202')])
    _ahead(dbx, World(), tokens)
    log = _stored(dbx, 'published')
    assert [e.get('day') for e in log if e.get('missed')] == ['2026-12-03', '2026-12-04']


def test_ahead_from_an_explicit_date_notes_nothing(dbx, tokens):
    _put(dbx, wc.state_path('published'), [_published('20261202')])
    results = _ahead(dbx, World(), tokens, ahead=1, day=date(2026, 12, 7))
    assert [r['day'] for r in results] == ['2026-12-07', '2026-12-08']
    assert not [e for e in _stored(dbx, 'published') if e.get('missed')]


@pytest.mark.parametrize('january,banks', [
    (True, ['2026-12', '2026-12', '2027-01', '2027-01']),
    (False, ['2026-12'] * 4),
])
def test_ahead_picks_the_bank_of_each_day(dbx, tokens, january, banks):
    if january:
        data = _bank('2027-01')
        for number, item in enumerate(data['items'], 1):
            item['title'] = f'january is soft, night {"i" * number}.'
        _put(dbx, wc.bank_mod.dropbox_path('2027-01'), data)
    first = date(2026, 12, 30)
    world = World()
    results = _ahead(dbx, world, tokens, clock=_clock(9, first))
    assert [r['bank'] for r in results] == banks
    assert len({u['title'] for u in world.uploads}) == 4
    missing = [line for line in world.logs if 'falta el banco de 2027-01' in line]
    assert len(missing) == (0 if january else 2)


def test_ahead_private_pilot_does_one_day(dbx, tokens):
    world = World()
    (result,) = _ahead(dbx, world, tokens, private_pilot=True)
    assert result['status'] == 'pilot' and len(world.uploads) == 1
    assert not dbx.writes


def test_ahead_dry_run_renders_every_day_without_writing(dbx):
    world = World()
    results = _ahead(dbx, world, None, dry_run=True)
    assert [r['status'] for r in results] == ['dry-run'] * 4
    assert [r['publish_at'][:10] for r in results] == [
        '2026-12-05', '2026-12-06', '2026-12-07', '2026-12-08']
    assert len(world.renders) == 4 and not world.uploads and not dbx.writes


# --- CLI -------------------------------------------------------------------

class _Env(dict):
    def __init__(self, **extra):
        super().__init__({cli.ENV_YT_TOKEN: TOKEN, 'BEAT_DROPBOX_APP_KEY': 'key',
                          'BEAT_DROPBOX_REFRESH_TOKEN': 'refresh',
                          'KIT_TELEGRAM_TOKEN': '1:a', 'KIT_TELEGRAM_CHAT_ID': '2',
                          'PATH': 'p'}, **extra)


def _main(dbx, world, env, argv=(), sent=None):
    sent = [] if sent is None else sent
    seen = {}

    def factory(env):
        seen['dropbox_env'] = dict(env)
        return dbx

    options = world.options()
    uploader = options['upload_options']['uploader']

    def inspecting(channel, video, title, description, **kwargs):
        folder = kwargs['tokens_dir']
        seen['token'] = (folder, open(youtube._token_path(channel, folder)).read(),
                         os.stat(youtube._token_path(channel, folder)).st_mode & 0o777)
        return uploader(channel, video, title, description, **kwargs)

    options['upload_options']['uploader'] = inspecting
    code = cli.main(list(argv), env=env, client_factory=factory,
                    send=lambda text, env: sent.append(text), clock=_clock(),
                    sleep=lambda s: None, **options)
    return code, seen


def test_cli_takes_secrets_and_removes_the_token(dbx, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # nada depende del directorio actual
    env = _Env()
    code, seen = _main(dbx, World(), env)
    assert code == 0
    assert env == {'PATH': 'p'}
    assert cli.ENV_YT_TOKEN not in seen['dropbox_env']
    assert seen['dropbox_env']['BEAT_DROPBOX_APP_KEY'] == 'key'
    folder, written, mode = seen['token']
    assert json.loads(written) == json.loads(TOKEN)
    if os.name != 'nt':
        assert mode == 0o600
    assert not os.path.exists(folder)


def test_cli_failure_exits_1_and_alerts(dbx):
    sent = []
    code, _ = _main(dbx, World(upload_error=youtube.YouTubeError('secret detail')), _Env(),
                    sent=sent)
    assert code == 1 and len(sent) == 1
    assert 'subida' in sent[0] and 'secret detail' not in sent[0]


def test_cli_render_failure_alerts(dbx):
    sent = []
    code, _ = _main(dbx, World(render_error=RuntimeError('boom')), _Env(), sent=sent)
    assert code == 1 and 'render' in sent[0]


def test_cli_without_token_fails(dbx):
    env, sent, world = _Env(), [], World()
    del env[cli.ENV_YT_TOKEN]
    code, _ = _main(dbx, world, env, sent=sent)
    assert code == 1 and sent and not world.renders and not dbx.writes


def test_cli_without_telegram_still_runs(dbx):
    env = _Env()
    del env['KIT_TELEGRAM_TOKEN']
    sent = []
    assert _main(dbx, World(), env, sent=sent)[0] == 0
    assert not sent


def test_cli_dry_run_needs_no_token_and_sends_nothing(dbx):
    env, sent, world = _Env(), [], World(render_error=RuntimeError('boom'))
    del env[cli.ENV_YT_TOKEN]
    code, _ = _main(dbx, world, env, argv=['--dry-run'], sent=sent)
    assert code == 1 and not sent
    assert _main(dbx, World(), _Env(), argv=['--dry-run'])[0] == 0
    assert not dbx.writes


def test_cli_flags_are_exclusive():
    with pytest.raises(SystemExit):
        cli.main(['--dry-run', '--private-pilot'], env={})


@pytest.mark.parametrize('value', ['4', '-1', 'x'])
def test_cli_ahead_is_capped_by_the_quota(value):
    with pytest.raises(SystemExit):
        cli.main(['--ahead', value], env={})


def test_cli_ahead_uploads_each_day(dbx, capsys):
    world = World()
    assert _main(dbx, world, _Env(), argv=['--ahead', '3'])[0] == 0
    assert len(world.uploads) == 4
    assert capsys.readouterr().out.count('"status": "uploaded"') == 4


def test_cli_ahead_failure_reports_the_day_and_what_was_done(dbx, capsys):
    world, sent = World(), []

    def second_fails():
        if len(world.renders) == 2:
            world.upload_error = youtube.YouTubeError('secret detail')

    world.on_render = second_fails
    assert _main(dbx, world, _Env(), argv=['--ahead', '3'], sent=sent)[0] == 1
    out = capsys.readouterr().out
    assert 'https://youtu.be/new123' in out and 'Se cortó en el 2026-12-06' in out
    assert 'Día: 2026-12-06' in sent[0] and 'secret detail' not in sent[0]
    assert _uploaded_days(dbx) == ['20261204', '20261205']


def _workflow(name):
    path = os.path.join(os.path.dirname(__file__), os.pardir, '.github', 'workflows', name)
    with open(path, encoding='utf-8') as fh:
        return fh.read()


def test_scheduled_beats_runs_also_fill_the_buffer():
    text = _workflow('wyrescapes-daily.yml')
    # El disparador va por nombre: si el de beats se renombra, el respaldo muere sin avisar.
    assert _workflow('type-beats-daily.yml').startswith('name: type-beats-daily\n')
    assert 'workflows: [type-beats-daily]' in text
    # Solo las corridas programadas de beats suben, y en modo real con el búfer completo.
    assert "github.event.workflow_run.event == 'schedule'" in text
    for flag in ('RUN_DRY', 'RUN_PRIVATE', 'RUN_DATE'):
        (line,) = [ln for ln in text.splitlines() if ln.strip().startswith(f'{flag}:')]
        assert "github.event_name == 'workflow_dispatch' &&" in line
    assert "inputs.ahead || '3'" in text


def test_state_missing_fails(dbx, tokens):
    del dbx.files[wc.state_path('published')]
    with pytest.raises(wc.WyreCloudError, match='falta'):
        _run(dbx, World(), tokens)
    assert not dbx.writes
