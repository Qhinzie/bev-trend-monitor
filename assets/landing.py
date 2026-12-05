"""assets/landing.py — the landing composition, ported verbatim from the
mockup's screen-land (origin/UI @ 2b794d6). §5e corrections applied: NO
'Data as of' eyebrow (5e.3), true hero copy (5e.4), agreed tagline (5e.5).

Splitting the hero card and the glassware floor into separate strings so
the real Gradio capture control (gr.Row #land_herocta) sits between them
in the DOM and is pulled up into the card's .herocta slot by CSS — the
mockup has the button inside the hero; Gradio components can't nest
inside gr.HTML, so the overlay is the faithful equivalent.
"""
LANDING_HERO = """
<div class="screen show" id="screen-land">
  <div class="wrap">
    <div class="hero landhero">
      <div class="landinner">
        <span class="eyebrow">Beverage Trend Monitor</span>
        <h1>What&rsquo;s <span class="grad">Trending</span> on Drink Menus?</h1>
        <p class="herosub">Reading drink lists, digital attention, and
        open-source media across major US metros to surface emerging
        beverage trends from measured evidence.</p>
        <div class="herocta" id="landHeroCta"></div>
        <p class="landtag">Beverage trend status across open-source, digital media and menus</p>
      </div>
    </div>
  </div>
</div>
"""

LANDING_FLOOR = """
<div class="landfloor">
  <span class="floorline"></span>
  <div class="flooricons" id="floorIconsLand">__FLOOR__</div>
</div>
"""

FLOOR_GLASS = """<svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5 h16"/><path d="M4 5 L12 15 M20 5 L12 15"/><path d="M12 15 V21"/><path d="M8 21 H16"/></svg>
<svg width="42" height="42" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M7 4 H17"/><path d="M9 4 V21"/><path d="M15 4 V21"/><path d="M8 14 H16"/></svg>
<svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M6 6 H18"/><path d="M6 6 C7 12 17 12 18 6"/><path d="M9 12 L11.6 20"/><path d="M15 12 L12.4 20"/><path d="M10 20 H14"/></svg>
<svg width="38" height="38" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M10 4 H14"/><path d="M10 4 C9.6 9 9 13 9.5 17.5 H14.5 C15 13 14.4 9 14 4"/><path d="M10.5 20.5 H13.5"/></svg>
<svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M6 7 H18"/><path d="M6 7 C6 13 18 13 18 7"/><path d="M12 13 V19"/><path d="M9 21 H15"/></svg>
<svg width="44" height="44" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M10.5 3 H13.5"/><path d="M10.5 3 V9 C8.5 10.5 8 15 8.5 21 H15.5 C16 15 15.5 10.5 13.5 9 V3"/><path d="M9 15.5 H15"/></svg>
<svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M8 5 H16"/><path d="M9 5 L8.5 20.5 H15.5 L16 5"/><path d="M9.5 16.5 H14.5"/></svg>
"""
