# JyotishRaksa — Free Vedic Astrology Toolkit

*Formerly OpenJyotish. The `openjyotish` command still works as an alias.*

Free, open-source, cross-platform Vedic astrology software.  
**CLI** + **GUI** (PyQt6). AI-powered readings via local LLMs.

```
56 CLI commands  |  13 GUI categories + sub-tabs
32-section JSON API for AI agents (+ JSON-LD)  |  1999 tests  |  GPL v3.0
```

<img src="docs/images/wheel.png" width="600" alt="Circular natal + transit bi-wheel with drishti lines">

> **Showcase: [the Gandhi retrospective](docs/gandhi-retrospective.md)** —
> a pre-registered validation study. Fixed chart, seven datable life events,
> dashas/transits/yogas checked in the open, miss included.

## Quick Install

### From source with uv (Linux and macOS)

JyotishRaksa uses [uv](https://docs.astral.sh/uv/) for its environment and
dependencies. Install uv once
([instructions](https://docs.astral.sh/uv/getting-started/installation/)),
then:

```bash
git clone https://github.com/dharmaraksa/jyotishraksa.git
cd jyotishraksa
uv sync                    # creates .venv with the locked dependencies
uv run jyotishraksa gui     # or ./run.sh
```

uv uses Python 3.15 (pinned in `.python-version`) and downloads it if you
don't have it; any Python 3.11+ still works. Run any
command through uv (`uv run jyotishraksa chart "…"`), or put `jyotishraksa`
on your PATH with `uv tool install .` so the examples below work as
written.

Ephemeris data (2 files, ~1 MB) is offered as a one-time download on
your first Calculate (or Settings → Ephemeris → Download, or
`uv run jyotishraksa download-ephe`). Your own textbook `.txt` files go
in the books folder inside your per-user data directory (Settings → Knowledge →
"Import books…" or `jyotishraksa knowledge-import f.txt`), then
Build/Rebuild the Vector DB. The public repo ships a clean database
(schema + city atlas, no book texts): your library stays yours. Out of
the box you still get a working library: our 10-chapter OpenJyotish
Primer plus four public-domain classics (Iyer's Brihat Jataka 1885 and
Brihat Samhita 1884, Burgess's Surya Siddhanta 1860, Sastri's Siddhanta
Siromani 1861 — provenance in src/jhora/data/books/SOURCES-PD.md). The
vector build loads them automatically on first run, so the Guru and
Learn cite real textbooks with zero setup.

### Linux binaries (no Python needed)

Each [release](https://github.com/dharmaraksa/jyotishraksa/releases) ships
ready-to-run Linux builds that include the app, glyph fonts and
ephemeris data:

| File | Install |
|------|---------|
| `JyotishRaksa-<ver>-Linux-amd64.deb` | `sudo dpkg -i …` (menu entry + `jyotishraksa` CLI) |
| `JyotishRaksa-<ver>-Linux-x86_64.tar.gz` | unpack anywhere; run `JyotishRaksa` (GUI) or `jyotishraksa` (CLI) |

## One-Minute Examples

```bash
# Get your chart
jyotishraksa chart "1973-03-14 14:55 +0100 45.41 11.88"

# Everything at a glance (AI-friendly JSON)
jyotishraksa analyze "1973-03-14 14:55 +0100 45.41 11.88"

# Current dasa period
jyotishraksa dasa-timeline "1973-03-14 14:55 +0100 45.41 11.88"

# Choghadiya — auspicious/inauspicious time slots for today
jyotishraksa choghadiya --lat 28.61 --lon 77.21 --tz 5.5

# Strengths
jyotishraksa shadbala --bhava --vimsopaka "birthdata"

# Prediction (Tithi Pravesha)
jyotishraksa tithi-pravesha "birthdata"

# Matchmaking
jyotishraksa kuta "girl_birthdata" "boy_birthdata"

# AI interpretation (defaults to the Claude Code CLI; or Codex, Ollama, …)
# Full guide: https://github.com/velteyn/OpenJyotish/wiki/AI-Complete-Guide
jyotishraksa ai "birthdata"                      # claude-cli
jyotishraksa ai "birthdata" --provider ollama
jyotishraksa ai "birthdata" --provider codex-cli
jyotishraksa teach "How do I read my 7th house?" --chart "birthdata"

# Any coding agent (Claude Code, opencode, …): export once, ask anything
# Example: docs/AI-AGENT-FORTUNE.md
jyotishraksa analyze "1990-01-15 17:30 +0530 12.9716 77.5946" > chart.json

# Launch desktop app
./run.sh      # same as: uv run jyotishraksa gui
```

## Birth Data Format

All commands accept birth data as: `"YYYY-MM-DD HH:MM TZ LAT LON"`

```
"1973-03-14 14:55 +0100 45.41 11.88"
  │         │     │     │      └─ Longitude (E positive)
  │         │     │     └─ Latitude (N positive)  
  │         │     └─ Timezone (+0100 = UTC+1, +0530 = India, -0500 = EST)
  │         └─ Local time (24h)
  └─ Date
```

## GUI

`uv run jyotishraksa gui` or `./run.sh` — 13 main categories with sub-tabs:

| Category | Contains |
|----------|----------|
| **Dashboard** | TL;DR (three things to focus on and three to avoid in the next 30 days, from the running dasas, transits and day ratings); Daily, Monthly and Yearly Horoscope (each with an AI narrative saved to the profile) |
| **Birth** | Birth form + confirmation chart, with the rule-based Reading of the chart below (written automatically); Reading (Birth Chart: nine topic cards — Personality, True Essence, External Persona, Karmic Blueprint, Mars, Mercury, Venus, Jupiter, Saturn — with AI readings saved to the profile); Interpretation (21 AI-written topics from computed facts: Life Goals, Dominant Energy, Career, Wealth, Planetary, Aspects, Relationships, Favorable and Unfavorable Colors, How the World Sees You, Hidden Mind Patterns, Sacred Sounds, Soul Planet, Karmas Stored in Chakras, Panchang, Deities and Mantras, Past Life, Planets on Your Fingers, Yearly Vedic Birthday, Ayurvedic Constitution, Amatya Karaka, Spirit Animal); Chart (Planets & Data, Ashtakavarga; Calculate lands here), Planets (click a planet or the Lagna for an AI summary with a 12-month Prediction from the dasas and transits that touch it), Houses & Chalit (click a house for an AI summary with a 12-month Prediction from the running dasas and slow transits), Nakshatras (the birth nakshatra: deity, symbol, nature, gana, Shakti, with an AI report: Current Nakshatra, Your Strengths, Your Weaknesses, Your Shakti), Varga (click a planet or the Lagna for an AI summary of its placement in the divisional chart, with a 12-month Prediction from the dasa lords in that varga and the D-1 transits), Strengths (Shadbala, Arudha & Karaka, Ashtakavarga; click any row for an AI summary), Yogas (click a yoga for an AI summary with a 12-month Prediction from the dasas and transits of its planets), Remedies (gemstones, mantras, charity; marriage remedies with a partner profile), Compare (pick another saved profile as chart B, or enter B by hand). AI summaries are saved to the profile. With saved profiles the app opens on the Dashboard with the last profile used; with none it opens on Birth |
| **Dasas** | Reading (the running Mahadasha, Antardasha and Pratyantardasha, with an AI reading: 3 things to do and 3 to avoid, saved to the profile); Dasa Periods with interactive bar chart |
| **Transits** | Upcoming (current dasa, transits, strengths, what is coming), Transits (with an AI summary), Wheel (circular natal + transit bi-wheel: Lagna-left, glyphs, drishti), Tajaka & TP, Mundane, Chakras (with an AI summary) |
| **Muhurta** | Muhurta (incl. Choghadiya, City search; starts at the current location set on the Daily Horoscope, with a Date column), Matchmaking (the current chart as the girl, the boy picked from profiles), Prasna, Calendar, KP, Points & Maitri (incl. Marana, Vaiseshikamsa) |
| **Settings** | AI (provider, model, context, vector DB); Knowledge (books library, import, search); Ephemeris (planet-position tables, Swiss files download) |

**Getting started**: Fill form → "Find" city → "Now" button → "Calculate"

### Supported AI Models

Prompt templates, thinking behavior and context needs differ per model, so
only this slate is verified (eval harness) and guaranteed:

| Pick | Model (LM Studio key) | For |
|------|----------------------|-----|
| Quality | `mistralai/ministral-3-14b-reasoning` | Best entities/faithfulness; slow on small GPUs |
| Speed/VRAM | `qwen/qwen3.5-9b` (clean instruct release) | Fits 8GB VRAM, fast; weaker entity tracking |

Set it in the AI tab's **Prefer** field (or CLI `--preferred-model`); the app
auto-loads it with a VRAM-safe context and never unloads your own models.
Roleplay/abliterated merges and ultra-low quants (IQ1_S) confabulate lore —
avoid them for readings. Anything outside the slate may work but is **not
guaranteed**.

Full audit trail, per-model scorecards and setup laws: `docs/AI_LESSONS.md`.

### Claude Code (default, cloud)

**`claude-cli`** is the default Provider in **Settings → AI** and for the
`ai`, `teach` and `mundane --ai` commands. Install
[Claude Code](https://claude.com/claude-code) and log in, and the AI
features work with no further setup. To stay local/offline, pick `ollama`,
`lmstudio` or `unsloth` in Settings → AI (or pass `--provider`). The app runs
`claude -p` as a subprocess: no server to start and no API key to enter, since
the CLI uses your existing login. Pick `default` (your Claude Code setting),
`sonnet`, `opus` or `haiku` in the Model box. The app's AI narratives and
summaries, and the `ai` and `teach` commands, all use it.

Notes:
- Chart data is sent to Anthropic, so this is not a local/offline option.
- The CLI runs with no tools, MCP servers, settings or saved sessions: it
  only answers the prompt.
- Claude has no embeddings endpoint. Build the Vector DB with a local
  Ollama/LM Studio, or the Teacher falls back to keyword search.
- Set `JHORA_CLAUDE_BIN` if `claude` is not on your `PATH`.

### OpenAI Codex (optional, cloud)

With the [Codex CLI](https://developers.openai.com/codex/cli) installed and
signed in (`codex login`), choose **`codex-cli`** as the Provider in
**Settings → AI** (or pass `--provider codex-cli` to `ai` / `teach`). The
app runs `codex exec` as a subprocess, using your existing Codex login, so
there is no server or API key to set up. `default` uses the model from your
Codex config; type any other model name Codex accepts into the Model box.

Notes:
- Chart data is sent to OpenAI, so this is not a local/offline option.
- Codex is an agent: the app runs it in an empty temporary folder with a
  read-only sandbox and no saved sessions, and asks it to answer without
  running commands.
- `codex exec` returns the whole reply at once, so the answer appears when
  it is finished instead of streaming word by word.
- No embeddings endpoint, as with Claude: use a local server for the Vector
  DB, or the Teacher falls back to keyword search.
- Set `JHORA_CODEX_BIN` if `codex` is not on your `PATH`.

### Astrologer adapter (optional)

A domain LoRA — `openjyotish-astrologer-lora-vN` — is published with each
release to cut verifier flags on readings. It assists wording only; the engine
still owns every fact and verify-repair stays on. Dataset generation, the
Unsloth recipe, the eval harness and the LM Studio / Ollama / Unsloth Studio
loader steps (plus the `--provider`/`--model`/`--url` setting) are in
`tools/train/README.md`.

## AI Tool-Calling (JSON API)

One command, everything computed. Pipe to AI agents, `jq`, or Python:

```bash
jyotishraksa analyze "birthdata"
# → 10KB JSON — 21 sections, every calculation

# Pipe it around
jyotishraksa analyze "..." | jq '.planets.Su.house'
jyotishraksa analyze "..." | jq '.dasa.mahadashas[] | select(.current)'
jyotishraksa analyze "..." | jq '.dasa.systems'   # current MD in every dasa system
jyotishraksa analyze "..." | jq '.choghadiya.current'   # current Choghadiya slot
jyotishraksa analyze "..." | jq '.muhurta_adjuncts.chandra_bala'   # daily adjunct grades
```

```python
import json, subprocess
data = json.loads(subprocess.run(
    ["jyotishraksa", "analyze", birthdata], capture_output=True, text=True
).stdout)
```

## All CLI Commands (41)

| Command | What it does |
|---------|-------------|
| `chart` | Rasi chart + planets (combustion, gandanta, avastha) + upagrahas + outer planets (`--nodes` mean/true, `--chalit` + `--bhava-method` default/sripati) |
| `analyze` | AI-friendly JSON dump (32 sections, incl. omens, Sade Sati timeline, dasa entry, transit search) |
| `shadbala` | Six-fold planetary strength (+ --bhava + --vimsopaka) |
| `kuja-dosha` | Kuja Dosha (Mangal Dosha) Mars affliction |
| `yogas` | Detect 200+ planetary combinations (incl. 32 Naabhasa) |
| `ashtakavarga` | BAV, SAV, Sodhya Pinda, Kakshya bindu, Bala reduction stages (`--bala`) |
| `dasa` | Dasa periods for any system: vimsottari/ashtottari/yogini/sudasa/chara/narayana/kalachakra/brahma/karaka/shoola/trikona/varnada/sthira/navamsa/yogardha/niryana-shoola/lagna-kendradi/drig/sudarshana/moola/tara/buddhi-gati/lagnamsaka/padanaathaamsa/rasi-bhukta-vimsottari (MD/AD; system positional, `--karaka-role` for karaka, `--house` for shoola, `--buddhi-gati-varga` for buddhi-gati) |
| `dasa-timeline` | Text bar chart with now-marker |
| `dasa-chart` | Period tree around the running period (MD → AD → PD; `--at`, `--depth`) |
| `dasa-entry` | Entry chart — sky at a period's opening (`PATH` like `Jupiter/Saturn`; `--system`) |
| `conditional-dasas` | List additional dasa systems that apply |
| `transit` | Current transits with SAV scores and gochara vedha (obstruction) |
| `sade-sati` | Sade Sati phase dates (12th/peak/2nd) + Kantaka/Ashtama Shani timeline |
| `special-points` | Baadhaka sthana, Pushkara navamsa/bhaga, Mrityu bhaga, 64th navamsa, 22nd drekkana |
| `maitri` | Graha Maitri — natural, temporal and compound (Panchadha) friendship tables |
| `argala` | Planetary intervention on the bhavas (Jaimini 1-1-5/10; `--house`) |
| `avakahada` | Birth identity — rasi, nakshatra, pada, nama syllable, gana, yoni, nadi |
| `asta-udaya` | Venus/Jupiter combust + rising windows for a year (marriage blockers) |
| `dasa-sandhi` | MD junctions (10% rule) + `--chidra` final bhukti (`--system`) |
| `drishti` | Parashara aspects — houses from lagna each planet aspects |
| `tajaka` | Tajaka return charts — annual/monthly/2.5-day/5-hr/25-min/2-min (`--level`, `--index`, `--sunrise`, `--vimshottari` sesham/full from the return Moon) + Tajaka yogas on CLI/GUI |
| `tithi-pravesha` | Annual solar-tithi ingress |
| `progression` | Secondary progressions (1 day = 1 year) |
| `kuta` | Marriage compatibility (Porutham + Ashta Koota) |
| `prasna` | Horary (108/249/Nadi modes) |
| `muhurta` | Electional — 11 task types (+ `--adjuncts` daily table, `--janma-nakshatra` Bala grades) |
| `choghadiya` | 8 day + 8 night auspicious/inauspicious time slots |
| `hora` | Planetary hours — 24 horas (12 day + 12 night) in Chaldean order |
| `mundane` | World events, eclipses, ingresses |
| `compare` | Natal vs transit or two-chart comparison |
| `interpret` | Rule-based chart reading |
| `traditional-report` | Formatted traditional-style chart report |
| `knowledge` | Search Vedic textbooks provided by you in txt format |
| `ai` | LLM chart reading (Ollama/LM Studio/Unsloth/Claude Code/Codex) |
| `teach` | AI Teacher — learn Vedic astrology |
| `export` | HTML report — positions, strengths (incl. per-varga), ashtakavarga, yogas, sahamas, special lagnas, arudhas, karakas, KP, chalit, dasa, transits, Sade Sati timeline |
| `ephemeris` | Daily planet table |
| `varga` | Any divisional chart (D-1 to D-150) |
| `navamsa` | D-9 Navamsa |
| `vargottama` | Planets/lagna holding the same rasi in D-1 and each varga (D-9 classical) |
| `panchanga` | Monthly calendar (paksha/tithi/nakshatra/yoga/karana, sunrise/sunset, rahu kalam; `--adjuncts` adds Durmuhurta/Varjya) |
| `chakras` | Sarvatobhadra + Kota chakras |
| `lagnas` | All special lagnas with meanings |
| `kp` | Krishnamurti Paddhati — Placidus cusp/planet lord chains, Ruling Planets, bhava significators, and the KP view of the Vimsottari dasa (`--ayanamsa krishnamurti`, `--when`) |
| `sphutas` | Prasna Marga auspicious points (Tri/Chatus/Pancha/Prana/Deha/Mrityu/Beeja/Kshetra/Yoga) |
| `upagrahas` | Solar + temporal (Gulika/Mandi) sub-planets |
| `remedies` | Rule-based remedies — Ishta/Palana devata, gemstone, mantra, yantra, charity, dasha-lord, doshas; `--partner` adds marriage doshas (sourced) |
| `learning` | Marana karaka, KP sub-lords, vaiseshikamsas |
| `gui` | Launch desktop GUI |

## Features

### Calculation Engine
Rasi chart (D-1) with South/North/East styles · 23 varga charts (D-2 to D-150) ·
32 dasa systems (incl. Moola + Tara + Narayana variants) · 8 conditional dasas · Shadbala · Bhava Bala (per-varga) · Vimsopaka Bala (5 schemes incl. Dwadasa Vargeeya) ·
200+ yogas · 36 Sahamas · Rule-based remedies · Ashtakavarga (BAV/SAV/Kakshya) · Arudha Padas · Chara Karakas ·
36 Sahamas · 20 ayanamsa modes (Lahiri/Raman/KP/Fagan/Tropical/etc.) ·
Outer planets (Uranus/Neptune/Pluto) · Upagrahas (5 solar + Gulika/Mandi) ·
Special lagnas (Bhrigu Bindu/Indu/Varnada/Pranapada/Vighati) ·
KP mode — Placidus cusp/planet lord chains, Ruling Planets, sub-lords (5 levels) · Chalit/Bhava charts (any varga)
Tattva dignities · Jaimini rasi strength · Graha-drishti API (give/receive) · JSON-LD export (`analyze --jsonld`)

### Forecasting
Transits with SAV scores · Tajaka solar return · Tithi Pravesha ·
Progressions · Dasa timeline · Mundane (ingresses/eclipses/conjunctions) ·
Matchmaking (10 Porutham + Ashta Koota 36pt) · Muhurta · Monthly calendar · Choghadiya · Hora · Prasna

### AI & Data
Local LLM (Ollama/LM Studio/Unsloth) or Claude Code / Codex CLI · RAG pipeline with textbook citations ·
AI Teacher (`teach` command) · 8 AI topic templates · Context budgeting for small models ·
LM Studio setup guard (preferred model auto-load with VRAM-safe context) ·
Mechanical answer verification (every reading checked against computed data) ·
Unified SQLite DB (atlas 34K cities + knowledge + charts) · HTML export ·
JHD import/export · Chart browser · JSON API for AI agents

## Architecture

```
src/jhora/
├── types/          Enums: Graha, Rasi, Nakshatra, Varga, Bhava, Dasa
├── ephemeris/      Swiss Ephemeris wrapper (18 API functions)
├── charts/         ChartBuilder, ChartData (frozen), VargaChartComputer
├── calc/           29 modules: strengths, yogas, dasas, transits, chakras...
├── dasas/          32 dasa systems (+ shared Jaimini core)
├── ai/             AI engine, RAG pipeline, JSON export, teacher
├── interpreter/    Chart reading, knowledge base
├── export/         HTML report generator
├── io/             Atlas (SQLite/FTS5), JHD parser
├── core/           Unified database
├── cli/            Typer CLI (41 commands)
└── ui/             PyQt6 GUI (8-category tabs, chart widget, dasa timeline)
```

### 💬 Community & Support
If you want to discuss the project, ask questions, or share your own astrology software tools, join our official community on Reddit: [r/AstrologySoftware](https://www.reddit.com/r/AstrologySoftware/).

## Traditions & Lineage

No single sampradaya — like the classical compendium tradition itself, this toolkit follows an eclectic
school with a clear backbone:

- **Parashara core** (Brihat Parashara Hora Shastra): Lahiri ayanamsa,
  whole-sign Rasi houses, Vimsottari dasa, Shadbala, Ashtakavarga —
  the mainstream North-Indian practice most software implements.
- **Jaimini integration** (SJC / Sanjay Rath lineage, via P.V.R. Narasimha
  Rao's integrated approach): Arudha Padas, Chara Karakas, Rasi dasas
  (Chara, Narayana, Sudasa).
- **Karnataka muhurta** (B.V. Raman): electional rules, Panchaka-Rahita,
  Durmuhurta/Varjya.
- **Krishnamurti elements**: KP sub-lords for stellar precision.
- **Tajaka annual horoscopy**: Indo-Persian Varshaphala (solar returns,
  Muntha, Mudda/Patyayini dasas).

Purists of any single tradition will find foreign bodies here; that mixing
*is* the school this project continues.

## Credits

Methodology follows the PVR Narasimha Rao / Sri Jagannath Centre tradition; classical texts are cited per module.  
Atlas data: GeoNames.org (CC BY 4.0).  

## License

**GNU GENERAL PUBLIC LICENSE v3.0** — free forever.  
Modifications must remain open. Network use counts as distribution.
