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
DEFAULT_CHECKS = ['compile', 'warnings', 'asan', 'ubsan']
WARNING_FLAGS = [
    '-Wall', '-Wextra', '-Wpedantic', '-Wshadow', '-Wconversion',
]
ERROR_RE = re.compile(
    r'^(?P<file>.+?):(?P<line>\d+):(?P<col>\d+): '
    r'(?P<kind>warning|error): (?P<message>.+)$'
)
SANITIZER_RE = re.compile(
    r'(AddressSanitizer|UndefinedBehaviorSanitizer|ThreadSanitizer|'
    r'runtime error|SUMMARY:.*Sanitizer)'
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


def discover_sources(target: Path) -> list[Path]:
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
        sources.append(path)
    return sources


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

    result = {
        'kind': kind,
        'severity': severity,
        'file': relative(path, repo),
        'line': line,
        'message': message.strip(),
        'evidence': evidence.strip()[-4000:],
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
        results.append(finding(
            kind=kind,
            severity=severity,
            path=path,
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
            'tsan': ['-fsanitize=thread', '-fno-omit-frame-pointer'],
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


def verdict_for(findings: list[dict], checks: list[dict]) -> str:
    if any(item['severity'] in {'critical', 'error', 'warning'}
           for item in findings):
        return 'issues-found'
    if any(item['status'] == 'fail' for item in checks):
        return 'issues-found'
    if any(item['status'] in {'inconclusive', 'tool-missing'}
           for item in checks):
        return 'inconclusive'
    if any(item['status'] == 'skipped' for item in checks):
        return 'static-only'
    return 'healthy'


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
                        help='comma-separated: compile,warnings,run,asan,ubsan,tsan')
    parser.add_argument('--std', help='compiler standard; default c++20 or c11')
    parser.add_argument('--timeout', type=int, default=30,
                        help='seconds per compiler/process invocation')
    parser.add_argument('--format', choices=['markdown', 'json'], default='markdown')
    parser.add_argument('--max-files', type=int, default=100)
    args = parser.parse_args()

    repo = find_repo_root()
    target = Path(args.target).expanduser()
    if not target.is_absolute():
        target = (Path.cwd() / target).resolve()
    if repo not in target.parents and target != repo:
        raise SystemExit(f'target must be inside the repository: {repo}')

    requested = [item.strip() for item in args.checks.split(',') if item.strip()]
    unknown = set(requested) - {'compile', 'warnings', 'run', 'asan', 'ubsan', 'tsan'}
    if unknown:
        raise SystemExit(f'unknown checks: {sorted(unknown)}')

    sources = discover_sources(target)
    if not sources:
        raise SystemExit('no C/C++ source files found')
    if len(sources) > args.max_files:
        raise SystemExit(
            f'too many sources ({len(sources)}); limit is {args.max_files}')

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
        for path in sources:
            findings, checks, limits = audit_file(
                path, repo, requested, standard_for(path, args.std),
                args.timeout, temp_root,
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
    report = sanitize_value(report, repo)
    if args.format == 'json':
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(markdown(report), end='')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
