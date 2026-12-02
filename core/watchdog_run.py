# -*- coding: utf-8 -*-
"""Vigilancia: lee GitHub Actions con ``GITHUB_TOKEN`` y avisa por Telegram.

Solo librería estándar: el job corre sin instalar nada (``python3 -m core.watchdog_run``).
Los errores imprimen el tipo y el código HTTP, nunca URLs ni cabeceras (llevan tokens).
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

from core import watchdog
from core.beat_notion import NoRedirect


def _open(request):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    return opener.open(request, timeout=20)


class GitHub:
    def __init__(self, repo, token):
        self.base = f'https://api.github.com/repos/{repo}'
        self.token = token

    def _call(self, method, path, body=None):
        request = urllib.request.Request(
            self.base + path, method=method,
            data=None if body is None else json.dumps(body).encode(),
            headers={'Accept': 'application/vnd.github+json',
                     'X-GitHub-Api-Version': '2022-11-28',
                     'Content-Type': 'application/json',
                     'Authorization': 'Bearer ' + self.token})
        with _open(request) as response:
            raw = response.read(8_000_001)
        return json.loads(raw) if raw else {}

    def state(self, name):
        return self._call('GET', f'/actions/workflows/{name}.yml').get('state')

    def runs(self, name):
        path = f'/actions/workflows/{name}.yml/runs?branch=master&per_page=100'
        return self._call('GET', path)['workflow_runs']

    def dispatch(self, name, inputs):
        self._call('POST', f'/actions/workflows/{name}.yml/dispatches',
                   {'ref': 'master', 'inputs': inputs})

    def issues(self):
        # Solo los del bot: en un repo público cualquiera puede abrir uno con el mismo título.
        rows = self._call('GET', '/issues?state=open&per_page=100&creator=github-actions%5Bbot%5D')
        return {row['title']: row for row in rows if 'pull_request' not in row}

    def create_issue(self, title, body):
        self._call('POST', '/issues', {'title': title, 'body': body})

    def update_issue(self, number, **fields):
        self._call('PATCH', f'/issues/{number}', fields)


def telegram(token, chat):
    if not token or not chat:
        raise ValueError('telegram_unconfigured')

    def send(text):
        request = urllib.request.Request(
            'https://api.telegram.org/bot' + token + '/sendMessage', method='POST',
            data=json.dumps({'chat_id': chat, 'text': text}).encode(),
            headers={'Content-Type': 'application/json'})
        with _open(request) as response:
            if json.loads(response.read(65537)).get('ok') is not True:
                raise ValueError('telegram_failed')
    return send


def _detail(exc):
    return f'{type(exc).__name__} {getattr(exc, "code", "")}'.strip()


def check(watch, github, send, now, dispatch=False):
    """Revisa un workflow; devuelve qué hizo (texto corto para el log)."""
    if github.state(watch.name) == 'disabled_manually':
        return 'desactivado a mano: no se vigila'
    runs = github.runs(watch.name)
    verdict = watchdog.judge(watch, runs, now)
    title = watchdog.issue_title(watch)
    issue = github.issues().get(title)
    if not verdict.stale:
        if issue:
            github.update_issue(issue['number'], state='closed')
        return 'al día'
    if issue and not watchdog.due(issue.get('body'), now):
        return 'atrasado, ya avisado'
    dispatched = False
    if dispatch and watchdog.may_dispatch(watch, verdict, runs, now):
        try:
            github.dispatch(watch.name, watch.inputs)
            dispatched = True
        except Exception as exc:  # el aviso sale igual
            print(f'{watch.name}: no se pudo disparar ({_detail(exc)})')
    text = watchdog.message(watch, verdict, now, dispatched)
    send(text)
    body = watchdog.issue_body(text, now)
    if issue:
        github.update_issue(issue['number'], body=body)
    else:
        github.create_issue(title, body)
    return 'avisado y disparado' if dispatched else 'avisado'


def main(env=None, github=None, send=None, now=None):
    env = os.environ if env is None else env
    try:
        send = send or telegram(env.get('WATCHDOG_TELEGRAM_TOKEN'),
                                env.get('WATCHDOG_TELEGRAM_CHAT_ID'))
        if env.get('WATCHDOG_TEST') == 'true':
            send(watchdog.SAMPLE)
        github = github or GitHub(env['GITHUB_REPOSITORY'], env['GITHUB_TOKEN'])
    except Exception as exc:
        print(f'watchdog: no se pudo empezar ({_detail(exc)})')
        return 1
    now = now or datetime.now(timezone.utc)
    test = env.get('WATCHDOG_TEST') == 'true'
    failed = False
    for watch in watchdog.WATCHES:
        try:
            if test:  # prueba: solo lee; no avisa, no dispara ni toca issues
                verdict = watchdog.judge(watch, github.runs(watch.name), now)
                result = 'atrasado' if verdict.stale else 'al día'
            else:
                result = check(watch, github, send, now,
                               dispatch=env.get('WATCHDOG_DISPATCH') == 'true')
            print(f'{watch.name}: {result}')
        except Exception as exc:
            failed = True  # un workflow ilegible no tapa a los otros
            print(f'{watch.name}: no se pudo revisar ({_detail(exc)})')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
