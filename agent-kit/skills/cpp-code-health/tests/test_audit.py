import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
SCRIPT = REPO / 'agent-kit/skills/cpp-code-health/scripts/audit.py'
UNSAFE = '''
#include <iostream>
int main() {
    int* p = new int(42);
    delete p;
    std::cout << *p << "\\n";
    return 0;
}
'''


def run_audit(target: Path, *extra: str) -> dict:
    command = [
        sys.executable, str(SCRIPT), str(target),
        '--checks', 'compile,warnings,asan,ubsan',
        '--format', 'json',
        *extra,
    ]
    result = subprocess.run(
        command, cwd=REPO, capture_output=True, text=True, timeout=120,
    )
    if result.returncode != 0:
        raise AssertionError(
            f'audit failed ({result.returncode}):\n{result.stderr}\n{result.stdout}'
        )
    return json.loads(result.stdout)


def run_audit_raw(target: Path, *extra: str) -> subprocess.CompletedProcess:
    command = [
        sys.executable, str(SCRIPT), str(target),
        *extra,
    ]
    return subprocess.run(
        command, cwd=REPO, capture_output=True, text=True, timeout=120,
    )


class AuditTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('g++'), 'g++ is not available')
    def test_unsafe_source_is_reported(self):
        with tempfile.TemporaryDirectory(
            prefix='.audit-test-', dir=REPO / 'agent-kit/skills/cpp-code-health/tests'
        ) as temporary:
            source = Path(temporary) / 'unsafe.cpp'
            source.write_text(UNSAFE, encoding='utf-8')
            report = run_audit(source)

            self.assertEqual(report['verdict'], 'issues-found')
            self.assertNotIn('score', report)
            self.assertTrue(any(
                finding['kind'] == 'asan' and finding['severity'] == 'critical'
                for finding in report['findings']
            ))
            self.assertTrue(any(
                check['name'] == 'asan' and check['status'] == 'fail'
                for check in report['checks']
            ))

    @unittest.skipUnless(shutil.which('g++'), 'g++ is not available')
    def test_safe_source_does_not_invent_findings(self):
        report = run_audit(REPO / 'examples/pitfall-dangling-pointer.cpp')

        self.assertEqual(report['verdict'], 'healthy')
        self.assertEqual(report['findings'], [])
        self.assertNotIn('score', report)
        self.assertTrue(all(
            check['status'] in {'pass', 'skipped'}
            for check in report['checks']
        ))

    @unittest.skipUnless(
        shutil.which('g++') and shutil.which('cmake') and shutil.which('ctest'),
        'CMake toolchain is not available',
    )
    def test_project_mode_runs_ctest(self):
        with tempfile.TemporaryDirectory(
            prefix='.audit-project-', dir=REPO / 'agent-kit/skills/cpp-code-health/tests'
        ) as temporary:
            project = Path(temporary)
            (project / 'CMakeLists.txt').write_text(
                'cmake_minimum_required(VERSION 3.16)\n'
                'project(health_probe LANGUAGES CXX)\n'
                'enable_testing()\n'
                'add_executable(probe main.cpp)\n'
                'add_test(NAME probe_runs COMMAND probe)\n',
                encoding='utf-8',
            )
            (project / 'main.cpp').write_text('int main() { return 0; }\n',
                                              encoding='utf-8')
            result = run_audit_raw(
                project, '--checks', 'compile,warnings,tests',
                '--format', 'json',
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertIn('cmake.configure', [c['name'] for c in report['checks']])
            self.assertIn('cmake.build', [c['name'] for c in report['checks']])
            self.assertIn('tests', [c['name'] for c in report['checks']])
            self.assertTrue(all(
                check['status'] == 'pass'
                for check in report['checks']
                if check['name'] in {'cmake.configure', 'cmake.build', 'tests'}
            ))

    @unittest.skipUnless(shutil.which('g++'), 'g++ is not available')
    def test_sarif_shape(self):
        with tempfile.TemporaryDirectory(
            prefix='.audit-sarif-', dir=REPO / 'agent-kit/skills/cpp-code-health/tests'
        ) as temporary:
            source = Path(temporary) / 'unsafe.cpp'
            source.write_text(UNSAFE, encoding='utf-8')
            result = run_audit_raw(
                source, '--checks', 'compile,asan', '--format', 'sarif',
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            sarif = json.loads(result.stdout)
            self.assertEqual(sarif['version'], '2.1.0')
            self.assertEqual(len(sarif['runs']), 1)
            self.assertGreaterEqual(len(sarif['runs'][0]['tool']['driver']['rules']), 1)
            self.assertGreaterEqual(len(sarif['runs'][0]['results']), 1)
            self.assertEqual(sarif['runs'][0]['results'][0]['level'], 'error')


if __name__ == '__main__':
    unittest.main()
