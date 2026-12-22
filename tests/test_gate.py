"""Offline checks for deployment denial and the passing path."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'deploy' / 'ec2'))
import verify_gate as gate


class GateTests(unittest.TestCase):
    def setUp(self):
        self.run_data = dict(id=4, head_sha='a' * 40, head_branch='main', event='push',
                             head_repository={'full_name': gate.REPO},
                             path='.github/workflows/integration-e2e.yml',
                             status='completed', conclusion='success')

    def test_success(self):
        self.assertEqual(gate.require_run([self.run_data], 'a' * 40), 4)

    def test_reject_unverified_releases(self):
        for override in [dict(conclusion='failure'), dict(status='in_progress'),
                         dict(conclusion='cancelled'), dict(head_sha='old'),
                         dict(event='pull_request'), dict(head_branch='feature/test'),
                         dict(head_repository={'full_name': 'other/repo'}),
                         dict(path='other.yml')]:
            with self.subTest(override=override), self.assertRaises(ValueError):
                gate.require_run([self.run_data, dict(self.run_data, id=5, **override)], 'a' * 40)
        with self.assertRaises(ValueError):
            gate.require_run([], 'a' * 40)

    def test_skipped_jobs_and_network_failure(self):
        ref = {'sha': 'a' * 40}
        with patch.object(gate, 'github', side_effect=[ref, {'workflow_runs': [self.run_data]},
                          {'jobs': [{'name': 'integration', 'conclusion': 'skipped'}]}]):
            with self.assertRaises(ValueError):
                gate.verify('a' * 40)
        with patch.object(gate, 'github', side_effect=OSError('offline')):
            with self.assertRaises(OSError):
                gate.verify('a' * 40)

    def test_stale_main_response_and_missing_revision(self):
        with patch.object(gate, 'github', return_value={'sha': 'b' * 40}) as fetch:
            with self.assertRaisesRegex(ValueError, 'Archive revision differs'):
                gate.verify('a' * 40)
            fetch.assert_called_once_with('commits/main')
            with self.assertRaisesRegex(ValueError, 'full commit ID'):
                gate.verify('')

    def test_changed_or_extra_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in gate.DIRECTORIES:
                (root / folder).mkdir()
            tree = {'truncated': False, 'tree': []}
            for name in gate.FILES:
                (root / name).write_bytes(b'ok')
                tree['tree'].append({'path': name, 'type': 'blob',
                                     'sha': hashlib.sha1(b'blob 2\0ok').hexdigest()})
            gate.verify_files(root, tree)
            (root / gate.FILES[0]).write_bytes(b'changed')
            with self.assertRaises(ValueError):
                gate.verify_files(root, tree)
            (root / gate.FILES[0]).write_bytes(b'ok')
            (root / 'frontend' / 'extra').touch()
            with self.assertRaises(ValueError):
                gate.verify_files(root, tree)


if __name__ == '__main__':
    unittest.main()
