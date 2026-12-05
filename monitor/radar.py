"""monitor/radar.py — unmatched-token radar (novelty discovery, deterministic).

Buckles capitalized noun-phrases that are NOT covered by any tracked entity
name or alias into a raw candidate log. Purely surfaces candidates — it never
assigns family or fires flags. Association judgment stays human + pre-registered
(via store.review_novel_token → alias-table addition before any flag trusts it).

Cost: local text pass over fetched menus; no network, no quota.
"""
import re

# A candidate is a 1-4 word phrase adjacent to a price marker — strong
# menu-item signal (a drink list line is "Item — $16"). D81 (2026-11-21):
# CASE-INSENSITIVE — any initial letter case; all-lowercase menus (common
# in design-forward venues) must produce candidates too. Casing was a
# proxy for "menu item"; price-adjacency is the real signal.
PHRASE_NEAR_PRICE = re.compile(
    r'((?:(?>[A-Za-z][A-Za-z0-9\'&\-]{1,40})\s*){1,4})\s*[—\-–:]\s*\$\s?\d{1,3}(?:\.\d{2})?'
)
# fallback: phrase + price within ~6 words (no dash separator)
PHRASE_SPACED_PRICE = re.compile(
    r'((?:(?>[A-Za-z][A-Za-z0-9\'&\-]{1,40})\s*){1,4})\s+\$\s?\d{1,3}(?:\.\d{2})?'
)
# ignore phrases that are menu chrome / nav, not beverage items
CHROME = {
    'menu', 'menus', 'cocktail', 'cocktails', 'wine', 'beers', 'beer', 'spirits',
    'drinks', 'drink', 'appetizers', 'appetizer', 'entrees', 'entree', 'desserts',
    'dessert', 'main', 'mains', 'specials', 'happy hour', 'hours', 'location',
    'locations', 'about us', 'our story', 'contact us', 'gift cards', 'gift card',
    'events', 'party', 'private dining', 'reservations', 'reservation', 'order',
    'delivery', 'pickup', 'catering', 'frequently asked questions', 'faq', 'careers',
    'gallery', 'reviews', 'book now', 'join our team', 'sign up', 'login', 'cart',
    'checkout', 'search', 'home', 'new', 'view full', 'full menu', 'tasting menu',
    'chef', 'chefs', 'bar menu', 'dinner menu', 'lunch menu', 'brunch menu',
    'food menu', 'beverage menu', 'bottles', 'shots', 'specialty', 'signature',
    'house', 'the house', 'daily', 'seasonal', 'features', 'featured',
}
# word-level disallow: generic leads and junk tokens
LEAD_STOP = {
    'a', 'an', 'the', 'and', 'our', 'your', 'my', 'all', 'new', 'classic', 'build',
    'choose', 'try', 'add', 'with', 'of', 'for', 'to', 'on', 'at', 'by', 'in', 'from',
}
JUNK_WORD = re.compile(r'^[\$%\d&@#*]+$|^[a-z]$|http|www|\.com|\.net|©|™|®')
# R-A1/R-A2 (2026-11-28, capture-test noise): unit and time words never
# float, alone or as phrase tails — "oz", "ml", "pm", "am", "hr(s)", "min",
# "ct", "ea", "g/kg/lb". A phrase whose ONLY content is a number + unit
# ("1 oz", "7pm", "2 oz $4") is a portion/measure, not a drink.
UNIT_WORD = {
    'oz', 'ml', 'pm', 'am', 'hr', 'hrs', 'min', 'mins', 'g', 'kg', 'lb',
    'lbs', 'ct', 'ea', 'fl', 'ozs', 'l', 'gal', 'pt', 'qt',
}
# trailing unit tokens that mark a measure when ANY word is numeric
TIME_WORD = {'pm', 'am', 'hrs', 'hr', 'min', 'mins'}
# R-C2 (2026-11-28, capture-test noise): food/service words that show up
# price-adjacent on beverage menus but are never drink candidates. A phrase
# containing one is dropped UNLESS the phrase also carries a DRINK_CUE word
# (R-C3 — "Fish House Punch" keeps 'punch' and survives; "Cheese Plate"
# has no cue and is dropped). Word-membership, not substring.
FOOD_WORD = {
    'cheese', 'cheeses', 'cheeseplate', 'burger', 'burgers',
    'fries', 'salad', 'salads', 'sandwich', 'sandwiches', 'pizza', 'wings',
    'nachos', 'tacos', 'bruschetta', 'caprese', 'hummus', 'sliders',
    'steak', 'chicken', 'fish', 'shrimp', 'lobster', 'oysters', 'eggrolls',
    'springrolls', 'dumplings', 'bacon', 'sausage', 'meatballs', 'calamari',
    'crabcake', 'tarte', 'crostini', 'flatbread', 'quesadilla', 'burrito',
    'pretzel', 'popcorn', 'edamame', 'ceviche', 'guacamole', 'dip', 'dips',
    'soup', 'toast', 'biscuit', 'muffin', 'scone', 'croissant', 'cake',
    'cheesecake', 'brownie', 'cookie', 'gelato', 'sorbet', 'pie', 'tart',
    'dessert', 'desserts',
}
DRINK_CUE = {
    'punch', 'cocktail', 'martini', 'negroni', 'sour', 'fizz', 'toddy',
    'julep', 'smash', 'spritz', 'mule', 'toddy', 'old fashioned', 'daiquiri',
    'mai tai', 'hurricane', 'sidecar', 'sazerac', 'bloody', 'margarita',
    'mojito', 'paloma', 'manhattan', 'highball', 'cooler', 'tonic',
    'sangria', 'amaro', 'spritz', 'espresso', 'mezcal', 'whiskey', 'whisky',
    'vodka', 'gin', 'rum', 'tequila', 'vermouth', 'chartreuse', 'absinthe',
}


