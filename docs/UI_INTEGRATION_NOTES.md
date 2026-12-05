> **Artifact status — 2026-12-03:** Historical pre-integration gap report, not an outstanding status-bar defect list. The current UI has capture stage/outcome reporting; see updated_spec11.12.md §12 and CLOSEOUT_CHECKS_2026-12-01.md for tested scope.


**D79 in-flight render gap (folded in 2026-11-21 — from the UI check-in):**
the mockup currently has NO in-flight state: the Capture button never
greys out and the console shows idle only — the styled running/ETA
render exists in code but nothing triggers it. The engine side is
complete (lock file + PID liveness + exit 23 + our app grey-out), so
the mockup must render, to match: (1) button grey-out + "Capture in
progress…" while in flight, (2) the running console state with staged
ETA ("time remaining (estimate · pacing floor included)"), (3) the
exit-23 refusal surface ("capture REFUSED — already in flight").
The D80 exit-4 refusal IS already rendered correctly. (Engine-side
mirror fix: our app labels now read "Dismiss → tombstone (never
re-presented)" matching the mockup + D71.)
