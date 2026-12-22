---
name: cpp-code-health
description: Audit C/C++ code with compiler and sanitizer evidence.
version: 0.1.0
author: polarours (polarours), Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [cpp, code-health, audit, sanitizers, review]
    related_skills: [cpp-core-invariants, cpp-build-and-test, cpp-language-bridges]
---

# C++ Code Health

An evidence-first audit of local C/C++ code. It compiles the target, collects
warnings, runs sanitizers when an executable is available, and reports only
what the tools actually observed. It does not assign a health score and does
not edit source files.

## When to Use

- A C/C++ file or project may have a lifetime, memory, concurrency or
  undefined-behavior problem.
- A compiler warning or sanitizer report needs to become an actionable report.
- A review needs a baseline check before proposing a refactor.
- A project needs a repeatable health check rather than a one-off opinion.

Don't use for:

- “Explain this C++ feature” or general syntax questions.
- Code that is outside this repository.
- A numeric health score, a style-only review, or an automatic fix.
- Running untrusted code uploaded by a third party.

## Prerequisites

- Python 3.9+ with the standard library only.
- `g++` for C++ and `gcc` for C; the compiler must support the requested
  sanitizer.
- Run from the repository root. The script rejects targets outside the
  repository.

## How to Run

Single file with the full default checks:

```bash
python3 agent-kit/skills/cpp-code-health/scripts/audit.py \
  examples/pitfall-dangling-pointer.cpp \
  --checks compile,warnings,asan,ubsan \
  --format markdown
```

Project directory, bounded file count:

```bash
python3 agent-kit/skills/cpp-code-health/scripts/audit.py \
  cpp-mastery-roadmap/02-intermediate/tiny-http-server \
  --checks compile,warnings,asan,ubsan \
  --max-files 20 \
  --format json
```

C source:

```bash
python3 agent-kit/skills/cpp-code-health/scripts/audit.py \
  path/to/file.c --std c11 --checks compile,warnings,asan,ubsan
```

The JSON form is the machine-readable report; the Markdown form is for a
human or an agent's final response. The script writes temporary binaries only
in its temporary directory.

## Procedure

1. **Resolve the scope.** Identify one file or one directory below the
   repository root. Completion: the target exists and contains at least one
   supported source file.
2. **Inspect the target class.** Headers and sources without `main()` cannot
   produce runtime sanitizer evidence. Completion: know whether the report
   can be runtime or static only.
3. **Run the tool.** Use the checks that apply; default is
   `compile,warnings,asan,ubsan`. Add `tsan` only when the target uses threads.
   Completion: the JSON report contains a `checks` row for every requested
   check.
4. **Read the evidence.** For each finding, read `message`, `evidence`, `file`,
   `line` and `related`. Completion: every reported issue has a tool output
   or a compiler diagnostic behind it.
5. **Report the verdict.** Use `healthy`, `issues-found`, `inconclusive` or
   `static-only` exactly as the report gives it. Completion: no skipped check
   is described as passed.
6. **Map to learning material.** If `related` is present, mention the
   repository article. Do not claim it is verified unless the article's audit
   status says so.

## Quick Reference

```text
--checks compile,warnings,run,asan,ubsan,tsan,tests,tidy
--std c++20 | c++17 | c11
--format markdown | json | sarif
--max-files N
--timeout seconds
--baseline FILE
--write-baseline FILE
--new-only
--fail-on-new
--changed-since REV
--tidy-checks CHECK_GLOBS
```

`--changed-since` limits source discovery to files changed in the working tree
against a revision (including untracked source files). CI should pass its base
branch, for example `--changed-since origin/master`. If no source file in
scope changed, the verdict is `no-changed-sources` and the command exits 0.

`--format sarif` emits SARIF 2.1.0 for GitHub code scanning; the JSON form is
the full report. A directory containing `CMakeLists.txt` uses the project
target graph for `tests`: it configures/builds in a temporary directory, runs
CTest, and runs a separate ASan/UBSan or TSan project build. This avoids false
link/include findings from compiling each file as an isolated translation
unit.

