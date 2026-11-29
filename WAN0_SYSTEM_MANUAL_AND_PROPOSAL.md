# WAN0.FYI // Human Assisted Training (HAT) & Regional EOC System
**Plain-Language Operator Manual, Regional Proposal & Community Playbook (V1.1)**
*Port McNeill Regional Response Group (PMRRG) • Unceded Kwakwaka'wakw Territory*

---

## 1. Why Waiting for Dead Air Fails — And How `WAN0.FYI` Solves It
Most emergency software sits untouched on a shelf until the power fails, cell towers go dark, and nobody in the room remembers how to run a radio net. **WAN0.FYI** flips that model on its head: it is built to be **installed ahead of time and kept up and on every day** as your community's living radio desk, local knowledge archive, and Human Assisted Training (HAT) coach.

- **It trains itself with your community:** Through 15-minute daily **Regional Radio Games**, youth `maven` classes, and early local seeders adding neighborhood terrain notes into `seed_trays.csv`, **MAVEN1** (`Llama 3.2 3B` + `Piper` offline voice) steadily accumulates real local wisdom—so by the time a winter storm or outage hits, the computer already knows your ridges, callsigns, and habits, and everyone knows how to use it.
- **It listens around the clock:** An inexpensive USB radio receiver (`RTL-SDR`) block-hops automatically across all 15 full-power license-free **FRS** channels and **Marine VHF Ch 16 / Resource Road LADD 2**, illuminating the studio **ON AIR** bar on both desktop and web and recording every voice clip with its exact channel and frequency.
- **It is ready for a grab-and-run emergency too:** Built as a self-healing, unlocked emergency OS, any pre-seeded node or external SSD boots straight into the desktop, starts the dual-band radio scanner and **ON AIR** Drag Rack automatically, and begins speaking **MAVEN1**'s plain-language orientation while you are literally walking down the trail with the laptop open—completely without internet or cell towers.
- **It stays in your hands:** Any town, fire hall, or household can customize its own `channels.csv` and `seed_trays.csv` directly in LibreOffice Calc or Excel—zero vendor lock-in, zero annual fees.

---

## 2. Zero Prior Expertise Required: The Pre-Loaded Field Brain
When the grid goes down and nobody around has radio or emergency-management training, the computer itself carries the complete, practical field brain right out of the box:
- **Radio Handling & Field Craft:** Built-in spoken and searchable cards covering the **Push-Pause-Speak 1-Second Rule**, line-of-sight ridge elevation math, cold-weather battery stretching (top-of-the-hour 5-minute check-in windows), and keeping Marine VHF Ch 16 (`156.800 MHz`) strictly for distress and brief hailing while running community check-ins on license-free **FRS**.
- **Emergency Sensibilities:** Calm, plain-language triage steps for the first 15 minutes after an earthquake or coastal storm, 3-part check-in discipline (**Callsign + Location + Headcount/Need** in under 10 seconds), and boreal smoke, warmth, and clean water priorities.
- **Primed Conversations & Cultural Depth:** Beyond emergency response, the **Active Knowledge Matrix** hosts living, primed conversations spanning the *Body Electric* chronicles, Boreal Botanical & Smudging Rigor, Cultural Traditions & Mores, and deep northern human lineage—linking related threads gently without interrupting active context.

---

## 3. One-Click Desktop & Treat Box Workflow (No Terminal Required)
Every node ships with a floating, self-healing **Status Drag Rack** (`⠿ ON AIR`) and a double-clickable **Operator & Maven Treat Box (`OPEN_TREAT_BOX.html`)**:
- **Studio `⠿ ON AIR` Light:** Stays dim when the air is quiet and illuminates bright studio red with the active channel and MHz the moment a transmission lands.
- **Self-Editable Spreadsheets (`channels.csv` & `seed_trays.csv`):** Open either file in LibreOffice Calc or Excel to tailor local radio channels, emergency contacts, or checklists, then click **Sync Edited CSVs**.
- **1-Click Drill Debriefs (`export_aar.py`):** Generates a timestamped HTML & ZIP After-Action Report with embedded audio playback and 10-second clip-discipline scores.
- **Automatic Deployment & Peer Sync (`wan0-sync.timer`):** Mirrors updates every 5 minutes across `/opt/pmrrg-node1/`, `/etc/skel/` (ready for `MX Snapshot` `.iso` builds), USB external SSDs, and awake peer nodes (`peers.csv`), plus 1-click website zipping (`wan0_site_upload.zip`) for domain publishing.

