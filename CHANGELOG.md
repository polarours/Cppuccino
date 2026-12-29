# Changelog

Notable changes to Cppuccino. This file is the short, readable index for
readers and for stable references.

## [Unreleased]

### Added

- Added `agent-kit/`, a package of independent skills for agents working on
  C/C++ code: code-health audits, core C++ invariants, language boundaries,
  and build/test rules. The code-health skill includes a read-only compiler/
  sanitizer audit script and tests; it reports a check matrix and verdict,
  never a fabricated health score.
- The code-health audit now uses a CMake project's target graph for
  `compile`, `warnings` and `tests`, runs project tests under separate
  ASan/UBSan or TSan builds, and emits SARIF 2.1.0 for GitHub code scanning.
  It avoids false link/include findings from isolated per-file compiles.
- Code-health audits now support stable, line-independent baselines,
  `--new-only`, `--fail-on-new` and a `known-issues` verdict, so CI can gate
  on newly introduced findings without failing on accepted historical ones.
- `--changed-since REV` scopes an audit to changed working-tree sources,
  including untracked files, and reports `no-changed-sources` when nothing
  relevant changed.
- CMake project audits now support opt-in `clang-tidy` via the generated
  `compile_commands.json`, with project-local `.clang-tidy` configuration.
- `tidy` can run without CTest, and `--tidy-checks` lets a project replace the
  configured check set (for example `-*,bugprone-*`) instead of accepting all
  style diagnostics.
- Sanitizer detection now matches actual `ERROR`/`WARNING`/`runtime error`
  reports instead of prose that merely mentions a sanitizer; TSan findings
  now carry a real source line when one is available. A real data-race test
  guards both behaviors.
- The build workflow has an `agent-kit health` job that uploads SARIF to
  GitHub code scanning, and baselines record the compiler/toolchain identity.
- The docs search now filters result documents to the active interface
  language: English pages show English results, Chinese pages show Chinese
  results, and the visible result count follows the filter.
- Added a compact top-right language menu (English, 中文, 한국어, 日本語,
  Français) and a Light/Dark theme menu; Arcade and Retro are now secondary
  skins in that menu rather than three competing header buttons. Added
  Korean, Japanese and French entry pages as interface entry points while
  the article translations remain in progress.
- Added a bilingual `library/` collection: an annotated reading shelf with
  technical and philosophy/life books, plus a C++ ecosystem map of widely
  used projects and what each one teaches. The root README now carries an
  accuracy note and surfaces only the technical shelf; the full collection
  is linked from both READMEs and the documentation site.
- Deepened the object-model article (en + zh): separated standard guarantees
  from ABI/vtable implementation details, corrected slicing and virtual
  destructor claims, and added verified construction/destruction dispatch
  examples.
- Corrected the copy-elision article (en + zh): distinguished guaranteed
  prvalue initialization from optional NRVO, removed misleading `std::move`
  advice, and added verified examples with deleted copy/move operations.
- Rewrote the coroutine lifetime article (en + zh): separated the C++20
  coroutine state contract from borrow/view lifetime, corrected the lambda
  capture hazard, and added ASan-verified examples.
- Rewrote the `const` semantics article (en + zh): replaced the performance
  framing with type-level guarantees, added pointer/reference levels,
  mutable/thread-safety caveats, and `const_cast` undefined-behavior rules.
- Rewrote the RAII and exception-safety article (en + zh): separated
  deterministic destruction from rollback design, corrected the strong
  guarantee/commit pattern, and documented failure reporting in destructors.
- Rewrote the `noexcept` and move-operations article (en + zh): separated the
  exception contract from performance folklore, documented move-if-noexcept
  and conditional specifications, and added compile-checked examples.
- Rewrote the C++ memory-model article (en + zh): corrected the data-race
  definition, added happens-before/publication proofs, pointer-lifetime and
  CAS-loop examples, and standard references.
