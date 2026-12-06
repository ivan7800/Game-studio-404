import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import game_anything_bridge as ga

def report(**changes):
    data = {'scope': 'full', 'buildDigest': 'a' * 64, 'suites': {
        'launch': {'status': 'PASS'}, 'art': {'status': 'NOT_RUN'},
        'mastery': {'status': 'NOT_APPLICABLE'}}}
    data.update(changes)
    return json.dumps(data).encode()

class GameAnythingBridgeTests(unittest.TestCase):
    def test_summary_never_approves_release(self):
        r = ga.summarize(report())
        self.assertEqual(r['status'], 'REVIEW_REQUIRED')
        self.assertEqual(r['counts']['PASS'], 1)
        self.assertEqual(r['counts']['NOT_RUN'], 1)
        self.assertEqual(len(r['report_sha256']), 64)

    def test_failure(self):
        self.assertEqual(ga.summarize(report(suites={'input': {'status': 'FAIL'}}))['status'], 'FAIL_REPORTED')

    def test_invalid_reports(self):
        for raw in (report(scope='subset'), report(buildDigest='stale'),
                    report(suites={}), report(suites={'art': {'status': 'UNKNOWN'}}),
                    report(suites={'art': {'status': []}}),
                    b'{"scope":"full","scope":"full"}', b'{"n":NaN}', b'\xff'):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    ga.summarize(raw)

    def test_bounded_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'report.json'
            p.write_bytes(report())
            with patch.object(ga, 'LIMIT', 10):
                with self.assertRaises(ValueError):
                    ga.inspect(p)

    def test_no_execution_without_trust(self):
        with patch.object(ga.swarm_bridge, 'context') as context:
            with self.assertRaises(ValueError):
                ga.run('demo', 'engine', 'out')
            context.assert_not_called()

    def test_wrong_platform(self):
        with patch.object(ga.sys, 'platform', 'win32'):
            with self.assertRaises(ValueError):
                ga.run('demo', 'engine', 'out', trusted=True)

if __name__ == '__main__':
    unittest.main()
