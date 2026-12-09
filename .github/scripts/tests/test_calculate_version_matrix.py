# Copyright 2026 The MathWorks, Inc.
"""Unit tests for calculate_version_matrix.py."""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import calculate_version_matrix as cvm  # noqa: E402


class VersionMatrixTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        self.output = os.path.join(tmp.name, 'github_output')

    def make(self, folder, dirs=(), files=()):
        path = os.path.join(self.tmp, folder)
        for name in dirs:
            os.makedirs(os.path.join(path, name))
        os.makedirs(path, exist_ok=True)
        for name in files:
            open(os.path.join(path, name), 'w').close()
        return path

    def run_script(self, target_dir, input_str=''):
        env = {'TARGET_DIR': target_dir, 'INPUT_STR': input_str, 'GITHUB_OUTPUT': self.output}
        with mock.patch.dict(os.environ, env):
            cvm.main()
        with open(self.output) as f:
            return json.loads(f.read().removeprefix('matrix='))

    def test_release_configs_give_the_newest_five(self):
        configs = self.make('release-config', files=[f'{v}.pkrvars.hcl' for v in
                                                     ('R2024b', 'R2025a', 'R2025b', 'R2026a', 'R2026b', 'R2027a')]
                            + ['common.pkrvars.hcl', 'README.md'])
        self.assertEqual(self.run_script(configs), ['R2027a', 'R2026b', 'R2026a', 'R2025b', 'R2025a'])

    def test_release_folders_skip_anything_that_isnt_a_version(self):
        releases = self.make('releases', dirs=('R2019a_and_older', 'R2025b', 'R2026a', 'R2026c', 'notes'),
                             files=('README.md', '.DS_Store', 'R2026b'))
        self.assertEqual(self.run_script(releases), ['R2026a', 'R2025b'])

    def test_explicit_versions_are_deduplicated(self):
        configs = self.make('release-config', files=('R2026a.pkrvars.hcl', 'R2026b.pkrvars.hcl'))
        self.assertEqual(self.run_script(configs, 'R2026b, R2026a,R2026b'), ['R2026b', 'R2026a'])

    def test_explicit_version_that_isnt_one_fails(self):
        releases = self.make('releases', dirs=('R2019a_and_older',))
        with self.assertRaises(SystemExit):
            self.run_script(releases, 'R2019a_and_older')

    def test_explicit_version_without_a_release_config_fails(self):
        configs = self.make('release-config', files=('R2026b.pkrvars.hcl',))
        with self.assertRaises(SystemExit):
            self.run_script(configs, 'R2027a')


if __name__ == '__main__':
    unittest.main()
