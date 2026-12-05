# Final deployment checks — December 4, 2026

## Tested release candidate

PR #26 merged at `e021dd0092a4df03dba80095d0d3195bd658b0d5`. A new remote clone and a separately extracted `git archive` ZIP were tested on macOS with Python 3.14.7. Each received its own new virtual environment and successful `pip install -r requirements.txt`. Resolved packages are recorded in `release_checks_2026-12-04/installed-dependencies.txt`; this is an observed environment, not a lockfile or guarantee of future dependency resolution.

Credentials from the separately delivered private document were loaded into each server's environment without printing or committing their values. Saved-data checks do not independently reauthenticate each provider; provider operation is evidenced by the separate December 4 live capture.

The documented default launch reached application startup but port 7861 was already occupied by an existing local process. It was not stopped. The same app was served via Uvicorn on loopback ports 7864 (clean clone) and 7865 (extracted ZIP). Evaluators may use the documented default when free; this is a local port-conflict adjustment, not a code change.

## Results

Both deployments passed all 17 recorded checks: baseline/December 1/December 4 history; newest tag; 18 pending candidates; 25 watched terms; flag counts 0/5/7; both saved reports; status for all three selections; audit availability; SQLite integrity; exactly two recorded capture attempts; and both frozen-store manifest hashes. See the JSON records in `release_checks_2026-12-04/`.

Visible Chrome checks:

- Clean clone: landing showed the December 4 Complete/frozen outcome; Trend Explorer rendered the saved December 4 report.
- Extracted ZIP: landing showed Complete/frozen; Capture & Refresh stayed on landing and visibly refused because 18 candidates remain; Operations displayed all systems nominal and 74/74 readable menus.
- Earlier source-copy Chrome checks verified baseline -> December 1 -> December 4 report selection, as recorded in the capture diagnostic. The deployment API checks separately verified all three selections in both new environments.

No new provider capture, report regeneration, queue disposition or watched-set mutation was performed. The operational deployment and original checkpoints were not used as test scratch stores. The earlier 45-test focused offline pass is recorded in the capture diagnostic; this deployment pass does not claim another Windows run or exhaustive browser/device testing.

## Package and inventory

The tested candidate ZIP was about 31.01 MB. The final archive is regenerated from the tagged revision after adding this record and the inventory. Those closing changes are documentation/inventory only; compare final application/data bytes with the tested candidate before delivery. The external ZIP checksum identifies the final archive; it cannot be embedded in the archive itself.

`FINAL_ARTIFACT_INVENTORY_2026-12-04.json` lists tracked file sizes and SHA-256 values, excluding only itself to avoid a recursive hash. It is the final inventory; the a6f413b keep-list remains historical. The release tag and final ZIP identify the exact submitted revision.

## Remaining limitations and evaluator state

Both original checkpoint sets are retained. The operational queue deliberately contains 18 candidates for evaluator interaction and must be resolved before a further capture. Saved report prose is not factually certified; examples and queue noise are disclosed in the December 4 diagnostic and README. Neither these checks nor the capture establishes empirical trend precision/recall.

Canvas upload and verification of the separate deck, MP4, private credentials document and individual peer evaluations remain the team's submission actions. No claim of Canvas submission is made here.
