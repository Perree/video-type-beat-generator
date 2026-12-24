"""CLI de Dark Saint Beats: el corte no es una falla y la corrida usa su canal."""
import sys
import unittest
from unittest import mock

from core import darktrap as dt
from core.darktrap_run import DARKTRAP
from scripts import darktrap_run as cli


class DarkTrapCliTest(unittest.TestCase):
    def main(self, *argv, **fake):
        with mock.patch.object(sys, 'argv', ['darktrap_run.py', *argv]), \
                mock.patch.object(cli, 'dropbox_client', return_value=object()), \
                mock.patch.object(cli, 'run', **fake) as run, \
                mock.patch('builtins.print') as printed:
            cli.main()
        return run, printed

    def test_finished_ends_without_error_and_stops_the_days(self):
        run, printed = self.main('--live', '--ahead', '4', side_effect=dt.Finished('corte'))
        self.assertEqual(run.call_count, 1)
        self.assertEqual(str(printed.call_args.args[0]), 'corte')

    def test_default_is_dry_run_on_the_darktrap_channel(self):
        run, _ = self.main(return_value={'status': 'dry-run'})
        self.assertEqual(run.call_args.kwargs['mode'], 'dry-run')
        self.assertIs(run.call_args.kwargs['channel'], DARKTRAP)

    def test_other_errors_still_fail(self):
        with self.assertRaises(RuntimeError):
            self.main(side_effect=RuntimeError('boom'))


if __name__ == '__main__':
    unittest.main()
