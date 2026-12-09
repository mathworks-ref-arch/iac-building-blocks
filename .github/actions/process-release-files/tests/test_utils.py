# Copyright 2026 The MathWorks, Inc.
"""Unit tests for the top-level release table in utils.py (no GitHub calls)."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import utils  # noqa: E402

SISTER = 'https://github.com/example-org/sister'


class RemovalDateTest(unittest.TestCase):
    def test_five_supported_releases(self):
        # With five releases supported, 2026a goes when 2028b ships and 2026b when 2029a does.
        self.assertEqual(utils.removal_date('R2026a', 5), ('September', '2028'))
        self.assertEqual(utils.removal_date('R2026b', 5), ('March', '2029'))

    def test_even_supported_releases(self):
        self.assertEqual(utils.removal_date('R2026a', 4), ('March', '2028'))
        self.assertEqual(utils.removal_date('R2026b', 4), ('September', '2028'))


class ReleaseTableTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.releases_dir = tmp.name
        for name in ('R2019a_and_older', 'R2025b', 'R2026a', '.hidden'):
            os.mkdir(os.path.join(tmp.name, name))

    def table(self, target, sister_releases, supported=5):
        listing = ([{'label': label.replace('_', '\\_'), 'dual_url': f'{SISTER}/tree/main/releases/{label}'}
                    for label in sister_releases], f'{SISTER}/tree/main/releases')
        with mock.patch.object(utils, 'list_dual_releases', return_value=listing):
            return utils.create_release_object(self.releases_dir, target, SISTER, supported)

    def test_new_release_is_listed_newest_first_with_a_link_to_the_sister_folder(self):
        rows = self.table(['R2026b'], ['R2019a_and_older', 'R2025b', 'R2026a'])
        self.assertEqual([r['label'] for r in rows], ['R2026b', 'R2026a', 'R2025b', 'R2019a\\_and\\_older'])
        self.assertEqual(rows[0]['dir'], 'R2026b')
        # The sister repository hasn't published R2026b yet: link the folder it will have.
        self.assertEqual(rows[0]['dual_url'], f'{SISTER}/tree/main/releases/R2026b')
        self.assertEqual((rows[0]['removal_month'], rows[0]['removal_year']), ('March', '2029'))

    def test_table_keeps_the_supported_releases(self):
        rows = self.table(['R2026b'], ['R2025b', 'R2026a'], supported=2)
        self.assertEqual([r['label'] for r in rows], ['R2026b', 'R2026a'])

    def test_release_only_one_repository_has(self):
        rows = {r['label']: r for r in self.table(['R2026a'], ['R2024b', 'R2026a'])}
        self.assertEqual((rows['R2025b']['dir'], rows['R2025b']['dual_url']), ('R2025b', None))
        self.assertEqual((rows['R2024b']['dir'], rows['R2024b']['dual_url']),
                         (None, f'{SISTER}/tree/main/releases/R2024b'))

    def test_all_releases_when_none_supported_is_set(self):
        rows = self.table(['R2026b'], [], supported=0)
        self.assertEqual(len(rows), 4)
        self.assertIsNone(rows[0]['removal_month'])


if __name__ == '__main__':
    unittest.main()
