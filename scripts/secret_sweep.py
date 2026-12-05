#!/usr/bin/env python3
"""secret_sweep.py — confirm no secrets in files that would be committed.

Sweeps the repo working tree (excluding .git, .venv, corpus_seed data) for
credential patterns: real-looking API keys, app passwords, and key assignments
in tracked files. Exit 0 = clean.

Usage: python3 scripts/secret_sweep.py [--verbose]
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'.git', '.venv', 'venv', '__pycache__', 'corpus_seed', 'runtime'}
SKIP_FILES = {'.env', '.DS_Store'}

# patterns: real key shapes and suspicious assignments (envar reads are fine)
PATTERNS = [
    re.compile(r'(?i)(api[_-]?key|app[_-]?password|token|secret)\s*[:=]\s*[\'"]([A-Za-z0-9_\-]{16,})'),
    re.compile(r'\b(github_pat_|gho_|ghp_|sk-|AIza[a-zA-Z0-9_\-]{20,})\w+'),
    re.compile(r'\bAKIA[0-9A-Z]{16}\b'),
]


def walk():
    hits = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if fn in SKIP_FILES:
                continue
            path = os.path.join(dirpath, fn)
            try:
                with open(path, 'r', errors='ignore') as f:
                    content = f.read()
            except Exception:
                continue
            for i, line in enumerate(content.splitlines(), 1):
                if 'os.environ.get' in line or 'environ[' in line:
                    continue  # env reads are the intended pattern
                for pat in PATTERNS:
                    m = pat.search(line)
                    if m:
                        rel = os.path.relpath(path, ROOT)
                        hits.append((rel, i, m.group(0)[:40]))
                        break
    return hits


def main():
    verbose = '--verbose' in sys.argv
    hits = walk()
    if not hits:
        print('CLEAN: no credential patterns in tracked files')
        return 0
    for rel, line, snippet in hits:
        print(f'{rel}:{line}: {snippet}')
    print(f'\n{len(hits)} hit(s) — review before committing.')
    return 1


if __name__ == '__main__':
    sys.exit(main())
