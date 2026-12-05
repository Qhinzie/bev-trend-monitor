"""corpus_media_baselines.py — D32 batch: YoY media gate baselines for ALL tracked entities.

Pulls 2023-01..2025-12 monthly exact-phrase counts per entity (24 tokens),
anchor-verifies the backtest trio, writes media_baselines rows. Same machinery
as the elevation-contract backfill (monitor/media_gate.pull_token_series) —
the batch is the initial-24 application; future promotions call it per-token.

Cost: 24 calls at 2 req/min pacing (~15-18 min) — ~0.6% of weekly quota.
"""
import sys, pathlib, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import monitor.config as cfg
from monitor.store import Store
from monitor import events, media_gate
from monitor.media_gate import pull_token_series

def main():
    cfg.ensure_dirs()
    store = Store(cfg.STORE_PATH)
    events.bind(store)
    tokens = [e['entity'] for e in store.entities()]
    print(f'[media baselines] {len(tokens)} entities to backfill')
    done, skipped, failed = 0, 0, 0
    for i, tok in enumerate(tokens):
        series = pull_token_series(store, tok)
        if series is None:
            if tok in media_gate.ANCHORS:
                failed += 1
                print(f'  [{i+1}/{len(tokens)}] FAIL {tok}')
            else:
                skipped += 1
                print(f'  [{i+1}/{len(tokens)}] skip {tok} (pull returned None)')
        else:
            done += 1
            print(f'  [{i+1}/{len(tokens)}] ok {tok} ({len(series)} months)')
        time.sleep(35)   # 2 req/min pacing
    print(f'[media baselines] done={done} skipped={skipped} failed={failed}')
    store.close()

if __name__ == '__main__':
    main()
