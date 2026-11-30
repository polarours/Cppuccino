#!/usr/bin/env python3
"""Compile and run every marked broken/fixed pair in the Failure Atlas.

The atlas is only useful if its claims keep reproducing.  A marker such as

    <!-- atlas: id=use-after-free variant=broken sanitizer=address expect=heap-use-after-free -->

is followed by a fenced C++ block.  The verifier compiles the block, runs it
with the declared sanitizer, and checks that the broken program emits the
expected marker.  The matching ``variant=fixed`` block must exit cleanly.

Usage:
    python3 tools/verify_failure_claims.py
    python3 tools/verify_failure_claims.py --id use-after-free
    python3 tools/verify_failure_claims.py --compiler clang++
"""
from __future__ import annotations

import argparse
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PAGE = ROOT / 'docs/en/failure-atlas.md'
MARKER_RE = re.compile(r'^\s*<!--\s*atlas:\s*(.*?)\s*-->\s*$')
FENCE_RE = re.compile(r'^\s*```(\S*)\s*$')

SANITIZERS = {
    'address': ('-fsanitize=address', '-fno-omit-frame-pointer'),
    'thread': ('-fsanitize=thread', '-fno-omit-frame-pointer', '-pthread'),
    'undefined': ('-fsanitize=undefined', '-fno-sanitize-recover=all'),
    'debug': ('-D_GLIBCXX_DEBUG',),
}


def parse_page(path: Path) -> list[dict[str, str]]:
    lines = path.read_text(encoding='utf-8').splitlines()
    entries: list[dict[str, str]] = []
    i = 0
    while i < len(lines):
        marker = MARKER_RE.match(lines[i])
        if marker is None:
            i += 1
            continue

        metadata: dict[str, str] = {}
        try:
            attributes = shlex.split(marker.group(1))
        except ValueError as error:
            raise ValueError(f'{path}:{i + 1}: malformed atlas marker: {error}') from error
        for item in attributes:
            if '=' not in item:
                raise ValueError(f'{path}:{i + 1}: malformed atlas attribute {item!r}')
            key, value = item.split('=', 1)
            metadata[key] = value

        j = i + 1
        while j < len(lines) and not lines[j].strip():
            j += 1
        fence = FENCE_RE.match(lines[j]) if j < len(lines) else None
        if fence is None or fence.group(1) not in ('cpp', 'c++'):
            raise ValueError(f'{path}:{i + 1}: atlas marker is not followed by a C++ fence')

        code_lines = []
        j += 1
        while j < len(lines) and not FENCE_RE.match(lines[j]):
            code_lines.append(lines[j])
            j += 1
        if j >= len(lines):
            raise ValueError(f'{path}:{i + 1}: unterminated code fence')

        metadata['code'] = '\n'.join(code_lines) + '\n'
        metadata['line'] = str(i + 1)
        entries.append(metadata)
        i = j + 1

    return entries


def validate(entries: list[dict[str, str]], selected: set[str] | None) -> list[str]:
    problems: list[str] = []
    seen: dict[tuple[str, str], dict[str, str]] = {}
    for entry in entries:
        identifier = entry.get('id')
        variant = entry.get('variant')
        sanitizer = entry.get('sanitizer')
        if not identifier or variant not in ('broken', 'fixed'):
            problems.append(f'line {entry["line"]}: missing id or invalid variant')
            continue
        if sanitizer not in SANITIZERS:
            problems.append(f'line {entry["line"]}: unknown sanitizer {sanitizer!r}')
        if selected and identifier not in selected:
            continue
        key = (identifier, variant)
        if key in seen:
            problems.append(f'line {entry["line"]}: duplicate {identifier}/{variant}')
        seen[key] = entry

    if selected:
        for identifier in sorted(selected):
            if (identifier, 'broken') not in seen or (identifier, 'fixed') not in seen:
                problems.append(f'{identifier}: needs both broken and fixed entries')

    # Check every unselected id too, so a typo cannot silently skip an entry.
    ids = {entry.get('id') for entry in entries}
    for identifier in sorted(ids):
        if not identifier:
            continue
        if (identifier, 'broken') not in seen and not selected:
            problems.append(f'{identifier}: missing broken entry')
        if (identifier, 'fixed') not in seen and not selected:
            problems.append(f'{identifier}: missing fixed entry')
    return problems


