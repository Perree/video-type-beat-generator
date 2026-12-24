"""Vigilancia de automatizaciones: sin red."""
import os
from datetime import datetime, timedelta, timezone

import pytest

from core import watchdog, watchdog_run

NOW = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)
BEATS, KITS, SCAPES, AMBR, SAINT, ALABAMA, DARKTRAP, SUNDOWN, LOWSEASON = watchdog.WATCHES


def run(hours, event='schedule', conclusion='success', title='x', status='completed'):
    at = (NOW - timedelta(hours=hours)).strftime('%Y-%m-%dT%H:%M:%SZ')
    return {'event': event, 'conclusion': conclusion, 'status': status,
            'display_title': title, 'created_at': at, 'updated_at': at}


class FakeGitHub:
    def __init__(self, runs=(), issues=None, state='active'):
        self._runs, self._issues, self._state = list(runs), issues or {}, state
        self.dispatched, self.created, self.updated = [], [], []

    def state(self, name):
        return self._state

    def runs(self, name):
        return self._runs

    def dispatch(self, name, inputs):
        self.dispatched.append((name, inputs))

    def issues(self):
        return self._issues

    def create_issue(self, title, body):
        self.created.append((title, body))

    def update_issue(self, number, **fields):
        self.updated.append((number, fields))


def test_recent_scheduled_success_is_fine():
    assert not watchdog.judge(BEATS, [run(20)], NOW).stale


@pytest.mark.parametrize('title', ['x [dry-run]', 'x [pilot]', 'x [partial]', 'type-beats-daily'])
def test_manual_runs_that_are_not_live_do_not_count(title):
    verdict = watchdog.judge(BEATS, [run(1, 'workflow_dispatch', title=title), run(50)], NOW)
    assert verdict.stale and verdict.missing


def test_manual_live_run_counts():
    runs = [run(1, 'workflow_dispatch', title='type-beats-daily [live]')]
    assert not watchdog.judge(BEATS, runs, NOW).stale


def test_workflow_run_counts_only_for_wyrescapes_and_never_when_skipped():
    assert not watchdog.judge(SCAPES, [run(1, 'workflow_run')], NOW).stale
    assert watchdog.judge(SCAPES, [run(1, 'workflow_run', 'skipped')], NOW).stale
    assert watchdog.judge(BEATS, [run(1, 'workflow_run')], NOW).stale


def test_ambrnoir_counts_its_backup_trigger():
    assert AMBR.name == 'ambrnoir-daily'
    assert not watchdog.judge(AMBR, [run(1, 'workflow_run')], NOW).stale
    assert watchdog.judge(AMBR, [run(31)], NOW).stale


def test_melodic_saint_counts_schedule_and_manual_live_only():
    assert not watchdog.judge(SAINT, [run(1)], NOW).stale
    live = run(1, 'workflow_dispatch', title='melodic-saint-daily [live]')
    assert not watchdog.judge(SAINT, [live], NOW).stale
    pilot = run(1, 'workflow_dispatch', title='melodic-saint-daily [pilot]')
    assert watchdog.judge(SAINT, [pilot], NOW).stale


def test_failed_run_is_stale_but_not_missing_nor_redispatched():
    runs = [run(2, conclusion='failure'), run(50)]
    verdict = watchdog.judge(BEATS, runs, NOW)
    assert verdict.stale and not verdict.missing
    assert not watchdog.may_dispatch(BEATS, verdict, runs, NOW)
    assert '«failure»' in watchdog.message(BEATS, verdict, NOW)


def test_run_in_progress_is_given_time():
    going = run(2, conclusion=None, status='in_progress')
    assert not watchdog.judge(BEATS, [going, run(50)], NOW).stale
    stuck = run(20, conclusion=None, status='queued')
    assert watchdog.judge(BEATS, [stuck, run(50)], NOW).stale