`tinyshell` is a useful project example: its default build is tested with
`--checks tests,asan,ubsan`, but its exercise tests are opt-in and
intentionally failing. Do not enable `-DTINYSHELL_BUILD_EXERCISES=ON` for a
normal health audit, and do not treat those deliberate failures as defects to
fix automatically.

`tidy` is opt-in and runs `clang-tidy` against the project's generated
`compile_commands.json`. It can run alone or with `tests`; a CMake configure
and build are still required. The project's `.clang-tidy` configuration is
respected. `--tidy-checks` adds globs to that configuration; pass
`--tidy-checks='-*,bugprone-*'` to replace the configured set instead of
merely adding to it. Treat tidy diagnostics as findings, not proof: use a
baseline to keep historical diagnostics from hiding a new regression.

### Baseline workflow

1. Run the audit once and write the known state:

```bash
python3 .../audit.py path/to/project \
  --checks compile,warnings,asan,ubsan,tests \
  --write-baseline .cppuccino-baseline.json
```

2. In CI, compare only new findings:

```bash
python3 .../audit.py path/to/project \
  --checks compile,warnings,asan,ubsan,tests \
  --baseline .cppuccino-baseline.json \
  --new-only --fail-on-new --format sarif
```

Fingerprints deliberately exclude line numbers, so adding a comment or moving
code does not make a known issue look new. ASan/TSan addresses and process IDs
are normalized. A baseline is still not a proof: it records accepted known
findings, not safety. It also records the compiler/toolchain identity; a
toolchain change is a reason to regenerate it, not to silently trust an old
comparison.

The check statuses are:

| Status | Meaning |
|---|---|
| `pass` | Tool ran and reported no issue in its scope. |
| `fail` | Tool ran and reported a failure. |
| `skipped` | The target has no runtime surface, or a check was not requested. |
| `inconclusive` | A requested check could not be executed reliably. |
| `tool-missing` | The compiler or sanitizer is unavailable. |

Verdicts:

| Verdict | Meaning |
|---|---|
| `healthy` | All requested checks with a runtime surface ran and passed. |
| `static-only` | Static checks passed, but no runtime check could run. |
| `issues-found` | At least one new or unbaselined finding exists. |
| `known-issues` | All findings match the baseline; no new finding was introduced. |
| `no-changed-sources` | Changed-files mode was used and no C/C++ source changed. |
| `inconclusive` | A requested check could not be executed reliably. |

## Pitfalls

- **A clean compiler is not a clean program.** Warnings and compilation do not
  detect heap lifetime or data races; the report says `static-only` when
  sanitizers could not run.
- **Sanitizers are not proofs.** ASan/UBSan detect only executions that
  actually happen. State this in the final report when relevant.
- **Headers have no runtime surface.** Sanitizer checks are skipped for a
  header, not passed.
- **Warnings can be noisy.** Report the exact diagnostic and let a human decide
  whether it is a real defect; do not silently suppress warnings.
- **No health score.** “Four checks passed” is not a percentage. Preserve the
  check matrix and verdict.
- **No edits.** This skill is read-only. A fix belongs in a separate, reviewed
  change.

## Verification

Use a known unsafe file and a known safe file:

```bash
# Unsafe: expect issues-found and an AddressSanitizer finding.
python3 agent-kit/skills/cpp-code-health/scripts/audit.py \
  /path/inside/repo/unsafe.cpp --checks compile,warnings,asan,ubsan --format json

# Safe: expect healthy only if runtime checks actually ran.
python3 agent-kit/skills/cpp-code-health/scripts/audit.py \
  examples/pitfall-dangling-pointer.cpp --checks compile,warnings,asan,ubsan
```

The skill is working only when the unsafe case produces a real tool finding
and the safe case does not invent one.

## References

- [`references/severity.md`](references/severity.md) — the finding vocabulary.
- `tools/check_warnings.py`, `tools/run_sanitizers.py` — repository checks
  that this script complements rather than duplicates.
