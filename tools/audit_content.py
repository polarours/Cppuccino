#!/usr/bin/env python3
"""Build the English content-audit inventory for Cppuccino.

This is a triage list, not a claim that unreviewed articles are wrong.  The
inventory makes breadth visible: word count, code-block count and standard
references per document.  A document only becomes ``verified`` after its claims
have a reproducible check (the Failure Atlas is the first such set).
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / 'docs/quality/content-audit.md'
FOLDERS = (('docs/en', 'concept'), ('pitfalls/en', 'pitfall'))
CORE_WORDS = (
    'ownership', 'lifetime', 'raii', 'undefined', 'reference', 'rvalue',
    'lvalue', 'move', 'smart-pointer', 'unique', 'shared', 'iterator',
    'data-race', 'double-free', 'string-view', 'virtual', 'casting',
    'const', 'object-model', 'exception', 'allocator', 'memory-model',
    'concurrency', 'thread',
)
REVIEWED = {
    'const-correctness-pitfalls.md',
    'copy-elision-and-prvalue-materialization.md',
    'coroutines-lifetime-and-suspension-points.md',
    'cpp-memory-model-and-atomics-basics.md',
    'data-race.md',
    'noexcept-and-move-operations.md',
    'raii-and-exception-safety.md',
    'the-true-semantics-of-const.md',
    'dangling-lambda-captures.md',
    'dangling-pointer.md',
    'dangling-string-view.md',
    'iterator-invalidation.md',
    'lvalue-references.md',
    'ownership-and-lifetime.md',
    'reference-binding-rules.md',
    'returning-reference-to-local-object.md',
    'rvalue-references.md',
    'undefined-behavior.md',
    'understanding-the-cpp-object-model.md',
}
REFERENCE_RE = re.compile(
    r'cppreference|eel\.is|wg21|'
    r'\[(?:basic\.|expr\.|class\.|temp\.|thread\.|intro\.|dcl\.|'
    r'container\.|vector\.|string\.|deque\.|sequence\.|associative\.|'
    r'unord\.|iterator\.|atomics\.|util\.|defns\.|func\.|stmt\.)', re.IGNORECASE)
CODE_RE = re.compile(r'```cpp')
WORD_RE = re.compile(r"[A-Za-z][A-Za-z'_-]*")


def word_count(text: str) -> int:
    prose = re.sub(r'```.*?```', '', text, flags=re.S)
    return len(WORD_RE.findall(prose))


def row(path: Path, kind: str) -> dict[str, str | int]:
    text = path.read_text(encoding='utf-8', errors='replace')
    words = word_count(text)
    code = len(CODE_RE.findall(text))
    refs = len(REFERENCE_RE.findall(text))
    name = path.name
    gaps = []
    if words < 300:
        gaps.append('short')
    if refs == 0:
        gaps.append('no-std-ref')
    if code < 2:
        gaps.append('few-code')
    if 'pattern' in name:
        gaps.append('catalog')

    if name == 'failure-atlas.md':
        status = 'verified'
    elif name in REVIEWED:
        status = 'reviewed'
    elif name == 'const-correctness-pitfalls.md':
        status = 'needs-fix'
    else:
        status = 'unreviewed'

    core = any(word in name for word in CORE_WORDS)
    if status == 'needs-fix' or core:
        priority = 'P0'
    elif 'short' in gaps or 'catalog' in gaps:
        priority = 'P1'
    else:
        priority = 'P2'

    return {
        'path': path.relative_to(ROOT).as_posix(),
        'kind': kind,
        'status': status,
        'words': words,
        'code': code,
        'refs': refs,
        'gaps': ', '.join(gaps) if gaps else '—',
        'priority': priority,
    }


def collect() -> list[dict[str, str | int]]:
    rows = []
    for folder, kind in FOLDERS:
        for path in sorted((ROOT / folder).glob('*.md')):
            rows.append(row(path, kind))
    return rows


def render(rows: list[dict[str, str | int]]) -> str:
    total = len(rows)
    verified = sum(1 for item in rows if item['status'] == 'verified')
    p0 = sum(1 for item in rows if item['priority'] == 'P0')
    short = sum(1 for item in rows if 'short' in str(item['gaps']))
    no_ref = sum(1 for item in rows if 'no-std-ref' in str(item['gaps']))
    lines = [
        '# Content Audit',
        '',
        'This is an inventory of the English concept and pitfall articles. It is',
        'not a claim that every unreviewed article is wrong; it is a queue for',
        'the depth pass.',
        '',
        '## How to read it',
        '',
        '- `verified` — has a reproducible check. The Failure Atlas is the first',
        '  verified set; a normal article reaches this state only when its code',
        '  and claims are covered by `tools/verify_failure_claims.py` or another',
        '  CI check.',
        '- `needs-fix` — a known contradiction or misleading explanation.',
        '- `unreviewed` — not yet checked against the standard, a compiler, and',
        '  a sanitizer.',
        '- `short` — under 300 prose words.',
        '- `no-std-ref` — no cppreference or standard-clause reference.',
        '- `few-code` — fewer than two C++ blocks.',
        '- `catalog` — a design-pattern entry, useful as a catalogue but not by',
        '  itself a deep article.',
        '',
        '## Snapshot',
        '',
        f'- {total} English documents',
        f'- {verified} verified, {p0} priority P0',
        f'- {short} short, {no_ref} without a standard reference',
        '',
        '## Inventory',
        '',
        '| Document | Kind | Status | Words | Code | Refs | Gaps | Priority |',
        '|---|---|---|---:|---:|---:|---|---|',
    ]
    for item in rows:
        lines.append(
            f"| `{item['path']}` | {item['kind']} | {item['status']} | "
            f"{item['words']} | {item['code']} | {item['refs']} | "
            f"{item['gaps']} | {item['priority']} |")
    lines.extend([
        '',
        '## Next pass',
        '',
        'Start with `P0` rows, not with the largest count. For a P0 article,',
        'add a standard clause, a minimal failing/repair example, a measured',
        'sanitizer or compiler result, and an explicit trade-off. The Failure',
        'Atlas is the format to imitate.',
        '',
        'Regenerate this inventory with:',
        '',
        '```bash',
        'python3 tools/audit_content.py --write',
        '```',
        '',
    ])
    return '\n'.join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true',
                        help='write docs/quality/content-audit.md')
    args = parser.parse_args()
    rows = collect()
    text = render(rows)
    if args.write:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(text, encoding='utf-8')
        print(f'wrote {OUTPUT.relative_to(ROOT)} ({len(rows)} documents)')
    else:
        print(text)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