---

## 4. Three Ways Communities & Families Use It

| Edition | Who It Is For | What You Get | Price |
| :--- | :--- | :--- | :--- |
| **Household & Prepper HAT Starter Pack** | Families, campers, boaters & home radio learners | Instant digital download, offline `MAVEN1` voice coach, pre-seeded field brain, local radio monitor, and a personal operator pass. | **$19.95 CAD** *(One-time)* |
| **Mobile Companion App (Google Play)** | Residents & field volunteers on Android phones | One-tap install, offline-cached local reference maps, community alerts, and quick field cards. | **$5–$10 CAD** *(App store)* |
| **Turnkey Municipal / EOC Node** | Towns, Regional Districts (RDMW), fire halls & reception centers | Instant digital OS/software package, signed node token, live dual-band radio capture + instant clip recall, self-editable `.csv` Primed Conversations, and an official regional subdomain (`<town>.wan0.fyi`). | **$975 CAD** *(Perpetual — zero annual lock-in)* |

*Note: Public emergency pages hosted on regional subdomains (`wan0.fyi/pmrrg`, `rdmw.wan0.fyi`, `phrrg.wan0.fyi`) remain free for residents to view—requiring zero municipal tokens for public access.*

---

## 5. Why Small Towns & Regional Districts Choose `wan0.fyi`

| Operational Requirement | Traditional Enterprise EOC Software | `wan0.fyi` Turnkey EOC Node ($975 CAD) |
| :--- | :---: | :---: |
| **Works 100% Offline (Internet & Cell Outage)** | ✗ *(Cloud-dependent)* | ✓ *(Fully local SQLite, Voice & Radio)* |
| **Live Radio Recording & Instant Clip Playback** | ✗ *(Separate hardware required)* | ✓ *(Built-in FRS + Marine VHF capture)* |
| **Spoken Step-by-Step Voice Checklists** | ✗ | ✓ *(Built-in offline neural voice)* |
| **Plain-Language Protocol Q&A (`MAVEN1` Local AI)** | ✗ *(Or costly add-on)* | ✓ *(Pre-seeded field brain + Ollama)* |
| **Self-Editable `.csv` Frequency & Plan Templates** | ✗ | ✓ *(Edit in LibreOffice Calc / Excel)* |
| **Connected Regional Subdomain Directory** | ✗ *(Siloed per town)* | ✓ *(Unified `wan0.fyi` network)* |
| **Total Cost & Licensing** | **$15,000–$50,000+ / yr** | **$975 CAD Perpetual (Zero Lock-In)** |

### How Many Tokens Does a Town Need?
A typical North Island municipality needs **6 to 12 scoped tokens total** (2 EOC Command tokens, 4–6 Department/Agency tokens, and 4 revocable Volunteer Response Group tokens), while public viewing requires **0 tokens**.

---

## 6. Daily Training: North Island Regional Radio Games
**WAN0.FYI** stays **up and on every day** for 15-to-30-minute **Regional Radio Games** where young `mavens` (wearing their own patch, oversized Montessori callsign label, and calling card) practice real radio leadership:
1. **Check-In & Relay Sprint (10 Minutes):** Check in using **Callsign + Location + Headcount** in under 10 seconds per call.
2. **Clear Copy / Phonetic Relay:** Transmit a 5-word supply code using the NATO phonetic alphabet (*Alpha, Bravo, Charlie...*).
3. **Channel Switch & Quiet Mic Discipline:** Switch cleanly from FRS Channel 01 (`462.5625 MHz`) to Channel 15 (`462.5500 MHz`) on Net Control's cue.
4. **Instant Debrief:** Click **Run After-Action Report** in the Treat Box to generate a timestamped HTML & ZIP scorecard with audio playback and clip-length discipline scores.

