---
name: cpp-build-and-test
description: CMake, compiler matrix and sanitizer CI for C++.
version: 0.1.0
author: polarours (polarours), Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [cpp, cmake, ci, testing, sanitizers]
    related_skills: [cpp-code-health, cpp-core-invariants, cpp-language-bridges]
---

# C++ Build and Test

A compact guide to the build and test parts that change C++ correctness:
targets, include/link boundaries, standards, compiler matrices and sanitizer
presets.

It is not a CMake tutorial. Use it when a build change can change what is
actually tested or which ABI is produced.

## When to Use

- Adding a CMake target, dependency or public header.
- A test passes locally but fails in CI, or vice versa.
- Adding ASan/UBSan/TSan to a project.
- A compiler, standard library or generated-header version needs pinning.
- A cross-language boundary needs a separate build artifact.

Don't use for:

- General CMake syntax questions with no correctness consequence.
- Choosing a package manager for a brand-new project.
- Treating a successful build as a successful test.

## Checklist

### Target boundaries

- [ ] Each executable and library has one clear purpose.
- [ ] Public headers are separated from private implementation headers.
- [ ] Include directories are scoped to the target that needs them.
- [ ] Link dependencies are explicit; no transitive “just add it globally.”
- [ ] A C ABI target does not export C++ templates or class layout.

### Standards and compilers

- [ ] `CMAKE_CXX_STANDARD` is explicit; extensions are intentional.
- [ ] GCC and Clang are both considered for public C++ code.
- [ ] Warnings are part of CI, not only a developer's local flags.
- [ ] Compiler and standard-library versions are recorded for ABI-sensitive
      projects.

### Sanitizers

- [ ] ASan+UBSan run for ownership, bounds and UB checks.
- [ ] TSan is a separate build; it is not combined blindly with ASan.
- [ ] `-fno-omit-frame-pointer` and debug info are present.
- [ ] Leak detection policy is explicit.
- [ ] Sanitizer failures fail CI; skipped sanitizer jobs are visible.

### Tests

- [ ] CTest discovers tests, and a failing test makes the command fail.
- [ ] A test can fail for the expected reason (avoid tests that always pass).
- [ ] Boundary tests exercise the public API, not only internal helpers.
- [ ] Teardown and repeated create/destroy are tested.
- [ ] CI logs retain the command line and the failing output.

## Procedure

1. **Identify the changed artifact.** Completion: executable, library, header,
   binding or test target is named.
2. **Check include and link scope.** Completion: the target does not rely on a
   global include or transitive link accidentally.
3. **Check the standard/compiler matrix.** Completion: local and CI settings
   agree for the code being changed.
4. **Choose the sanitizer set.** Completion: ASan/UBSan/TSan are selected
   deliberately, not all at once by default.
5. **Run the smallest relevant test first.** Completion: a failing test is
   reproduced locally or the CI-only difference is stated.
6. **Record the evidence.** Completion: command, toolchain, exit status and
   output are in the report or PR.

## Quick reference

```bash
cmake -S . -B build -DBUILD_TESTING=ON
cmake --build build
ctest --test-dir build --output-on-failure
```

For a sanitizer build, use a separate build directory. Do not mix sanitizer
objects with normal objects.

## Pitfalls

- A target that compiles is not a target that was tested.
- `ctest` can report “no tests” and still exit zero; check discovery.
- A global `include_directories` can hide a missing target dependency.
- Mixing C++ standards across targets can create ODR or ABI problems.
- Adding ASan to an existing normal build directory produces stale objects.
- TSan and ASan do not compose into one universal sanitizer build.
- A public header that includes implementation headers leaks ABI and build
  requirements.

## Verification

- A deliberate failing test must fail under the documented command.
- A sanitizer build must produce a real finding for a known unsafe sample.
- The normal build must not silently pick up sanitizer objects.
- The exact toolchain and command are retained with the result.

## References

- [`cpp-code-health`](../cpp-code-health/SKILL.md) for source-level evidence.
- [`cpp-core-invariants`](../cpp-core-invariants/SKILL.md) for lifetime and
  ABI decisions.
