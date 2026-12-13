# Finding Vocabulary

Use these words consistently in reports, pull-request comments and agent
summaries.

| Severity | Meaning | Examples |
|---|---|---|
| `critical` | The tool observed a memory-safety or concurrency failure during execution. | ASan `heap-use-after-free`; TSan data race. |
| `error` | Compilation failed, or a checked process failed without a sanitizer diagnosis. | `error:` diagnostic; non-zero run. |
| `warning` | The tool ran successfully but reported a warning in the checked scope. | `-Wshadow`, `-Wconversion`, `-Wunused`. |
| `info` | A check was skipped, unavailable or not applicable; no defect is claimed. | header-only target; compiler lacks ASan. |

## Verdicts

| Verdict | Meaning |
|---|---|
| `healthy` | All requested checks that have a runtime surface ran and passed. |
| `static-only` | Compile/warning checks passed, but no runtime check could run. |
| `issues-found` | At least one new or unbaselined finding exists. |
| `known-issues` | Findings match the baseline; no new finding was introduced. |
| `no-changed-sources` | Changed-files mode was used and no C/C++ source changed. |
| `inconclusive` | A requested check could not be executed reliably, so no health claim is justified. |

Do not translate a verdict into a score. Do not call a `static-only` result
“safe”; it only means no runtime evidence was available.
