# Changelog — jyotishraksa (formerly OpenJyotish)

All notable changes, newest first. Release tags: `vX.Y.Z`.

## Unreleased

### Added
- Daily, Monthly and Yearly Horoscope narratives end with **3 things to
  focus on** and **3 things to avoid** (put back to three if needed).
- Strengths: click any row in Shadbala, Bhava Bala, Vimsopaka, the
  Ashtakavarga tables, the Arudhas, Chara Karakas or Sahamas for an AI
  summary of it, with what the table measures (e.g. the BPHS Shadbala
  minimums) and the planet's or house's natal facts; saved with the
  profile.
- Transits → Transits and Transits → Chakras: an ✦ AI Summary of the
  current transits (houses, bindus, gochara, changes in the next 30 days,
  Saturn phase) and of the Sarvatobhadra vedhas struck by transits and the
  Kota Chakra; saved per day.
- Birth → Yogas: each yoga's AI summary ends with a **Prediction** for the
  next 12 months. Following the classical rule that a yoga acts in the
  periods of the planets forming it, the facts say whether the running
  dasa lords are forming planets, list the forming planets' Antardashas
  and Pratyantardashas starting in the window, and the slow transits over
  them. Only the summary is repaired; yoga summaries are saved per year.
- Birth → Varga: each AI summary ends with a **Prediction** for the next 12
  months. Dasas are read in the varga (where the running Mahadasha,
  Antardasha and Pratyantardasha lords sit from the varga Lagna and from
  the body, and the body's own periods starting in the window); transits
  are read in the D-1 (slow transits over the natal planet, or over the
  1st house for the Lagna). Varga summaries are saved per year.
- Birth → Planets: each planet's AI summary ends with a **Prediction** for
  the next 12 months, from timing facts only: how the running dasa lords
  relate to the planet (its own period, conjunct, aspecting, sign lord),
  its own Antardashas and Pratyantardashas starting in the window, the
  slow transits over its natal sign, its own transit through the houses
  with the gochara verdict, and its retrograde stations (the Lagna uses
  the 1st house's timing). As with Houses, only the summary is repaired
  and summaries are saved per year.
- Dashboard → TL;DR (last tab): the next 30 days as exactly three
  things to focus on and three to avoid, written by the AI from computed
  timing only: running dasas and any change in the window, each planet's
  transit house from the Moon and Lagna with its gochara verdict, sign
  changes and retrograde stations, Sade Sati, and the best and hardest
  days (Tara and Chandra Bala). Lists are put back to three if needed;
  saved with the profile per day.
- Birth → Houses: each house's AI summary ends with a **Prediction** for
  the next 12 months, built only from timing facts: which running
  Mahadasha/Antardasha/Pratyantardasha lords rule, occupy or aspect the
  house (and the next Antardasha if it starts in the window), when
  Jupiter, Saturn, Rahu and Ketu transit or aspect it, and its
  Sarvashtakavarga. Verify-and-repair checks the summary only (it would
  misread future transits); house summaries are now saved per year.
- Birth → Interpretation: ten more topics. Your Soul Planet (Atma Karaka,
  Karakamsa, Ishta Devata), Karmas Stored in Chakras (the modern tantric
  planet-chakra mapping, flagged as such), Panchang Reading (the five limbs
  at birth, vara counted from sunrise), Deities and Mantras, Past Life
  Reading (Ketu, 5th and 12th houses), Planets on Your Fingers (Hasta
  Samudrika plus the gemstone finger), Your Yearly Vedic Birthday (next
  Tithi Pravesha with its year lord, and the Tajaka solar return with
  Muntha), Ayurvedic Constitution Analysis (dosha tally from Lagna, its
  lord, the Moon and planets in the 1st; not medical advice), Amatya
  Karaka (Karma Planet) in D-1, D-9 and D-10, and Your Spirit Animal
  Reading (the birth nakshatra's yoni).
- Birth → Nakshatras (after Houses): the birth (Janma) nakshatra with its
  deity, symbol, seven-fold nature, gana/yoni/nadi, naming syllable and
  Shakti (Taittiriya Brahmana, as given by David Frawley), and an AI
  report with Current Nakshatra, Your Strengths, Your Weaknesses and Your
  Shakti, saved with the profile. The Birth tab bar now uses tighter
  padding and never shortens labels (scroll arrows if the window is too
  narrow).
- Birth → Interpretation (after Reading): eleven topic cards, each built
  from computed facts and written up by ✦ AI Reading, saved with the
  profile: Life Goals Analysis (purusharthas by house group), Your
  Dominant Energy (elements, modalities, strongest planet), Career
  (10th house, Amatya Karaka, D-10), Wealth (2nd/11th, Jupiter, wealth
  yogas), Planetary (placements and Shadbala), Aspects (graha drishti,
  mutual aspects, conjunctions), Relationships (7th house, Venus, Dara
  Karaka, Upapada), Favorable and Unfavorable Colors (BPHS planet colours
  by functional benefics per lagna, B.V. Raman), How the World Sees You
  (Lagna vs Arudha Lagna), Hidden Mind Patterns (Moon, 8th, 12th, Ketu)
  and Sacred Sounds (naming syllable, beeja mantras quoted exactly, Ishta
  and Palana Devata). The Reading widget now takes its topics from a
  subclass hook, so both tabs share it.
- Dasas → Reading: the running Vimshottari Mahadasha, Antardasha and
  Pratyantardasha (dates, lords' houses and lordships, the next
  Antardashas) and an AI reading of them with exactly 3 things to do and
  3 to avoid. Built only from the computed dasas, checked by verify-and-
  repair (a repair that drops a numbered item is put back to three), and
  saved with the profile per Mahadasha / Antardasha.
- Muhurta tasks: Product Launch / Opening a Shop, Business Formation /
  Incorporation, Travel / Journey (Yatra), Signing Contracts / Agreements
  and Property / Land Purchase (GUI and `muhurta --task`). Their rules use
  the standard nakshatra natures (Dhruva, Chara, Kshipra, Mridu), shubha
  tithis and weekdays, and fixed or movable lagnas as the texts prescribe.
- Birth → Planets and Birth → Houses: click a row for a short AI summary
  of that planet (or the Lagna) or house, built only from the computed
  placement, nakshatra, lordships, conjunctions and aspects (houses:
  sign, lord, occupants, aspects). Checked by verify-and-repair and saved
  with the profile.
- Birth → Varga (was Varga Charts): click a planet or the Lagna for a short
  AI summary of its placement in the chosen divisional chart, built only
  from the computed varga and natal placements (what the varga is read
  for, sign, house, dignity, sign lord, vargottama). Summaries are saved
  with the profile. The Yogas and Varga summaries share one panel
  (`jhora.ui.ai_summary_panel`).
- Birth Data → Compare: a "Compare with" menu of the other saved profiles.
  Picking one fills chart B from it (with its own sex, ayanamsa and nodes)
  and compares right away. "Manual entry" keeps typing B by hand.
- Chart & Varga → Yogas: click a yoga for a short AI summary under the
  table (how it forms here, what it brings, its strength, when it is
  felt), written only from the detected yoga and its planets'
  placements, with verify-and-repair on. Summaries are saved with the
  profile (and come back without a new AI call); an unsaved chart's
  summaries are saved when it is saved as a profile.
- Reports → Daily Planner is now **Daily Horoscope**, with a ✦ AI Narrative
  button like the Monthly and Yearly Horoscopes. The AI writes the chosen
  day from the computed facts only (day rating and why, Moon nakshatra and
  house, panchanga, best and avoid windows, running dasa, the week's
  ratings); narratives are saved per day to the profile.
- A + button beside PROFILES in the sidebar starts a new profile: a
  blank Birth Data form with nothing selected, ready for Save Profile.
- Chart Reading page: nine topic cards for the profile selected in the sidebar
  (Personality/Lagna, True Essence/Moon, External Persona/Sun, Karmic
  Blueprint/Rahu-Ketu, then Mars, Mercury, Venus, Jupiter, Saturn). Each
  opens the placements (sign, whole-sign house, nakshatra, dignity,
  lordship) and a reading built from the standard meanings, plus an
  optional AI reading (verify-and-repair on) saved to the profile.
- `codex-cli` AI provider: runs the local OpenAI Codex CLI
  (`codex exec`) with your existing Codex login, in a read-only sandbox
  in an empty temp folder. Works in AI Chat, AI Teacher, the report
  narratives and `--provider codex-cli` on the CLI. CLI providers now
  share a small registry (`jhora.ai.cli_providers`).

### Fixed
- Birth → Chart natal panel: tithi 15 of the bright half now reads Purnima
  and tithi 30 Amavasya (they were swapped), and Vedic Day is right (it
  showed the day before, e.g. Friday for a Saturday birth) and counts
  from sunrise. Both come from the same birth Panchang as Interpretation.

### Changed
- Project links point to the renamed repository, github.com/dharmaraksa/jyotishraksa (the AI guide stays on the upstream wiki).
- The app is renamed **jyotishraksa** (formerly OpenJyotish), all
  lowercase: window titles and sidebar, reports, CLI help, the
  `jyotishraksa` command (`openjyotish` is kept as an alias), the Python
  distribution name, the PyInstaller bundle (`jyotishraksa.app`,
  `com.jyotishraksa.app`, GUI binary `jyotishraksa-gui`, CLI
  `jyotishraksa` on every platform) and the release artifacts. The
  per-user data folder moves from `OpenJyotish` (or `JyotishRaksa`) to
  `jyotishraksa` on first start, database, ephemeris and books included;
  if it cannot be moved the old folder keeps being used. The internal
  `jhora` package, the primers' authorship credit and the JSON-LD
  vocabulary are unchanged.
- Dasas → Reading is the first Dasas tab.
- Muhurta starts at the current location set on Dashboard → Daily
  Horoscope (city, coordinates, time zone), falling back to the profile's
  place; every Muhurta table (Find, Choghadiya, Hora, Adjuncts) starts
  with a Date column.
- Matchmaking: the girl is the current chart and the boy is picked from
  the saved profiles (with each profile's own settings).
- Prompts: the instruction section is never truncated, even on a tiny
  context budget (as its docstring always promised).
- Wheel moved from Birth to Transits (after the Transits tab).
- Muhurta → Muhurta is now the first tab of the Muhurta page.
- Remedies moved from Muhurta to Birth (after Yogas). Marriage remedies now
  take a partner picked from the saved profiles (built with its own sex,
  ayanamsa and nodes) instead of typed date, time and place.
- Dashboard → Dashboard moved to Transits → Upcoming, the first Transits tab.
- Muhurta → Muhurta takes its timezone and place from the current profile
  (the calculated chart) and starts at today's date and time, instead of
  the startup example's birth data.
- Muhurta → Muhurta has a City search (Find) that fills its timezone,
  latitude and longitude, like the Birth form's.
- The Special sidebar item is now called Muhurta (same tabs).
- On start the app opens the Dashboard with the last profile used (or the
  first) when there are saved profiles, and the Birth form when there
  are none.
- Birth → Chart View is now Chart, and Compare is the last Birth tab.
- Strengths moved from the sidebar to a Strengths tab on Birth (after
  Varga), keeping its Shadbala, Arudha & Karaka and Ashtakavarga sub-tabs.
- The rule-based reading moved from Birth → Reading to the bottom of the
  Birth tab, headed "Reading" (drag the divider to resize). Birth →
  Reading now holds only the Birth Chart cards.
- The Birth Data sidebar item and its first tab are now called Birth.
- Ephemeris moved from Tools to Settings (after AI and Knowledge); the
  Tools sidebar item is gone.
- Wheel moved from the sidebar to the last tab of Birth Data.
- Chart Reading → Birth Chart moved to the top of Birth Data → Reading,
  above the rule-based reading (drag the divider to resize). The Chart
  Reading sidebar item is gone.
- The Knowledge tab moved from AI & Learn to Settings (next to AI).
- Chart & Varga merged into Birth Data: its tabs (Chart View, Compare,
  Planets, Houses & Chalit, Varga Charts, Yogas) follow Birth Data and
  Reading. Calculate lands on the Chart View tab.
- Reports merged into Dashboard, now the first sidebar item (above Birth
  Data). Its tabs are Daily Horoscope, Monthly Horoscope, Yearly Horoscope
  and the chart overview (Dashboard) last. The app still opens on Birth
  Data, since nothing is calculated at launch.
- The rule-based Reading moved from AI & Learn to a Reading tab on the
  Birth Data page (next to the birth form).
- The Reading tab writes the reading automatically when a chart is
  calculated or a profile is picked. The Style menu (concise and detailed
  gave the same text) and the Generate Reading button are gone.
- The Marriage profile type is now Partnership, covering business
  partnerships and marriages (chart moment: solemnization or signing).
  Saved Marriage profiles become Partnerships automatically. Each type
  now has a short description in the Type selector's tooltip.
- Claude Code (`claude-cli`) is the default AI provider in Settings → AI
  and for `ai`, `teach` and `mundane --ai` (was `ollama`). Pick a local
  provider or pass `--provider ollama` to stay offline.
- Settings → AI remembers the chosen provider, model, URL, Prefer model,
  Context and Temperature across restarts.
- Python 3.15 is the default: `.python-version` pins it for `uv sync`,
  and CI, the Linux binaries and the PyPI publish use it. CI also runs
  the suite on 3.11, the oldest supported version (`requires-python`
  stays `>=3.11`).
- The project uses [uv](https://docs.astral.sh/uv/): `uv sync` sets up
  `.venv` from the committed `uv.lock`, `uv run openjyotish gui` (or
  `./run.sh`) launches the app, and `uv run pytest` runs the tests
  (pytest now lives in a `dev` dependency group). CI, the Linux binary
  build and the PyPI publish run through uv.

### Removed
- AI & Learn (the AI Chat and AI Teacher tabs) is removed from the app.
  The `ai` and `teach` commands still work, and Settings → AI still sets
  the provider for every AI feature.
- Windows builds and instructions: the Inno Setup installer, the
  portable zip, the Windows source zip (`release.yml`,
  `make_release.sh`) and `install.bat` / `run.bat`. Releases ship Linux
  binaries (`.deb`, `.tar.gz`); the binaries workflow now creates the
  GitHub release itself.
- `install.sh` and `requirements.txt` (replaced by `uv sync` and
  `uv.lock`).
- The terminal UI (`openjyotish tui`, `src/jhora/tui/`) and its
  `prompt_toolkit` dependency; the Windows installer no longer adds an
  "OpenJyotish TUI" Start Menu entry. The CLI and GUI are unchanged.

## v1.12.0 — 2026-11-04

### Added
- Transit search: new `transit-search` CLI command answers "when"
  questions — planet in a house from Moon/lagna, Parashara aspects on
  a natal planet, Saturn Sade-Sati/dhaiya windows, sign ingresses —
  over a date window with day-precision boundaries (retrograde
  re-entries as separate intervals). New `transit_search` JSON
  section (32 total) with Saturn periods ±8y plus a serializer for
  arbitrary queries.

### Fixed
- Knowledge refresh: edited primers now reach installed DBs (content
  hash per book; changed text replaces, FTS refreshes, stale embedding
  chunks drop). Schema migrates to v2; existing user data untouched.
- Test isolation: the suite runs against throwaway databases — the
  repo DB is byte-identical before/after, and the embeddings
  in-suite flake is fixed as a side effect (shared-state pollution).
- Seed/working split: the repo tracks read-only `data/jhora.seed.db`
  (schema + cities); first run copies it to gitignored
  `data/jhora.db`. The tracked file never churns again.
- Primer 3 worked example: the verbatim yoga quote is regenerated from
  the detector (the Mercury–Saturn Raja Yoga, Adhi and Paasa were
  missing since #279) and the prose in primers 3 and 10 is corrected
  (two strong Raja Yogas; no Moon–Ketu conjunction). A new train-data
  test fails whenever a primer's verbatim quote drifts from
  `detect_all` (#285).
- Windows upgrades installed over the old folder, leaving stale
  files behind (v1.10.0's ghost `openjyotish.exe`, old Qt DLLs) —
  mixed trees render a half-styled window. The installer now wipes
  `{app}` first (user data lives in %APPDATA%, never there). If your
  window looks half-white, uninstall fully and reinstall fresh.

## v1.11.0 — 2026-11-03

### Fixed
- Yoga doctrine wave (external issues #284, #288–#293, #298, contributor
  out of time): Raja Yoga via conjunction or mutual 7th aspect graded
  medium; Viparita is placement-based (Harsha/Sarala/Vimala); Amala
  needs Jupiter/Venus/Mercury in the 10th; Kala Sarpa reported for both
  arcs (Amrita named); flanking yogas and Kemadruma exclude luminaries
  and nodes; dignities use natural friend/enemy (Vimsopaka inimical
  scores quarter); Kuja Dosha cancelled by exalted Mars and whole-sign
  Jupiter conjunction; PD-library test uses a fixed book. Primers 1/3/4/6/10
  and the Gandhi retrospective updated to match the detector.


## v1.10.2 — 2026-09-26

### Fixed
- Release process: the new fail-fast block in the release workflow
  shipped with broken indentation, so the v1.10.1 release job failed
  and that tag carries no release assets — it is superseded by this
  version (code is otherwise identical). The embedded workflow
  Python is now covered by a compile regression test, so a syntax
  error there can never reach tag day again.

## v1.10.1 — 2026-09-26

### Fixed
- Windows frozen apps were a single binary: the filesystem is
  case-insensitive, so the CLI (`openjyotish`) overwrote the GUI
  (`OpenJyotish`) in the bundle — v1.10.0 shipped a CLI binary as
  `OpenJyotish.exe` (GUI icon opened a terminal, portable zip had no
  CLI). The frozen CLI is now `openjyotish-cli.exe` on Windows
  (Start Menu TUI entry and docs updated); CI asserts both exes
  exist in dist and inside the portable zip, with a case-sensitive
  match.
- Houses & Chalit tab: the cusp table and the Chalit table were
  stacked and both cut off. Chalit (with its label, Varga and Bhava
  selectors) moved into a right-hand panel; both tables full height
  with widths pinned. The cusp table finally gets a title.
- Ashtakavarga tab: same stacked-table squeeze as Arudha — BAV,
  Sodhya Pinda and Kakshya are now side-by-side vertical panels
  (Tradition selector stays on top, Kakshya planet selector moved
  into its panel header), each full height with width pinned.
- Arudha & Karaka tab: the four tables were stacked vertically and
  starved each other of height. They are now side-by-side vertical
  panels, each full tab height with its width pinned to its content
  (the tab scrolls horizontally on narrow windows).

### Added
- Windows portable build: every release now ships
  `OpenJyotish-<ver>-Windows-portable.zip` (frozen folder, exe
  included, no Python needed) alongside the Setup.exe.

### Fixed
- Windows source zip: `download_ephe.py` was missing from the
  package so the ephemeris auto-download always failed; it is
  packed again.
- `install.bat` crashed with `. was unexpected` on some locales:
  a parenthesis in an `echo` line inside an `if` block broke
  cmd.exe parsing; reworded.
- Windows installer: bundle the wheel glyph fonts (frozen app had
  none); Start Menu gets GUI + TUI icons, the TUI opening in a
  persistent console instead of flashing and closing.
- Calendar tab freezes (4.5s per click with adjuncts on): the month
  grid always uses the cheap sweep; Durmuhurta/Varjya compute lazily
  for the selected day only (~0.15s).

## v1.10.0 — 2026-09-25

### Added
- Wheel annotations (LUNA grammar): inline degree + retro marks,
  Ascendant degree on the lagna line, click-to-select with hub
  readout (sign/house/dignity/state).
- Dashboard fills out: Yoga/Karana/sunrise/sunset today, next Dasa
  Sandhi, Watchouts (marana/combust/gandanta), next solar ingress —
  one line each, no scrolling.

### Changed
- Dasa entry chart is a real table (summary + Planet/Natal/Entry/
  Moved rows) instead of monospace text.

### Fixed
- Points single-table sub-tabs (Upagrahas, Sphutas, Special) no
  longer cap table height — all rows visible.
- Points sub-tabs: section labels no longer absorb layout space —
  tables sit directly under their headings.
- Wheel font vendored as TTF (was WOFF2): Qt on Windows renders via
  DirectWrite, which cannot create a face from WOFF2 data. Same
  glyphs, no more font errors.
- `install.bat` verifies the `openjyotish` console script exists and
  retries without build isolation instead of failing silently.

### Changed
- Points Learning sub-tab lays its four tables side by side with
  weighted widths; Marana longitude header shortened to fit.
- Points Omens sub-tab lays its three tables side by side; drishti
  houses read ascending.
- Dasa tab: entry-chart report sits beside the running-branch table
  instead of in a full-width strip below it.

### Fixed
- Tajaka tab: all seven tables size to content (shared fit helper)
  and the tab scrolls; Find Tajaka no longer shows one-row slits.
- Chakra grid enlarged (80px cells, bold glyphs, rebalanced split)
  so full nakshatra names render.
- Dasa tab readability: high-contrast bar labels (luminance switch,
  system fonts), dynamic timeline height (no clipped rows), scrollable
  tab with a taller period tree; click-to-expand AD rows mapped
  correctly. Running-branch table and entry output size to content.
- Tables size columns to content (`ResizeToContents`) instead of
  stretching the last column across the page.
- Theme audit: BAV scroll viewport, calendar header strip and table
  corner buttons painted light — all now follow the dark theme.
  Screenshot-swept every page.
- Tab labels with `&` rendered as mnemonics (e.g. `Tajaka_TP`);
  escaped across all tab bars.
- Points tab split into sub-tabs (Upagrahas, Sphutas, Special,
  Maitri, Learning, Omens) — the eleven stacked tables were
  unusable; scroll areas use the theme background.

## v1.9.0 — 2026-09-25

### Added
- Wheel rulers and numbers (AstroChart grammar): 5° ruler ticks,
  degree numerals beside every glyph, whole-sign house numbers,
  sign divider lines.

### Changed
- GUI: birth-data inputs moved off the persistent rail onto their own
  Birth Data page (form + confirmation chart); every other page is now
  full-width. Calculate lands on Chart View.

### Added
- Wheel settings panel: zoom knob (crisp vector scaling), layer
  toggles (drishti/nodes/transits/sign colors), transit-date scrubber
  with Now reset. Hover any glyph for its dignity, state and house.
- Circular bi-wheel chart (sidebar Wheel section): natal + transit
  rings, Lagna-left, bundled OFL glyph fonts (Zodiac Free + Noto
  Symbols 2, no system fonts), decluttered labels with leader ticks,
  semantic colors, drishti/nodes/transit toggles.
- Drishti surfaces on the existing aspect engine (give/receive/point
  views, SJC node trines): CLI `drishti` (56 commands), Points tab
  table, `aspects` in JSON planets.
- Dasa Sandhi (10% rule, most-used reading): junction windows in CLI
  `dasa-sandhi` (55 commands, `--system`), the GUI dasa text and the
  JSON dasa block. Chidra-dasha (final bhukti) rides along: `--chidra`
  flag, GUI lines, `dasa.chidra`.
- Asta-Udaya: Venus/Jupiter combust + rising windows per year (daily
  elongation scan, ±1 day) — CLI `asta-udaya` (54 commands), Mundane
  tab table. Annual data stays out of the natal JSON.
- Avakahada birth identity (108-syllable nama table, gana/yoni/nadi
  off the shared tables): new CLI `avakahada` (53 commands), Points
  tab table, folded into JSON `omens` (still 31 sections).
- Birth omens: Ganda Moola nakshatras (Moon + lagna) and Vishti
  karana — CLI `chart` footer, Points tab table, JSON `omens`
  section (31). Lagna row now carries its Gnd flag in chart/GUI.
- Argala (Jaimini 1-1-5/10): primary/virodha pairs, strict-majority
  rule, trikona secondary, visesha, Ketu mirror — new CLI `argala`
  (52 commands), Points tab table, JSON `argala` section (30).
- Graha Yuddha: five-planet wars inside 1° (Venus exception, then
  northern latitude, disc tiebreak) — CLI `chart` footer, Points tab
  table, new JSON `yuddha` section (29 sections).
- Avasthas (Balaadi set, odd/even bands) in CLI `chart`, the GUI
  planet table and JSON.
- Gandanta: water-fire junction zones flagged in CLI `chart` (Gnd
  column), the GUI planet table and JSON (per planet + lagna).
- Combustion (Asta): per-planet orbs (Mercury/Venus retro-aware),
  flagged in CLI `chart`, the GUI planet table and the JSON planets
  block.
- GUI learning sections on the Points tab: Marana Karaka Sthana
  table and Vaiseshikamsa ranks (scores shown alongside).

### Fixed
- Marana Karaka Sthana drops the Ketu assignment (Jataka Parijata
  17.34-36 lists eight planets; Ketu carries no classical MKS).
- GUI Compare view (Chart & Varga page): second birth-data form with
  Copy-from-A, two charts side by side in a splitter, A side mirroring
  the main chart; Packed toggle and chart style apply to both.
- GUI monthly Calendar tab (Special Topics page): 7x6 panchanga grid
  (tithi + nakshatra per day, today highlighted), prev/next + month/
  year navigation, place fields synced from birth data, click-a-day
  detail (limbs, sunrise/sunset, Rahu/Gulika/Yama, optional
  Durmuhurta/Varjya adjuncts).
- GUI Chakras tab (Transits & Tajaka page): interactive 9x9
  Sarvatobhadra grid with Janma-nakshatra reference, vedha table,
  Kota Chakra summary and a current-transit overlay.
- Buddhi Gati dasa (Agni Purana tradition): chart-read MD order swept
  from the 4th from lagna, descending-longitude planets, count years
  ± dignity, configurable base varga (`dasa ... buddhi-gati
  --buddhi-gati-varga D-9`); CLI/TUI/GUI/JSON wired.
- Naabhasa yogas, all 32 (P.V.R. Rao ch. 11.5): Asraya, Dala, Akriti,
  Sankhya (fallback-only per doctrine) — flowing into detect_all and
  every yoga surface.

## v1.8.1 — 2026-09-24

### Fixed
- Windows installer build: the frozen CLI is built as `openjyotish`
  again (the rename missed the PyInstaller spec, pointing smoke and the
  installer shortcut at an unbuilt file); smoke hardens with a dist
  listing, `--version` probe and timeout. Debian ships both
  `openjyotish` and `jhora` symlinks.

## v1.8.0 — 2026-09-24

### Added
- GUI Points & Maitri tab (Upagrahas, Sphutas, Special Points, Maitri
  matrix) + `upagrahas` CLI + Vargottama column on the Varga tab.
- Graha Maitri (`maitri` CLI): Naisargika (asymmetric BPHS tables),
  Tatkalika and Panchadha compound tables with scores.
- Sripati bhava option for chalit (`chart --chalit --bhava-method
  sripati`, GUI Houses combo); default behavior unchanged. Sripati
  spans now live in `calc/chalit.py` (single source).
- Tajaka yogas (P.V.R. Rao ch. 29.2, worked numbers as tests): Ithasala
  (Vartamaana/Poorna/Bhavishya, retrograde-aware), Eesarpha, Nakta,
  Yamaya, Manahoo, Kamboola, Radda, Ishkavala, Induvara, Khallasara —
  on the `tajaka` CLI and the GUI Tajaka tab.
- D-60 Shashtiamsa start (count forward from the sign, P.V.R. Rao
  ch. 6.2.20, Jupiter-in-Sg worked example).
- Classical varga starts for D-5, D-6, D-8, D-11 (P.V.R. Rao ch. 6.2,
  pinned on his worked examples) plus the Raman anti-zodiacal D-11
  variant. Remaining unsourced levels unchanged.
- Special sensitive points (`special-points` CLI): Baadhaka sthana/lord,
  Pushkara navamsa/bhaga, Mrityu bhaga (with Mandi), 64th navamsa (Khara),
  22nd drekkana.
- Mean/true lunar nodes option (the reference program exposes the same
  preference): `SweEngine.set_use_true_nodes`, `ChartBuilder.build(...,
  nodes=...)`, `chart --nodes`, GUI nodes combo; transit Rahu/Ketu follow
  the chart mode and are now reported on the transit result. Default stays
  mean (all reference vectors were pinned with it).

### Fixed
- Kalachakra Revati grouping (Revati → Savya-2 per the pada tables;
  previously misassigned, affecting Moon-in-Revati charts only).
- Sodhya Pinda now follows BPHS / P.V.R. Rao ch. 12: occupation-aware
  Ekadhipatya Shodhana (rules 1–4) and Rasi Pinda + Graha Pinda with the
  Rasimana/Grahamana multipliers (verified: Mercury 152 = 77 + 75).
  Values change accordingly wherever Sodhya Pinda is shown.

## v1.7.0 — 2026-09-23

### Added
- Sade Sati phase timeline with dates — new `sade-sati` CLI, Transits-tab
  table, dashboard KEY DATES with exact dates, TUI menu entry, HTML report
  section, and `sade_sati` block in the `analyze` JSON; Kantaka/Ashtama Shani
  included, retrograde re-entries as separate intervals.
- Dasa entry chart — new `dasa-entry` CLI (period path like `Jupiter/Saturn`,
  any dasa engine); double-click a period in the GUI dasa-chart table to see
  its entry chart; `dasa_entry` block in the `analyze` JSON; HTML report section.
- Tajaka annual Vimshottari from the return Moon (`tajaka --vimshottari
  sesham|full|none`).
- Ashtakavarga Bala view (`ashtakavarga --bala`): per-planet strength at each
  reduction stage (BAV → Trikona → Ekadhipatya = Sodhya Pinda).
- GUI packed chart mode + per-widget D-1/D-9 styles ("Two styles").
- Yogakaraka reported as a detected yoga (flows to CLI/GUI/JSON).
- Rasi-Bhukta Vimsottari dasa system.
- Rule-based remedy engine (sourced): yantra, dasha-lord, timing, doshas,
  partner-aware marriage remedies; Remedies GUI panel.
- KP Vimsottari presentation (`kp --when`) and bhava significators
  ( CLI table, GUI tab, AI JSON).
- Five classical yogas: Budha-Aditya, Chandra-Mangala, Adhi (graded),
  Lagnaadhi, Vasumati.
- Dasa chart view (running period tree): `dasa-chart` CLI + GUI dasa tab.
- Per-varga Shadbala and Bhava Bala matrices (report + `varga_strength` JSON).
- Gochara vedha (transit obstruction, Raman ch. 34 exemptions).
- `jhora --version` / `-V`.

### Fixed
- Swiss Ephemeris planet mapping order (transits at birth now equal natal).
- Special-lagna SE body map; Tajaka Harsha Bala exaltation scoring.
- Whole-sign house counting in learning/comparison, Kuja dosha, and aspects.
- Classical varga start signs for the default mapping (D-2/3/4/7/9/10/12 and
  D-16/20/24/27/30/40/45); navamsa/vargottama corrected.
- `compute_all_upagrahas` sunrise call (temporal upagrahas were silently dropped).
- `analyze` redaction no longer blanks astrological longitudes.
- Kalachakra rewritten to the Raghavaacharya method (nine mahadasas).
- Rasi-dasa seeds (Lagnamsaka, Narayana) from the stronger of lagna and 7th.

### Changed
- Release packaging never ships `data/jhora.db` (app creates a fresh
  database); `make_release.sh` fails loudly when the version is unknown.
- Varga variant wiring verified; D-7/D-10 offset parity flagged as needing
  published variant tables (no behavior change).
- Traditional one-pager values pinned against their engines (test-only).

## v1.6.3 and earlier

See GitHub Releases and the git history (`git log --oneline v1.6.2..v1.6.3`).
Detailed per-PR notes for the v1.7.0 cycle are the PR bodies (#160–#199).
