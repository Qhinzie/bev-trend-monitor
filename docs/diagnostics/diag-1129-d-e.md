# Diagnostic captures diag-1129-d and diag-1129-e (the testing lead, 2026-11-29)

Two back-to-back captures from baseline, run as test passes on a scratch clone (never the shipped store), followed by a re-test of the report prompt fix `3ef137e`.

- **Code:** `astra_pass` `0ace1f7` + PR #7 (`8095f4a`), Python 3.11, own API keys.
- **Sequence:** capture d from baseline → queue cleared by review (25 decisions) → capture e (`--reports`) building on d.
- **Repo state:** untouched. The repo's `data/monitor.db` was never written or committed.

## Run summary

| | diag-1129-d | diag-1129-e |
|---|---|---|
| Exit | 0 (complete) | 0 (complete) |
| Duration | 28 min | 29 min |
| Menus | 72/74 (ANVIL, Sunken Harbor Club failed) | 72/74 (same two) |
| Bluesky / Media Cloud | 25/25 · 25/25 | 25/25 · 25/25 |
| Flags | tequila, vodka `saturating` (Denver only, 6/12 = 50%) · maple bourbon `emerging:bsky` (vol7 36 vs 7, vol30 64 vs 27) | Same three; maple bourbon fired on vol30 only (same-day captures, so vol7 has no gap) |
| Queue | 25 distinct (54 rows) · 1,278 ranked out | 25 distinct · 1,245 ranked out |
| Batch report | Generated afterwards (`--reports` omitted), ok | ok, 1,937 chars, prior = d |

## Review queue

