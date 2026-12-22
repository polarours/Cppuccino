<a id="cppuccino"></a>

![Cppuccino banner](assets/images/cppuccino-banner-light.svg#gh-light-mode-only)
![Cppuccino banner](assets/images/cppuccino-banner-dark.svg#gh-dark-mode-only)

<p align="center">One C++ idea, in two languages, with runnable proof.</p>

<p align="center"><a href="README.md">English</a> · <a href="README_zh-CN.md">中文</a></p>

<p align="center">
  <a href="https://github.com/polarours/Cppuccino/actions/workflows/build.yml"><img alt="Build status" src="https://github.com/polarours/Cppuccino/actions/workflows/build.yml/badge.svg?branch=master"></a>
  <a href="https://github.com/polarours/Cppuccino/actions/workflows/docs.yml"><img alt="Documentation checks" src="https://github.com/polarours/Cppuccino/actions/workflows/docs.yml/badge.svg?branch=master"></a>
  <a href="https://github.com/polarours/Cppuccino/actions/workflows/pages.yml"><img alt="Pages deployment" src="https://github.com/polarours/Cppuccino/actions/workflows/pages.yml/badge.svg?branch=master"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/github/license/polarours/Cppuccino?style=flat-square"></a>
</p>

<p align="center"><a href="https://polarours.github.io/Cppuccino/">Documentation</a> · <a href="https://polarours.github.io/Cppuccino/docs/en/failure-atlas/">Failure Atlas</a> · <a href="https://polarours.github.io/Cppuccino/arcade/">Arcade</a> · <a href="https://polarours.github.io/Cppuccino/arcade/camp/">UB Camp</a> · <a href="https://polarours.github.io/Cppuccino/lab/">Labs</a> · <a href="https://polarours.github.io/Cppuccino/practice/">Practice Zone</a> · <a href="https://github.com/polarours/Cppuccino/actions">Actions</a> · <a href="CONTRIBUTING.md">Contributing</a> · <a href="LICENSE">MIT</a></p>

<p align="center">
  <a href="https://polarours.github.io/Cppuccino/arcade/"><img src="assets/images/arcade-hero-en.png" alt="Cppuccino Arcade: choose a stage, enter the UB Training Camp, or return to Read Mode" width="860"></a>
</p>

<p align="center"><strong>Read an idea. Break it. Repair it. Prove it.</strong></p>

<p align="center">
  <a href="https://polarours.github.io/Cppuccino/docs/en/undefined-behavior/">Start with Undefined Behavior</a> ·
  <a href="https://polarours.github.io/Cppuccino/arcade/">Open the Arcade</a> ·
  <a href="https://polarours.github.io/Cppuccino/arcade/boss/">Fight the Dangling Pointer</a>
</p>

## A Note on Accuracy

> This is a personal C++ learning notebook, built from my study notes and my
> current understanding. It is not an official C++ reference, and some
> explanations may be incomplete or wrong. Code examples are compiled and
> run in CI, but that does not prove every conceptual claim. If you find a
> mistake, please
> [open an issue](https://github.com/polarours/Cppuccino/issues/new/choose);
> questions and corrections are welcome.

## Quick Stats

Counts are recomputed by `tools/check_stats.py`, so they stay in step with the repository.

| Category | Count |
|----------|-------|
| Documentation | 142 articles (71 en + 71 zh) |
| Pitfalls | 74 articles (37 en + 37 zh) |
| Examples | 161 runnable examples |
| Projects | 151 projects across 43 stages |
| Tests | 975 (all passing) |

## Start Here

One cycle at a time: read an idea, inspect how it fails, then change code.
If this is your first visit, use this order:

1. Read the [Roadmap Overview](cpp-mastery-roadmap/00-overview.md).
2. Pick one topic track from the concept docs.
3. Read one related pitfall article.
4. Finish by touching code in an example or project.

**Want the shortest path through failure modes?** The
[UB Training Camp](https://polarours.github.io/Cppuccino/arcade/camp/) runs four
bosses in order: lifetime → containers → concurrency → ownership. Each stop is
read → reproduce → repair → prove. The final
[Proof Gate](https://polarours.github.io/Cppuccino/arcade/camp/prove/) asks
three questions per boss; only a 3/3 pass stamps the proof and completes the
camp.

**No toolchain at hand?** Open the repo in
[GitHub Codespaces](https://codespaces.new/polarours/Cppuccino?quickstart=1).
The [devcontainer](.devcontainer/devcontainer.json) ships GCC 15, clang, CMake
and Python; run `tools/run_all_checks.sh` inside it.

The published site is at
[polarours.github.io/Cppuccino](https://polarours.github.io/Cppuccino/).

### Suggested Entry Points

- **Ownership and lifetime**
  - Read: [Ownership - Starting from Here](docs/en/ownership-starts-here.md),
    [Ownership and Lifetime](docs/en/ownership-and-lifetime.md),
    [RAII and Exception Safety](docs/en/raii-and-exception-safety.md)
  - Failure mode: [Dangling Pointer](pitfalls/en/dangling-pointer.md)
  - Code: [ownership-and-lifetime.cpp](examples/ownership-and-lifetime.cpp)

- **References, move semantics, and value categories**
  - Read: [Lvalue and Rvalue References](docs/en/lvalue-and-rvalue-references.md),
    [Understanding the Semantics of `std::move`](docs/en/understanding-the-semantics-of-std::move.md),
    [Forwarding References and Perfect&nbsp;Forwarding](docs/en/understanding-forwarding-references-and-perfect-forwarding.md)
  - Code: [move-semantics-example.cpp](examples/move-semantics-example.cpp)

- **Object model and deeper semantics**
  - Read: [Virtual Dispatch and Object Model](docs/en/virtual-dispatch-and-object-model.md),
    [Understanding the C++ Object Model](docs/en/understanding-the-cpp-object-model.md),
    [Undefined Behavior](docs/en/undefined-behavior.md),
    [C++ Memory Model and Atomics Basics](docs/en/cpp-memory-model-and-atomics-basics.md)
  - Code: [virtual-dispatch-and-slicing.cpp](examples/virtual-dispatch-and-slicing.cpp)

## Reading Shelf

Books are companions to practice, not a substitute for it. This shelf
collects the technical books that pair with the repository.

| Book | Read it for |
|---|---|
| *Effective Modern C++* | Type deduction, move semantics, smart pointers, lambdas |
| *C++ Concurrency in Action* | Threads, atomics, and the memory model |
| *C++ Templates: The Complete Guide* | Templates, constraints, and readable generic code |
| *The C++ Standard Library* | Containers, algorithms, and invalidation rules |
| *Design Patterns* | Vocabulary and tradeoffs for recurring designs |

[Browse the annotated reading shelf →](library/en/books.md)

## Roadmap Overview

The [Mastery Roadmap](cpp-mastery-roadmap/00-overview.md) is a staged path through
the material — an index, not a syllabus to finish.

| Stages | Theme | Projects |
|--------|-------|----------|
| 1–7 | C++ Foundations to Advanced | 35 |
| 8–27 | Design Patterns (GoF 23 + Specification) | 61 |
| 28–31 | Architecture Patterns | 12 |
| 32–33 | Concurrency Patterns | 7 |
| 34 | C++ Specific Patterns (CRTP, SFINAE, Variadic) | 4 |
| 35 | Memory Patterns | 4 |
| 36 | Modern C++ (Coroutines, Ranges, Concepts) | 3 |
| 37 | Error Handling Patterns | 4 |
| 38 | Testing Patterns | 4 |
| 39 | Content Enhancement (Parser / Diff Tools) | 3 |
| 40 | C++23 Features | 4 |
| 41 | Capstone (HTTP Framework, Router, Template Engine) | 3 |
| 42 | Performance Patterns | 3 |
| 43 | Toolchain Patterns (CMake, CI/CD, Package Manager) | 3 |

## C++ Ecosystem

A small, opinionated map of widely used C++ projects worth opening. This
is not a star ranking; each project teaches a different engineering lesson.

| Project | Area | Why open it |
|---|---|---|
| fmt | Formatting / API design | Modern, readable API design |
| nlohmann/json | JSON / header-only C++ | Ergonomic API and parser design |
| spdlog | Logging / async I/O | Fast logging and sink architecture |
| GoogleTest | Testing | Test structure, assertions, fixtures |
| protobuf | Schema / code generation | IDL, compatibility, cross-language tooling |
| cpp-httplib | Networking | Compact HTTP server design |
| simdjson | Performance | SIMD parsing and measurement |
| LLVM | Compiler infrastructure | Large-scale C++ architecture |

[Browse the annotated C++ project map →](library/en/cpp-projects.md)

## Agent Kit

`agent-kit/` packages independent skills for agents working on C/C++ code:
code-health checks, C++ invariants, language boundaries, and build/test rules.
The skills are evidence-first and read-only by default; they do not replace
cppreference or a human review.

- [Agent Kit overview](agent-kit/README.md)
- [Code health](agent-kit/skills/cpp-code-health/SKILL.md)
- [C++ invariants](agent-kit/skills/cpp-core-invariants/SKILL.md)
- [Language bridges](agent-kit/skills/cpp-language-bridges/SKILL.md)

## Repository Map

Six kinds of material, cross-linked so an idea can be read, tested, and then used.

### Documentation

- [docs/en](docs/en) and [docs/中文版](docs/中文版):
  Concept-focused essays, usually one idea per document
- [pitfalls/en](pitfalls/en) and [pitfalls/中文版](pitfalls/中文版):
  Common mistakes, invalid assumptions, and review-oriented notes
- Project API references:
  [Glossary](docs/en/glossary.md),
  [Chat Server](docs/en/chat-server-api.md),
  [Simple Database](docs/en/simple-db-api.md),
  [Task Scheduler](docs/en/task-scheduler-api.md),
  [Connection Pool](docs/en/connection-pool-api.md)

### Library

- [library/README.md](library/README.md):
  Curated books and C++ projects, with notes on what to learn and where to
  start
- [Reading shelf](library/en/books.md):
  Technical books, with notes on when to read and what to practice
- [C++ ecosystem map](library/en/cpp-projects.md):
  Widely used projects organized by the engineering lesson they teach

### Agent Kit

- [agent-kit/README.md](agent-kit/README.md):
  Independent skills for code health, C++ invariants, language boundaries
  and build/test work

### Tooling

See [tools/README.md](tools/README.md) for what each check does and why, and
[CHANGELOG.md](CHANGELOG.md) for the short list of notable changes.

- [tools/run_all_checks.sh](tools/run_all_checks.sh):
  one entry point for every repository check, the same one CI runs
- [tools/check_docs.py](tools/check_docs.py):
  verifies that every document is written in the right language, and that the
  English and Chinese halves agree on their heading skeleton and code
- [tools/check_links.py](tools/check_links.py):
  verifies that every relative link and `#anchor` still resolves
- [tools/check_doc_examples.py](tools/check_doc_examples.py):
  assembles the complete example of every document, compiles it and runs it
- [tools/check_examples.py](tools/check_examples.py):
  compiles every standalone file in `examples/`, using the build command its
  own header declares
- [tools/check_stats.py](tools/check_stats.py):
  verifies that the statistics in the READMEs still match the repository
- [tools/build_all_projects.py](tools/build_all_projects.py):
  configures, builds and tests every project in the roadmap

```bash
tools/run_all_checks.sh          # documentation checks
tools/run_all_checks.sh --full   # and every project build
```

### Examples

- [examples](examples), indexed in [examples/README.md](examples/README.md):
  161 runnable code samples covering:
  - Core concepts: ownership, move semantics, smart pointers, RAII
  - Modern C++: lambda, constexpr, structured bindings, ranges
  - C++20: concepts, ranges, span, format, coroutines
  - C++23: fold expressions, CRTP, SFINAE, type traits
  - Pitfall reproductions: one runnable example for every pitfall article

### Projects

<details>
<summary>Beginner · Stage 1</summary>

#### Stage 1: Beginner

- [student-management/v1](cpp-mastery-roadmap/01-beginner/student-management/v1):
  Basic student management system
- [student-management/v2](cpp-mastery-roadmap/01-beginner/student-management/v2):
  Improved version with better I/O and tests
- [student-management/v3](cpp-mastery-roadmap/01-beginner/student-management/v3):
  Borrowing parameters with std::string_view

</details>

<details>
<summary>Intermediate · Stage 2</summary>

#### Stage 2: Intermediate

- [key-value-store](cpp-mastery-roadmap/02-intermediate/key-value-store):
  Complete key-value store with protocol, server, client, and concurrency
- [tiny-http-server](cpp-mastery-roadmap/02-intermediate/tiny-http-server):
  HTTP server with routing and thread pool
- [copy-move-demo](cpp-mastery-roadmap/02-intermediate/copy-move-demo):
  Copy/move semantics with observable constructors
- [reference-binding-demo](cpp-mastery-roadmap/02-intermediate/reference-binding-demo):
  Reference binding and lifetime extension rules
- [trie](cpp-mastery-roadmap/02-intermediate/trie):
  Prefix tree with word/prefix counts
- [union-find](cpp-mastery-roadmap/02-intermediate/union-find):
  Disjoint set union with path compression
- [binary-heap](cpp-mastery-roadmap/02-intermediate/binary-heap):
  Array-backed heap with bottom-up heapify

</details>

<details>
<summary>Advanced · Stage 3</summary>

#### Stage 3: Advanced

- [thread-pool](cpp-mastery-roadmap/03-advanced/thread-pool):
  Thread pool with futures and synchronization
- [allocator](cpp-mastery-roadmap/03-advanced/allocator):
  Fixed-block memory allocator with STL interface
- [json-parser](cpp-mastery-roadmap/03-advanced/json-parser):
  Recursive descent JSON parser
- [http-parser](cpp-mastery-roadmap/03-advanced/http-parser):
  HTTP request/response parser
- [smart-pointer](cpp-mastery-roadmap/03-advanced/smart-pointer):
  Custom smart pointer implementation
- [event-loop](cpp-mastery-roadmap/03-advanced/event-loop):
  Event loop with priority queue for timers
- [static-init-demo](cpp-mastery-roadmap/03-advanced/static-init-demo):
  Static initialization order fiasco and the fix
- [skip-list](cpp-mastery-roadmap/03-advanced/skip-list):
  Probabilistic ordered set with randomized levels
- [csv-parser](cpp-mastery-roadmap/03-advanced/csv-parser):
  RFC-4180 quoting rules with roundtrip formatting
- [base64-codec](cpp-mastery-roadmap/03-advanced/base64-codec):
  RFC 4648 encode/decode with strict padding validation

</details>

<details>
<summary>More practice · Stages 4–7</summary>

#### Stages 4–7: More Practice

- [simple-db](cpp-mastery-roadmap/04-stage4/simple-db):
  File-based key-value database
- [chat-server](cpp-mastery-roadmap/04-stage4/chat-server):
  Multi-client chat server
- [web-server](cpp-mastery-roadmap/04-stage4/web-server):
  HTTP web server with static files
- [mini-redis](cpp-mastery-roadmap/04-stage4/mini-redis):
  In-memory KV store with RESP-style replies and lazy TTL
- [task-scheduler](cpp-mastery-roadmap/05-stage5/task-scheduler):
  Priority/delayed/repeating task scheduler
- [timer-wheel](cpp-mastery-roadmap/05-stage5/timer-wheel):
  O(1) tick-based timer scheduling
- [blocking-queue](cpp-mastery-roadmap/06-stage6/blocking-queue):
  Bounded MPMC queue with dual condition variables
- [lfu-cache](cpp-mastery-roadmap/07-stage7/lfu-cache):
  Least-frequently-used eviction with LRU tie-breaking
- [bloom-filter](cpp-mastery-roadmap/07-stage7/bloom-filter):
  Probabilistic membership with double hashing

</details>

<details>
<summary>Design patterns · Stages 8–27</summary>

#### Stages 8–27: Design Patterns

- [GoF 23 patterns](cpp-mastery-roadmap/00-overview.md#stage-8-projects-08-stage8):
  All 23 Gang-of-Four patterns + Specification
- **Command pattern variants**: command-history, command-logger, command-memento, command-router, command-snapshot, command-translator, command-validator
- **Observer pattern variants**: observer-bus, observer-buffer, observer-debouncer, observer-filter-chain, observer-mediator, observer-subscription, observer-throttler
- **Strategy pattern variants**: strategy-adapter, strategy-chain, strategy-combinator, strategy-decorator, strategy-evaluator, strategy-factory, strategy-pipeline, strategy-resolver
- [rate-limiter](cpp-mastery-roadmap/08-stage8/rate-limiter):
  Token bucket, fixed window, and sliding window algorithms

</details>

<details>
<summary>Architecture · Stages 28–31</summary>

#### Stages 28–31: Architecture Patterns

- [mvc-pattern](cpp-mastery-roadmap/28-stage28/mvc-pattern):
  Model-View-Controller architecture
- [repository-pattern](cpp-mastery-roadmap/28-stage28/repository-pattern):
  Data access abstraction
- [cqrs-pattern](cpp-mastery-roadmap/28-stage28/cqrs-pattern):
  Command Query Responsibility Segregation
- [event-sourcing](cpp-mastery-roadmap/29-stage29/event-sourcing):
  Event-based state management and replay
- [circuit-breaker](cpp-mastery-roadmap/29-stage29/circuit-breaker):
  Fault tolerance pattern
- [middleware-pipeline](cpp-mastery-roadmap/29-stage29/middleware-pipeline):
  Chained request/response processing
- [service-locator](cpp-mastery-roadmap/30-stage30/service-locator):
  Centralized service registry
- [unit-of-work](cpp-mastery-roadmap/30-stage30/unit-of-work):
  Transaction-like change tracking
- [active-record](cpp-mastery-roadmap/30-stage30/active-record):
  ORM pattern
- [type-object](cpp-mastery-roadmap/31-stage31/type-object):
  Runtime type system
- [delegation](cpp-mastery-roadmap/31-stage31/delegation):
  Behavior delegation
- [balking](cpp-mastery-roadmap/31-stage31/balking):
  Guard-check pattern

</details>

<details>
<summary>Concurrency · Stages 32–33</summary>

#### Stages 32–33: Concurrency Patterns

- [guarded-suspension](cpp-mastery-roadmap/32-stage32/guarded-suspension):
  Wait for condition before proceeding
- [producer-consumer](cpp-mastery-roadmap/32-stage32/producer-consumer):
  Bounded buffer with thread-safe push/pop
- [double-buffer](cpp-mastery-roadmap/32-stage32/double-buffer):
  Smooth data transition
- [read-write-lock](cpp-mastery-roadmap/33-stage33/read-write-lock):
  Shared/exclusive locking
- [lock-free-queue](cpp-mastery-roadmap/33-stage33/lock-free-queue):
  Wait-free queue
- [thread-pool-advanced](cpp-mastery-roadmap/33-stage33/thread-pool-advanced):
  Task-based thread pool with futures
- [actor-mailbox](cpp-mastery-roadmap/33-stage33/actor-mailbox):
  Bounded mailbox with a single-consumer actor loop

</details>

<details>
<summary>Idioms, memory, modern C++ · Stages 34–38</summary>

#### Stages 34–38: C++, Memory, Modern C++, Error, Testing

- [crtp-pattern](cpp-mastery-roadmap/34-stage34/crtp-pattern):
  Curiously Recurring Template Pattern
- [sfinae-pattern](cpp-mastery-roadmap/34-stage34/sfinae-pattern):
  Compile-time dispatch
- [varargs-pattern](cpp-mastery-roadmap/34-stage34/varargs-pattern):
  Variadic templates
- [memory-pool](cpp-mastery-roadmap/35-stage35/memory-pool):
  Pre-allocated block pool
- [arena-allocator](cpp-mastery-roadmap/35-stage35/arena-allocator):
  Bump allocator
- [slab-allocator](cpp-mastery-roadmap/35-stage35/slab-allocator):
  Size-classified cache
- [coroutine-pattern](cpp-mastery-roadmap/36-stage36/coroutine-pattern):
  C++20 coroutines
- [ranges-pattern](cpp-mastery-roadmap/36-stage36/ranges-pattern):
  Range pipelines
- [concepts-pattern](cpp-mastery-roadmap/36-stage36/concepts-pattern):
  C++20 Concepts
- [result-type](cpp-mastery-roadmap/37-stage37/result-type):
  Type-safe error handling
- [error-code](cpp-mastery-roadmap/37-stage37/error-code):
  Enum-based error reporting
- [expected-pattern](cpp-mastery-roadmap/37-stage37/expected-pattern):
  Value-or-error with monadic ops
- [mock-objects](cpp-mastery-roadmap/38-stage38/mock-objects):
  Test doubles
- [test-fixture](cpp-mastery-roadmap/38-stage38/test-fixture):
  Reusable test setup
- [parameterized-tests](cpp-mastery-roadmap/38-stage38/parameterized-tests):
  Data-driven tests
- [type-erasure](cpp-mastery-roadmap/34-stage34/type-erasure):
  Hand-rolled std::function-style wrapper (Concept/Holder)
- [allocation-tracker](cpp-mastery-roadmap/35-stage35/allocation-tracker):
  Process-wide allocation counters and counting allocator
- [error-category](cpp-mastery-roadmap/37-stage37/error-category):
  Custom std::error_code category mapped to std::errc
- [golden-file-testing](cpp-mastery-roadmap/38-stage38/golden-file-testing):
  Snapshot assertions with line diffs and UPDATE_GOLDEN flow

</details>

<details>
<summary>Content tools · Stage 39</summary>

#### Stage 39: Content Enhancement

- [markdown-parser](cpp-mastery-roadmap/39-stage39/markdown-parser):
  Block-level markdown parsing with inline link extraction
- [link-checker](cpp-mastery-roadmap/39-stage39/link-checker):
  Relative link validation with lexical path normalization
- [text-diff](cpp-mastery-roadmap/39-stage39/text-diff):
  LCS line diff with unified-style rendering

</details>

<details>
<summary>C++23 · Stage 40</summary>

#### Stage 40: C++23 Features

- [std-print](cpp-mastery-roadmap/40-stage40/std-print):
  Type-safe formatted output
- [deducing-this](cpp-mastery-roadmap/40-stage40/deducing-this):
  C++23 explicit object parameter
- [zip-range](cpp-mastery-roadmap/40-stage40/zip-range):
  Parallel iteration
- [generator-pipeline](cpp-mastery-roadmap/40-stage40/generator-pipeline):
  Lazy std::generator pipelines with early-exit propagation

</details>

<details>
<summary>Capstone · Stage 41</summary>

#### Stage 41: Capstone Project

- [mini-http-framework](cpp-mastery-roadmap/41-stage41/mini-http-framework):
  Complete HTTP framework combining 10 design patterns
- [http-router](cpp-mastery-roadmap/41-stage41/http-router):
  Method+path routing with :param extraction
- [template-engine](cpp-mastery-roadmap/41-stage41/template-engine):
  Mustache-like sections with context chaining

</details>

<details>
<summary>Performance · Stage 42</summary>

#### Stage 42: Performance Patterns

- [cache-friendly](cpp-mastery-roadmap/42-stage42/cache-friendly):
  AoS vs SoA data layout for cache performance
- [simd-pattern](cpp-mastery-roadmap/42-stage42/simd-pattern):
  Manual SIMD-style vectorization
- [memory-alignment](cpp-mastery-roadmap/42-stage42/memory-alignment):
  Cache-line alignment and aligned allocation

</details>

<details>
<summary>Toolchain · Stage 43</summary>

#### Stage 43: Toolchain Patterns

- [cmake-pattern](cpp-mastery-roadmap/43-stage43/cmake-pattern):
  Programmatic CMakeLists.txt generation
- [package-manager](cpp-mastery-roadmap/43-stage43/package-manager):
  Dependency resolution and package management
- [ci-cd-pattern](cpp-mastery-roadmap/43-stage43/ci-cd-pattern):
  Pipeline pattern for build/test/deploy workflows

</details>

### Featured systems project

- [tinyshell](tinyshell): a small Unix shell for learning process creation,
  file-descriptor redirection, pipelines, signal handling, and basic job
  control. It includes 41 unit tests, scripted end-to-end tests, and seven
  deliberately failing exercises. Read the [project README](tinyshell/README.md)
  and the [exercises](tinyshell/EXERCISES.md) before running it.

## How To Use This Repo

- **Read by topic** if you want a concise explanation of one C++ idea.
- **Read by roadmap** if you want a more structured learning path.
- **Use the pitfalls folder** as a review checklist when writing or reviewing code.
- **Jump between docs and examples** when you want the semantic explanation and the code sample together.
- **Build the projects** to practice applying concepts in real code.

## Building Projects

Most projects use CMake. To build and test any project:

```bash
cd cpp-mastery-roadmap/<stage>/<project>
cmake -S . -B build -DBUILD_TESTING=ON
cmake --build build
ctest --test-dir build --output-on-failure
```

Some projects require C++20 or C++23 — check the CMakeLists.txt for `CMAKE_CXX_STANDARD`.

## Project Philosophy

- One document should focus on one central idea.
- Content should stay concise, technically grounded, and reviewable.
- Explanation matters more than prescription.
- Ownership, lifetime, semantics, and tradeoffs matter more than folklore.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

Technical corrections, simplifications, better examples, and thoughtful
counterexamples are especially useful contributions.

## Community

- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Security Policy](SECURITY.md)
- [Support](SUPPORT.md)
- [Third-party notices](THIRD_PARTY_NOTICES.md)
