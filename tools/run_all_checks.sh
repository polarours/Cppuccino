#!/usr/bin/env bash
# Run every repository check, in the same order the CI does.
#
# Usage:
#   tools/run_all_checks.sh                       # documentation checks only
#   tools/run_all_checks.sh --full                # also build and test every project
#   tools/run_all_checks.sh --sanitize            # also run every test under the sanitizers
#   tools/run_all_checks.sh --full --sanitize     # the full CI-equivalent run
#
# The documentation checks are fast enough to run before every commit. The
# full run builds and tests all projects, which takes a while. The sanitizer
# run builds everything a second time, so it is opt-in.

set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

FULL=0
SANITIZE=0
for arg in "$@"; do
    case "$arg" in
        --full) FULL=1 ;;
        --sanitize) SANITIZE=1 ;;
        -h|--help)
            sed -n '2,10p' "$0"
            exit 0
            ;;
        *)
            echo "unknown option: $arg" >&2
            echo "usage: $0 [--full] [--sanitize]" >&2
            exit 2
            ;;
    esac
done

FAILED=()

run() {
    local name="$1"
    shift
    echo ""
    echo "=============================================================="
    echo "== $name"
    echo "=============================================================="
    if "$@"; then
        echo "-- $name: OK"
    else
        echo "-- $name: FAILED"
        FAILED+=("$name")
    fi
}

run "documentation: language and bilingual parity" \
    python3 tools/check_docs.py

run "documentation: relative links" \
    python3 tools/check_links.py

run "documentation: examples compile and run" \
    python3 tools/check_doc_examples.py

run "failure atlas: every broken/fixed claim reproduces" \
    python3 tools/verify_failure_claims.py

run "examples: compile and run" \
    python3 tools/check_examples.py --run

run "statistics: the READMEs agree with the repository" \
    python3 tools/check_stats.py

run "terminology: bilingual docs use one vocabulary" \
    python3 tools/check_terminology.py

run "site: assembled pages have no broken links" \
    bash -c 'python3 tools/build_site.py >/dev/null && python3 tools/check_links.py .site'

run "agent-kit: code-health audit tests" \
    python3 -m unittest agent-kit/skills/cpp-code-health/tests/test_audit.py

run "projects: the READMEs agree with their twin and their build" \
    python3 tools/check_project_readmes.py

run "projects: the README examples compile" \
    python3 tools/check_readme_examples.py

run "the code: no warning the compiler did not expect" \
    python3 tools/check_warnings.py

run "articles: every one points at something runnable" \
    python3 tools/check_article_examples.py

run "projects: the tests call what they define and can report a failure" \
    python3 tools/check_tests.py

run "projects: no callback is called while a lock is held" \
    python3 tools/check_callback_under_lock.py

run "projects: no two of them use the same port" \
    python3 tools/check_test_ports.py

run "projects: every demo runs" \
    python3 tools/check_demos.py

run "roadmap: the two indexes describe the same thing" \
    python3 tools/check_overview_parity.py

if [ "$FULL" = "1" ]; then
    run "projects: configure, build and test" \
        python3 tools/build_all_projects.py
fi

if [ "$SANITIZE" = "1" ]; then
    run "projects: the tests under the sanitizers" \
        python3 tools/run_sanitizers.py
fi

echo ""
echo "=============================================================="
if [ ${#FAILED[@]} -eq 0 ]; then
    echo "all checks passed"
    exit 0
fi
echo "${#FAILED[@]} check(s) failed:"
for name in "${FAILED[@]}"; do
    echo "  - $name"
done
exit 1