- Promoted `tinyshell` as a featured systems project in both READMEs,
  pointed exercise links at its `main` branch, documented its opt-in exercise
  contract in the agent kit, and added its default build to the health CI job.
- Added a browser-local Practice Zone at `/practice/`: project cartridges,
  per-lab progress, export/import JSON saves, and a tinyshell source ZIP that
  unlocks after all seven labs are checked. The project manifest is data-driven
  so future projects can be added without a new page.
- Community health files: [Code of Conduct](CODE_OF_CONDUCT.md),
  [Security Policy](SECURITY.md), [Support](SUPPORT.md), `CODEOWNERS`, and
  structured GitHub issue forms for bugs and feature requests.
- CI, documentation, Pages, and license badges at the top of both READMEs.
- `tools/run_all_checks.sh` now accepts combined flags, so
  `--full --sanitize` is one local command instead of two separate runs.
- `tools/fix_html_lang.py` rewrites the generated Chinese pages to
  `lang="zh-CN"`; `site-src/assets/lang.js` keeps the attribute correct during
  Material instant navigation. Every Play-mode language toggle now updates the
  document language as well as the visible text.
- Navigation now uses each article's real H1 instead of a lowercased filename,
  and groups the 70 concepts into Foundations / Modern C++ / Design Patterns /
  Architecture & Enterprise / Systems & Performance / Craft & Tooling. The 37
  pitfalls are grouped by failure family. A new top-level **Play** menu links
  Arcade, UB Camp, Proof Gate, and the Labs.
- `/lab/` is now an index as well as the Lifetime Timeline: four numbered cards
  link to the lifetime, iterator, data-race, and double-free experiments. The
  homepage label changed from `LIFETIME LAB` to `INTERACTIVE LABS`, and both
  READMEs link the Labs from the first screen.
- Every generated page now carries a short, page-specific meta description
  derived from its first paragraph. A Material `overrides/main.html` adds
  Open Graph and Twitter card tags, backed by a real 1200×630 branded social
  image. `robots.txt` points at the sitemap, and `404.html` gives lost readers
  a recovery path instead of a blank error.
- The site no longer requests Google Fonts. Inter, Space Grotesk and JetBrains
  Mono are self-hosted as small Latin WOFF2 subsets; Chinese text falls back to
  the reader's system CJK font. Material's `theme.font` is disabled so it
  cannot re-introduce the external request.
- Every GitHub Action is pinned by commit SHA, not a movable major tag.
  Dependabot now also watches `requirements-docs.txt`, the docs toolchain is
  locked to exact versions, and build/docs runs share a concurrency group so a
  new push cancels the previous run.
- The build shards use a persistent ccache, Pages caches pip downloads, and a
  new `coverage (tinyshell)` job publishes a gcovr XML report as a workflow
  artifact. `tools/check_tests.py` now rejects any project with fewer than
  three test functions; the four projects that had only two now cover empty
  input, unknown factories, handler replacement, and empty-buffer flushes.

### Fixed

- The English and Chinese Start Here pages had malformed template tokens
  (`{{DOCS}`), so the live pages showed literal placeholders instead of the
  repository counts. `tools/build_site.py` now fails the build if a known
  token is left unresolved.
- Documentation and Play pages reported `<html lang="en">` even when the
  reader selected Chinese. This is a WCAG language-of-page failure, not only
  an SEO detail.
- The runtime language correction decoded percent-encoded path segments, so a
  Chinese page such as `/docs/%E4%B8%AD%E6%96%87%E7%89%88/...` no longer flipped
  back to `lang="en"` after JavaScript started. `fix_html_lang.py --check
  --require 1` now fails the Pages build if the static correction stops
  finding Chinese pages.
- Build matrix jobs are named by their numeric shard id instead of the
  meaningless `shard Object`.
- Pushing a `v*` tag now creates a GitHub Release from the tag through
  `.github/workflows/release.yml`, using generated notes and the workflow token.