*Operational & Training Notice: `wan0.fyi` is an independent decision-support, radio-monitoring, and Human Assisted Training (HAT) platform designed to support—not replace—official municipal, RDMW, EMCR, or Coast Guard directives.*


---

## Town-Funded Readiness (~$15/Month) & Zero-Barrier Access
- **90% Token Compression = ~$15/Month Municipal Budget:** Because ~6 KB Seed Trays compress context by roughly 90%, a town can fund continuous EOC and staff readiness training for roughly **$15/month (~$180/year)**—far less than one hour of outside consulting.
- **No Paywalls for Community Members:** Residents and volunteers in need never face subscription fees or token billing; public trays, FTS5 Vault search, Piper voice alerts, and ~6 KB payload exports stay 100% free while the town or nonprofit covers core readiness synthesis.
- **Zero Black-Box Lock-In:** Every script, tray, and manual lives as readable Python, HTML, SQLite, and Markdown inside the MX Linux 25.3 image—ready for any future IT tech and AI assistant to co-edit and re-snap with **MX Snapshot**.

- **Token Sizing:** At ~2,000 tokens per ~6 KB tray round-trip (~90% reduction), 1,000 queries/day runs ~$15–$25/mo and 3,000 queries/day runs ~$45–$75/mo, with an instant `emergency_unlimited` override in `node_config.json` and BYOK browser metering for public web voice.


---

## v0.9-rc1 Operational Updates
- **Portal vs. Console:** `/` serves the front-room portal; `/matrix` and `/console` open the back-room Seed Tray & Policy Audit Console.
- **Configurable Limits (`node_config.json`):** IT can edit `global_daily_limit` (3000), `per_user_daily_limit` (300), `emergency_unlimited`, and `public_web_voice_requires_byok`.
- **Local Piper Voice:** Both `wx_briefing.py` and `/run/orient` use local `en_US-lessac-high.onnx`.
- **Tattler Deduplication & Quicksand Audit:** `/clips` collapses ±3s multi-channel splatter onto `ch01` (`?raw=1` shows all raw files), and `/run/audit` verifies all 6 subsystems before `/run/sync_all`.

---
## V1.2 Release Notes (November 21, 2026 — Port Hardy / Port McNeill)
- **Zero-API-Key Local AI Queries:** `hat_server.py` routes live Seed Tray queries directly to local Ollama (`llama3.2:3b` on `localhost:11434`).
- **Zero-API-Key Local AI:** Live Seed Tray queries route directly to local Ollama (`llama3.2:3b` on `localhost:11434`).
- **SQLite WAL Mode & 60 Tray Slots:** `hat_matrix.db` runs in `WAL` mode (`timeout=10.0`) with `ExecStartPre` permission recovery and 60 active slots.
- **Portable Cross-Platform Bundle:** `wan0_portable_crossplatform.zip` runs on Windows, macOS, and Linux with Python 3 stdlib (no ISO required).
- **2x RTL-SDR Dual-Band Monitoring:** Supports simultaneous UHF FRS (`device_index=0`) and VHF Marine/Mic (`device_index=1`) capture without SQLite lock conflicts.
- **2x RTL-SDR Dual-Band Monitoring:** Runs simultaneous UHF FRS (`device 0`) and VHF Marine/Mic (`device 1`) capture.
- **Zero-Lock Concurrency:** SQLite WAL mode + `timeout=10.0` prevents database lock errors during dual-SDR writes.
