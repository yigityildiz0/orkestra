**English** · [Türkçe](README.tr.md)

# Orkestra

A Claude Code skill that picks the model, effort and platform for sub-agent and multi-step work: **quality first, then quota**.

[![Latest release](https://img.shields.io/github/v/release/yigityildiz0/orkestra)](https://github.com/yigityildiz0/orkestra/releases/latest)
[![License: MIT](https://img.shields.io/github/license/yigityildiz0/orkestra)](LICENSE)
[![Runs in Claude Code](https://img.shields.io/badge/runs%20in-Claude%20Code-D97757)](https://claude.com/claude-code)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](#install)
[![Docs: EN | TR](https://img.shields.io/badge/docs-EN%20%7C%20TR-informational)](README.tr.md)

[![Download orkestra.zip](https://img.shields.io/badge/Download-orkestra.zip-2ea44f?style=for-the-badge&logo=github)](https://github.com/yigityildiz0/orkestra/releases/latest/download/orkestra.zip)
[![Releases](https://img.shields.io/badge/Releases-all%20versions-555?style=for-the-badge&logo=github)](https://github.com/yigityildiz0/orkestra/releases)
[![Changelog](https://img.shields.io/badge/Changelog-what%20changed-8250df?style=for-the-badge)](#what-changed-in-this-release)

It is for people who run Claude Code next to other subscriptions (Codex, Gemini via Antigravity, a free API, local models) and do not want to choose a model by hand for every sub-task, or drain one quota while the others sit idle.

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
| 📝 | **Briefs sized to the worker** | Every model role has a brief level (B1 to B3). A small model gets a stricter brief: fixed fields, a done criterion, a copy-exactly output template. `ork brief --denetle` lints a brief before it is sent. |
| 🪜 | **Escalation ladder** | A failed result is retried once on the same model, then moved up one step (at most two), then handed back to the leader. Every step records why. |
| 🧱 | **Cheap workers, fenced in** | Small models (Haiku, Luna, Terra, Hydrogen) never take clinical, legal, code or health-data work and never verify someone else's output. Starting cheap and promoting after measured success are **off by default** (`ucuz_isci.acik` in `data/siniflar.json`). |
| 🔒 | **Privacy by default** | Data with no declared class counts as unknown. Health and secret data stays on the host provider and local models unless you explicitly approve otherwise. |
| 🔄 | **Self-updating registry** | `/orkestra-guncelle` finds new models, successors and retirements, and records every score with its source link. |
| 🪶 | **Cheap to run** | The scripts use only the Python standard library and call no model themselves; reading quota and choosing a model cost zero tokens. |

## How a task is routed

```mermaid
flowchart TD
    T["Your task"] --> C["Classify: class, domain, data class, size"]
    C --> Q["Read quota per pool"]
    Q --> S["ork sec: model, effort, platform"]
    S --> B["Brief at level B1 / B2 / B3 for the target family"]
    B --> W["Workers run, in parallel when independent"]
    W --> G{"Gate: schema, tests, sources, counts"}
    G -->|"pass"| V["Cross-family check"]
    G -->|"fail"| L["Ladder: retry once, then one step up"]
    L --> W
    V --> R["Leader reports the choice and every worker"]
```

1. **Classify**: task class (mechanical, simple, research, normal, code, hard, critical), domain, data class, size.
2. **Read quota**: remaining share per pool; unreadable pools count as unknown and are never preferred.
3. **Select**: `ork sec` returns the model, effort, platform, a ready call line, fallbacks and, for every model it did not pick, the reason.
4. **Split and brief**: independent parts run in parallel, each with a brief written for the target model family and level.
5. **Run, gate and verify**: workers return; a deterministic gate checks what can be checked mechanically, then a different family checks the rest.
6. **Report**: the leader states the choice up front and lists every worker at the end.

Small tasks are not split: the leader just does them.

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

**Requirements:** Python 3.10 or newer (verified on 3.12) and Claude Code. Codex, Antigravity and free APIs are optional; a platform that is not installed stays closed during discovery.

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
| `/orkestra-guncelle [hizli \| tam \| platform \| platform-ekle <name> \| model <name>]` | Update the model and platform registry. `tam` plans source-backed web research for the platforms you own. |

The keywords are Turkish (`hafif` = light, `kota` = quota, `neden` = why, `aç`/`kapat` = on/off, `guncelle` = update). You can also steer in plain words:

| You say | Orkestra does |
|---|---|
| "use 4 agents" | Sets the worker count. |
| "run this on Codex" | Forces that platform (`--zorla`), still inside privacy rules. |
| "do not spend Claude" | Runs in light mode. |
| "do it with the best" | Runs in ultra mode. |

Command-line helpers (`ork <name>`):

| Command | What it does |
|---|---|
| `ork sec --sinif … --alan …` | The selector on its own: model, effort, platform and the reason for every model left out. |
| `ork brief --rol <role> --is-turu <type>` | A brief at the role's level; `--denetle <file>` lints one you wrote. |
| `ork kapi --tur arastirma --dosya <report>` | The research gate: unsourced numbers, missing quotes, inconsistent bases, "not found" without two search routes. Exit 0 verified, 1 refuted, 5 could not be verified. |
| `ork olc ozet --brif` | Per model, effort, job type and brief level: first-attempt acceptance, promotions and demotions. |
| `ork olc kalibre` | Measures how much plan quota a call costs from your own quota history; says "not measured" when it cannot. |

<details>
<summary><b>More command-line helpers</b></summary>

| Command | What it does |
|---|---|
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

- **The skill:** `git -C ~/.claude/skills/orkestra pull`, then `ork kur` once more to refresh the menu command. If you installed from the ZIP, download the [latest orkestra.zip](https://github.com/yigityildiz0/orkestra/releases/latest/download/orkestra.zip) and unpack it over the old folder; your personal files in `~/.orkestra` are not touched.
- **Models and platforms:** `/orkestra-guncelle`. Run it when a new model ships, or about once a month.

## New models: keep it current

> [!IMPORTANT]
> Installing is not enough. Orkestra picks models from its own data files, so a model that shipped after your install is unknown to it until you update. Whenever a new model or platform appears, run `/orkestra-guncelle`, and pull the skill (`git -C ~/.claude/skills/orkestra pull`) for new releases. If a model is still missing or wrongly rated, ask your AI assistant to add or fix it in `data/`; it can do that when asked.

## What changed in this release

- **3.0.1: no separate clinical or finance category.** The fixed top-quality floor for clinical and finance/legal work is gone. A sub-area now only carries general difficulty signals (`olgu_riski`, `alan_uzmanligi`, plus `test_yok` when there is no outside check); the rubric decides the class, and the cheap-worker fence looks at signals instead of the area label. Work with an outside check (`--dis-kanit`, `--dogrulayici-var`) gets cheaper; fact-heavy work nobody can verify stays on a strong model. The brief guide also says a worker deletes only the files it created, by name. The suite is 852 tests.

<details>
<summary><b>3.0.0 changes</b></summary>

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
| `docs/img/` | Pixel Office screenshots used in this README. |
| `tests/` | Test suite, run by `ork kontrol`. |

The skill and its reference documents are written in Turkish; the skill description is bilingual.

## Contributing

Run `ork kontrol` before every change and add a test for new behavior. Before publishing, `ork disa-aktar --kuru` must come back clean (no personal data). The rules are in [AGENTS.md](AGENTS.md).

## License

[MIT](LICENSE). Third-party scores and licensing notes: [NOTICE.md](NOTICE.md). Claude, Codex, Antigravity and Gemini are named only as platform labels; this project is not affiliated with or endorsed by their owners.
