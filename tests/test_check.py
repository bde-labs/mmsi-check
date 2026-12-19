import contextlib
import io
import os
import subprocess
import unittest
from unittest import mock


class CheckSnapshotTests(unittest.TestCase):
    def test_new_entries_inside_git_are_detected(self):
        with open('check', encoding='utf-8') as check:
            script = check.read().split("<<'PY'\n", 1)[1].rsplit('\nPY', 1)[0]

        for new_entry in ('new-file', '__pycache__'):
            with self.subTest(new_entry=new_entry):
                running_tests = False

                def walk(path, followlinks):
                    self.assertEqual((path, followlinks), ('.', False))
                    dirs = ['.git']
                    yield '.', dirs, []
                    if '.git' in dirs:
                        yield './.git', [], [new_entry] if running_tests else []

                def run(args, **kwargs):
                    nonlocal running_tests
                    if 'unittest' in args:
                        running_tests = True
                        return subprocess.CompletedProcess(args, 0)
                    if args[-1] == 'samples/clean.txt':
                        return subprocess.CompletedProcess(args, 0, b'mmsi all-coast 009990000\n', b'')
                    return subprocess.CompletedProcess(args, 1, b'error bad-char\n', b'')

                with mock.patch.object(os, 'walk', side_effect=walk), \
                     mock.patch.object(subprocess, 'run', side_effect=run), \
                     contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as exit_:
                        exec(compile(script, 'check', 'exec'), {})
                self.assertIn('./.git/' + new_entry, str(exit_.exception))