**Capture d (25), all reviewed in the app:**
- **Dismissed (15):** france glass, italy glass, california glass, washington glass, oregon glass, spain, veneto, taiwan, washington, each, proof, select, year, envy, served with white rice
- **Added to vocab (10):** blanton's gold, buffalo trace, weller special reserve, taylor small batch, single barrel, small batch, lime juice, coconut, thai basil, vanilla
- Every decision was filed under category `other`. The app has no category control (issue #12, D5). Intended categories: brands, menu_descriptor_noise, mixers_ingredients.

**Capture e (25), not yet reviewed:** arnold, blackadder raw cask, brazil, cask strength, confit garlic bread crumbs, croix, dominican republic, england, fresno chili, guyana, holland, martinique, mexico, parmesan, pecorino, potato, puerto rico, rattray, sicily, sweden, tanos, taragonna, vegan, venezuela, wales. All are single-venue terms. Parmesan and pecorino are tombstoned in PR #9, which isn't merged yet.

**Ranked out:**
- The "ranked out" event counts include terms that are already tombstoned or reviewed. Excluding those, **715 distinct terms are outstanding** across both captures. They were exported to a CSV, which is with the back-end lead for the bulk vocabulary pass.
- Real drinks sit far down the ranking because each is on only one menu: sherry #71, asahi #116, frozen fruity margarita #294, house margarita #345, mini martini #442, smoked maple old fashioned #622.

## Reports

**With the old prompts (temperature 0.4):**
- Per-metro menu numbers are correct.
- But both reports say tequila and vodka are "fully saturated across every metro". Only Denver crossed 50%.
- Both say Bluesky "concentrates in Denver, LA, and Seattle". Bluesky has no metro data.
- Capture e's report is nearly a copy of d's, carried forward as the prior report (D78), mistakes included.

**Re-test with `3ef137e` (temperature 0.6), in capture order:**
- Capture d was regenerated first (no prior report).
- Then capture e, carrying forward d's new report.
- Each capture got a batch report plus 3 per-drink reports, all on the stored data with no new capture.

| Rule / check | Result |
|---|---|
| Channels are national | **Fixed** in all 8 reports. Bluesky/Media are described as national with no metro attached. |
| Flag scope | **Not fixed.** "widespread menu penetration across the monitored circuit", "steady menu dominance across six metros", "the combined footprint clears the system's saturation threshold", "Across every tracked market, the menu density validates the system's saturating designation". Only Denver crossed 50%. |
| Vary the shape across captures | **Not fixed.** 5 of e's 16 batch sentences are verbatim from d, including the whole 3-sentence takeaway. |
| Channel facts | **Wrong in both batches.** Tequila: "heavier Media Cloud coverage" / "news coverage runs heavier than routine social chatter", but Bluesky 49 > Media 41. |
| D85 wording | **Misread.** "Empty slots reflect unmeasured pulls rather than inventory gaps". The venues without the drink were measured; only failed fetches are unmeasured. |
| Calendar wording | "next week", "this week", "Week-Level Takeaway". The prompt itself asks for these ("what to watch next week", "week-level takeaway", `report.py` L338/L384), against contract Rule 1. |
| Unsupported claims | "operators are experimenting with niche finishes", "core spirits remain fully stocked", "convert to repeat orders", "Operators can rely on supply continuity" |

**Likely root cause:** the evidence string the LLM receives is `FLAGS ['saturating']`, with no scope. It also repeats the national Bluesky/Media counts on every city line:

```
Chicago: menu 4/10 | bluesky 50 | media 55
Denver: menu 6/12 | bluesky 50 | media 55
...
FLAGS ['saturating']
```

So the prompt says "national" while the data looks per-city, and nothing says the flag fired only in Denver. Suggested data-side fix: send the flag's scope (`saturating: Denver 6/12 = 50%`) and print the channels once as a national line.

## Other findings

- **The Bluesky count is capped at 50.** `ingest.py:300` makes a single search with `limit=50`, and 85 of 121 evidence rows are exactly 50. Reports compare it to Media Cloud as if it were volume ("Bluesky holding a slight edge").
- **Media Cloud counts are inflated for ambiguous names:** port 1,107 (shipping ports), manhattan 636 (the borough), cooler 287. Nothing is flagged from them today, but they would distort any media-led signal for these drinks.
- **Same-day captures add little.** The channel pulls are nearly identical, and the vol7 comparison has no gap to measure.

<details><summary>Capture d — batch report (old prompts)</summary>

**maple bourbon** | `emerging:bsky`
Its emerging:bsky gate fired — Bluesky volume rose at least 1.5x against the prior bucket from a non-zero base while baseline menus stayed below five — signals early traction before broad menu adoption. The signal concentrates in Denver, LA, and Seattle, where Bluesky mentions lead significantly over media stories. Menu presence remains low of the venues we track: Denver 1/12, LA 1/14, Seattle 1/13. Next week, watch whether the social surge drives menu updates in these markets or stays isolated to conversation.

**tequila** | `saturating`
Presence is widespread of the venues we track in Chicago, Denver, Houston, LA, NYC, and Seattle. Menu shares vary by metro: Chicago 3/10, Denver 6/12, Houston 5/12, LA 3/14, NYC 3/11, Seattle 4/13. Social and media channels show consistent activity across all regions. Next week, look for any menu contraction or shifts in channel balance as the category hits peak visibility.

**vodka** | `saturating`
Vodka also shows full penetration of the venues we track in Chicago, Denver, Houston, LA, NYC, and Seattle. Menu shares hold steady: Chicago 4/10, Denver 6/12, Houston 5/12, LA 5/14, NYC 3/11, Seattle 4/13. Media coverage runs slightly higher than social here, with consistent tone counts city-to-city. Tequila and vodka are both saturating, indicating stable staple status rather than active competition for new slots. Next week, track whether menu retention matches the current saturation level or if rotation occurs.

**Week Takeaway**
Maple bourbon is building social momentum without corresponding menu growth, pointing to an early-stage trend worth watching for conversion. Tequila and vodka maintain full saturation across all tracked metros, confirming no movement in these core categories. Prioritize checking the emerging social signal for maple bourbon against your local venue readiness.

</details>

<details><summary>Capture e — batch report (old prompts)</summary>

**maple bourbon** | `emerging:bsky`
Its emerging:bsky gate fired — Bluesky volume rose at least 1.5x against the previous non-overlapping bucket from a non-zero base — signals early traction while menu presence remains sparse. The signal concentrates in Denver, LA, and Seattle, where Bluesky mentions lead significantly over media stories. Menu presence is low of the venues we track: Denver 1/12, LA 1/14, Seattle 1/13. Next week, watch whether the social surge drives menu updates in these markets or stays isolated to conversation.

**tequila** | `saturating`
Presence is widespread of the venues we track in Chicago, Denver, Houston, LA, NYC, and Seattle. Menu shares vary by metro: Chicago 3/10, Denver 6/12, Houston 5/12, LA 3/14, NYC 3/11, Seattle 4/13. Social and media channels show consistent activity across all regions. Next week, look for any menu contraction or shifts in channel balance as the category hits peak visibility.

**vodka** | `saturating`
Vodka also shows full penetration of the venues we track in Chicago, Denver, Houston, LA, NYC, and Seattle. Menu shares hold steady: Chicago 4/10, Denver 6/12, Houston 5/12, LA 5/14, NYC 3/11, Seattle 4/13. Media coverage runs slightly higher than social here, with consistent tone counts city-to-city. Tequila and vodka are both saturating, indicating stable staple status rather than active competition for new slots. Next week, track whether menu retention matches the current saturation level or if rotation occurs.

**Week Takeaway**
Maple bourbon continues its emerging pattern: strong Bluesky conversation in Denver, LA, and Seattle has not yet translated into menu placement, keeping the signal in early traction. Tequila and vodka remain fully saturated across every metro, showing no shift in these staple categories. Focus attention on whether maple bourbon's social buzz converts to orders next week, while treating tequila and vodka as established fixtures.

</details>

<details><summary>Re-test 3ef137e — capture d batch report</summary>

**maple bourbon** | emerging:bsky — social volume rose >=1.5x against the previous non-overlapping 7-day or 30-day bucket, from a non-zero base. This flag marks an early-stage signal that fired because the drink sat on fewer than five tracked menus before the spike. Nationally, Bluesky led the conversation while media coverage stayed quiet. On the floor, the menu signal is still building across our panel: Denver 1/12, LA 1/14, and Seattle 1/13 of the venues we track. Next week, watch whether those placements climb toward the five-venue threshold while the social momentum holds.

**tequila** | saturating
At this stage, the flag indicates a spirit that has reached widespread menu penetration across the monitored circuit. The national channel split shows steady Bluesky activity paired with heavier Media Cloud coverage. Within our tracked venues, tequila sits firmly in established territory: Chicago 3/10, Denver 6/12, Houston 5/12, LA 3/14, NYC 3/11, and Seattle 4/13 of the venues we track. Look for any dip below current placement levels next week, as sustained saturation requires consistent bar-side adoption rather than one-off pours.

**vodka** | saturating
This category mirrors tequila’s position, holding firm at established menu density while carrying heavy national news coverage alongside routine social volume. Panel placement confirms the breadth: Chicago 4/10, Denver 6/12, Houston 5/12, LA 5/14, NYC 3/11, and Seattle 4/13 of the venues we track. Keep an eye on rotation rates next week; when a base spirit hits this level, the real shift comes from how quickly houses replace legacy SKUs rather than adding new ones.

**Week-Level Takeaway**
Social velocity pushed maple bourbon into early tracking while tequila and vodka maintained steady menu dominance across six metros. The signal suggests operators are experimenting with niche finishes even as core spirits remain fully stocked. Track whether the bourbon placements convert to repeat orders next week.
</details>

<details><summary>Re-test 3ef137e — capture e batch report (prior = new d)</summary>

**maple bourbon** | emerging:bsky — this gate fires when social volume rises at least 1.5x from a non-zero base while the drink sits on fewer than five menus before the spike. It marks an early-building phase where national Bluesky chatter led while media coverage stayed flat. The menu signal sits in Denver 1/12, LA 1/14, and Seattle 1/13 of the venues we track. Next week, watch whether those placements climb toward the five-venue threshold while the social momentum holds. If the chatter converts to repeat orders, the drink moves past early testing.

**tequila** | saturating. At this stage, the flag indicates a spirit that has reached widespread menu penetration across the monitored circuit, functioning as a standard pour rather than a trend. National news coverage runs heavier than routine social chatter, anchoring its presence. The menu signal sits in Chicago 3/10, Denver 6/12, Houston 5/12, LA 3/14, NYC 3/11, and Seattle 4/13 of the venues we track. Look for any dip below current placement levels next week, as sustained saturation requires consistent bar-side adoption rather than one-off pours.

**vodka** | saturating. This flag marks a base spirit that has locked in established menu density, operating as a reliable house staple rather than a seasonal push. Heavy national news coverage alongside routine social volume keeps the category visible without driving new placement. The menu signal sits in Chicago 4/10, Denver 6/12, Houston 5/12, LA 5/14, NYC 3/11, and Seattle 4/13 of the venues we track. Keep an eye on rotation rates next week; when a core spirit hits this level, the real shift comes from how quickly houses replace legacy SKUs rather than adding new ones.

**Week-Level Takeaway**
Social velocity pushed maple bourbon into early tracking while tequila and vodka maintained steady menu dominance across six metros. The signal suggests operators are experimenting with niche finishes even as core spirits remain fully stocked. Track whether the bourbon placements convert to repeat orders next week.
</details>

<details><summary>Re-test 3ef137e — capture d per-drink reports</summary>

**tequila**

For diag-1129-d, the engine sets the tequila flag as saturating. National conversation metrics hold steady on Bluesky and media channels at 49 and 41 hits respectively, carrying no geographic attribution. Actual menu presence, however, fractures distinctly across circuits among the venues we track.

Denver 6/12. Houston 5/12. Seattle 4/13. Chicago 3/10. LA 3/14. NYC 3/11. Each fraction maps directly to our curated panel; absent slots represent unmeasured pulls, not empty shelves. Placement breadth fluctuates independently by location, yet the combined footprint clears the system’s saturation threshold. Beverage teams should expect reliable inventory allocation, even as bar-level integration stays highly uneven.

**vodka**

Vodka carries the saturating classification this week. Chicago 4/10 of the venues we track feature the spirit on established backbars, anchoring the midwest corridor with steady shelf presence. Denver 6/12 of the venues we track push the saturation signal further west, reflecting tighter local alignment. Houston 5/12 of the venues we track extend that momentum southward, while LA 5/14 of the venues we track prove broader panels rarely fracture dense availability. Eastbound, NYC 3/11 of the venues we track sustain reliable pours despite rapid turnover, and Seattle 4/13 of the venues we track mirror the pacific baseline. 

Nationwide, Bluesky chatter anchors at 49 while media coverage sits at 55. These platform metrics operate strictly national, running parallel to the physical rollout without splitting by region. Across every tracked market, the menu density validates the system’s saturating designation.

**maple bourbon**

For diag-1129-d, national social chatter around maple bourbon registers 50 on Bluesky, while press coverage sits at 2. These channel metrics operate entirely nationwide, carrying no metro-specific weighting. Turning to physical menus, the curated panel shows isolated placements. Of the venues we track, Denver lists it at 1/12, LA carries it at 1/14, and Seattle offers it at 1/13. 

The monitoring engine has applied the flag emerging:bsky, reflecting the upfront digital conversation outpacing current shelf density. With just a single listing per surveyed cluster, the category is still building its footprint rather than achieving broad reach. The pattern points to early-stage momentum that requires more round-ups before crossing into sustained distribution.


</details>

<details><summary>Re-test 3ef137e — capture e per-drink reports</summary>

**tequila**

For tequila, the engine applies the saturating flag. National dialogue remains flat across communication channels, with Bluesky recording 49 hits and media tracking 41 signals; neither carries geographic detail. Within our curated circuit, menu penetration reinforces the saturation reading while display patterns split by region. Denver shows 6/12 of the venues we track carry the spirit, alongside Houston at 5/12 and Seattle at 4/13. Chicago lists 3/10, NYC 3/11, and LA 3/14. Empty slots reflect unmeasured pulls rather than inventory gaps. Operators can rely on supply continuity even as bar-level adoption drifts across markets.

**vodka**

Platform metrics climb to fifty on Bluesky and hold at fifty-five in media channels, operating strictly as national baselines that run parallel to physical inventory. Within this coverage band, vodka carries our saturating classification. The spirit’s footprint holds firm across our curated panel: Chicago 4/10 of the venues we track anchor the regional baseline, while Denver 6/12 of the venues we track push density further west. Southern traction rests at Houston 5/12 of the venues we track, and Los Angeles registers at LA 5/14 of the venues we track. Eastward, NYC 3/11 of the venues we track sustain steady pour-through amid turnover, and Seattle 4/13 of the venues we track mirror the pacific corridor. Menu placement across every tracked market validates the system’s saturating designation.

**maple bourbon**

Maple bourbon holds steady at the early-distribution stage. National social chatter registers 50 on Bluesky, with news coverage fixed at 2; both metrics operate entirely nationwide and do not map to specific markets. Physical placements remain sparse across our surveillance net. Of the venues we track, Denver lists it at 1/12, LA carries it at 1/14, and Seattle offers it at 1/13. 

The engine has applied the flag emerging:bsky, reflecting how upfront digital conversation currently outpaces physical shelf density. Because each surveyed cluster shows just a single mention, the category is climbing toward wider availability rather than enjoying entrenched placement. Sustained expansion will require deeper round-up integration before these isolated footprints consolidate into broader market penetration.

</details>
