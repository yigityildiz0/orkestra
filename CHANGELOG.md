# Changelog

Türkçe özetler her sürümün altında.

## 4.4.0 - 2026-12-29

Added:

- Model choice now counts the tokens a model actually burns: in token-quota pools the quota share is scaled by
  `s_p`, and in zero-cost pools the lighter model wins among equals (after `oncelik`).
- Daily-quota external pool (`alt_ajan_katman: 0`) is now documented as a preference, not an obligation: the lead may skip it.
- **Local measurement steps on update.** `guncelleme_adimlari` in a personal platform record lists commands that
  `ork guncelle` prints as `YEREL` lines, for example a catalogue diff and a test of a new model.

Changed:

- **Weak external models get a full brief.** New role flag `brif_zorunlu`: all level fields are required even without
  `--is-turu`, no light mode, `ork bedava` / `ork suru` warn on an incomplete prompt.

Fixed:

- DeepSeek, Qwen and GLM roles fell back to the `openai-bolumlu` adapter; they now use `cn-notr` as documented.

## 4.3.0

Added:

- **Sound effects (`ses.efekt`).** Library first, then the Codex Sound tool for natural sounds, or code for
  interface sounds and exact timing. `references/medya.md` has the licence notes and a small blind test.
- **How to get files out of Codex Sound.** The clip does not land in the folder by itself; the steps are in
  `references/platform-notlari.md`.
- **Oldest allowed version.** `yasak.en_eski_surum`, for example `{"anthropic/opus": "5.6"}`, blocks every older
  version of that line, dated and prefixed names included.
- **Opus or Sonnet.** Open-ended and creative work goes to Opus, work with a clear recipe to Sonnet. Creative
  writing no longer goes to a cheaper model that measured well behind.

Changed:

- **Audio analysis tries Astra first, then Neon;** video stays with Neon. The data file used to say the opposite.
- Research cards no longer name models that the selector would reject for that class.
- After a refusal and one retry, work moves to an equal model from another family and the user is told.
- Questions to the user carry one ❓; steps the user must do by hand come under 👉.
- Antigravity runs with one account only: no switching when a limit runs out.
- Before a heavy wave, check committed memory and the load of other open sessions; if tight, shrink your own work.
- A repeated mistake leads to a proposed rule, not to a rule written without asking.

Fixed:

- **An old local patch could hide new settings.** `~/.orkestra/modeller.yerel.json` replaced a whole role record,
  so the Sonnet effort ceiling from 4.2.0 had no effect on some machines. Role records now merge field by field.
- Generated briefs again say "do not guess" and "check every item of the definition of done"; 4.2.0 had dropped
  both. Workers that must return JSON are no longer asked to write a separate report.
- The high effort floor for Sonnet in long Turkish text is back, with the measurement table behind it.
- The automatic test workflow, removed by accident in 4.2.0, is back.

**Türkçe özet:** Ses efekti için yeni rota: önce kitaplık, sonra Codex Sound ya da kod. Ses analizinde önce
Astra, sonra Neon; videoda Neon. `yasak.en_eski_surum` bir hattın eski sürümlerini topluca kapatır. Ucu açık ve yaratıcı iş Opus'a, tarifi belli iş Sonnet'e gider. Eski yerel
yama yüzünden çalışmayan Sonnet efor tavanı düzeldi. 4.2.0'da brifden düşen "tahmin etme" ve "bitti ölçütünü
denetle" kuralları, uzun Türkçe metindeki efor tabanı ve otomatik sınama akışı geri geldi.

## 4.2.0

- Sonnet effort is capped at high; extra high and max cost more than Opus and score lower.
- Briefs name the steps that need permission (messages, deletion, publishing, spending).
- Model notes updated for Opus 5.6 and Sonnet 5.6.

**Türkçe özet:** Sonnet eforu high ile sınırlandı. Brifler izin gereken adımları adıyla yazar.

## 4.1.2

Changed:

- **No fixed agent limit.** The guidance no longer says one builder and one checker at most. The leader
  picks the number of agents for each job from the remaining quota, the size and risk of the work, the
  number of independent parts and the free memory. What you say in the conversation comes first.
  `es_zamanli_ajan` in your own settings still caps it, if you want a fixed number.

**Türkçe özet:** Ajan sayısında sabit sınır yok. Lider sayıyı her işte kalan kotaya, işin büyüklüğüne ve
riskine, bağımsız parça sayısına ve boş belleğe göre seçer; konuşmada söylediğiniz sayı ya da tercih
öndedir. Sabit sayı isterseniz kişisel ayardaki `es_zamanli_ajan` yine çalışır.

## 4.1.1

Fixed:

- **Lost answers on Linux and macOS.** When a worker finished but one of its own child processes kept the
  output pipe open, Orkestra could not stop that child and returned an empty answer. It now ends the whole
  process group and keeps the output. Windows was not affected.
- **Names with Turkish letters work.** `--alan yazım --sinif araştırma` used to stop with an error that only
  suggested the right name. Capital letters, Turkish letters, spaces and hyphens are now accepted in the
  names of areas, classes, data types, sizes and roles, also in plan files. A real typo still stops.

Checked:

- The test suite now runs on Linux, macOS and Windows on every push, before and after `ork kur`.
- A review of 4.0.0 reported 50 failing tests (25 failures, 25 errors). The same 50 were reproduced: files
  missing from the package, and tests that read the example settings as real ones. 4.1.0 had already fixed
  both; 4.1.1 adds the Linux fix above and keeps it that way with the automatic runs.
- The README states memory, time and GPU needs, and who starts which worker.

**Türkçe özet:** Linux ve macOS'ta, işi biten işçinin alt süreci çıktıyı açık tutarsa yanıt boş dönüyordu;
düzeldi. `yazım`, `Araştırma`, `uzun Türkçe` gibi Türkçe ya da büyük harfli adlar artık kabul ediliyor.
4.0.0'da bildirilen 50 sınama hatası yeniden üretildi, nedenleri 4.1.0'da giderilmişti; sınamalar artık her
gönderimde Linux, macOS ve Windows'ta kurulumdan önce ve sonra kendiliğinden çalışıyor.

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