def compiler_command() -> list[str]:
    raw = os.environ.get('CXX', 'g++')
    command = shlex.split(raw)
    return command or ['g++']


def compile_and_run(entry: dict[str, str], compiler: list[str], workdir: Path) -> tuple[bool, str]:
    identifier = entry['id']
    variant = entry['variant']
    sanitizer = entry['sanitizer']
    source = workdir / f'{identifier}-{variant}.cpp'
    binary = workdir / f'{identifier}-{variant}'
    source.write_text(entry['code'], encoding='utf-8')

    command = [
        *compiler,
        '-std=c++20',
        '-g',
        '-O0',
        *SANITIZERS[sanitizer],
        str(source),
        '-o',
        str(binary),
    ]
    try:
        compiled = subprocess.run(
            command, capture_output=True, text=True, timeout=45,
            cwd=workdir, env=os.environ.copy())
    except (OSError, subprocess.TimeoutExpired) as error:
        return False, f'compile failed: {error}'
    if compiled.returncode != 0:
        detail = (compiled.stderr or compiled.stdout).strip().splitlines()
        return False, 'compile failed: ' + (detail[-1] if detail else 'unknown error')

    environment = os.environ.copy()
    environment.update({
        'ASAN_OPTIONS': 'detect_leaks=0:abort_on_error=1',
        'UBSAN_OPTIONS': 'halt_on_error=1:print_stacktrace=1',
        'TSAN_OPTIONS': 'halt_on_error=1',
    })
    try:
        result = subprocess.run(
            [str(binary)], capture_output=True, text=True, timeout=20,
            cwd=workdir, env=environment)
    except (OSError, subprocess.TimeoutExpired) as error:
        return False, f'run failed: {error}'

    output = (result.stdout or '') + (result.stderr or '')
    if variant == 'fixed':
        if result.returncode != 0:
            return False, f'fixed program exited {result.returncode}'
        return True, 'clean exit'
    expected = entry.get('expect', '')
    if not expected:
        return False, 'broken entry has no expect= marker'
    if expected not in output:
        return False, f'exit {result.returncode}, expected {expected!r} not found'
    return True, f'exit {result.returncode}, found {expected!r}'


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--page', type=Path, default=DEFAULT_PAGE,
                        help='atlas page to read (default: docs/en/failure-atlas.md)')
    parser.add_argument('--id', action='append', default=None,
                        help='only verify this entry; may be repeated')
    parser.add_argument('--compiler', default=None,
                        help='compiler command (default: $CXX or g++)')
    args = parser.parse_args()

    if args.compiler:
        os.environ['CXX'] = args.compiler
    page = args.page.resolve()
    if not page.is_file():
        print(f'not a file: {page}', file=sys.stderr)
        return 2

    try:
        entries = parse_page(page)
        selected: set[str] | None = set(args.id) if args.id else None
        problems = validate(entries, selected)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    if problems:
        print('atlas metadata problems:', file=sys.stderr)
        for problem in problems:
            print(' ', problem, file=sys.stderr)
        return 2

    wanted = [entry for entry in entries
              if not selected or entry['id'] in selected]
    compiler = compiler_command()
    print(f'== failure atlas ==')
    print(f'   page: {page.relative_to(ROOT)}')
    try:
        version = subprocess.run(
            [*compiler, '--version'], capture_output=True, text=True, timeout=10)
        print('  ' + (version.stdout or version.stderr).splitlines()[0])
    except (OSError, subprocess.TimeoutExpired) as error:
        print(f'  cannot run compiler: {error}', file=sys.stderr)
        return 2

    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix='cppuccino-atlas-') as temporary:
        workdir = Path(temporary)
        for entry in sorted(wanted, key=lambda item: (item['id'], item['variant'])):
            ok, detail = compile_and_run(entry, compiler, workdir)
            status = 'OK' if ok else 'FAIL'
            print(f'  {status:<4} {entry["id"]:<24} {entry["variant"]:<6} {detail}')
            if not ok:
                failures.append(f'{entry["id"]}/{entry["variant"]}: {detail}')

    if failures:
        print(f'\n{len(failures)} atlas check(s) failed:', file=sys.stderr)
        for failure in failures:
            print(f'  {failure}', file=sys.stderr)
        return 1
    print(f'\nall {len(wanted)} atlas snippets verified')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
