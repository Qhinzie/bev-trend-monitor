"""monitor/textmatch.py — shared alias matcher (word-boundary, case-insensitive).

Single matching implementation used by the per-capture scanner, the baseline
calibration, and the baseline-frequency scans — consistency between baseline
and per-capture incidence is a hard requirement, and substring matching on
short canonical names is a false-positive factory ('port' matched 'import',
'Portland', 'airport' during calibration).

Rules:
- Every alias is matched as a word-boundary phrase, case-insensitive:
  \\b...\\b with re.escape — 'martini' matches 'martinis'? NO (boundary after
  'i'); the seed sets carry explicit plurals ('martinis', 'amari', ...) so
  boundaries are safe.
- The canonical name counts as a match ONLY if it is present in the entity's
  own alias list (load_aliases_default includes canonical in every set;
  promotions get canonical folded in by promote_novel_token). An entity whose
  canonical lacks word boundaries around it (e.g. 'port') must list explicit
  aliases ('tawny port', ...) instead.
"""
import re


def make_alias_pattern(aliases):
    """aliases: iterable of raw strings -> compiled regex (or None).

    Returns None if no usable aliases (caller then treats entity as
    non-matching rather than falling back to dangerous substring logic).
    """
    parts = []
    seen = set()
    for a in aliases or []:
        a = (a or '').strip()
        if not a or a.lower() in seen:
            continue
        seen.add(a.lower())
        parts.append(r'\b' + re.escape(a) + r'\b')
    if not parts:
        return None
    return re.compile('|'.join(parts), re.IGNORECASE)


def matches(pattern, text):
    """True if compiled pattern matches text (None pattern -> False)."""
    return bool(pattern and pattern.search(text))
