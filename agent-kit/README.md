# Cppuccino Agent Kit

A small, inspectable kit of agent skills for working on C/C++ code. It is a
package of independent skills, not a monolithic prompt and not a router
skill. Each child skill has its own trigger, procedure and verification.

The kit is intentionally narrow: it helps an agent review code, reason about
C++ lifetime and ownership, and cross language boundaries. It does not pretend
to replace cppreference, a compiler, or a human reviewer.

## Skills

| Skill | Use it when |
|---|---|
| [`cpp-code-health`](skills/cpp-code-health/SKILL.md) | You need an evidence-backed audit of C/C++ code: compile, warnings, sanitizers, tests. |
| [`cpp-core-invariants`](skills/cpp-core-invariants/SKILL.md) | You are writing or changing C++ and need to check lifetime, ownership, move, UB, ABI and template rules. |
| [`cpp-language-bridges`](skills/cpp-language-bridges/SKILL.md) | You are exposing C++ to C, Python, Rust, JavaScript/WASM or Java/JNI. |
| [`cpp-build-and-test`](skills/cpp-build-and-test/SKILL.md) | CMake, compiler matrix, sanitizer presets or CI behavior is the problem. |

The skills are independent. Load the one that matches the task; use the
others only when the task actually crosses their boundary.

## Quick start

From the repository root:

```bash
python3 agent-kit/skills/cpp-code-health/scripts/audit.py \
  examples/pitfall-dangling-pointer.cpp \
  --checks compile,warnings,asan,ubsan \
  --format markdown
```

For a directory:

```bash
python3 agent-kit/skills/cpp-code-health/scripts/audit.py \
  examples/ --max-files 20
```

For a CMake project, include the project-level test check:

```bash
python3 agent-kit/skills/cpp-code-health/scripts/audit.py \
  cpp-mastery-roadmap/02-intermediate/tiny-http-server \
  --checks compile,warnings,asan,ubsan,tests \
  --format json
```

### Auditing tinyshell

`tinyshell` is a real systems project in this repository's submodule. Its
default tests are green; the seven exercises are opt-in and intentionally
fail, so do not enable `-DTINYSHELL_BUILD_EXERCISES=ON` for a normal audit:

```bash
python3 agent-kit/skills/cpp-code-health/scripts/audit.py \
  tinyshell --checks tests,asan,ubsan --format json
```

The audit builds in a temporary directory and reports a check matrix and
verdict; it does not edit the shell or "fix" the deliberate exercise bugs.

Add `tidy` to the same check list to run project-aware `clang-tidy`; it needs
CMake to generate `compile_commands.json`, and can run alone or with `tests`.
The project's `.clang-tidy` is respected; `--tidy-checks` adds globs to it:

```bash
python3 agent-kit/skills/cpp-code-health/scripts/audit.py \
  cpp-mastery-roadmap/02-intermediate/tiny-http-server \
  --checks tidy --tidy-checks='-*,bugprone-*' --format json
```

For a CI-only changed-files audit and baseline:

```bash
python3 agent-kit/skills/cpp-code-health/scripts/audit.py \
  . --checks compile,warnings,tests \
  --changed-since origin/master \
  --baseline .cppuccino-baseline.json \
  --new-only --fail-on-new --format sarif > cppuccino.sarif
```

For GitHub code scanning, emit SARIF:

```bash
python3 agent-kit/skills/cpp-code-health/scripts/audit.py \
  path/to/project --format sarif > cppuccino.sarif
```

A CMake project is built in a temporary directory; the audit does not modify
the project's build tree. A project with `tests` uses CTest, and a separate
sanitizer build runs the same tests under ASan/UBSan or TSan.

## Design rules

- **Evidence over memory.** A finding needs a command and real output.
- **No health score.** Report a check matrix and a verdict; do not turn
  “three checks passed” into an invented 87/100.
- **No silent success.** If a check could not run, report `skipped` or
  `inconclusive`, not `pass`.
- **Read-only by default.** The audit does not edit source files or run
  arbitrary uploaded code.
- **One source of truth.** Skills reference repository files and tools; they
  do not copy the whole documentation into a prompt.
- **Small vertical slices.** Add a skill only when its workflow and tests
  exist; do not create empty skills for a catalogue.

## Distribution

The files are agent-readable Markdown so they can be installed into an agent
that supports skill folders, copied into a local skill directory, or read
directly by a coding agent. The kit is a package rather than a single
always-loaded prompt; load only the child skill that matches the task.

## License

The kit is part of Cppuccino and follows the repository's MIT license. C++ code
and external projects referenced by the repository keep their own licenses.
