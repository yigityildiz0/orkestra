# Changelog

Türkçe özetler her sürümün altında.

## 4.1.0

What you will see:

- **Sub-agents by default.** Substantial work (reading, writing, code, tests, research) goes to workers
  without you asking; the leader plans, separates, merges and verifies. Work that takes a few tool
  calls stays in the chat. Say "do not use sub-agents" to keep everything there. One topic still gets
  one worker: handing over is not the same as splitting.
- **Parallel only when nothing collides.** Each part lists what it writes and what it waits for.
  `ork sec --plan` puts the parts into waves, and parts that write the same file, folder, repository or
  service run one after the other. `ork suru calistir` keeps the same order; `--tamam <id>` tells it
  that a Claude part is finished.
- **The skill knows where it came from.** `UPDATE.md` names the repository, the version and the safe
  update steps, so "update Orkestra" works with any assistant. `ork surum` compares your copy with the
  latest release (read-only; it says so plainly when GitHub cannot be reached).
  `/orkestra-guncelle` still updates the model list, not the skill.
- **An effort floor.** Sonnet no longer runs below medium effort, or below high for long Turkish text.
  Your own floor goes into `efor_tabani`, and `max_efor_yasak` switches off maximum effort. Ultra mode
  offers no low efforts.
- **Fewer agents at once, if you want.** Set `es_zamanli_ajan` (for example `3`) in your personal rules
  and `ork sec --plan` splits the waves so that Claude agents and external workers together never pass
  that number. One maker per job and, when needed, one reviewer; no juries or repeat rounds by default.
- **Agents have readable names.** Every Agent line starts with the kind of work: `kod: login form`,
  `denetim: login form`. The word list lives in one place, `gorev_adlari` in `data/siniflar.json`.
- **Model notes from three kinds of source.** `references/model-profilleri.md` now says, per model, how
  to write the prompt, what each effort level buys, the known weak spots and the cost, with vendor
  claims, independent measurements and user comments labelled separately.

Changed on purpose:

- Opus briefs now ask for every relevant check as usual, slow ones included, in place of 4.0's "run
  the change's tests once". Prompt sentences that suit one kind of work appear only there.
- Every Claude worker's brief asks for tool calls under 4 minutes, with long jobs in the background: a
  sub-agent's prompt cache lives 5 minutes, and a longer call makes the whole context be written again.
- Every Claude worker's brief leaves out requests to write down its reasoning; the 5.6 models can
  refuse them.
- The model list follows the current generation: GPT-6.3 Astra added, Gemini Argon retired, older
  versions marked with their successor.
- A model marked `yedek` (backup) is used only with a visible warning.

Fixed:

- The published model data failed its own schema check unless you had personal settings.
- `data/temizlik.json` and the archived model list were missing from the published package.
- The documents pointed to scripts and folders that exist only on the author's computer.
- When every measured model was out of quota, suitable models without a measurement were never offered.
- With no platform switched on, the selector gave a misleading reason. It now names the cause.
- `oncelik` (which equal model goes first), `kipler_girdi` and `yetenekler` on a model's access entry
  in `platformlar.json` were ignored.
- Turkish letters broke in piped output on Windows.
- `ork kontrol -h` ran the whole test suite.

**Türkçe özet:** Esaslı iş artık siz söylemeden alt ajana gider; lider planlar, birleştirir ve doğrular.
Aynı dosyaya, depoya ya da hizmete yazan parçalar sırayla, ötekiler paralel yürür. Beceri kendi GitHub
adresini ve sürümünü bilir: "güncelle" deyince `UPDATE.md` adımları izlenir, `ork surum` son sürümle
karşılaştırır. Sonnet orta eforun, uzun Türkçe metinde yüksek eforun altına inmez; kişisel taban
`efor_tabani` ile konur. Kişisel kurallara `es_zamanli_ajan` (ör. 3) yazarsanız aynı anda o sayıdan çok
ajan açılmaz. Ajan adları iş türüyle başlar (`kod: giriş formu`). Model notları üretici, bağımsız ölçüm
ve kullanıcı yorumunu ayrı etiketler. Kişisel ayar olmadan şemadan geçmeyen veri, pakette eksik kalan dosyalar ve
Windows'ta bozulan Türkçe harfler düzeltildi.

Some working methods are adapted from Avenox's avenoxskills (MIT); see `NOTICE.md`.

## 4.0.0

- **One equation decides.** Every model that clears the quality bar competes on expected cost: the
  quota a run takes, priced by how scarce it is, plus what a wrong answer would cost you.
- Claude Opus 5.6 and Sonnet 5.6 replace the 5.5 versions.
- No silent downgrade when a model refuses a task or is unavailable.
- Opus can work under Opus.
- Fixed: briefs used the UTC date, so around midnight they could carry the wrong day.

Older versions: [Releases](https://github.com/yigityildiz0/orkestra/releases).
