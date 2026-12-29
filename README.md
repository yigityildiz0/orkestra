<a id="english"></a>

**English** · [Türkçe](#turkce)

# Orkestra

<p align="center">
  <img src="assets/kapak-en.png" alt="Orkestra cover: Picks the AI model and effort level." width="100%">
</p>

A Claude Code skill that picks the model, effort and platform for sub-agent and multi-step work: **quality first, then quota**.

[![Latest release](https://img.shields.io/github/v/release/yigityildiz0/orkestra)](https://github.com/yigityildiz0/orkestra/releases/latest)
[![License: MIT](https://img.shields.io/github/license/yigityildiz0/orkestra)](LICENSE)
[![Runs in Claude Code](https://img.shields.io/badge/runs%20in-Claude%20Code-D97757)](https://claude.com/claude-code)
[![Tests](https://github.com/yigityildiz0/orkestra/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/yigityildiz0/orkestra/actions/workflows/tests.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](#install)
[![Docs: EN | TR](https://img.shields.io/badge/docs-EN%20%7C%20TR-informational)](#turkce)

[![Download orkestra.zip](https://img.shields.io/badge/Download-orkestra.zip-2ea44f?style=for-the-badge&logo=github)](https://github.com/yigityildiz0/orkestra/releases/latest/download/orkestra.zip)
[![Releases](https://img.shields.io/badge/Releases-all%20versions-555?style=for-the-badge&logo=github)](https://github.com/yigityildiz0/orkestra/releases)
[![Changelog](https://img.shields.io/badge/Changelog-what%20changed-8250df?style=for-the-badge)](CHANGELOG.md)

Orkestra helps Claude Code choose which AI model and service to use for each part of a larger task.  
It looks at what the task needs and how much usage you have left. If no suitable model has enough usage left, the task waits.  
Parts that can be done separately run in parallel; parts that would collide run one after the other.  
The work is checked against tests or sources where possible, then reviewed by a different kind of AI model.

```mermaid
flowchart TD
    T["Your task"] --> A["Assess the task<br/>and check remaining usage"]
    A --> S["Choose a model,<br/>service and effort level"]
    S --> W["Give each part clear instructions<br/>and run independent parts in parallel"]
    W --> C{"Do the checks pass?"}
    C -->|"Yes"| V["Review with a model<br/>from a different family"]
    C -->|"No"| L["Retry once, then move up<br/>a step if needed"]
    L --> W
    V --> R["Report the result<br/>and which models did the work"]
```

<p align="center">
  <a href="#install"><img alt="Install" src="https://img.shields.io/badge/Install-1D4ED8?style=for-the-badge"></a>
  <a href="#use"><img alt="Usage" src="https://img.shields.io/badge/Usage-1D4ED8?style=for-the-badge"></a>
  <a href="#how-a-task-is-routed"><img alt="How it works" src="https://img.shields.io/badge/How%20it%20works-1D4ED8?style=for-the-badge"></a>
  <a href="#help-and-details"><img alt="FAQ" src="https://img.shields.io/badge/FAQ-1D4ED8?style=for-the-badge"></a>
</p>

**Is it for you?**

| Good fit | Probably not |
|---|---|
| You use Claude Code and often give it work with several parts. | You mostly ask short questions; the leader answers those itself. |
| You also have Codex, Gemini (Antigravity), a free API or local models, and one quota runs out while the others sit idle. | You always want one fixed model. |
| You want to see why a model was chosen. | You need an English-only tool: commands and reference documents are in Turkish. |

**Quick install** (macOS / Linux / Git Bash):

```sh
git clone https://github.com/yigityildiz0/orkestra ~/.claude/skills/orkestra && python3 -I ~/.claude/skills/orkestra/scripts/ork.py kur
```

Windows (PowerShell), the ZIP route and the remaining setup steps are under [Install](#install).

## Contents

- [Features](#features)
- [How a task is routed](#how-a-task-is-routed)
- [Using it with Pixel Office](#using-it-with-pixel-office)
- [Install](#install)
- [Use](#use)
- [Update](#update) · [New models: keep it current](#new-models-keep-it-current)
- [What changed in this release](#what-changed-in-this-release)
- [Help and details](#help-and-details): FAQ, troubleshooting, settings, privacy, uninstall
- [Repository layout](#repository-layout) · [Contributing](#contributing) · [License](#license)

## Features

| | Feature | What it means for you |
|---|---|---|
| 🎯 | **Quality floor** | Every task class has a quality threshold. A model below it is never picked to produce the result; when quota runs short, the job waits instead of falling back to a weaker model. |
| 📊 | **Capacity aware** | Reads what is left in each subscription pool (Claude, Codex, Gemini/Antigravity), plus optional free APIs and local models. Never spends below your per-pool floors and keeps a last share for critical work. |
| 🧭 | **Leader ceiling** | Workers never exceed the leader's own model and effort. If a task needs more, it asks you instead of quietly downgrading. |
| ✅ | **Verification that can fail** | Output is checked by external evidence first (tests, schemas, link lookups, the research gate `ork kapi`), then by a different model family. The leader never grades its own work. |
| 🤝 | **Sub-agents by default** | Substantial work goes to workers without you asking; the leader plans, merges and verifies. Parts that write the same file, repository or service never run at the same time. Say "do not use sub-agents" to keep the work in the chat. |
| 📝 | **Briefs sized to the worker** | Every model role has a brief level (B1 to B3). A small model gets a stricter brief: fixed fields, a done criterion, a copy-exactly output template. `ork brief --denetle` lints a brief before it is sent. |
| 🪜 | **Escalation ladder** | A failed result is retried once on the same model, then moved up one step (at most two), then handed back to the leader. Every step records why. |
| 🧱 | **Cheap workers, fenced in** | Small models (Haiku, Luna, Terra, Hydrogen) never take code, hard, critical, synthesis or irreversible work, never see health or secret data, and never verify someone else's output. Fact-heavy work goes to them only when something outside can check the result. Starting cheap and promoting after measured success are **off by default** (`ucuz_isci.acik` in `data/siniflar.json`). |
| 🔒 | **Privacy by default** | Data with no declared class counts as unknown. Health and secret data stays on the host provider and local models unless you explicitly approve otherwise. |
| 🔄 | **Self-updating registry** | The skill knows its own repository (`UPDATE.md`, `ork surum`). `/orkestra-guncelle` finds new models, successors and retirements, and records every score with its source link. |
| 🪶 | **Cheap to run** | The scripts use only the Python standard library and call no model themselves; reading quota and choosing a model cost zero tokens. |

## How a task is routed

```mermaid
flowchart TD
    T["Your task"] --> P["Split: what each part writes and waits for"]
    P --> C["Classify: class, domain, data class, size"]
    C --> Q["Read quota per pool"]
    Q --> S["ork sec: model, effort, platform"]
    S --> B["Brief at level B1 / B2 / B3 for the target family"]
    B --> W["Workers run: independent parts in parallel, colliding parts in turn"]
    W --> G{"Gate: schema, tests, sources, counts"}
    G -->|"pass"| V["Cross-family check"]
    G -->|"fail"| L["Ladder: retry once, then one step up"]
    L --> W
    V --> R["Leader reports the choice and every worker"]
```

1. **Split**: each part lists what it writes and which part it waits for. One topic stays one part.
2. **Classify**: task class (mechanical, simple, research, normal, code, hard, critical), domain, data class, size.
3. **Read quota**: remaining share per pool; unreadable pools count as unknown and are never preferred.
4. **Select**: `ork sec` ranks every model that clears the quality bar by expected cost and returns the model, effort, platform, a ready call line, fallbacks and, for every model it did not pick, the reason.
5. **Brief**: each part gets a brief written for the target model family and level.
6. **Run, gate and verify**: `ork sec --plan` sorts the parts into waves; each wave runs in parallel. Workers return; a deterministic gate checks what can be checked mechanically, then a different family checks the rest.
7. **Report**: the leader states the choice up front and lists every worker at the end.

Work that takes only a few tool calls is not handed over: the leader just does it.

**What `ork sec` can answer** (exit codes):

| Exit | Meaning | What happens next |
|---|---|---|
| `0` | A model was chosen (or a route / manual path) | The leader runs the worker. |
| `4` | Needs your answer or approval | You are asked, for example before a floor is crossed. |
| `5` | Wait: no pool has room yet | The message says when the earliest pool reopens. |
| `3` / `2` | Error / invalid name | Fix the input; `ork alanlar` lists valid names. |

## Using it with Pixel Office

[Pixel Office](https://github.com/yigityildiz0/claude-pixel-office) is a Claude Code mod that draws your session as a live pixel office in a side pane. Orkestra decides **who does what**; Pixel Office lets you **watch it happen**. Neither needs the other, but together you see at a glance which sub-task went to which platform.

[![Get Pixel Office](https://img.shields.io/badge/Get-Pixel%20Office-f0883e?style=for-the-badge&logo=github)](https://github.com/yigityildiz0/claude-pixel-office/releases/latest)
[![Pixel Office repository](https://img.shields.io/badge/Repository-claude--pixel--office-555?style=for-the-badge&logo=github)](https://github.com/yigityildiz0/claude-pixel-office)

```mermaid
flowchart TB
    BOSS["Boss desk: your Claude Code chat, the leader"] --> ORK["Orkestra picks model, effort and platform per sub-task"]
    ORK --> CL["Claude subagents: one desk each"]
    ORK --> CX["Codex runs: outside-expert desks"]
    ORK --> AG["Antigravity runs: outside-expert desks"]
    CL --> BACK["Results return to the boss, who gates and verifies them"]
    CX --> BACK
    AG --> BACK
    PO["Pixel Office pane"] -.->|"watches, never calls a model"| CL
    PO -.-> CX
    PO -.-> AG
```

![An Antigravity run at its own desk next to two Claude subagents, with the boss counter, gauges and ticker](docs/img/piksel-ofis-dis-uzman.png)

- **Marker 1, an outside expert:** an Antigravity run at its own desk, labelled *Dış Uzman* (outside expert), with the model and effort on the plate. A Codex run gets the same kind of desk with its own badge.
- **Marker 2, ticker:** *Dış Uzman … başladı · Antigravity*: a worker started on that platform.
- **Marker 3, boss counter:** *ALT AJAN 3 · Claude 2 · Codex 0 · Antigravity 1*: how many workers run, per platform.
- **Marker 7, Claude subagents:** two desks at *Sonnet 5.5 · orta* (a mid-tier Claude model at medium effort), the kind of seat a research or reading task gets when it does not need the strongest model.

![Six Claude subagents at their desks under the boss, with the scoreboard and gauge shelf](docs/img/piksel-ofis-calisan-ekip.png)

The boss is your leader session; each desk plate shows the model and effort the selector chose, which is how you can check at a glance that research went to a cheaper model while the hard part stayed on a stronger one.

> **About the screenshots.** They come from the author's own build of the office. That build draws a private character set; in the pictures its sign is repainted to read *Piksel Ofis* and the platform badges are redrawn. Model names are only examples of what was running at the time. Prompt text and personal names are blurred. The published plugin draws its own original figures. More pictures and a tour of every gauge: [Pixel Office README](https://github.com/yigityildiz0/claude-pixel-office#a-tour-in-pictures).

**Get Pixel Office** (run in Claude Code):

```
/plugin install piksel-ofis --marketplace yigityildiz0/claude-pixel-office
```

Then run `/reload-plugins` in chats that are already open, and `/ofis` to open the pane. Orkestra needs no setting for it: the office finds outside runs from this chat's shell calls and from the Codex and Antigravity session files.

## Install

**Requirements:** Python 3.10 or newer and Claude Code. Every push is tested on Linux (3.10, 3.12, 3.14) and Windows (3.12, 3.14); macOS is not tested automatically. Codex, Antigravity and free APIs are optional; a platform that is not installed stays closed during discovery. No GPU and no extra packages. One selection takes about a second and 60 MB of memory (measured on Windows 11, Python 3.14).

**Who runs the work:** `ork sec` picks the model and prints the call. Claude then starts Claude workers with its Agent tool, and `ork suru calistir` starts the external ones (Codex, Antigravity, free APIs).

```mermaid
flowchart LR
    A["1. Put the skill in ~/.claude/skills/orkestra"] --> B["2. ork kur: menu command + personal files"]
    B --> C["3. Edit ~/.orkestra: rules and platforms"]
    C --> D["4. ork kontrol, then a new session"]
```

1. **Put this repository in your skills folder.**

   ```sh
   # macOS / Linux / Git Bash
   git clone https://github.com/yigityildiz0/orkestra ~/.claude/skills/orkestra
   ```

   ```powershell
   # Windows PowerShell
   git clone https://github.com/yigityildiz0/orkestra "$HOME\.claude\skills\orkestra"
   ```

   No git? Download [orkestra.zip](https://github.com/yigityildiz0/orkestra/releases/latest/download/orkestra.zip) from the latest release and unpack it so that `SKILL.md` ends up at `~/.claude/skills/orkestra/SKILL.md`.

2. **Run the installer.** It copies the `/orkestra-guncelle` menu command (shipped under `references/komut-sablonlari/`) to `~/.claude/commands` and creates your personal files in `~/.orkestra` from the examples. Files you already have are left alone.

   ```sh
   python3 -I ~/.claude/skills/orkestra/scripts/ork.py kur
   ```

   ```powershell
   # Windows PowerShell
   python -I "$HOME\.claude\skills\orkestra\scripts\ork.py" kur
   ```

   Below, `ork` stands for this command (`python3 -I ~/.claude/skills/orkestra/scripts/ork.py`). `ork kur --kuru` shows what it would do without writing anything.

3. **Edit the two personal files in `~/.orkestra`:**
   - `kullanici-kurallari.json`: your rules (floors, banned model families, privacy lists, extra-cost policy).
   - `platformlar.json`: your platforms and pools. Codex and Antigravity start as `"durum": "kapali"` (closed); set `"aktif"` for the ones you actually have. `ork kesif --giris` shows which CLIs are installed and signed in.

4. **Check the setup, then start a new Claude Code session.**

   ```sh
   ork kontrol
   ```

`~` is your home folder (`%USERPROFILE%` on Windows). Personal files live only in `~/.orkestra` and never in this repository.

## Use

| Command | What it does |
|---|---|
| `/orkestra <task>` | Classify the task, choose, split, run, verify. |
| `/orkestra kota` | Remaining quota per pool. |
| `/orkestra hafif <task>` | Light: the cheapest model that still meets the threshold, at most 2 workers. |
| `/orkestra ultra <task>` | Ultra: top tier allowed, verified by a different family. Floors and privacy still apply. |
| `/orkestra neden <model> <class>` | Why a model was chosen or ruled out. |
| `/orkestra plan` | Weekly plan: target per day for each pool. |
| `/orkestra aç` / `kapat` | Orchestrate every substantial task in this session, or stop. |
| `/orkestra-guncelle [hizli \| tam \| surum \| platform \| platform-ekle <name> \| model <name>]` | Update the model and platform registry. `surum` compares the skill itself with the latest release. `tam` plans source-backed web research for the platforms you own. |

### Example: which model for a coding task?

```sh
ork sec --sinif kod --alan kod --claude 5s=80,hafta=70
```

With only Claude switched on (the shipped example settings) and Opus at medium effort as the leader, 4.3.0 answers as below. The real output is in Turkish and longer; this is a summary:

| Field | Answer |
|---|---|
| Chosen | Sonnet, medium effort, as a Claude subagent |
| Expected cost score | Sonnet medium 2.48 · Opus low 3.73 · Opus medium 4.13 (lower wins) |
| Ruled out | Haiku: small models do not write code. Sonnet low: below the effort floor. Opus high: above the leader's own effort. |
| Reviewer | Opus, low effort, marked *weak* because it is the same family; with Codex or Antigravity switched on, another family can review |

The choice changes with your quota, your rules and your leader model.

The keywords are Turkish (`hafif` = light, `kota` = quota, `neden` = why, `aç`/`kapat` = on/off, `guncelle` = update). You can also steer in plain words:

| You say | Orkestra does |
|---|---|
| "use 4 agents" | Sets the worker count. |
| "do not use sub-agents" | Keeps the whole task in this chat. |
| "run this on Codex" | Forces that platform (`--zorla`), still inside privacy rules. |
| "do not spend Claude" | Runs in light mode. |
| "do it with the best" | Runs in ultra mode. |

Command-line helpers (`ork <name>`):

| Command | What it does |
|---|---|
| `ork sec --sinif … --alan …` | The selector on its own: model, effort, platform and the reason for every model left out. |
| `ork sec --plan <parts.json>` | Chooses for every part and prints the waves: what runs in parallel, what waits. |
| `ork brief --rol <role> --is-turu <type>` | A brief at the role's level; `--denetle <file>` lints one you wrote. |
| `ork kapi --tur arastirma --dosya <report>` | The research gate: unsourced numbers, missing quotes, inconsistent bases, "not found" without two search routes. Exit 0 verified, 1 refuted, 5 could not be verified. |
| `ork olc ozet --brif` | Per model, effort, job type and brief level: first-attempt acceptance, promotions and demotions. |
| `ork olc kalibre` | Measures how much plan quota a call costs from your own quota history; says "not measured" when it cannot. |

<details>
<summary><b>More command-line helpers</b></summary>

| Command | What it does |
|---|---|
| `ork surum` | Compares this copy with the latest release on GitHub. Read-only; exits 5 if GitHub cannot be reached. |
| `ork kota [--havuz <pool>] [--claude hafta=<left>,5s=<left>]` | Quota read on its own; `--claude` passes Claude's share by hand. |
| `ork plan` | Weekly plan: target per pool per day, ahead or behind. |
| `ork kesif --giris` | Which platform CLIs are installed and signed in. |
| `ork neden <role\|id> <class>` | Why a model was chosen or ruled out for a class. |
| `ork alanlar` | Valid domain, sub-domain and class names. |
| `ork devam` | Unfinished jobs with progress; model-free. |
| `ork suru calistir --devam <job_id>` | Resume an interrupted batch of outside workers; finished items are skipped. |
| `ork gizlilik tara --dosya <file>` | Privacy scan: reports the finding type and line, never the value. |
| `ork temizle` | Rotates Orkestra's own logs and temp files. Dry run by default; `--uygula` applies. Backups, personal rules and platform files are never deleted. |
| `ork kur --denetle` | Checks the installed menu command and personal files without changing them; exits 1 if something is out of date. |

`ork --help` prints the full command-line reference.

</details>

## Update

- **Let your AI assistant do it:** say "update Orkestra". [UPDATE.md](UPDATE.md) in the folder names this repository, the installed version and the safe steps. `ork surum` only checks and changes nothing.
- **By hand:** `git -C ~/.claude/skills/orkestra pull`, then `ork kur` once more to refresh the menu command. If you installed from the ZIP, download the [latest orkestra.zip](https://github.com/yigityildiz0/orkestra/releases/latest/download/orkestra.zip) and unpack it over the old folder; your personal files in `~/.orkestra` are not touched.
- **Models and platforms:** `/orkestra-guncelle`. Run it when a new model ships, or about once a month.

## New models: keep it current

> [!IMPORTANT]
> Installing is not enough. Orkestra picks models from its own data files, so a model that shipped after your install is unknown to it until you update. Whenever a new model or platform appears, run `/orkestra-guncelle`, and pull the skill (`git -C ~/.claude/skills/orkestra pull`) for new releases. If a model is still missing or wrongly rated, ask your AI assistant to add or fix it in `data/`; it can do that when asked.

## What changed in this release

**4.3.0: sound effects, a clearer Opus/Sonnet split, and settings that really apply.**

- **Sound effects have a route:** your library first, then Codex Sound for natural sounds or code for interface sounds. Audio analysis tries Astra first; video stays with Gemini Neon.
- **Opus for open-ended and creative work, Sonnet for work with a clear recipe.** Briefs name the steps that need your permission.
- **Block old versions in one line:** `yasak.en_eski_surum`.
- **Memory check before a heavy wave:** the guidance now also counts other open sessions.
- **Fixed:** an old local patch could silently hide new settings, such as the Sonnet effort ceiling. Generated briefs again tell workers not to guess.

Full list: [CHANGELOG.md](CHANGELOG.md).

<details>
<summary><b>4.1.0 to 4.2.0 changes</b></summary>

**4.2.0:** Sonnet effort is capped at high, and model notes cover Opus 5.6 and Sonnet 5.6.

**4.1.1: a Linux and macOS fix, and names in Turkish.**

- **No more lost answers on Linux and macOS** when a worker leaves a child process behind.
- **`--alan yazım` and `--sinif Araştırma` just work;** Turkish and capital letters are accepted in names.
- **Tests run on every push,** before and after installation.

**4.1.0: sub-agents by default, and a skill that can update itself.**

- **Substantial work goes to sub-agents** without you asking. The leader plans, merges and verifies; short work stays in the chat.
- **Parallel only when nothing collides.** Parts that write the same file, folder, repository or service run one after the other.
- **"Update Orkestra" works with any assistant.** `UPDATE.md` names the repository and the safe steps; `ork surum` compares versions.
- **An effort floor.** Sonnet no longer runs below medium effort. Your own floor goes into `efor_tabani`; `max_efor_yasak` switches off maximum effort.
- **No fixed agent limit.** The leader picks the number from your remaining quota, the job and what you say. For a hard cap, `es_zamanli_ajan: 3` keeps Claude agents and external workers together at three.
- **Readable agent names** (`kod: login form`), and model notes that label vendor claims, measurements and user comments separately.
- **Fixed:** the published model data failed its own schema check without personal settings, two data files were missing from the package, and Turkish letters broke in piped output on Windows.

</details>

<details>
<summary><b>4.0.0 changes</b></summary>

**One equation decides.** Every model that clears the quality bar now competes on *expected cost*: what the run costs, priced by how scarce that quota is, plus what a wrong answer would cost you. When a weekly limit runs low its price rises, so work moves to a smaller model or another subscription on its own.

| Task (plenty of Claude quota left) | 3.0 picked | 4.0 picks |
|---|---|---|
| Everyday code | Opus, high effort | Sonnet, medium effort |
| Hard task | Opus, high effort | Opus, low effort |
| Critical task | Opus, xhigh effort | Opus, low to high effort, depending on the area |

- **Claude Opus 5.6 and Sonnet 5.6** replace the 5.5 versions in the model data.
- **No silent downgrade.** If a model refuses a task or is unavailable, Orkestra retries once, then moves to an equal model from another family and tells you. It never slips to an older model.
- **Prompt rules rewritten** from Anthropic's guides for Opus 5.6 and Sonnet 5.6: a goal and a definition of done instead of step-by-step recipes, no "double-check" lines, one test run for the change and one full run at the end.
- **Opus can work under Opus.** Reading and narrow code go to Sonnet or Haiku; design, hard code and synthesis can go to Opus.
- **Fixed:** briefs used the UTC date, so around midnight they could carry the wrong day.

</details>

<details>
<summary><b>3.0.x changes</b></summary>

- **3.0.1: no separate clinical or finance category.** The fixed top-quality floor for clinical and finance/legal work is gone. A sub-area now only carries general difficulty signals (`olgu_riski`, `alan_uzmanligi`, plus `test_yok` when there is no outside check); the rubric decides the class, and the cheap-worker fence looks at signals instead of the area label. Work with an outside check (`--dis-kanit`, `--dogrulayici-var`) gets cheaper; fact-heavy work nobody can verify stays on a strong model. The brief guide also says a worker deletes only the files it created, by name. The suite is 852 tests.
- **Selection is explained, not just made.** A model that was picked no longer shows up under "ruled out"; every ruled-out model carries a reason and the access path it would have used (for example `sonnet@high|claude-agent`).
- **Claude quota saving.** Before a task stays on Opus, the selector first looks for a non-Claude candidate that is still inside the quality band, then for Sonnet, then Haiku. It never leaves the band to do so.
- **Verifier tier.** A cheap producer is verified by a different family at least one tier higher; if none exists, the output says "gate required".
- **The research gate** (`ork kapi`) and a counting gate that re-derives every number, plus schema and scope gates.
- **Brief levels** B1 to B3 with six job-type modules (research collection, counting, extraction, code build, bug finder, media analysis).
- **Measurement fields** in the log (attempt, gate result, first-attempt acceptance, escalation reason) and `ork olc ozet --brif`, `ork olc kalibre`. Corrupt log data is ignored rather than trusted.
- **Housekeeping.** The menu command template moved to `references/komut-sablonlari/` (`ork kur` installs it as before); the long playbook is replaced by the shorter `references/is-turleri.md`; banned model families no longer appear in quota reads or plans; the suite is 848 tests.

</details>

Older versions and their notes: [Releases](https://github.com/yigityildiz0/orkestra/releases).

## Help and details

<details>
<summary><b>FAQ</b></summary>

**Does Orkestra spend tokens of its own?**
No. The scripts call no model; reading quota and choosing a model cost zero tokens. Only the workers the leader starts use quota.

**Do I need Codex, Antigravity or a free API?**
No. With Claude Code alone it still picks the model and effort for Claude subagents. A platform that is not installed or is still `"kapali"` is simply never a candidate.

**What happens when quota runs out?**
The job waits instead of dropping to a model below the quality floor. `ork sec` exits with 5 and says when the earliest pool reopens.

**Can I force a model or platform?**
Yes: say so in plain words ("run this on Codex") or pass `--zorla <role>[:effort]` to `ork sec`. Bans and privacy rules still apply.

**How does it know my Claude quota?**
Claude's quota has no programmatic endpoint. Pass it with `--claude 5s=<left>,hafta=<left>`, or let the leader read it from the usage screen. Unreadable pools count as unknown and are never preferred.

**Why are the commands in Turkish?**
The skill and its reference documents are written in Turkish; the skill description is bilingual (Turkish and English).

</details>

<details>
<summary><b>Troubleshooting</b></summary>

| Symptom | Fix |
|---|---|
| `HATA kişisel dosya yok, örnek veri yüklendi` | The personal files are missing. Run `ork kur`, then edit them. `--ornek-kabul` only tries the selector with the sample data. |
| `/orkestra-guncelle` is not in the `/` menu | Run `ork kur` and open a new session. |
| A platform is never chosen | It is still closed in `platformlar.json`, or not signed in. Check with `ork kesif --giris`. |
| A pool shows as unknown | Its quota cannot be read. Claude's quota has no programmatic endpoint: pass it with `--claude 5s=<left>,hafta=<left>`, or let the leader read it from the usage screen. |
| `ork sec` exits with 4 or 5 | 4: the selector needs your answer or approval first. 5: no pool has room yet; the message says when the earliest one reopens. |
| `ork kapi` exits with 5 | Nothing was refuted, but a source could not be checked (blocked page, no network). Re-run later or check the source by hand. |
| `ork kontrol` fails | Check `python --version` (3.10 or newer). If it still fails, open an issue with the output. |

</details>

<details>
<summary><b>Settings in detail</b></summary>

Precedence when rules conflict, highest first:

1. **Your explicit request in the chat** (model, platform, worker count, mode). It cannot override bans or privacy.
2. **Your rules:** `~/.orkestra/kullanici-kurallari.json` (banned families, floors, reserves, extra-cost ban).
3. **Project rule:** a `.orkestra.json` found by searching up from the working folder. `"gizli": true` or `"yasak_havuz": [...]` keeps the listed pools out of that project. If the file cannot be read, Orkestra stops with an error instead of ignoring it.
4. **The selector:** `data/` and `references/algoritma.md`.
5. **The leader's judgement:** it may override the selector, but must write the reason as `LİDER KARARI: ...`.

| Setting | Where | Notes |
|---|---|---|
| Personal folder | `ORKESTRA_DIR` environment variable | Default `~/.orkestra`. |
| Platforms and pools | `~/.orkestra/platformlar.json` | `"durum": "aktif"` or `"kapali"`; each pool has a privacy label. |
| Cheap workers | `ucuz_isci.acik` in `data/siniflar.json` | Off by default. |
| Effort floor | `efor_tabani` in your rules | For example `{"opus": "medium"}`. It only raises the general floor. |
| No maximum effort | `max_efor_yasak` in your rules | `true` keeps `max` out of every automatic choice. |
| Oldest allowed version | `yasak.en_eski_surum` in your rules | For example `{"anthropic/opus": "5.6"}` blocks every older Opus. |
| Order inside a pool | `oncelik` on a model in `platformlar.json` | Smaller goes first among models of equal quality. |
| Claude API credit | `claude_api.acik` in your rules + `ORKESTRA_CLAUDE_API_KEY` | Off by default; the key is read only from the environment variable, never from a file. |

Numbers and thresholds live in `data/`, not in the code; `references/algoritma.md` explains the formula.

</details>

<details>
<summary><b>Privacy</b></summary>

Every request carries a data class. If none is given, your default from `kullanici-kurallari.json` applies (typically `bilinmiyor`, unknown).

| Data class | Meaning | Allowed pools |
|---|---|---|
| `genel` | Public, non-personal | private, external, public |
| `bilinmiyor` | Not declared | private only |
| `kisisel` | Personal data or notes, third-party data | private only |
| `gizli` | Secrets, unpublished or financial/identity data | host provider and local models only (others need `--dis-onay`) |
| `saglik` | Health or clinical data | host provider and local models only (others need `--dis-onay`), plus human approval |

- **Pool labels:** `ozel` = your own subscription whose data is not used for training; `dis` = prompts may be used to improve the platform; `kamu` = everything sent counts as public (free platforms).
- **Before anything goes to a free platform** (`ork bedava`) it is scanned for keys, tokens, ID and card numbers, e-mail, phone numbers, health terms and banned paths. Any match stops the call with zero requests sent.
- **"I anonymised it"** does not make data `genel` on its own: the scan cannot catch every name or address in free text, so the declared class is the real gate.
- Mixed work is split: public parts run as `genel`, the sensitive core stays on the private branch.
- Secrets are never read or printed; keys are known only by their environment variable names.

Full rules (in Turkish): [references/gizlilik.md](references/gizlilik.md).

</details>

<details>
<summary><b>Uninstall</b></summary>

1. Delete the skill folder `~/.claude/skills/orkestra`.
2. Delete the menu command `~/.claude/commands/orkestra-guncelle.md`.
3. Optional: delete `~/.orkestra` too if you also want to drop your rules, platform file and measurement history.

</details>

## Repository layout

| Path | Contents |
|---|---|
| `SKILL.md` | Entry point the leader reads. |
| `references/` | Detail read on demand: algorithm, briefs, job types, privacy, update flow, platform notes (in Turkish). |
| `references/komut-sablonlari/` | The `/orkestra-guncelle` menu command template that `ork kur` installs. |
| `scripts/ork.py`, `scripts/ork/` | The command-line tool: selector, quota reader, discovery, updater, research gate. |
| `data/` | Public model data, schemas and `*.ornek.json` examples of the personal files. |
| `UPDATE.md`, `CHANGELOG.md` | Where this copy came from and how to update it; what changed. |
| `docs/img/` | Pixel Office screenshots used in this README. |
| `tests/` | Test suite, run by `ork kontrol`. |

The skill and its reference documents are written in Turkish; the skill description is bilingual.

## Contributing

Run `ork kontrol` before every change and add a test for new behavior. Before publishing, `ork disa-aktar --kuru` must come back clean (no personal data). The rules are in [AGENTS.md](AGENTS.md).

## License

[MIT](LICENSE). Third-party scores and licensing notes: [NOTICE.md](NOTICE.md). Claude, Codex, Antigravity and Gemini are named only as platform labels; this project is not affiliated with or endorsed by their owners.

Some working methods are adapted from Avenox's [avenoxskills](https://github.com/avenoxai/avenoxskills) repository (MIT) and public content; Avenox is not affiliated with this project and has not endorsed it.

---

<a id="turkce"></a>

[English](#english) · **Türkçe**

<p align="center">
  <img src="assets/kapak-tr.png" alt="Orkestra kapağı: İşe göre model ve efor seçer." width="100%">
</p>

# Orkestra

Alt ajanlı ve çok adımlı işlerde model, efor ve platformu seçen bir Claude Code skill'i: **önce kalite, sonra kota**.

[![orkestra.zip indir](https://img.shields.io/badge/%C4%B0ndir-orkestra.zip-2ea44f?style=for-the-badge&logo=github)](https://github.com/yigityildiz0/orkestra/releases/latest/download/orkestra.zip)
[![Sürümler](https://img.shields.io/badge/S%C3%BCr%C3%BCmler-t%C3%BCm%C3%BC-555?style=for-the-badge&logo=github)](https://github.com/yigityildiz0/orkestra/releases)
[![Değişiklik günlüğü](https://img.shields.io/badge/De%C4%9Fi%C5%9Fiklik%20g%C3%BCnl%C3%BC%C4%9F%C3%BC-ne%20de%C4%9Fi%C5%9Fti-8250df?style=for-the-badge)](CHANGELOG.md)

Orkestra, Claude Code'da büyük bir işin hangi parçasını hangi yapay zekâ modelinin ve hizmetin üstleneceğini belirler.  
İşin gerektirdiklerine ve kalan kullanım hakkına bakar. Uygun modellerin kullanım hakkı yetmezse iş bekler.  
Birbirine bağlı olmayan parçalar aynı anda, çakışacak parçalar sırayla yürür.  
Sonuç, mümkünse testlerle veya kaynaklarla kontrol edilir. Ardından başka bir model ailesinden bir yapay zekâ sonucu inceler.

```mermaid
flowchart TD
    T["Verdiğin iş"] --> A["İşi değerlendir<br/>ve kalan kullanım hakkına bak"]
    A --> S["Modeli, hizmeti ve<br/>çaba düzeyini seç"]
    S --> W["Her parçaya açık talimat ver<br/>ve bağımsız parçaları aynı anda yürüt"]
    W --> C{"Kontrollerden geçti mi?"}
    C -->|"Evet"| V["Farklı bir model ailesinden<br/>bir modele incelet"]
    C -->|"Hayır"| L["Bir kez daha dene,<br/>gerekirse bir üst düzeye geç"]
    L --> W
    V --> R["Sonucu ve hangi modellerin<br/>çalıştığını bildir"]
```

<p align="center">
  <a href="#kurulum"><img alt="Kurulum" src="https://img.shields.io/badge/Kurulum-1D4ED8?style=for-the-badge"></a>
  <a href="#kullanım"><img alt="Kullanım" src="https://img.shields.io/badge/Kullan%C4%B1m-1D4ED8?style=for-the-badge"></a>
  <a href="#bir-iş-nasıl-yönlendirilir"><img alt="Nasıl çalışır" src="https://img.shields.io/badge/Nas%C4%B1l%20%C3%A7al%C4%B1%C5%9F%C4%B1r-1D4ED8?style=for-the-badge"></a>
  <a href="#yardım-ve-ayrıntılar"><img alt="Sık sorulanlar" src="https://img.shields.io/badge/S%C4%B1k%20sorulanlar-1D4ED8?style=for-the-badge"></a>
</p>

**Sana göre mi?**

| Uygun | Pek değil |
|---|---|
| Claude Code kullanıyor ve ona sık sık çok parçalı iş veriyorsun. | Çoğunlukla kısa soru soruyorsun; onları lider zaten kendisi yanıtlar. |
| Codex, Gemini (Antigravity), ücretsiz API ya da yerel modelin de var; biri tükenirken öbürleri boşta duruyor. | Her işte hep aynı modeli kullanmak istiyorsun. |
| Bir modelin neden seçildiğini görmek istiyorsun. | Yalnız İngilizce bir araç arıyorsun: komutlar ve başvuru belgeleri Türkçe. |

**Hızlı kurulum** (macOS / Linux / Git Bash):

```sh
git clone https://github.com/yigityildiz0/orkestra ~/.claude/skills/orkestra && python3 -I ~/.claude/skills/orkestra/scripts/ork.py kur
```

Windows (PowerShell), ZIP yolu ve kalan adımlar [Kurulum](#kurulum) bölümünde.

## İçindekiler

- [Özellikler](#özellikler)
- [Bir iş nasıl yönlendirilir](#bir-iş-nasıl-yönlendirilir)
- [Piksel Ofis ile kullanım](#piksel-ofis-ile-kullanım)
- [Kurulum](#kurulum)
- [Kullanım](#kullanım)
- [Güncelleme](#güncelleme) · [Yeni modeller: güncel tut](#yeni-modeller-güncel-tut)
- [Bu sürümde ne değişti](#bu-sürümde-ne-değişti)
- [Yardım ve ayrıntılar](#yardım-ve-ayrıntılar): SSS, sorun giderme, ayarlar, gizlilik, kaldırma
- [Depo yapısı](#depo-yapısı) · [Katkı](#katkı) · [Lisans](#lisans)

## Özellikler

| | Özellik | Sana ne kazandırır |
|---|---|---|
| 🎯 | **Kalite tabanı** | Her iş sınıfının bir kalite eşiği vardır. Eşiğin altındaki model sonucu üretmek için seçilmez; kota azalırsa iş zayıf modele düşmez, sıraya girer. |
| 📊 | **Kapasiteye duyarlı** | Abonelik havuzlarının (Claude, Codex, Gemini/Antigravity), isteğe bağlı ücretsiz API'lerin ve yerel modellerin kalanını okur. Havuz başına koyduğun tabanların altına inmez, son payı kritik işe ayırır. |
| 🧭 | **Şef tavanı** | İşçi, liderin kendi model ve eforunu aşmaz. İş daha fazlasını gerektiriyorsa sessizce düşürmez, sana sorar. |
| ✅ | **Kalabilen doğrulama** | Çıktıyı önce dış kanıt (test, şema, bağlantı sorgusu, araştırma kapısı `ork kapi`), sonra farklı bir model ailesi denetler. Lider kendi işine not vermez. |
| 🤝 | **Varsayılan olarak alt ajan** | Esaslı iş, sen söylemeden işçilere gider; lider planlar, birleştirir ve doğrular. Aynı dosyaya, depoya ya da hizmete yazan parçalar hiçbir zaman aynı anda çalışmaz. "Alt ajanda yapma" dersen iş sohbette kalır. |
| 📝 | **İşçiye göre brief** | Her model rolünün bir brief düzeyi vardır (B1-B3). Küçük model daha sıkı brief alır: sabit alanlar, bitti ölçütü, birebir çıktı şablonu. `ork brief --denetle` brief'i göndermeden önce denetler. |
| 🪜 | **Yükseltme merdiveni** | Başarısız sonuç önce aynı modelde bir kez denenir, sonra bir basamak yukarı çıkar (en çok iki basamak), sonra lidere döner. Her basamak gerekçesini kaydeder. |
| 🧱 | **Ucuz işçi, çitin içinde** | Küçük modeller (Haiku, Luna, Terra, Hydrogen) kod, zor, kritik, sentez ya da geri alınamaz işe girmez, sağlık verisini ve gizli veriyi görmez, başkasının çıktısını doğrulamaz. Olgu ağırlıklı işi yalnız sonucu dışarıdan denetlenebiliyorsa alır. Ucuz başlamak ve ölçülmüş başarıdan sonra terfi **varsayılan olarak kapalıdır** (`data/siniflar.json` içinde `ucuz_isci.acik`). |
| 🔒 | **Varsayılan olarak gizlilik** | Veri sınıfı belirtilmemişse "bilinmiyor" sayılır. Sağlık ve gizli veri, sen açıkça onaylamadıkça yalnız host sağlayıcıda ve yerel modellerde kalır. |
| 🔄 | **Kendini güncelleyen kayıt** | Beceri kendi deposunu bilir (`UPDATE.md`, `ork surum`). `/orkestra-guncelle` yeni modelleri, halefleri ve emeklilikleri bulur; her puanı kaynak bağlantısıyla yazar. |
| 🪶 | **Ucuz çalışır** | Betikler yalnız Python standart kitaplığını kullanır, kendileri model çağırmaz; kota okumak ve model seçmek sıfır token harcar. |

## Bir iş nasıl yönlendirilir

```mermaid
flowchart TD
    T["Görevin"] --> P["Böl: her parça ne yazar, neyi bekler"]
    P --> C["Sınıfla: sınıf, alan, veri sınıfı, boyut"]
    C --> Q["Havuz başına kotayı oku"]
    Q --> S["ork sec: model, efor, platform"]
    S --> B["Hedef aileye göre B1 / B2 / B3 brief"]
    B --> W["İşçiler koşar: bağımsızlar paralel, çakışanlar sırayla"]
    W --> G{"Kapı: şema, test, kaynak, sayım"}
    G -->|"geçti"| V["Farklı aile denetimi"]
    G -->|"kaldı"| L["Merdiven: bir kez tekrar, sonra bir basamak yukarı"]
    L --> W
    V --> R["Lider seçimi ve her işçiyi bildirir"]
```

1. **Bölme:** her parçanın ne yazdığı ve hangi parçayı beklediği yazılır. Tek konuluk iş tek parça kalır.
2. **Sınıflama:** iş sınıfı (mekanik, basit, araştırma, normal, kod, zor, kritik), alan, veri sınıfı, boyut.
3. **Kota okuma:** havuz başına kalan pay; okunamayan havuz "bilinmiyor" sayılır ve öne geçmez.
4. **Seçim:** `ork sec`, kalite sınırını geçen modelleri beklenen maliyete göre sıralar; modeli, eforu, platformu, hazır çağrı satırını, yedekleri ve seçilmeyen her model için nedeni verir.
5. **Brief:** her parçaya hedef model ailesine ve düzeye göre yazılmış bir brief gider.
6. **Yürütme, kapı ve doğrulama:** `ork sec --plan` parçaları dalgalara dizer; aynı dalgadakiler paralel koşar. İşçiler döner; mekanik olarak denetlenebilen şeyi deterministik bir kapı denetler, kalanını farklı bir aile.
7. **Bildirim:** lider seçimi başta söyler, sonda her işçiyi listeler.

Birkaç araç çağrısıyla biten iş devredilmez: lider kendisi yapar.

**`ork sec` ne yanıt verebilir** (çıkış kodları):

| Çıkış | Anlamı | Sonra ne olur |
|---|---|---|
| `0` | Model seçildi (ya da rota / elle yol) | Lider işçiyi başlatır. |
| `4` | Yanıtın ya da onayın gerekiyor | Sana sorulur; örneğin bir taban delinmeden önce. |
| `5` | Bekle: hiçbir havuzda yer yok | Mesaj, en erken havuzun ne zaman açılacağını söyler. |
| `3` / `2` | Hata / geçersiz ad | Girdiyi düzelt; geçerli adları `ork alanlar` listeler. |

## Piksel Ofis ile kullanım

[Piksel Ofis](https://github.com/yigityildiz0/claude-pixel-office) (Pixel Office), oturumunu yan panelde canlı bir piksel ofis olarak çizen bir Claude Code modudur. Orkestra **kimin ne yapacağına** karar verir; Piksel Ofis bunu **olurken izletir**. İkisi birbirine bağımlı değildir, ama birlikte hangi alt görevin hangi platforma gittiğini tek bakışta görürsün.

[![Piksel Ofis'i edin](https://img.shields.io/badge/Edin-Piksel%20Ofis-f0883e?style=for-the-badge&logo=github)](https://github.com/yigityildiz0/claude-pixel-office/releases/latest)
[![Piksel Ofis deposu](https://img.shields.io/badge/Depo-claude--pixel--office-555?style=for-the-badge&logo=github)](https://github.com/yigityildiz0/claude-pixel-office)

```mermaid
flowchart TB
    BOSS["Patron masası: senin Claude Code sohbetin, lider"] --> ORK["Orkestra her alt görev için model, efor ve platform seçer"]
    ORK --> CL["Claude alt ajanları: her birine bir masa"]
    ORK --> CX["Codex koşuları: dış uzman masaları"]
    ORK --> AG["Antigravity koşuları: dış uzman masaları"]
    CL --> BACK["Sonuçlar patrona döner, patron kapıdan ve doğrulamadan geçirir"]
    CX --> BACK
    AG --> BACK
    PO["Piksel Ofis paneli"] -.->|"izler, model çağırmaz"| CL
    PO -.-> CX
    PO -.-> AG
```

![Kendi masasında bir Antigravity koşusu, yanında iki Claude alt ajanı; patron sayacı, göstergeler ve şerit](docs/img/piksel-ofis-dis-uzman.png)

- **1 numara, dış uzman:** kendi masasında bir Antigravity koşusu; etiketi *Dış Uzman*, plakasında model ve efor yazar. Codex koşusu da kendi rozetiyle aynı türden bir masa alır.
- **2 numara, şerit:** *Dış Uzman … başladı · Antigravity*: o platformda bir işçi başladı.
- **3 numara, patron sayacı:** *ALT AJAN 3 · Claude 2 · Codex 0 · Antigravity 1*: platform başına kaç işçi çalışıyor.
- **7 numara, Claude alt ajanları:** *Sonnet 5.5 · orta* masaları (orta kademe Claude modeli, orta efor): en güçlü modele gerek olmayan araştırma ya da okuma işinin oturduğu yer.

![Patronun altında masalarında çalışan altı Claude alt ajanı; skor tabelası ve gösterge rafı](docs/img/piksel-ofis-calisan-ekip.png)

Patron, lider oturumundur; her masa plakası seçicinin seçtiği model ve eforu gösterir. Böylece araştırmanın ucuz modele gittiğini, zor kısmın güçlü modelde kaldığını tek bakışta denetlersin.

> **Ekran görüntüleri hakkında.** Yazarın kendi ofis sürümünden alındı. O sürüm özel bir karakter seti çizer; resimlerde tabelası *Piksel Ofis* olarak yeniden boyandı, platform rozetleri yeniden çizildi. Model adları o sırada çalışanlardan yalnız örnektir. Prompt metinleri ve kişisel adlar bulanıklaştırıldı. Yayınlanan eklenti kendi özgün figürlerini çizer. Daha fazla resim ve her göstergenin turu: [Pixel Office README](https://github.com/yigityildiz0/claude-pixel-office#a-tour-in-pictures) (İngilizce; Türkçe sürüm aynı depoda `#turkce`).

**Piksel Ofis'i kur** (Claude Code içinde çalıştır):

```
/plugin install piksel-ofis --marketplace yigityildiz0/claude-pixel-office
```

Sonra açık sohbetlerde `/reload-plugins`, paneli açmak için `/ofis`. Orkestra'da bunun için ayar gerekmez: Ofis, dış koşuları bu sohbetin kabuk çağrılarından ve Codex ile Antigravity oturum dosyalarından bulur.

## Kurulum

**Gereksinim:** Python 3.10 ya da üstü ve Claude Code. Her gönderim Linux'ta (3.10, 3.12, 3.14) ve Windows'ta (3.12, 3.14) sınanır; macOS otomatik sınanmaz. Codex, Antigravity ve ücretsiz API isteğe bağlıdır; kurulu olmayan platform keşifte kapalı kalır. Ekran kartı ve ek paket gerekmez. Bir seçim yaklaşık bir saniye sürer ve 60 MB bellek kullanır (Windows 11, Python 3.14'te ölçüldü).

**İşi kim yürütür:** `ork sec` modeli seçer ve çağrıyı yazar. Claude işçilerini Claude'un kendisi Agent aracıyla, dış işçileri (Codex, Antigravity, ücretsiz API) `ork suru calistir` başlatır.

```mermaid
flowchart LR
    A["1. Skill'i ~/.claude/skills/orkestra altına koy"] --> B["2. ork kur: menü komutu + kişisel dosyalar"]
    B --> C["3. ~/.orkestra: kuralları ve platformları düzenle"]
    C --> D["4. ork kontrol, sonra yeni oturum"]
```

1. **Bu depoyu skill klasörüne koy.**

   ```sh
   # macOS / Linux / Git Bash
   git clone https://github.com/yigityildiz0/orkestra ~/.claude/skills/orkestra
   ```

   ```powershell
   # Windows PowerShell
   git clone https://github.com/yigityildiz0/orkestra "$HOME\.claude\skills\orkestra"
   ```

   Git yoksa son sürümden [orkestra.zip](https://github.com/yigityildiz0/orkestra/releases/latest/download/orkestra.zip) dosyasını indir ve `SKILL.md` dosyası `~/.claude/skills/orkestra/SKILL.md` konumuna gelecek biçimde aç.

2. **Kurulum betiğini çalıştır.** `/orkestra-guncelle` menü komutunu (`references/komut-sablonlari/` altında gelir) `~/.claude/commands` altına kopyalar, kişisel dosyalarını örneklerden `~/.orkestra` altında üretir. Zaten var olan dosyalara dokunmaz.

   ```sh
   python3 -I ~/.claude/skills/orkestra/scripts/ork.py kur
   ```

   ```powershell
   # Windows PowerShell
   python -I "$HOME\.claude\skills\orkestra\scripts\ork.py" kur
   ```

   Aşağıda `ork` bu komutun yerine geçer (`python3 -I ~/.claude/skills/orkestra/scripts/ork.py`). `ork kur --kuru` hiçbir şey yazmadan ne yapacağını gösterir.

3. **`~/.orkestra` altındaki iki kişisel dosyayı düzenle:**
   - `kullanici-kurallari.json`: kuralların (tabanlar, yasak model aileleri, gizlilik listeleri, ek ücret politikası).
   - `platformlar.json`: platformların ve havuzların. Codex ve Antigravity `"durum": "kapali"` olarak başlar; sahip olduklarını `"aktif"` yap. Hangi CLI'ların kurulu ve girişli olduğunu `ork kesif --giris` gösterir.

4. **Kurulumu sına, sonra yeni bir Claude Code oturumu aç.**

   ```sh
   ork kontrol
   ```

`~` ev klasörüdür (Windows'ta `%USERPROFILE%`). Kişisel dosyalar yalnız `~/.orkestra` altındadır, bu depoya girmez.

## Kullanım

| Komut | Ne yapar |
|---|---|
| `/orkestra <görev>` | Görevi sınıflar, seçer, böler, yürütür, doğrular. |
| `/orkestra kota` | Havuz başına kalan kota. |
| `/orkestra hafif <görev>` | Hafif: eşiği hâlâ karşılayan en ucuz model, en çok 2 işçi. |
| `/orkestra ultra <görev>` | Ultra: üst kademe serbest, farklı aile doğrular. Tabanlar ve gizlilik aynen geçerli. |
| `/orkestra neden <model> <sınıf>` | Bir modelin neden seçildiğini ya da elendiğini gösterir. |
| `/orkestra plan` | Hafta planı: havuz başına günlük hedef. |
| `/orkestra aç` / `kapat` | Bu oturumda her esaslı işi orkestrayla yürütür ya da bırakır. |
| `/orkestra-guncelle [hizli \| tam \| surum \| platform \| platform-ekle <ad> \| model <ad>]` | Model ve platform kaydını günceller. `surum`, becerinin kendisini son sürümle karşılaştırır. `tam` kipi, sahip olduğun platformlar için kaynaklı web araştırması planlar. |

### Örnek: kod işine hangi model?

```sh
ork sec --sinif kod --alan kod --claude 5s=80,hafta=70
```

Yalnız Claude açıkken (paketle gelen örnek ayarlar) ve lider orta eforda Opus iken 4.3.0'ın yanıtı aşağıda. Asıl çıktı daha uzundur, burada özeti var:

| Alan | Yanıt |
|---|---|
| Seçilen | Sonnet, orta efor, Claude alt ajanı olarak |
| Beklenen maliyet puanı | Sonnet orta 2,48 · Opus düşük 3,73 · Opus orta 4,13 (düşük olan kazanır) |
| Elenen | Haiku: küçük model kod yazmaz. Sonnet düşük: efor tabanının altında. Opus yüksek: liderin kendi eforunu aşıyor. |
| Doğrulayan | Opus, düşük efor; aynı aileden olduğu için *zayıf* diye işaretlenir. Codex ya da Antigravity açıksa başka bir aile doğrulayabilir |

Seçim kotana, kurallarına ve lider modeline göre değişir.

Düz sözle de yönlendirebilirsin:

| Sen dersin | Orkestra yapar |
|---|---|
| "4 ajan çalıştır" | İşçi sayısını ayarlar. |
| "alt ajanda yapma" | İşin tamamını bu sohbette tutar. |
| "bunu Codex'e yaptır" | O platformu zorlar (`--zorla`); gizlilik kuralları yine geçerlidir. |
| "Claude harcama" | Hafif kipte yürütür. |
| "en iyisiyle yap" | Ultra kipte yürütür. |

Komut satırı yardımcıları (`ork <ad>`):

| Komut | Ne yapar |
|---|---|
| `ork sec --sinif … --alan …` | Tek başına seçici: model, efor, platform ve elenen her model için neden. |
| `ork sec --plan <parcalar.json>` | Her parça için seçim yapar ve dalgaları yazar: hangisi paralel yürür, hangisi bekler. |
| `ork brief --rol <rol> --is-turu <tür>` | Rolün düzeyinde brief; `--denetle <dosya>` kendi yazdığını denetler. |
| `ork kapi --tur arastirma --dosya <rapor>` | Araştırma kapısı: kaynaksız sayı, eksik alıntı, tutarsız taban, iki arama yolu denenmeden "bulunamadı". Çıkış 0 doğrulandı, 1 çürütüldü, 5 doğrulanamadı. |
| `ork olc ozet --brif` | Model, efor, iş türü ve brief düzeyi başına: ilk denemede kabul, terfi ve indirmeler. |
| `ork olc kalibre` | Bir çağrının plan kotasından ne kadar yediğini kendi kota geçmişinden ölçer; ölçemezse "ölçülmedi" der. |

<details>
<summary><b>Diğer komut satırı yardımcıları</b></summary>

| Komut | Ne yapar |
|---|---|
| `ork surum` | Bu kopyayı GitHub'daki son sürümle karşılaştırır. Yalnız okur; GitHub'a ulaşılamazsa 5 koduyla çıkar. |
| `ork kota [--havuz <havuz>] [--claude hafta=<kalan>,5s=<kalan>]` | Tek başına kota okuma; `--claude` Claude payını elle verir. |
| `ork plan` | Hafta planı: havuz başına günlük hedef, önde mi geride mi. |
| `ork kesif --giris` | Hangi platform CLI'larının kurulu ve girişli olduğu. |
| `ork neden <rol\|kimlik> <sınıf>` | Bir modelin o sınıfta neden seçildiği ya da elendiği. |
| `ork alanlar` | Geçerli alan, alt alan ve sınıf adları. |
| `ork devam` | Yarım kalan işler ve ilerlemeleri; model çağırmaz. |
| `ork suru calistir --devam <is_id>` | Yarıda kalan dış işçi grubunu sürdürür; tamamlanan öğeler atlanır. |
| `ork gizlilik tara --dosya <dosya>` | Gizlilik taraması: bulgu türünü ve satırı verir, değeri asla basmaz. |
| `ork temizle` | Orkestra'nın kendi günlük ve geçici dosyalarını döndürür. Varsayılanı kuru çalışmadır; `--uygula` uygular. Yedekler, kişisel kurallar ve platform dosyaları asla silinmez. |
| `ork kur --denetle` | Kurulu menü komutunu ve kişisel dosyaları değiştirmeden denetler; eskimiş bir şey varsa 1 koduyla çıkar. |

`ork --help` tüm komut satırı başvurusunu verir.

</details>

## Güncelleme

- **Yapay zekâ asistanına yaptır:** "Orkestra'yı güncelle" de. Klasördeki [UPDATE.md](UPDATE.md) bu depoyu, kurulu sürümü ve güvenli adımları söyler. `ork surum` yalnız denetler, bir şey değiştirmez.
- **Elle:** `git -C ~/.claude/skills/orkestra pull`, ardından menü komutunu tazelemek için bir kez daha `ork kur`. ZIP ile kurduysan [son orkestra.zip](https://github.com/yigityildiz0/orkestra/releases/latest/download/orkestra.zip) dosyasını indirip eski klasörün üstüne aç; `~/.orkestra` altındaki kişisel dosyalarına dokunulmaz.
- **Model ve platformlar:** `/orkestra-guncelle`. Yeni model çıkınca ya da ayda bir çalıştır.

## Yeni modeller: güncel tut

> [!IMPORTANT]
> Kurulum tek başına yetmez. Orkestra modelleri kendi veri dosyalarından seçer; kurulumdan sonra çıkan bir model, güncelleme yapana kadar onun için yoktur. Yeni bir model ya da platform çıktığında `/orkestra-guncelle` komutunu çalıştır, yeni sürümler için de beceriyi çek (`git -C ~/.claude/skills/orkestra pull`). Bir model hâlâ eksik ya da yanlış puanlanmışsa yapay zekâ asistanından `data/` içinde eklemesini ya da düzeltmesini iste; istendiğinde yapar.

## Bu sürümde ne değişti

**4.3.0: ses efekti, daha net Opus/Sonnet ayrımı ve gerçekten uygulanan ayarlar.**

- **Ses efektinin yolu var:** önce kendi kitaplığın, sonra doğal sesler için Codex Sound, arayüz sesleri için kod. Ses analizinde önce Astra denenir, video Gemini Neon'da kalır.
- **Ucu açık ve yaratıcı iş Opus'a, tarifi belli iş Sonnet'e.** Brifler iznini gerektiren adımları adıyla yazar.
- **Eski sürümler tek satırla kapanır:** `yasak.en_eski_surum`.
- **Ağır dalgadan önce bellek denetimi:** yönerge artık diğer açık oturumları da hesaba katıyor.
- **Düzeltildi:** eski bir yerel yama, Sonnet efor tavanı gibi yeni ayarları sessizce gizleyebiliyordu. Brifler işçiye yine tahmin etmemesini söylüyor.

Tam liste: [CHANGELOG.md](CHANGELOG.md).

<details>
<summary><b>4.1.0 - 4.2.0 değişiklikleri</b></summary>

**4.2.0:** Sonnet eforu yüksek ile sınırlandı, model notları Opus 5.6 ve Sonnet 5.6'yı kapsıyor.

**4.1.1: Linux ve macOS düzeltmesi, Türkçe harfli adlar.**

- **Linux ve macOS'ta yanıt kaybolmuyor;** işçi arkasında alt süreç bıraksa da çıktısı korunuyor.
- **`--alan yazım` ve `--sinif Araştırma` çalışıyor;** adlarda Türkçe ve büyük harf kabul ediliyor.
- **Sınamalar her gönderimde** kurulumdan önce ve sonra çalışıyor.

**4.1.0: alt ajan artık varsayılan, beceri de kendini güncelleyebiliyor.**

- **Esaslı iş alt ajana gider;** ayrıca söylemen gerekmez. Lider planlar, birleştirir ve doğrular; kısa iş sohbette kalır.
- **Yalnız çakışmayan parçalar paralel yürür.** Aynı dosyaya, klasöre, depoya ya da hizmete yazan parçalar sıraya girer.
- **"Orkestra'yı güncelle" her asistanda çalışır.** `UPDATE.md` depoyu ve güvenli adımları söyler; `ork surum` sürümleri karşılaştırır.
- **Efor tabanı.** Sonnet artık orta eforun altında çalışmaz. Kendi tabanını `efor_tabani` ile koyarsın; `max_efor_yasak` en yüksek eforu kapatır.
- **Ajan sayısında sabit sınır yok.** Lider sayıyı kalan kotana, işe ve sözüne göre seçer. Kesin bir tavan istersen `es_zamanli_ajan: 3` yaz; Claude ajanları ile dış işçilerin toplamı üçü geçmez.
- **Ajan adları okunur** (`kod: giriş formu`); model notları üretici iddiasını, ölçümü ve kullanıcı yorumunu ayrı etiketler.
- **Düzeltildi:** Yayımlanan model verisi, kişisel ayar yokken kendi şema denetiminden geçmiyordu. İki veri dosyası pakette eksikti. Windows'ta başka programa aktarılan çıktıda Türkçe harfler bozuluyordu.

</details>

<details>
<summary><b>4.0.0 değişiklikleri</b></summary>

**Seçimi tek denklem yapıyor.** Kalite sınırını geçen bütün modeller artık *beklenen maliyetle* yarışıyor: işin harcayacağı kota (azaldıkça pahalanır) ve yanlış yanıtın sana çıkaracağı bedel. Haftalık limit azalınca iş kendiliğinden daha küçük bir modele ya da başka bir aboneliğe geçer.

| İş (Claude kotası bolken) | 3.0'ın seçtiği | 4.0'ın seçtiği |
|---|---|---|
| Günlük kod | Opus, yüksek efor | Sonnet, orta efor |
| Zor iş | Opus, yüksek efor | Opus, düşük efor |
| Kritik iş | Opus, çok yüksek efor | Opus, alana göre düşükten yükseğe |

- **Claude Opus 5.6 ve Sonnet 5.6**, model verisinde 5.5 sürümlerinin yerini aldı.
- **Sessiz geri düşüş yok.** Model işi reddederse ya da erişilemezse Orkestra bir kez daha dener, sonra başka aileden denk bir modele geçer ve bunu söyler; eski bir modele gizlice geçmez.
- **İstem kuralları yenilendi.** Anthropic'in Opus 5.6 ve Sonnet 5.6 rehberlerine göre: adım adım tarif yerine hedef ve bitti tanımı, "iki kez kontrol et" cümlesi yok, değişikliğin testi bir kez, tam paket sonda bir kez.
- **Opus'un altında Opus da çalışabilir.** Okuma ve dar kod Sonnet'e ya da Haiku'ya, tasarım, zor kod ve sentez gerekirse Opus'a gider.
- **Düzeltildi:** Briflerde UTC tarihi kullanılıyordu; gece yarısı civarında yanlış gün yazılabiliyordu.

</details>

<details>
<summary><b>3.0.x değişiklikleri</b></summary>

- **3.0.1: klinik ve finans için ayrı kategori yok.** Klinik ve finans/hukuk işi için sabit en yüksek kalite tabanı kalktı. Alt alan artık yalnız genel zorluk sinyali taşır (`olgu_riski`, `alan_uzmanligi`, dış kontrol yoksa ayrıca `test_yok`); sınıfı rubrik belirler, ucuz işçi çiti de alan etiketine değil sinyale bakar. Dış kontrolü olan iş (`--dis-kanit`, `--dogrulayici-var`) ucuzlar; kimsenin doğrulayamadığı, olgu ağırlıklı iş güçlü modelde kalır. Brief rehberine ayrıca "işçi yalnız kendi oluşturduğu dosyayı adıyla siler" kuralı girdi. Paket 852 test.
- **Seçim yalnız yapılmıyor, açıklanıyor.** Seçilen model artık "elenenler" arasında görünmez; elenen her modelin nedeni ve kullanacağı erişim yolu yazılır (örneğin `sonnet@high|claude-agent`).
- **Claude kotası tasarrufu.** Bir iş Opus'ta kalmadan önce seçici, kalite bandı içindeki Claude dışı adaya, sonra Sonnet'e, sonra Haiku'ya bakar. Bunun için bandın dışına çıkmaz.
- **Doğrulayıcı kademesi.** Ucuz üreticiyi farklı bir aile ve en az bir kademe üstteki model doğrular; yoksa çıktı "kapı gerekli" der.
- **Araştırma kapısı** (`ork kapi`) ve her sayıyı yeniden üreten sayım kapısı; ayrıca şema ve kapsam kapıları.
- **Brief düzeyleri** B1-B3 ve altı iş türü modülü (araştırma toplama, sayım, çıkarma, kod inşa, hata bulucu, medya analizi).
- **Ölçüm alanları** günlükte (deneme, kapı sonucu, ilk denemede kabul, yükseltme nedeni) ve `ork olc ozet --brif`, `ork olc kalibre`. Bozuk günlük verisine güvenilmez, yok sayılır.
- **Düzen.** Menü komutu şablonu `references/komut-sablonlari/` altına taşındı (`ork kur` eskisi gibi kurar); uzun el kitabı yerine daha kısa `references/is-turleri.md`; yasaklı model aileleri kota okumalarında ve planlarda görünmez; paket 848 test.

</details>

Eski sürümler ve notları: [Sürümler](https://github.com/yigityildiz0/orkestra/releases).

## Yardım ve ayrıntılar

<details>
<summary><b>SSS</b></summary>

**Orkestra kendisi token harcar mı?**
Hayır. Betikler model çağırmaz; kota okumak ve model seçmek sıfır token harcar. Kotayı yalnız liderin başlattığı işçiler kullanır.

**Codex, Antigravity ya da ücretsiz API şart mı?**
Değil. Yalnız Claude Code ile de Claude alt ajanları için model ve efor seçer. Kurulu olmayan ya da hâlâ `"kapali"` olan platform hiçbir zaman aday olmaz.

**Kota biterse ne olur?**
İş, kalite tabanının altındaki bir modele düşmez, bekler. `ork sec` 5 koduyla çıkar ve en erken havuzun ne zaman açılacağını söyler.

**Bir modeli ya da platformu zorlayabilir miyim?**
Evet: düz sözle söyle ("bunu Codex'e yaptır") ya da `ork sec`'e `--zorla <rol>[:efor]` ver. Yasaklar ve gizlilik kuralları yine geçerlidir.

**Claude kotamı nereden biliyor?**
Claude kotasının programatik ucu yok. `--claude 5s=<kalan>,hafta=<kalan>` ile ver ya da lider kullanım ekranından okusun. Okunamayan havuz "bilinmiyor" sayılır, öne geçmez.

**Komutlar neden Türkçe?**
Skill'in kendisi ve başvuru belgeleri Türkçedir; skill açıklaması iki dillidir (Türkçe ve İngilizce).

</details>

<details>
<summary><b>Sorun giderme</b></summary>

| Belirti | Çözüm |
|---|---|
| `HATA kişisel dosya yok, örnek veri yüklendi` | Kişisel dosyalar yok. `ork kur` çalıştır, sonra düzenle. `--ornek-kabul` seçiciyi yalnız örnek veriyle dener. |
| `/orkestra-guncelle` `/` menüsünde yok | `ork kur` çalıştır, yeni oturum aç. |
| Bir platform hiç seçilmiyor | `platformlar.json` içinde hâlâ kapalı ya da girişi yok. `ork kesif --giris` ile bak. |
| Bir havuz "bilinmiyor" görünüyor | Kotası okunamıyor. Claude kotasının programatik ucu yok: `--claude 5s=<kalan>,hafta=<kalan>` ile ver ya da lider kullanım ekranından okusun. |
| `ork sec` 4 ya da 5 koduyla çıkıyor | 4: Seçici önce senin yanıtına ya da onayına ihtiyaç duyuyor. 5: Hiçbir havuzda yer yok; mesaj en erken ne zaman açılacağını söyler. |
| `ork kapi` 5 koduyla çıkıyor | Çürütülen bir şey yok ama bir kaynak denetlenemedi (engelli sayfa, ağ yok). Sonra yeniden çalıştır ya da kaynağı elle denetle. |
| `ork kontrol` hata veriyor | `python --version` ile sürümü bak (3.10 ya da üstü). Yine hata varsa çıktıyla birlikte issue aç. |

</details>

<details>
<summary><b>Ayarların ayrıntısı</b></summary>

Kurallar çeliştiğinde öncelik sırası (üstteki geçer):

1. **Sohbetteki açık isteğin** (model, platform, işçi sayısı, kip). Yasağı ve gizliliği geçemez.
2. **Senin kuralların:** `~/.orkestra/kullanici-kurallari.json` (yasak aileler, tabanlar, rezervler, ek ücret yasağı).
3. **Proje kuralı:** çalışma klasöründen yukarı doğru aranan `.orkestra.json`. `"gizli": true` ya da `"yasak_havuz": [...]` listelenen havuzları o projenin dışında tutar. Dosya okunamazsa Orkestra sessizce geçmez, hatayla durur.
4. **Seçici:** `data/` ve `references/algoritma.md`.
5. **Liderin kararı:** Seçiciyi geçersiz kılabilir ama gerekçesini `LİDER KARARI: ...` diye yazmak zorundadır.

| Ayar | Nerede | Not |
|---|---|---|
| Kişisel klasör | `ORKESTRA_DIR` ortam değişkeni | Varsayılan `~/.orkestra`. |
| Platform ve havuzlar | `~/.orkestra/platformlar.json` | `"durum": "aktif"` ya da `"kapali"`; her havuzun bir gizlilik etiketi vardır. |
| Ucuz işçi | `data/siniflar.json` içinde `ucuz_isci.acik` | Varsayılan kapalı. |
| Efor tabanı | Kurallarında `efor_tabani` | Örneğin `{"opus": "medium"}`. Yalnız genel tabanı yükseltir. |
| En yüksek efor kapalı | Kurallarında `max_efor_yasak` | `true` iken `max` hiçbir otomatik seçimde çıkmaz. |
| En eski sürüm | kurallarında `yasak.en_eski_surum` | Örneğin `{"anthropic/opus": "5.6"}` daha eski bütün Opus sürümlerini kapatır. |
| Havuz içi sıra | `platformlar.json` içinde modelin `oncelik` alanı | Dengi modeller arasında küçük sayı önce gelir. |
| Claude API kredisi | Kurallarında `claude_api.acik` + `ORKESTRA_CLAUDE_API_KEY` | Varsayılan kapalı; anahtar dosyadan değil, yalnız ortam değişkeninden okunur. |

Sayı ve eşikler koda değil `data/` dosyalarına yazılır; formülü `references/algoritma.md` anlatır.

</details>

<details>
<summary><b>Gizlilik</b></summary>

Her istek bir veri sınıfı taşır. Verilmezse `kullanici-kurallari.json` içindeki varsayılanın geçerli olur (tipik olarak `bilinmiyor`).

| Veri sınıfı | Anlamı | İzinli havuzlar |
|---|---|---|
| `genel` | Kamuya açık, kişisel olmayan | özel, dış, kamu |
| `bilinmiyor` | Beyan yok | yalnız özel |
| `kisisel` | Kişisel veri ya da not, üçüncü kişi verisi | yalnız özel |
| `gizli` | Sır, yayımlanmamış metin, finans ya da kimlik verisi | yalnız host sağlayıcı ve yerel model (başkası için `--dis-onay`) |
| `saglik` | Sağlık ya da klinik veri | yalnız host sağlayıcı ve yerel model (başkası için `--dis-onay`), ayrıca insan onayı |

- **Havuz etiketleri:** `ozel` = verisi eğitimde kullanılmayan kendi aboneliğin; `dis` = istemler platformu iyileştirmek için kullanılabilir; `kamu` = gönderilen her şey herkese açık sayılır (bedava platform).
- **Bedava platforma** (`ork bedava`) bir şey gitmeden önce anahtar, token, kimlik ve kart numarası, e-posta, telefon, sağlık terimi ve yasak yol taranır. Bir eşleşme bile çağrıyı durdurur; tek istek gitmez.
- **"Anonimleştirdim" demek** veriyi tek başına `genel` yapmaz: Tarama serbest metindeki her adı ya da adresi yakalayamaz, asıl kapı veri beyanıdır.
- Karışık iş bölünür: Kamu parçaları `genel` olarak koşar, hassas çekirdek özel kolda kalır.
- Sırlar okunmaz, yazdırılmaz; anahtarlar yalnız ortam değişkeni adıyla bilinir.

Kuralların tamamı: [references/gizlilik.md](references/gizlilik.md).

</details>

<details>
<summary><b>Kaldırma</b></summary>

1. `~/.claude/skills/orkestra` skill klasörünü sil.
2. `~/.claude/commands/orkestra-guncelle.md` menü komutunu sil.
3. İsteğe bağlı: Kurallarını, platform dosyanı ve ölçüm geçmişini de silmek istersen `~/.orkestra` klasörünü kaldır.

</details>

## Depo yapısı

| Yol | İçerik |
|---|---|
| `SKILL.md` | Liderin okuduğu giriş. |
| `references/` | İhtiyaç anında okunan ayrıntı: algoritma, brief, iş türleri, gizlilik, güncelleme akışı, platform notları. |
| `references/komut-sablonlari/` | `ork kur`'un kurduğu `/orkestra-guncelle` menü komutu şablonu. |
| `scripts/ork.py`, `scripts/ork/` | Komut satırı aracı: seçici, kota okuyucu, keşif, güncelleyici, araştırma kapısı. |
| `data/` | Genel model verisi, şemalar ve kişisel dosyaların `*.ornek.json` örnekleri. |
| `UPDATE.md`, `CHANGELOG.md` | Bu kopyanın nereden geldiği ve nasıl güncelleneceği; neyin değiştiği. |
| `docs/img/` | Bu README'deki Piksel Ofis ekran görüntüleri. |
| `tests/` | Test paketi; `ork kontrol` çalıştırır. |

Skill'in kendisi ve başvuru belgeleri Türkçedir; skill açıklaması iki dillidir.

## Katkı

Her değişiklikten önce `ork kontrol` çalıştır, yeni davranışa test ekle. Yayından önce `ork disa-aktar --kuru` temiz çıkmalı (kişisel veri yok). Kurallar [AGENTS.md](AGENTS.md) içinde.

## Lisans

[MIT](LICENSE). Üçüncü taraf puanları ve lisans notları: [NOTICE.md](NOTICE.md). Claude, Codex, Antigravity ve Gemini yalnız platform etiketi olarak anılır; bu proje onların sahipleriyle bağlantılı değildir ve onlarca onaylanmamıştır.

Bazı çalışma yöntemleri Avenox'un [avenoxskills](https://github.com/avenoxai/avenoxskills) deposundan (MIT) ve herkese açık içeriklerinden uyarlandı; Avenox'un bu projeyle bağlantısı ya da onayı yoktur.
