# C++ Ecosystem Map

A small, opinionated map of widely used C++ projects worth opening. This is
not a star ranking and not a “must-use” list. Each project is here because
it teaches a distinct engineering lesson: API design, testing, networking,
performance, compilers, or large-scale maintenance.

[中文版本](../zh/C++项目.md) · [Reading shelf](books.md) ·
[Library index](../README.md)

## How to read a project

You do not need to read a repository from the first line to the last line.
Use this loop:

1. Read the README and one example.
2. Find the smallest public API you can understand.
3. Follow one call path from the public API into the implementation.
4. Read the tests for that path; tests document behavior better than prose.
5. Write down one design decision you would reuse and one you would not.

For large projects, pick a **seam**, not a “whole codebase.” One good seam
is worth more than a week of browsing.

Each project has its own license. Check the repository before copying code
or vendoring a dependency; this page only links to the upstream projects.

## The short list

The eight projects in the repository README are marked **core** here. The
rest are useful next steps once you have a reason to open them.

| Project | Area | Difficulty |
|---|---|---|
| [fmt](https://github.com/fmtlib/fmt) | Formatting, API design | core · low |
| [nlohmann/json](https://github.com/nlohmann/json) | JSON, header-only design | core · low |
| [spdlog](https://github.com/gabime/spdlog) | Logging, sinks | core · medium |
| [GoogleTest](https://github.com/google/googletest) | Testing | core · medium |
| [protobuf](https://github.com/protocolbuffers/protobuf) | Schema, code generation | core · medium |
| [cpp-httplib](https://github.com/yhirose/cpp-httplib) | HTTP server/client | core · low |
| [simdjson](https://github.com/simdjson/simdjson) | SIMD parsing, performance | core · high |
| [LLVM](https://github.com/llvm/llvm-project) | Compiler infrastructure | core · high |
| [Abseil](https://github.com/abseil/abseil-cpp) | Foundational C++ libraries | next · medium |
| [Catch2](https://github.com/catchorg/Catch2) | Testing, BDD style | next · low |
| [CLI11](https://github.com/CLIUtils/CLI11) | Command-line parsing | next · low |
| [Drogon](https://github.com/drogonframework/drogon) | Async HTTP framework | next · high |
| [gRPC](https://github.com/grpc/grpc) | RPC, streaming, codegen | next · high |
| [OpenCV](https://github.com/opencv/opencv) | Computer vision | next · high |
| [Taskflow](https://github.com/taskflow/taskflow) | Task graphs, parallelism | next · medium |
| [PyTorch](https://github.com/pytorch/pytorch) | Tensor runtime, autograd | next · very high |
| [Chromium](https://github.com/chromium/chromium) | Browser architecture | next · very high |

## Core projects

### fmt

**Area:** formatting and API design · **Difficulty:** low

A modern replacement for `printf`-style formatting, built around type
safety and readable call sites. It is a good first repository because the
public API is small and the implementation is close to the surface.

- **Why open it:** learn how a library can be both ergonomic and
  compile-time checked, and how format strings are parsed.
- **Start here:** `include/fmt/format.h`, `src/format.cc`, then the tests
  under `test/`.
- **What to steal:** the habit of designing the call site before the
  implementation.

### nlohmann/json

**Area:** JSON and header-only C++ · **Difficulty:** low

A single-header JSON library with an intentionally readable API. It shows
how templates, iterators, and STL-style containers can make a complex
format feel ordinary.

- **Why open it:** study API ergonomics, header-only packaging, and the
  cost of that convenience.
- **Start here:** `single_include/nlohmann/json.hpp`, then the unit tests
  and the examples in the README.
- **What to steal:** the discipline of making a difficult type look easy
  at the call site.

### spdlog

**Area:** logging and sinks · **Difficulty:** medium

A fast logging library organized around sinks, formatters, and a
thread-safe core. It is a compact example of separating a hot path from
policy.

- **Why open it:** learn how to design a library that is both
  header-friendly and configurable without turning every call into a
  branch.
- **Start here:** `include/spdlog/spdlog.h`, `include/spdlog/sinks/`,
  then the tests.
- **What to steal:** the sink abstraction and the distinction between
  formatting, delivery, and flushing.

### GoogleTest

**Area:** testing · **Difficulty:** medium

The xUnit-style test framework behind many C++ projects. Read it for
fixtures, assertions, matchers, and the infrastructure that makes a test
failure readable.

- **Why open it:** tests are executable documentation; this project shows
  how much engineering goes into making that documentation trustworthy.
- **Start here:** `googletest/include/gtest/gtest.h`,
  `googletest/src/`, then `googletest/test/`.
- **What to steal:** fixture design and failure messages that explain the
  observed value, not just the line number.

### protobuf

**Area:** schema, wire format, code generation · **Difficulty:** medium

Protocol Buffers turns an IDL into generated C++ types and a compact wire
format. It is a good introduction to compatibility rules and generated
code that humans do not edit.

- **Why open it:** understand why schema evolution is a design problem,
  not just a parser problem.
- **Start here:** `src/google/protobuf/`, `src/google/protobuf/compiler/`,
  and the examples.
- **What to steal:** the separation between the schema, the generated
  API, and the runtime.

### cpp-httplib

**Area:** HTTP server and client · **Difficulty:** low

A compact, header-only HTTP implementation. It is small enough to follow
one request from socket to handler, which makes it a useful first
networking repository.

- **Why open it:** see how an HTTP server is assembled without a large
  framework, and where the simplification stops being safe.
- **Start here:** `httplib.h`, then `test/` for the behavior that is easy
  to get wrong.
- **What to steal:** the value of a narrow scope and a readable public
  interface.

### simdjson

**Area:** SIMD parsing and performance · **Difficulty:** high

A JSON parser built around SIMD instructions and a staged parsing
pipeline. Read it when you want to connect performance claims to a
measurement method.

- **Why open it:** learn how to discuss performance without folklore:
  stages, branch behavior, and reproducible benchmarks.
- **Start here:** `include/simdjson.h`, `src/`, then the benchmarks and
  tests.
- **What to steal:** the separation between “fast in a benchmark” and
  “predictable in production.”

### LLVM

**Area:** compiler infrastructure · **Difficulty:** high

The compiler and toolchain infrastructure behind Clang and many other
tools. It is a large codebase; read a single pass or a single IR utility,
not the whole tree.

- **Why open it:** understand IR design, pass structure, and how a large
  C++ project stays modular.
- **Start here:** `llvm/include/llvm/`, `llvm/lib/`, or one tool under
  `llvm/tools/`.
- **What to steal:** the discipline of interfaces and the habit of
  keeping transformations small and testable.

## Next steps

### Abseil

**Area:** foundational C++ libraries · **Difficulty:** medium

Abseil provides building blocks that sit between the standard library and
a full framework: strings, containers, synchronization, and utilities.
Read it when you need to understand a production-grade abstraction before
inventing your own.

- **Start here:** `absl/strings/`, `absl/container/`, and the corresponding
  tests.
- **What to steal:** how to make an internal utility safe by default.

### Catch2

**Area:** testing, BDD style · **Difficulty:** low

A modern test framework with expressive assertions and a single-header
distribution. Compare its design with GoogleTest: the interesting part is
not which one is “better,” but which tradeoffs each makes.

- **Start here:** `src/catch2/`, then `tests/`.
- **What to steal:** how test names and assertions can read like behavior.

### CLI11

**Area:** command-line parsing · **Difficulty:** low

A header-only command-line parser with subcommands, options, and
validation. It is small enough to study as a complete API design exercise.

- **Start here:** `include/CLI/`, then `tests/`.
- **What to steal:** how to make a parser friendly without hiding its
  failure modes.

### Drogon

**Area:** asynchronous HTTP framework · **Difficulty:** high

A C++ web framework built around non-blocking I/O and controllers. Read it
after you understand the basic HTTP request lifecycle; otherwise the
framework abstractions have nothing to attach to.

- **Start here:** `lib/src/`, then `examples/`.
- **What to steal:** how a framework separates transport, routing, and
  application code.

### gRPC

**Area:** RPC, streaming, code generation · **Difficulty:** high

A service framework built on Protocol Buffers, with generated stubs and
streaming support. Read it when you need to understand the boundary
between a schema, a generated client, and a runtime channel.

- **Start here:** `include/grpcpp/`, `src/core/`, then `examples/cpp/`.
- **What to steal:** the layering that keeps generated code and transport
  code from collapsing into each other.

### OpenCV

**Area:** computer vision · **Difficulty:** high

A large computer-vision library with modules for core math, image
processing, and high-level algorithms. Read one module and one sample,
not the whole repository.

- **Start here:** `modules/core/`, `modules/imgproc/`, then `samples/`.
- **What to steal:** how a large library keeps a stable public API while
  allowing many implementations.

### Taskflow

**Area:** task graphs and parallelism · **Difficulty:** medium

A task-parallel programming model based on dependency graphs. It is a
useful contrast to raw threads: the interesting design question is how to
express dependencies without making the caller build a scheduler.

- **Start here:** `taskflow/`, then `unittests/`.
- **What to steal:** how a graph abstraction can hide work-stealing
  details from the user.

### PyTorch

**Area:** tensor runtime, autograd · **Difficulty:** very high

PyTorch's C++ core includes tensor storage, dispatch, kernels, and
autograd. It is not a “read it all” project; choose one operator or one
dispatch path and follow it.

- **Start here:** `c10/`, `aten/`, and `torch/csrc/`.
- **What to steal:** how a large system keeps a Python-facing API stable
  while the C++ backend evolves.

### Chromium

**Area:** browser architecture · **Difficulty:** very high

A browser engine and application platform at enormous scale. Read a
single component under `base/` or a small part of `content/`; use the
architecture docs as a map.

- **Start here:** `base/`, `content/`, or `third_party/blink/` — one
  directory, not the tree.
- **What to steal:** process boundaries, ownership conventions, and the
  cost of keeping a huge codebase buildable.

## What to read next

- If you liked **fmt** and **nlohmann/json**, study one more small
  header-only library and compare its API decisions.
- If you liked **GoogleTest**, write tests for one of your own projects
  before adding another framework.
- If you liked **LLVM**, read one pass and write down its input, output,
  and invariants.
- If you liked **simdjson**, measure before optimizing; a benchmark that
  cannot be reproduced is only a story.

Return to the [reading shelf](books.md) for the slower, non-code side of
the same craft.
