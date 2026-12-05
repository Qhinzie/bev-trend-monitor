"""monitor/baseline_channels.py — attention-channel baseline freeze.

Establishes the Bluesky + Media Cloud baseline windows per seeded token so
the first (and later) capture runs can compute deltas. Same bounded shape as
the per-capture pull; labeled tag='baseline' with pulled_at timestamps.

Usage: python -m monitor.baseline_channels
"""
import monitor.config as cfg
from monitor.store import Store, utcnow
from monitor.ingest import Ingester


def run():
    cfg.ensure_dirs()
    store = Store(cfg.STORE_PATH)
    from monitor import events
    events.bind(store)   # audit log: baseline pulls must leave events rows (fix 2026-11-18:
                         # previously unbound, so failures like tonic/tequila conn-resets
                         # went to stdout instead of the events table)
    if not store.entities():
        print('no entities seeded — run python -m monitor.seed first')
        store.close()
        return
    tokens = [e['entity'] for e in store.entities()]  # D69: NO slice (bounded count = watched set)
    print(f'[baseline channels] tokens={tokens}')
    ing = Ingester(store, 'baseline')

    bsky = ing.pull_bluesky_counts(tokens)
    for tok, n in bsky.items():
        store.set_channel_baseline(tok, 'bluesky', n, tag='baseline')
    print(f'  bluesky baseline: {bsky}')

    media = ing.pull_media_counts(tokens)
    for tok, n in media.items():
        store.set_channel_baseline(tok, 'media_cloud', n, tag='baseline')
    print(f'  media baseline:   {media}')

    store.freeze('baseline')  # re-freeze with channels anchored
    store.close()
    print('channel baselines frozen (tag=baseline)')


if __name__ == '__main__':
    run()
