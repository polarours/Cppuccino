---
name: cpp-language-bridges
description: C++ boundaries with C, Python, Rust, JS and Java.
version: 0.1.0
author: polarours (polarours), Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [cpp, interop, ffi, abi, python, rust, wasm, jni]
    related_skills: [cpp-core-invariants, cpp-build-and-test, cpp-code-health]
---

# C++ Language Bridges

A boundary-first guide for projects that use C++ together with C, Python,
Rust, JavaScript/WASM or Java/JNI. It focuses on what breaks at the boundary:
ownership, allocation, exceptions, threading, ABI and versioning.

It does not prescribe one binding library for every project. The binding
mechanism is a design choice; the boundary contract is not optional.

## When to Use

- C++ is called from another language, or another language is called from C++.
- A new binding, FFI layer, callback or shared library is being designed.
- A crash, leak or hang only happens at the language boundary.
- A type, memory ownership rule or exception is crossing the boundary.
- A project needs a stable ABI or a versioned native SDK.

Don't use for:

- A single-language C++ refactor with no external boundary.
- General “which language is better” discussions.
- Copying a library's license or headers without checking its terms.

## The boundary contract

Write these decisions down before writing code:

| Decision | Question | Evidence |
|---|---|---|
| Ownership | Who allocates, who frees, and with which allocator? | One explicit owner and one matching free function. |
| Lifetime | Can the other language keep a handle after the call returns? | A documented handle/capsule protocol. |
| Errors | Are exceptions allowed to cross? If not, how are errors encoded? | Error codes or result objects; no unwinding through C. |
| Threading | Which thread may call what, and is there a GIL/runtime lock? | Thread-affinity and callback rules. |
| ABI | Which compiler, standard library, struct layout and symbol visibility? | `extern "C"` boundary, fixed-width types, `repr(C)` or generated headers. |
| Versioning | How does a consumer detect an incompatible native library? | Explicit ABI/version checks and contract tests. |
| Build | Who owns the toolchain and dependency versions? | Pinned build images and lockfiles. |

## C ABI

- Use `extern "C"` for functions that must have a stable symbol name.
- Do not let C++ exceptions cross a C frame. Translate to an error code or a
  result type at the boundary.
- Do not assume C++ class layout is a C struct layout. Use an opaque handle or
  an explicit `struct` with fixed-width fields.
- Match allocation and deallocation. A pointer allocated by `new` must not be
  freed by a C consumer with `free`.
- Treat callbacks as lifetime contracts: who owns the callback context, and
  when may it be invoked?
- Keep the boundary header C-compatible: no default arguments, references,
  templates or overloaded functions in the exported interface.

## Python

- **pybind11** is a common C++ binding layer; **CPython C API** is the direct
  ABI. Pick one and keep it out of the internal core where possible.
- Understand the GIL: do not call Python APIs without it; do not hold it while
  doing blocking C++ work unless you release it intentionally.
- Reference counting is ownership. A new reference must eventually be
  decref'd; a borrowed reference must not outlive its owner.
- Translate C++ exceptions into Python exceptions at the boundary; do not
  terminate the interpreter.
- Keep Python objects alive for callbacks and async work; a raw pointer into
  a Python-owned object is not a lifetime guarantee.
- Test with the debug Python allocator where available and with repeated
  create/destroy cycles.

## Rust

- `bindgen` and `cxx` are different contracts: one exposes C ABI, the other
  provides a typed bridge. Do not hand-write a third version of the same type.
- `repr(C)` is required for structs that cross the boundary; Rust layout is
  not a C layout by default.
- Panics must not unwind through C++ or C frames. Catch at the boundary and
  translate to an error.
- Ownership must be explicit: who frees the C++ allocation, and which
  allocator does Rust use?
- `unsafe` blocks need a comment explaining the invariant they rely on.
- Contract-test callbacks, nullability, aliasing and lifetime edge cases.

## JavaScript and WASM

- The JS heap and the WASM/C++ heap are different address spaces. Pointers
  are not JS object references.
- Define who owns a WASM allocation and when it is freed. Emscripten helpers
  do not automatically make ownership obvious.
- Do not block the JS event loop with long synchronous C++ work; use an async
  boundary or a worker.
- Translate exceptions and fatal errors into JS-visible results.
- Test reloads, teardown and repeated calls; stale pointers often survive one
  call but fail on the next.

## Java and JNI

- `System.loadLibrary` and native method registration are version-sensitive.
- Check and clear pending JNI exceptions before continuing.
- Local references are scoped; do not store one across a return unless you
  create a global reference.
- Attach native threads to the JVM before calling JNI, and detach them when
  done.
- Do not let C++ exceptions cross into the JVM; use `ThrowNew` or an explicit
  error result.
- Contract-test GC pressure, repeated attach/detach and callback lifetimes.

## Cross-language development rules

1. **One schema, one source of truth.** Define the data model once (IDL,
   protobuf, C header or generated bindings); do not maintain three hand-written
   copies.
2. **One ownership protocol.** Every boundary object has an explicit owner and
   a `free`/`release` path.
3. **One error model.** Choose exception translation, result codes or both,
   and test it.
4. **One threading model.** Document which thread may call which function.
5. **Contract tests at the boundary.** Test nulls, empty values, max sizes,
   cancellation, teardown, repeated calls and error paths.
6. **Pin the ABI.** Compiler, standard library, flags and generated headers
   belong in the build contract.
7. **Do not hide a boundary behind a normal-looking API.** The caller should
   know whether it owns the result.

## Pitfalls

- Letting a C++ exception unwind through a C frame.
- Freeing a C++ allocation with the wrong allocator.
- Storing a borrowed Python/Rust/JS reference after its owner is gone.
- Assuming `std::string` or `std::vector` layout is a C ABI.
- Returning a pointer to a temporary from a binding.
- Using JNI local references across a return.
- Assuming a Rust `Vec` and a C++ `std::vector` share layout.
- Treating “it links” as proof of ABI compatibility.

## Verification

- Run a boundary contract test from the **consumer's** language.
- Run the native side under ASan/UBSan where the binding allows it.
- Test teardown and repeated create/destroy cycles.
- Record the exact toolchain and ABI version used.

## References

- [Interop checklist](references/interop-checklist.md)
- [`cpp-code-health`](../cpp-code-health/SKILL.md) for native-side evidence.
- [`cpp-core-invariants`](../cpp-core-invariants/SKILL.md) for ownership and
  lifetime rules.