- The READMEs open with a real arcade screenshot and a 60-second entry path
  instead of repeating the statistics table. The launch copy lives under
  `docs/launch/` so it can be reused without turning the repository into a
  marketing page.
- Added `.editorconfig`, `.clang-format`, `.clang-tidy` and `CITATION.cff`, plus
  a single `CI` aggregator check so branch protection can require one stable
  job instead of every matrix shard.
- Added the bilingual **C++ Failure Atlas**: eight minimal broken/fixed pairs
  covering lifetime, iterator, race, ownership, bounds, `string_view`, virtual
  destruction and downcast failures. `tools/verify_failure_claims.py` compiles
  and runs every pair with the declared sanitizer, and the Build workflow now
  fails if a claim stops reproducing.
- Added a content-audit inventory (`docs/quality/content-audit.md`) generated
  by `tools/audit_content.py`, and rewrote the const-correctness,
  lvalue-reference, ownership/lifetime, undefined-behavior, data-race,
  iterator-invalidation, dangling-`string_view`, dangling-pointer,
  dangling-lambda-capture, returning-reference-to-local,
  reference-binding-rules, and rvalue-references articles with standard
  references, corrected `mutable`/lifetime guidance, a measured signed-overflow
  optimization, and explicit storage-duration, happens-before, invalidation,
  null-termination, use-after-free, temporary-lifetime-extension, and ownership
  trade-offs.

## [1.0.0] - 2026-11-25

### Changed

- The dangling-pointer pitfall (EN + ZH) now embeds the Lifetime Timeline lab
  inline. It is progressive enhancement: the article is complete without
  JavaScript, and the embedded instrument follows the page's theme and
  language.
- A canonical bilingual **terminology glossary** at `docs/i18n/terminology.md`,
  enforced by `tools/check_terminology.py` and published in the site nav. AI or
  human translations now share one vocabulary and update incrementally.
- Read mode now has a three-theme switcher in the header: **CAPPUCCINO**
  (the original warm palette), **ARCADE** (CRT dark with pixel headings),
  and **RETRO CLASSIC** (paper and copper). The choice is saved locally.

### Added

- A **Lifetime Timeline lab** at `/lab/`: a step-through, bilingual widget that
  shows an object dying and a reference becoming dangling, with a real ASan
  report in the failing scenario. It is a separate static page, so the
  documentation stays readable without JavaScript.
- Three more inline labs, each embedded in its EN + ZH pitfall article:
  `/lab/iterator/` (vector reallocation, `_GLIBCXX_DEBUG` singular-iterator
  abort), `/lab/race/` (lost update, real TSan report), and
  `/lab/double-free/` (second delete, real ASan double-free report). All three
  share the same embed/theme/language contract as the lifetime lab.
- A **UB Training Camp** at `/arcade/camp/`: a four-boss route through
  lifetime, containers, concurrency, and ownership. Each stop is
  read → reproduce → repair → prove, with links to the real pitfall article,
  runnable example, and boss fight. It reads the arcade's local progress and
  marks cleared bosses in place.
- The camp now tracks a four-step chain per boss: **READ → LAB → FIGHT →
  PROVE**. Camp article links carry `?camp=1`; the article's inline lab records
  READ when it mounts and LAB when the iframe loads, while the boss fight
  records FIGHT; PROVE is written only by passing the Proof Gate.
- A **Proof Gate** at `/arcade/camp/prove/`: three bilingual questions per boss
  (12 total), with explanations after each answer. A 3/3 pass writes
  `cppuccino-proof-v1`; the camp card only reaches PROVE / CLEARED after the
  gate is stamped. Passing all four reveals a four-stamp camp completion panel.
- Every boss page now has a **CAMP** link in the header and a **BACK TO CAMP**
  link beside the editor. After a win, the reader can return to the camp and
  see the card advance to PROVE / CLEARED without using the browser back button.