def test_missing_run_alerts_once_and_does_not_dispatch_by_default():
    github, sent = FakeGitHub([run(50)]), []
    assert watchdog_run.check(BEATS, github, sent.append, NOW) == 'avisado'
    assert not github.dispatched and 'No arrancó' in sent[0] and 'hace 50 h' in sent[0]
    title, body = github.created[0]
    again = FakeGitHub([run(50)], {title: {'number': 7, 'body': body}})
    assert watchdog_run.check(BEATS, again, sent.append, NOW) == 'atrasado, ya avisado'
    assert len(sent) == 1
    watchdog_run.check(BEATS, again, sent.append, NOW + timedelta(hours=12))
    assert len(sent) == 2 and again.updated[0][0] == 7 and not again.created


def test_dispatch_runs_live_inputs():
    github, sent = FakeGitHub([run(50)]), []
    assert watchdog_run.check(BEATS, github, sent.append, NOW, True) == 'avisado y disparado'
    name, inputs = github.dispatched[0]
    assert name == 'type-beats-daily'
    assert inputs['dry_run'] == inputs['private_pilot'] == 'false'
    assert 'La disparé' in sent[0]


def test_no_redispatch_for_kits_active_runs_or_recent_attempt():
    old = [run(50)]
    assert not watchdog.may_dispatch(KITS, watchdog.judge(KITS, old, NOW), old, NOW)
    busy = old + [run(1, 'workflow_dispatch', None, 'x [dry-run]', 'in_progress')]
    assert not watchdog.may_dispatch(BEATS, watchdog.judge(BEATS, busy, NOW), busy, NOW)
    verdict = watchdog.Verdict(True, True, None, None)
    tried = [run(10, 'workflow_dispatch', 'failure', 'x [live]')]
    assert not watchdog.may_dispatch(BEATS, verdict, tried, NOW)


def test_recovery_closes_the_issue():
    title = watchdog.issue_title(BEATS)
    github = FakeGitHub([run(1)], {title: {'number': 3, 'body': ''}})
    assert watchdog_run.check(BEATS, github, pytest.fail, NOW) == 'al día'
    assert github.updated == [(3, {'state': 'closed'})]


def test_manually_disabled_workflow_is_silent():
    github = FakeGitHub([run(500)], state='disabled_manually')
    watchdog_run.check(BEATS, github, pytest.fail, NOW)


def test_failed_telegram_leaves_no_mark():
    github = FakeGitHub([run(50)])

    def broken(text):
        raise ValueError('secret')

    with pytest.raises(ValueError):
        watchdog_run.check(BEATS, github, broken, NOW)
    assert not github.created


def test_test_mode_sends_only_the_sample():
    github, sent = FakeGitHub([run(500)]), []
    env = {'WATCHDOG_TEST': 'true', 'WATCHDOG_DISPATCH': 'true'}
    assert watchdog_run.main(env, github, sent.append, NOW) == 0
    assert sent == [watchdog.SAMPLE]
    assert not (github.dispatched or github.created or github.updated)


def test_unconfigured_telegram_fails_without_details(capsys):
    assert watchdog_run.main({}, FakeGitHub()) == 1
    assert 'ValueError' in capsys.readouterr().out


def _workflow(name):
    path = os.path.join(os.path.dirname(__file__), os.pardir, '.github', 'workflows', name + '.yml')
    with open(path, encoding='utf-8') as fh:
        return fh.read()


def test_workflows_stay_in_sync_with_the_watchdog():
    watcher = _workflow('watchdog')
    for watch in watchdog.WATCHES:
        text = _workflow(watch.name)
        assert text.startswith(f'name: {watch.name}\n')
        assert f'run-name: "{watch.name} [' in text
        assert watch.name in watcher.split('workflow_run:')[1].split('types:')[0]
        for key in watch.inputs or {}:
            assert f'\n      {key}:\n' in text


def test_beats_dependencies_step_has_a_timeout():
    step = _workflow('type-beats-daily').split('- name: Dependencies')[1].split('- name:')[0]
    assert 'timeout-minutes: 15' in step