# R-E (2026-11-29, real-capture fix): short words that ARE legitimate drink
# names' language articles — "La Paloma", "El Diablo", "Le Vieux Carré".
# Anything not listed here and <3 chars is still rejected by R-A3.
SHORT_WORD_ALLOW = {
    'la', 'el', 'le', 'de', 'du', 'des', 'au', 'aux', 'un', 'une', 'en',
    'y', 'o', 'et', 'di', 'da', 'al',
}


def extract_novel_phrases(text, known_aliases):
    """Return list of (phrase, count) candidate tokens.

    D69: the caller passes known_aliases for OPTIONAL downstream filtering,
    but the ingest radar pass calls with an empty set — floats are
    ALIAS-BLIND by design (no tracked alias suppresses a candidate; noise is
    bounded by the K=15/M=5 review batch). The parameter is kept so the
    function stays usable for offline/scratch analyses that DO want
    suppression.
    """
    # visible text only, collapse whitespace
    visible = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', text, flags=re.S | re.I)
    visible = re.sub(r'<[^>]+>', ' ', visible)
    # R-B1/R-B2 (2026-11-28, capture-test noise): HTML entities create
    # space-free runs that defeat the phrase regexes and leak partial words
    # ("Moscow&nbsp;Mule" -> "Mule"). Decode the common menu entities to
    # real whitespace/punctuation BEFORE scanning — never match text with
    # invisible separators.
    visible = (visible.replace('&nbsp;', ' ').replace('&#160;', ' ')
               .replace('&emsp;', ' ').replace('&ensp;', ' ')
               .replace('&mdash;', '—').replace('&ndash;', '–')
               .replace('&amp;', '&').replace('&lt;', '<')
               .replace('&gt;', '>').replace('&quot;', '"')
               .replace('&#39;', "'").replace('&rsquo;', "'")
               .replace('&lsquo;', "'").replace('&ldquo;', '"')
               .replace('&rdquo;', '"'))
    visible = re.sub(r'\s+', ' ', visible)
    known = [a.lower() for a in known_aliases if a]

    hits = []
    for pat in (PHRASE_NEAR_PRICE, PHRASE_SPACED_PRICE):
        for m in pat.finditer(visible):
            phrase = re.sub(r'\s+', ' ', m.group(1)).strip().rstrip('.,:;')
            hits.append(phrase)

    # filter
    seen = {}
    for phrase in hits:
        words = [w for w in phrase.split() if w]
        if not words or len(words) > 4:
            continue
        if words[0].lower() in LEAD_STOP:
            continue
        low = phrase.lower()
        if low in CHROME:
            continue
        if any(JUNK_WORD.search(w) for w in words):
            continue
        # R-A1/R-A2: unit/time words never float — "oz", "ml", "pm", "am".
        # A phrase that IS a unit word, or contains one, is a measure, not a
        # drink ("1 oz — $3", "Happy Hour 4 pm $5", "500 ml $12"). Multi-word
        # phrases are dropped if they contain a unit word AND nothing but
        # numbers/units otherwise (e.g. "2 oz"); intermediate food-unit cases
        # ("Coconut Milk oz") are unusual enough to fall to CHROME/FOOD.
        lw = [w.lower() for w in words]
        if any(w in UNIT_WORD for w in lw):
            continue
        # R-A3: words shorter than 3 chars never float (was <2; "eg", "oz",
        # "am" sneaked through as standalone or joined phrases).
        # R-E (2026-11-29, real-capture fix): except LANGUAGE ARTICLES in
        # drink names — "La Paloma" ("la" = 2) was dropped by the blanket
        # rule. Allowlisted articles pass; all other short words still die.
        if any(len(w) < 3 and w.lower() not in SHORT_WORD_ALLOW
               for w in words):
            continue
        # R-C2/R-C3: food words dropped UNLESS a drink cue keeps the phrase
        # alive ("Fish House Punch" has 'punch'; "Cheese Plate" has none).
        if any(w in FOOD_WORD for w in lw) and \
                not any(_c in low for _c in DRINK_CUE):
            continue
        # covered by a tracked alias?
        # D73 (2026-11-21): WORD-BOUNDARY, not substring — the historical
        # 'k in low' suppressed 'gin' inside 'ginger', 'ale' inside 'nopales',
        # 'rum' inside 'crumble' (the ghost class fixed for hit annotations).
        # The caller today passes an empty set (alias-blind), but if any
        # future path feeds vocabulary/tombstones here, substring containment
        # would over-suppress short words ('black' blocking 'black manhattan').
        if any(re.search(r'(?<![a-z0-9])' + re.escape(k) + r'(?![a-z0-9])', low)
               for k in known if k):
            continue
        seen[phrase] = seen.get(phrase, 0) + 1

    return sorted(seen.items(), key=lambda kv: -kv[1])