- The camp now shows a **NEXT STEP** strip derived from the same progress state:
  it points directly at the first missing READ / LAB / FIGHT / PROVE action.
  A completed camp switches it to a proof-review link.
- The arcade landing banner now shows live camp progress (`0 / 4 BOSSES`) and
  changes its CTA from **ENTER CAMP** to **CONTINUE CAMP** or **REVIEW CAMP**
  as proofs are stamped.
- A **Double Free boss fight** at `/arcade/boss/double-free/`: use the resource
  while it lives, release it once, and set the pointer to `nullptr`. A second
  `delete` triggers a real ASan `attempting double-free` report captured locally.
  This completes the four-boss UB set (lifetime / iterator / concurrency /
  ownership).
- A **Data Race boss fight** at `/arcade/boss/data-race/`: two threads execute
  your worker body; a bare shared increment triggers a real ThreadSanitizer
  report captured locally. Guarding the counter with `lock(m)` clears the boss.
  This completes the lifetime / iterator / concurrency UB trio.
- An **Iterator Invalidation boss fight** at `/arcade/boss/iterator-invalidation/`:
  the vector grows, your iterator becomes singular, and the debugger shows a
  real `-D_GLIBCXX_DEBUG` report captured locally. It appears as a Systems
  world challenge in the arcade.
- A **Dangling Pointer boss fight** at `/arcade/boss/`: a split-screen battle
  where the player writes a small C++ lifetime spell to control the hero.
  Wrong lifetimes trigger a glitch and a real `-fsanitize=address` report;
  clearing the boss feeds XP into the existing arcade progress.
- A **Play mode / arcade** at `/arcade/`: a level-select shell over the real
  articles, pitfalls, examples and tinyshell labs. Quests are generated from
  the repository by `tools/build_site.py`; progress lives only in the browser.
  Two switchable themes (ARCADE / RETRO CLASSIC) share one layout.
- A **documentation site** built from the existing Markdown by
  `tools/build_site.py` and MkDocs Material, deployed to GitHub Pages by the
  `Pages` workflow. No article is duplicated; the landing pages and nav are
  generated from the repository, and their numbers come from `check_stats.py`.
- A **devcontainer / GitHub Codespaces** environment: GCC 15, clang, CMake,
  Python and the C++ VS Code extensions, with a `postCreateCommand` that
  initialises the tinyshell submodule and checks the README statistics.
  "Start Here" and `CONTRIBUTING.md` link to it.
- A **Clang portability** CI job: the examples and document examples are
  compiled and run with `clang++` in addition to GCC. Code that only one
  compiler accepts is not good teaching material.
- This changelog.

### Fixed

- `examples/constexpr.cpp` called `std::sqrt` from a `constexpr` function,
  which GCC accepts as an extension and clang rejects. The squared distance
  is computed at compile time; the square root happens at run time.
- `check_examples.py` now recognises clang's "missing header" and "unsupported
  `-std=`" diagnostics, so an older toolchain skips those examples instead
  of failing the whole job. `check_warnings.py` shares those rules, so an
  older compiler missing a new standard-library header is not reported as
  a warning in our source. When the runner's compiler is older than GCC 15,
  C++23/26 examples are skipped outright — the modern toolchain job checks
  them instead of reporting a false source defect.
- `check_doc_examples.py` tolerates non-UTF-8 program output and no longer
  treats a compiler-dependent "expected segfault" as stale on clang: the
  article itself says the program may also appear to work. Compiler family
  is detected by name, so `g++-14` is still GCC (an earlier string compare
  wrongly treated it as clang and broke the sanitizer job).
- GitHub Actions upgraded to `actions/checkout@v7` and
  `actions/setup-python@v7` (Dependabot issues #1 and #2), removing the
  Node 20 deprecation warnings.

### Changed

- CI shard planning now uses the script's `--json` output, and apt installs
  use the correct `--no-install-recommends` flag.
