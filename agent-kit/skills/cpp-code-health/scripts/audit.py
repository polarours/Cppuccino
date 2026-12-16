#!/usr/bin/env python3
"""Read-only health audit for a local C/C++ source tree.

The audit is deliberately evidence-first: it compiles, collects warnings,
runs sanitizers when possible, and reports what was actually observed. It
does not assign a made-up "health score" and it never edits source files.

Example:
    python3 agent-kit/skills/cpp-code-health/scripts/audit.py \\
        examples/pitfall-dangling-pointer.cpp --format markdown
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SOURCE_SUFFIXES = {'.c', '.cc', '.cpp', '.cxx', '.h', '.hh', '.hpp', '.hxx'}
HEADER_SUFFIXES = {'.h', '.hh', '.hpp', '.hxx'}
EXCLUDED_PARTS = {
    '.git', '.site', 'build', 'site', 'node_modules', 'third_party',
    'vendor', 'external_baselines', 'runs',
}
DEFAULT_CHECKS = ['compile', 'warnings', 'asan', 'ubsan', 'tests']
WARNING_FLAGS = [
    '-Wall', '-Wextra', '-Wpedantic', '-Wshadow', '-Wconversion',
]
ERROR_RE = re.compile(
    r'^(?P<file>.+?):(?P<line>\d+):(?P<col>\d+): '
    r'(?P<kind>warning|error): (?P<message>.+)$'
)
SANITIZER_RE = re.compile(
    r'(?m)^(?:==\d+==)?(?:ERROR|WARNING|SUMMARY): '
    r'(?:AddressSanitizer|ThreadSanitizer|UndefinedBehaviorSanitizer|'
    r'LeakSanitizer)|^\s*runtime error:'
)


def find_repo_root() -> Path:
    try:
        raw = subprocess.check_output(
            ['git', 'rev-parse', '--show-toplevel'],
            cwd=Path(__file__).resolve().parent,
            text=True,
        ).strip()
        if raw:
            return Path(raw).resolve()
    except (OSError, subprocess.CalledProcessError):
        pass
    return Path(__file__).resolve().parents[4]


def relative(path: Path, repo: Path) -> str:
    try:
        return str(path.resolve().relative_to(repo))
    except ValueError:
        return str(path.resolve())


def discover_sources(target: Path, changed_paths: set[Path] | None = None) -> list[Path]:
    if target.is_file():
        candidates = [target]
    elif target.is_dir():
        candidates = sorted(target.rglob('*'))
    else:
        raise SystemExit(f'target does not exist: {target}')

    sources = []
    for path in candidates:
        if not path.is_file() or path.suffix.lower() not in SOURCE_SUFFIXES:
            continue
        if any(part in EXCLUDED_PARTS for part in path.parts):
            continue
        if changed_paths is not None and path.resolve() not in changed_paths:
            continue
        sources.append(path)
    return sources


def git_changed_paths(repo: Path, revision: str) -> list[Path]:
    """Return changed source paths from the working tree against revision."""
    try:
        tracked = subprocess.check_output(
            ['git', 'diff', '--name-only', '-z', '--diff-filter=ACMR',
             revision],
            cwd=repo, text=True,
        )
        untracked = subprocess.check_output(
            ['git', 'ls-files', '--others', '--exclude-standard', '-z'],
            cwd=repo, text=True,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f'cannot read git changes against {revision}: {exc}')
    names = [item for item in tracked.split('\0') if item]
    names += [item for item in untracked.split('\0') if item]
    paths = []
    for name in names:
        candidate = (repo / name).resolve()
        if candidate.suffix.lower() in SOURCE_SUFFIXES:
            paths.append(candidate)
    return paths


def compiler_for(path: Path) -> str:
    if path.suffix.lower() == '.c':
        return shutil.which('gcc') or 'gcc'
    return shutil.which('g++') or 'g++'


def standard_for(path: Path, requested: str | None) -> str:
    if requested:
        return requested
    return 'c11' if path.suffix.lower() == '.c' else 'c++20'


def command_for(path: Path, repo: Path, std: str) -> list[str]:
    compiler = compiler_for(path)
    command = [
        compiler,
        f'-std={std}',
        '-I' + str(repo),
        '-I' + str(path.parent),
        *WARNING_FLAGS,
    ]
    return command


def run_process(command: list[str], timeout: int, cwd: Path) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            command,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
            env={**os.environ, 'LC_ALL': 'C'},
        )
    except subprocess.TimeoutExpired as exc:
        return subprocess.CompletedProcess(
            command, 124,
            stdout=(exc.stdout or ''),
            stderr=(exc.stderr or '') + '\n[audit] timed out\n',
        )


def sanitize_text(text: str, repo: Path) -> str:
    """Keep reports portable: no home-directory or temporary build paths."""
    text = str(text).replace(str(repo), '<repo>')
    text = re.sub(r'/home/[^\s]+', '<path>', text)
    return text


def sanitize_value(value, repo: Path):
    if isinstance(value, dict):
        return {key: sanitize_value(item, repo) for key, item in value.items()}
    if isinstance(value, list):
        return [sanitize_value(item, repo) for item in value]
    if isinstance(value, str):
        return sanitize_text(value, repo)
    return value


def sanitizer_line(output: str) -> int | None:
    for line in output.splitlines():
        match = re.search(r'(?P<path>[^ \n]+\.(?:cpp|cc|cxx|hpp|hh|h)):(?P<line>\d+)', line)
        if match:
            return int(match.group('line'))
    return None


def stable_fingerprint(kind: str, file: str, message: str) -> str:
    """A line-independent identity for baseline matching.

    Line numbers are intentionally excluded: inserting a comment should not
    make a known finding look new. Addresses and process ids are normalized
    because ASan and TSan include them in their messages.
    """
    normalized = re.sub(r'0x[0-9a-fA-F]+', '0xADDR', message)
    normalized = re.sub(r'==\d+==', '==PID==', normalized)
    normalized = re.sub(r'\b(pid|thread|tid)\s+\d+\b', r'\1 #', normalized)
    normalized = re.sub(r'\b\d+\s+bytes?\b', '# bytes', normalized)
    digest = hashlib.sha256(
        f'{kind}|{file}|{normalized}'.encode('utf-8')
    ).hexdigest()
    return digest[:32]


def finding(
    kind: str,
    severity: str,
    path: Path,
    repo: Path,
    message: str,
    line: int | None = None,
    evidence: str = '',
) -> dict:
    related = []
    lowered = message.lower()
    if 'heap-use-after-free' in lowered:
        related.append('pitfalls/en/dangling-pointer.md')
    if 'stack-use-after-return' in lowered:
        related.append('pitfalls/en/returning-reference-to-local-object.md')
    if 'stack-use-after-scope' in lowered:
        related.append('pitfalls/en/dangling-string-view.md')
    if 'data race' in lowered or 'threadsanitizer' in lowered:
        related.append('pitfalls/en/data-race.md')
    if 'runtime error' in lowered or 'undefinedbehaviorsanitizer' in lowered:
        related.append('docs/en/undefined-behavior.md')

    file_name = relative(path, repo)
    result = {
        'kind': kind,
        'severity': severity,
        'file': file_name,
        'line': line,
        'message': message.strip(),
        'evidence': evidence.strip()[-4000:],
        'fingerprint': stable_fingerprint(kind, file_name, message),
    }
    result['related'] = [item for item in related if (repo / item).exists()]
    return result


def parse_diagnostics(
    output: str,
    path: Path,
    repo: Path,
    kind: str,
    severity: str,
) -> list[dict]:
    results = []
    for line in output.splitlines():
        match = ERROR_RE.match(line)
        if not match:
            continue
        raw_file = match.group('file')
        source = Path(raw_file)
        if not source.is_absolute():
            candidates = [repo / raw_file]
            if path.is_dir():
                candidates.append(path / raw_file)
            else:
                candidates.append(path.parent / raw_file)
            source = next(
                (candidate for candidate in candidates if candidate.exists()),
                path,
            )
        if source == path and path.is_dir():
            # A truncated first line can leave a fragment that does not
            # resolve to a real source path; don't invent a directory finding.
            continue
        results.append(finding(
            kind=kind,
            severity=severity,
            path=source,
            repo=repo,
            message=match.group('message'),
            line=int(match.group('line')),
            evidence=line,
        ))
    return results


def has_main(path: Path) -> bool:
    try:
        text = path.read_text(encoding='utf-8', errors='replace')
    except OSError:
        return False
    return bool(re.search(r'\bmain\s*\(', text))


def add_check(checks: list[dict], name: str, status: str, command: str,
              output: str, reason: str = '') -> None:
    checks.append({
        'name': name,
        'status': status,
        'command': command,
        'reason': reason,
        'output': output.strip()[-4000:],
    })


def audit_file(path: Path, repo: Path, checks_requested: list[str],
               std: str, timeout: int, temp_root: Path) -> tuple[list[dict], list[dict], list[str]]:
    findings: list[dict] = []
    checks: list[dict] = []
    limits: list[str] = []
    is_header = path.suffix.lower() in HEADER_SUFFIXES
    main = has_main(path)

    # Compile and warning collection are one compiler invocation. They are
    # reported as separate checks because warnings and hard errors have
    # different consequences.
    if 'compile' in checks_requested or 'warnings' in checks_requested:
        command = command_for(path, repo, std)
        if is_header:
            command += ['-fsyntax-only', str(path)]
            compile_target = 'syntax-only'
        else:
            object_file = temp_root / (path.stem + '.o')
            command += ['-c', str(path), '-o', str(object_file)]
            compile_target = 'object'
        result = run_process(command, timeout, path.parent)
        output = (result.stdout or '') + (result.stderr or '')
        diagnostics = parse_diagnostics(output, path, repo, 'compiler', 'error')
        warnings = parse_diagnostics(output, path, repo, 'compiler', 'warning')
        findings.extend(diagnostics)
        findings.extend(warnings)
        if 'compile' in checks_requested:
            add_check(
                checks, 'compile',
                'pass' if result.returncode == 0 else 'fail',
                shlex.join(command),
                output,
                f'{compile_target} compile returned {result.returncode}',
            )
        if 'warnings' in checks_requested:
            add_check(
                checks, 'warnings',
                'pass' if result.returncode == 0 and not warnings else 'fail',
                shlex.join(command),
                output,
                f'{len(warnings)} warning(s)',
            )

    if 'run' in checks_requested and not is_header and main:
        executable = temp_root / (path.stem + '-run')
        command = command_for(path, repo, std) + [str(path), '-o', str(executable)]
        compile_result = run_process(command, timeout, path.parent)
        output = (compile_result.stdout or '') + (compile_result.stderr or '')
        if compile_result.returncode != 0:
            add_check(checks, 'run', 'fail', shlex.join(command), output,
                      'normal compile failed')
            findings.extend(parse_diagnostics(output, path, repo, 'run', 'error'))
        else:
            run_result = run_process([str(executable)], timeout, path.parent)
            combined = (run_result.stdout or '') + (run_result.stderr or '')
            add_check(
                checks, 'run',
                'pass' if run_result.returncode == 0 else 'fail',
                shlex.join([str(executable)]),
                combined,
                f'process returned {run_result.returncode}',
            )
            if run_result.returncode != 0:
                findings.append(finding(
                    'process', 'error', path, repo,
                    f'process returned {run_result.returncode}',
                    evidence=combined,
                ))
    elif 'run' in checks_requested:
        add_check(checks, 'run', 'skipped', '', '',
                  'no main() or header-only source')

    for sanitizer in ('asan', 'ubsan', 'tsan'):
        if sanitizer not in checks_requested:
            continue
        if is_header or not main:
            add_check(
                checks, sanitizer, 'skipped', '', '',
                'no main()/runtime surface; sanitizer needs an executable',
            )
            limits.append(f'{sanitizer}: skipped because target has no main()')
            continue

        executable = temp_root / (path.stem + '-' + sanitizer)
        flags = {
            'asan': ['-fsanitize=address,undefined', '-fno-omit-frame-pointer'],
            'ubsan': ['-fsanitize=undefined', '-fno-omit-frame-pointer'],
            'tsan': ['-fsanitize=thread', '-fno-omit-frame-pointer', '-pthread'],
        }[sanitizer]
        command = command_for(path, repo, std) + flags + [
            '-g', '-O1', str(path), '-o', str(executable),
        ]
        compile_result = run_process(command, timeout, path.parent)
        compiled_output = ((compile_result.stdout or '') +
                            (compile_result.stderr or '')
                            )
        if compile_result.returncode != 0:
            add_check(checks, sanitizer, 'fail', shlex.join(command),
                      compiled_output, 'sanitizer compile failed')
            findings.extend(parse_diagnostics(
                compiled_output, path, repo, sanitizer, 'error'))
            continue

        run_result = run_process([str(executable)], timeout, path.parent)
        combined = (run_result.stdout or '') + (run_result.stderr or '')
        sanitizer_hit = bool(SANITIZER_RE.search(combined))
        status = 'fail' if run_result.returncode != 0 or sanitizer_hit else 'pass'
        add_check(
            checks, sanitizer, status, shlex.join([str(executable)]),
            combined, f'process returned {run_result.returncode}',
        )
        if sanitizer_hit:
            message = next(
                (line.strip() for line in combined.splitlines()
                 if SANITIZER_RE.search(line)),
                f'{sanitizer} reported an issue',
            )
            findings.append(finding(
                sanitizer, 'critical', path, repo, message,
                line=sanitizer_line(combined), evidence=combined,
            ))
        elif run_result.returncode != 0:
            findings.append(finding(
                sanitizer, 'error', path, repo,
                f'process returned {run_result.returncode}', evidence=combined,
            ))

    return findings, checks, limits


def audit_project(target: Path, repo: Path, checks_requested: list[str],
                  timeout: int, temp_root: Path,
                  sources: list[Path] | None = None,
                  tidy_checks: str | None = None
                  ) -> tuple[list[dict], list[dict], list[str]]:
    """Run a CMake/CTest check only when the target is a CMake project."""
    findings: list[dict] = []
    checks: list[dict] = []
    limits: list[str] = []
    want_tests = 'tests' in checks_requested
    want_tidy = 'tidy' in checks_requested

    if not want_tests and not want_tidy:
        return findings, checks, limits
    if not target.is_dir() or not (target / 'CMakeLists.txt').is_file():
        if want_tests:
            add_check(checks, 'tests', 'skipped', '', '',
                      'not a CMake project; no project-level test command')
        if want_tidy:
            add_check(checks, 'tidy', 'skipped', '', '',
                      'not a CMake project; no compile_commands.json')
        return findings, checks, limits

    cmake = shutil.which('cmake')
    ctest = shutil.which('ctest')
    if not cmake:
        for name in ('tests', 'tidy'):
            if name in checks_requested:
                add_check(checks, name, 'tool-missing', '', '',
                          'cmake is not installed')
                limits.append(f'{name}: cmake is not installed')
        return findings, checks, limits
    if want_tests and not ctest:
        add_check(checks, 'tests', 'tool-missing', '', '',
                  'ctest is not installed')
        limits.append('tests: ctest is not installed')
        want_tests = False
        if not want_tidy:
            return findings, checks, limits

    build_dir = temp_root / 'cmake-build'
    configure = [
        cmake, '-S', str(target), '-B', str(build_dir),
        '-DBUILD_TESTING=ON',
        '-DCMAKE_EXPORT_COMPILE_COMMANDS=ON',
        '-DCMAKE_BUILD_TYPE=Debug',
    ]
    project_timeout = max(timeout, 120)
    result = run_process(configure, project_timeout, target)
    output = (result.stdout or '') + (result.stderr or '')
    add_check(
        checks, 'cmake.configure',
        'pass' if result.returncode == 0 else 'fail',
        shlex.join(configure), output,
        f'cmake configure returned {result.returncode}',
    )
    if result.returncode != 0:
        findings.append(finding(
            'cmake', 'error', target, repo,
            'CMake configure failed', evidence=output,
        ))
        return findings, checks, limits

    build = [cmake, '--build', str(build_dir), '--parallel', '2']
    result = run_process(build, project_timeout, target)
    output = (result.stdout or '') + (result.stderr or '')
    build_findings = parse_diagnostics(output, target, repo, 'build', 'warning')
    findings.extend(build_findings)
    add_check(
        checks, 'cmake.build',
        'pass' if result.returncode == 0 else 'fail',
        shlex.join(build), output,
        f'cmake build returned {result.returncode}',
    )
    if result.returncode != 0:
        findings.append(finding(
            'cmake', 'error', target, repo,
            'CMake build failed', evidence=output,
        ))
        return findings, checks, limits

    if 'tidy' in checks_requested:
        clang_tidy = shutil.which('clang-tidy')
        if not clang_tidy:
            add_check(checks, 'tidy', 'tool-missing', '', '',
                      'clang-tidy is not installed')
            limits.append('tidy: clang-tidy is not installed')
        else:
            tidy_sources = sources if sources is not None else discover_sources(target)
            tidy_output: list[str] = []
            tidy_findings: list[dict] = []
            tidy_failed = False
            for source in tidy_sources:
                command = [clang_tidy, '-p', str(build_dir)]
                if tidy_checks:
                    command.append('-checks=' + tidy_checks)
                command.append(str(source))
                result = run_process(command, max(timeout, 60), target)
                output = (result.stdout or '') + (result.stderr or '')
                tidy_output.append(f'$ {shlex.join(command)}\n{output}')
                if result.returncode != 0:
                    tidy_failed = True
                tidy_findings.extend(
                    parse_diagnostics(output, target, repo, 'clang-tidy', 'warning')
                )
            combined = '\n'.join(tidy_output)
            check_command = [clang_tidy, '-p', str(build_dir)]
            if tidy_checks:
                check_command.append('-checks=' + tidy_checks)
            check_command.append('<source>')
            add_check(
                checks, 'tidy',
                'fail' if tidy_findings else ('pass' if not tidy_failed else 'fail'),
                shlex.join(check_command),
                combined,
                f'{len(tidy_findings)} clang-tidy diagnostic(s)',
            )
            findings.extend(tidy_findings)

    if want_tests:
        assert ctest is not None
        test = [ctest, '--test-dir', str(build_dir), '--output-on-failure']
        result = run_process(test, project_timeout, target)
        output = (result.stdout or '') + (result.stderr or '')
        no_tests = (
            'No tests were found' in output or
            'No test configuration file found' in output
        )
        status = 'skipped' if no_tests else (
            'pass' if result.returncode == 0 else 'fail'
        )
        add_check(
            checks, 'tests', status, shlex.join(test), output,
            'no CTest tests discovered' if no_tests else
            f'ctest returned {result.returncode}',
        )
        if no_tests:
            limits.append('tests: CMake project configured but no CTest tests were found')
        elif result.returncode != 0:
            findings.append(finding(
                'tests', 'error', target, repo,
                'CTest failed', evidence=output,
            ))

    sanitizer_sets = []
    if want_tests and ('asan' in checks_requested or 'ubsan' in checks_requested):
        sanitizer_sets.append((
            [name for name in ('asan', 'ubsan') if name in checks_requested],
            ['-fsanitize=address,undefined', '-fno-omit-frame-pointer'],
            'sanitizers',
        ))
    if want_tests and 'tsan' in checks_requested:
        sanitizer_sets.append((
            ['tsan'], ['-fsanitize=thread', '-fno-omit-frame-pointer'],
            'tsan',
        ))

    for names, sanitizer_flags, label in sanitizer_sets:
        if not names:
            continue
        flags = ' '.join(sanitizer_flags + ['-g', '-O1'])
        sanitizer_build = temp_root / ('cmake-' + label)
        configure = [
            cmake, '-S', str(target), '-B', str(sanitizer_build),
            '-DBUILD_TESTING=ON',
            '-DCMAKE_EXPORT_COMPILE_COMMANDS=ON',
            '-DCMAKE_BUILD_TYPE=Debug',
            '-DCMAKE_C_FLAGS=' + flags,
            '-DCMAKE_CXX_FLAGS=' + flags,
            '-DCMAKE_EXE_LINKER_FLAGS=' + ' '.join(sanitizer_flags),
            '-DCMAKE_SHARED_LINKER_FLAGS=' + ' '.join(sanitizer_flags),
        ]
        result = run_process(configure, project_timeout, target)
        output = (result.stdout or '') + (result.stderr or '')
        if result.returncode != 0:
            for name in names:
                add_check(checks, name, 'fail', shlex.join(configure),
                          output, 'sanitizer CMake configure failed')
            findings.append(finding(
                'sanitizer', 'error', target, repo,
                f'{label} configure failed', evidence=output,
            ))
            continue

        build = [cmake, '--build', str(sanitizer_build), '--parallel', '2']
        result = run_process(build, project_timeout, target)
        output = (result.stdout or '') + (result.stderr or '')
        if result.returncode != 0:
            for name in names:
                add_check(checks, name, 'fail', shlex.join(build),
                          output, 'sanitizer build failed')
            findings.append(finding(
                'sanitizer', 'error', target, repo,
                f'{label} build failed', evidence=output,
            ))
            continue

        test = [ctest, '--test-dir', str(sanitizer_build),
                '--output-on-failure']
        result = run_process(test, project_timeout, target)
        output = (result.stdout or '') + (result.stderr or '')
        if 'No tests were found' in output or 'No test configuration file found' in output:
            for name in names:
                add_check(checks, name, 'skipped', shlex.join(test), output,
                          'no CTest tests discovered for sanitizer run')
            limits.append(f'{label}: CMake project configured but no CTest tests')
            continue

        hit = bool(SANITIZER_RE.search(output))
        status = 'fail' if result.returncode != 0 or hit else 'pass'
        for name in names:
            add_check(checks, name, status, shlex.join(test), output,
                      f'ctest returned {result.returncode}; sanitizer signal={hit}')
        if hit:
            message = next(
                (line.strip() for line in output.splitlines()
                 if SANITIZER_RE.search(line)),
                f'{label} reported an issue',
            )
            findings.append(finding(
                names[0], 'critical', target, repo, message,
                line=sanitizer_line(output), evidence=output,
            ))
        elif result.returncode != 0:
            findings.append(finding(
                'tests', 'error', target, repo,
                f'{label} CTest failed', evidence=output,
            ))

    return findings, checks, limits


def load_baseline(path: Path) -> set[str]:
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f'cannot read baseline {path}: {exc}')
    entries = data.get('findings', data if isinstance(data, list) else [])
    fingerprints = set()
    for entry in entries:
        if isinstance(entry, dict) and entry.get('fingerprint'):
            fingerprints.add(str(entry['fingerprint']))
    return fingerprints


def make_baseline_document(target: str, findings: list[dict],
                           toolchain: dict | None = None) -> dict:
    document = {
        'version': 1,
        'target': target,
        'findings': [
            {
                'fingerprint': item['fingerprint'],
                'kind': item['kind'],
                'severity': item['severity'],
                'file': item['file'],
                'message': item['message'],
            }
            for item in findings
        ],
    }
    if toolchain is not None:
        document['toolchain'] = toolchain
    return document


def verdict_for(findings: list[dict], checks: list[dict],
                 known_issues: int = 0) -> str:
    if any(item['severity'] in {'critical', 'error', 'warning'}
           for item in findings):
        return 'issues-found'
    if known_issues:
        return 'known-issues'
    if any(item['status'] == 'fail' for item in checks):
        return 'issues-found'
    if any(item['status'] in {'inconclusive', 'tool-missing'}
           for item in checks):
        return 'inconclusive'
    if any(item['status'] == 'skipped' for item in checks):
        return 'static-only'
    return 'healthy'


def sarif(report: dict) -> str:
    """Emit SARIF 2.1.0 so GitHub code scanning can annotate findings."""
    rules = []
    rule_index = {}
    for item in report['findings']:
        rule_id = 'cppuccino.' + item['kind']
        if rule_id in rule_index:
            continue
        rule_index[rule_id] = len(rules)
        rules.append({
            'id': rule_id,
            'name': item['kind'],
            'shortDescription': {'text': f'Cppuccino {item["kind"]} finding'},
            'helpUri': 'https://github.com/polarours/Cppuccino',
            'defaultConfiguration': {
                'level': (
                    'error' if item['severity'] in {'critical', 'error'}
                    else 'warning'
                ),
            },
        })

    level_for = {
        'critical': 'error',
        'error': 'error',
        'warning': 'warning',
        'info': 'note',
    }
    results = []
    for item in report['findings']:
        rule_id = 'cppuccino.' + item['kind']
        location = {'uri': item['file']}
        region = {'startLine': item.get('line') or 1, 'startColumn': 1}
        results.append({
            'ruleId': rule_id,
            'ruleIndex': rule_index[rule_id],
            'level': level_for.get(item['severity'], 'warning'),
            'message': {'text': item['message']},
            'locations': [{
                'physicalLocation': {
                    'artifactLocation': location,
                    'region': region,
                },
            }],
            'partialFingerprints': {
                'cppuccino/v1': (
                    f'{item["kind"]}|{item["file"]}|{item.get("line") or 0}|'
                    f'{item["message"]}'
                ),
            },
            'properties': {
                'related': item.get('related', []),
                'severity': item['severity'],
            },
        })

    document = {
        '$schema': 'https://json.schemastore.org/sarif-2.1.0.json',
        'version': '2.1.0',
        'runs': [{
            'tool': {
                'driver': {
                    'name': 'cppuccino-code-health',
                    'informationUri': 'https://github.com/polarours/Cppuccino',
                    'rules': rules,
                },
            },
            'invocations': [{
                'executionSuccessful': True,
                'properties': {'verdict': report['verdict']},
            }],
            'results': results,
            'properties': {
                'target': report['target'],
                'checks': report['checks'],
                'limits': report['limits'],
            },
        }],
    }
    return json.dumps(document, indent=2, ensure_ascii=False)


def markdown(report: dict) -> str:
    lines = [
        '# C/C++ Code Health Audit',
        '',
        f'- **Target:** `{report["target"]}`',
        f'- **Verdict:** `{report["verdict"]}`',
        f'- **Toolchain:** {report["toolchain"]}',
        '',
        '## Checks',
        '',
        '| Check | Status | Evidence / reason |',
        '|---|---|---|',
    ]
    for check in report['checks']:
        detail = check['reason'] or check['output'].splitlines()[-1:] or ''
        if isinstance(detail, list):
            detail = detail[0] if detail else ''
        lines.append(
            f'| {check["name"]} | {check["status"]} | {detail} |'
        )

    lines.extend(['', '## Findings', ''])
    if not report['findings']:
        lines.append('No finding was reported by the checks that actually ran.')
    for item in report['findings']:
        location = item['file']
        if item.get('line'):
            location += f':{item["line"]}'
        lines.append(f'### {item["severity"]} · {item["kind"]} · `{location}`')
        lines.append('')
        lines.append(item['message'])
        if item['evidence']:
            lines.extend(['', '```text', item['evidence'], '```'])
        if item['related']:
            lines.append('')
            lines.append('Related material: ' + ', '.join(
                f'`{path}`' for path in item['related']))
        lines.append('')

    if report['limits']:
        lines.extend(['## Limits', ''])
        lines.extend(f'- {limit}' for limit in report['limits'])

    return '\n'.join(lines).rstrip() + '\n'


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', help='file or directory below the repository root')
    parser.add_argument('--checks', default=','.join(DEFAULT_CHECKS),
                        help='comma-separated: compile,warnings,run,asan,ubsan,tsan,tests,tidy')
    parser.add_argument('--std', help='compiler standard; default c++20 or c11')
    parser.add_argument('--timeout', type=int, default=30,
                        help='seconds per compiler/process invocation')
    parser.add_argument('--format', choices=['markdown', 'json', 'sarif'],
                        default='markdown')
    parser.add_argument('--baseline',
                        help='JSON baseline to compare against')
    parser.add_argument('--write-baseline',
                        help='write the current findings as a baseline')
    parser.add_argument('--new-only', action='store_true',
                        help='show only findings not present in the baseline')
    parser.add_argument('--fail-on-new', action='store_true',
                        help='exit 1 when the baseline has new findings')
    parser.add_argument('--changed-since',
                        help='audit only source files changed against this git revision')
    parser.add_argument('--tidy-checks',
                        help='clang-tidy check globs, for example bugprone-*,modernize-*')
    parser.add_argument('--max-files', type=int, default=100)
    args = parser.parse_args()

    if args.new_only and not args.baseline:
        parser.error('--new-only requires --baseline')
    if args.fail_on_new and not args.baseline:
        parser.error('--fail-on-new requires --baseline')

    repo = find_repo_root()
    target = Path(args.target).expanduser()
    if not target.is_absolute():
        target = (Path.cwd() / target).resolve()
    if repo not in target.parents and target != repo:
        raise SystemExit(f'target must be inside the repository: {repo}')

    requested = [item.strip() for item in args.checks.split(',') if item.strip()]
    unknown = set(requested) - {
        'compile', 'warnings', 'run', 'asan', 'ubsan', 'tsan', 'tests', 'tidy',
    }
    if unknown:
        raise SystemExit(f'unknown checks: {sorted(unknown)}')

    changed_paths = None
    if args.changed_since:
        changed_paths = set(git_changed_paths(repo, args.changed_since))
    sources = discover_sources(target, changed_paths)
    if not sources and changed_paths is not None:
        report = {
            'target': relative(target, repo),
            'repo': '<repo>',
            'toolchain': 'unknown',
            'checks_requested': requested,
            'verdict': 'no-changed-sources',
            'checks': [{
                'name': 'changed',
                'status': 'skipped',
                'command': '',
                'reason': 'no changed C/C++ source files in scope',
                'output': '',
            }],
            'findings': [],
            'limits': [],
            'changed_since': args.changed_since,
            'changed_files': [],
        }
        if args.format == 'json':
            print(json.dumps(report, indent=2, ensure_ascii=False))
        elif args.format == 'sarif':
            print(sarif(report))
        else:
            print(markdown(report), end='')
        return 0
    if not sources:
        raise SystemExit('no C/C++ source files found')
    if len(sources) > args.max_files:
        raise SystemExit(
            f'too many sources ({len(sources)}); limit is {args.max_files}')

    is_cmake_project = (
        target.is_dir() and (target / 'CMakeLists.txt').is_file()
    )

    toolchain = 'unknown'
    try:
        toolchain = subprocess.check_output(
            ['g++', '--version'], text=True,
        ).splitlines()[0]
    except (OSError, subprocess.CalledProcessError):
        pass

    all_findings: list[dict] = []
    all_checks: list[dict] = []
    all_limits: list[str] = []
    with tempfile.TemporaryDirectory(prefix='cppuccino-health-') as temporary:
        temp_root = Path(temporary)
        if is_cmake_project and ('tests' in requested or 'tidy' in requested):
            # A CMake project's own target graph is the authority for include
            # paths and link order. Auditing the same files as isolated
            # translation units would create false link/include findings.
            findings, checks, limits = audit_project(
                target, repo, requested, args.timeout, temp_root,
                sources=sources,
                tidy_checks=args.tidy_checks,
            )
            all_findings.extend(findings)
            all_checks.extend(checks)
            all_limits.extend(limits)
        else:
            for path in sources:
                findings, checks, limits = audit_file(
                    path, repo, requested, standard_for(path, args.std),
                    args.timeout, temp_root,
                )
                all_findings.extend(findings)
                all_checks.extend(checks)
                all_limits.extend(limits)
            if target.is_dir():
                findings, checks, limits = audit_project(
                    target, repo, requested, args.timeout, temp_root,
                    sources=sources,
                    tidy_checks=args.tidy_checks,
                )
                all_findings.extend(findings)
                all_checks.extend(checks)
                all_limits.extend(limits)

    report = {
        'target': relative(target, repo),
        'repo': '<repo>',
        'toolchain': toolchain,
        'checks_requested': requested,
        'verdict': verdict_for(all_findings, all_checks),
        'checks': all_checks,
        'findings': all_findings,
        'limits': all_limits,
    }
    if changed_paths is not None:
        report['changed_since'] = args.changed_since
        report['changed_files'] = [
            relative(path, repo)
            for path in sorted(changed_paths)
            if path == target or target in path.parents
        ]

    baseline_fingerprints = None
    baseline_path = None
    if args.baseline:
        baseline_path = Path(args.baseline).expanduser()
        baseline_fingerprints = load_baseline(baseline_path)
        known = 0
        new = 0
        for item in report['findings']:
            item['new'] = item['fingerprint'] not in baseline_fingerprints
            if item['new']:
                new += 1
            else:
                known += 1
        fixed = len(baseline_fingerprints) - known
        report_findings = (
            [item for item in report['findings'] if item['new']]
            if args.new_only else report['findings']
        )
        report['findings'] = report_findings
        report['baseline'] = {
            'path': relative(baseline_path, repo)
            if baseline_path.resolve().is_relative_to(repo)
            else '<baseline>',
            'matched': known,
            'new': new,
            'fixed': max(0, fixed),
            'total': known + new,
        }
        report['verdict'] = verdict_for(
            [item for item in report['findings'] if item.get('new')]
            if args.new_only else
            [item for item in report['findings'] if item.get('new')],
            report['checks'],
            known_issues=known if new == 0 else 0,
        )

    if args.write_baseline:
        baseline_file = Path(args.write_baseline).expanduser()
        baseline_file.parent.mkdir(parents=True, exist_ok=True)
        document = make_baseline_document(
            report['target'], sanitize_value(all_findings, repo),
            sanitize_value(report['toolchain'], repo),
        )
        baseline_file.write_text(
            json.dumps(document, indent=2, ensure_ascii=False) + '\n',
            encoding='utf-8',
        )

    report = sanitize_value(report, repo)
    if args.format == 'json':
        print(json.dumps(report, indent=2, ensure_ascii=False))
    elif args.format == 'sarif':
        print(sarif(report))
    else:
        print(markdown(report), end='')
    if args.fail_on_new and report.get('baseline', {}).get('new', 0) > 0:
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
