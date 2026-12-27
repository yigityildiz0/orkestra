# Alan bazlı öncelikler (ÜRETİLMİŞ DOSYA)

> Bu dosya `data/modeller.json` (`liderler`, `rotalar`) ve `data/siniflar.json` (`alanlar`) kaynağından `ork guncelle` (G10) ile üretilir. Elle düzenleme bir sonraki güncellemede silinir; değişiklik veri dosyasına yazılır. Bu dosya yalnız genel veriyi gösterir; kişisel yerel katmanı da içeren kopya `~/.orkestra/alanlar.md` dosyasındadır.

Okuma: sıra **aynı kademe içinde** kalite sırasıdır; hangi kademenin gerektiğini işin Q sınıfı belirler (`algoritma.md`). Gürültü bandı δ içindekiler eşit kalite sayılır ve kapasiteye göre dağıtılır. Rol adı her zaman ailenin en son sürümüdür; kesin kimlik `modeller.json` `roller` yuvasından çözülür. "elle" = otomatik çağrı izni olmayan yol (hazır komut satırı üretilir, kullanıcı çalıştırır). Bir alan kullanıcının sabit kuralındaysa (ör. görsel üretim) bu tablo değil kural geçerlidir. Yazan efor puanın ölçüldüğü efordur, öneri değildir; eforu seçici verir. `°` = ölçüm o ailenin önceki neslinden; yeni sürümde ölçülmedi, sıra yaklaşıktır.

Kaynak okuma tarihi: veri dosyasındaki `okuma` alanları. Ölçek kilidi: `z_olcek` = `AA-II-v5.1`.

## Kademe × model@efor

Kademe işin Q sınıfından gelir (`siniflar.json`); bir model@efor Z değeri o kademenin aralığına düşüyorsa oraya girer. Hücre: `rol efor Z`; `~` = tahmin (seçici indirim uygular). Kademe içindeki sıra kalite sırası değildir: aynı kademedeki adaylar arasında karar alan ölçümü, δ bandı ve kapasiteyle verilir. Kullanıcı yasakları ve tabanlar bu tabloyu geçer.

| Kademe | Z aralığı | Q sınıfları | Claude (CC) | GPT (Codex) | Gemini (agy, elle) | Açık ağırlık / bedava |
|---|---|---|---|---|---|---|
| K1 | 0-25 | mekanik (13), basit (19) | **Haiku** low 17.2, medium 22.1 | **Terra** low 25<br>**Luna** low 8.9, medium 16.3, high 18.8, xhigh 20.6, max 24.4 | **Flash (yedek)** low 20 | **DeepSeek Flash** none 16.1<br>**GLM** low 20<br>**Qwen Flash** low ~22.9, medium ~23.9 |
| K2 | 26-35 | arastirma (35) | **Haiku** high 26.3, xhigh 31.2, max 34.1 | **Terra** none 28.2, medium 33.7 | **Flash (yedek)** medium 26.8, high 27.8 | - |
| K3 | 36-44 | normal (38), kod (41) | - | **Terra** high 37.9, xhigh 41.1<br>**Astra** low 38.6 | **Neon** low 38.8<br>**Helium** medium 39.9 | **DeepSeek Flash** max 37.7<br>**GLM** high 36.5, max 38.5<br>**Qwen Flash** xhigh 36.5 |
| K4 | 45-50 | zor (46) | **Sonnet** low 45.9, medium 49.1 | **Sol** medium 47.9<br>**Terra** max 47 | **Helium** high 49.8 | - |
| K5 | 51-55 | kritik (52) | **Sonnet** high 54.2<br>**Fable** medium 53.5 | **Sol** high 51.1, xhigh 51.8, max 53.8<br>**Astra** medium 53.7 | **Helium** xhigh 54.8<br>**Carbon** medium 53.4 | - |
| K6 | 56+ | - | **Opus** low 58.7, medium 58.9, high 61.2, xhigh 62, max 64.8<br>**Sonnet** xhigh 57.4, max 59.1<br>**Fable** high 58.1, xhigh 59, max 61.6 | **Astra** high 57.6, xhigh 58.9, max 61.5 | **Neon** high 56.8, xhigh 59.1 | - |

### Seviye sınıfları (boyut)

`roller.boyut` aynı büyüklük sınıfındaki rolleri eşler (ör. Haiku ≈ Luna, Sonnet ≈ Sol). Bu eşleme fiyat ve model büyüklüğü içindir, kalite eşitliği iddiası değildir: kalite kararı Z ve alan ölçümüyle verilir.

| Sınıf | Roller (yolu ile) |
|---|---|
| S | Haiku (CC) ≈ Luna (Codex) ≈ Flash (yedek) (agy, elle) ≈ DeepSeek Flash (bedava-api) ≈ Qwen Flash (bedava-api) |
| S/M | Helium (agy, elle) |
| M- | Terra (Codex) |
| M | Sonnet (CC) ≈ Sol (Codex) ≈ GLM (bedava-api) |
| L | Opus (CC) ≈ Astra (Codex) ≈ Neon (agy, elle) ≈ Carbon (agy, elle) |
| XL | Fable (CC) |

## Kod

| Alt alan | Lider | Sıra | Bant içi eşitlik / not | Kaynak |
|---|---|---|---|---|
| `zor_ajan` | Opus° (CC) | Opus° high (CC) > Sonnet° xhigh (CC) > Sol° xhigh (Codex) > Helium° high (agy, elle) > Terra max (Codex) | bant içinde: kapasiteye göre; Opus ve Sonnet yakın; Sol çok daha ucuz | https://artificialanalysis.ai/agents/coding-agents |
| `gunluk` | Astra (Codex) | Astra max (Codex) > Sonnet max (CC) > Opus max (CC) > Neon max (agy, elle) > Sol max (Codex) > Haiku max (CC) > Terra max (Codex) > Helium xhigh (agy, elle) > Luna max (Codex) | bant içinde: kapasiteye göre; ölçüt doymuş: eşit kalite kümesi, kapasiteye göre dağıt | https://www.vals.ai/benchmarks/vibe-code |
| `terminal` | Astra (Codex) | Astra max (Codex) > Opus max (CC) > Neon max (agy, elle) > Sonnet max (CC) > Sol max (Codex) > Terra max (Codex) > Helium xhigh (agy, elle) > Haiku max (CC) | bant içinde: kapasiteye göre; Helium bu işte yetmez | https://www.vals.ai/benchmarks/terminal-bench-4 |
| `sre` | Sol° (Codex) | Sol° high (Codex) > Opus° high (CC) > Sonnet° high (CC) | ayrışık (lider bandın dışında); Sol açık önde | https://www.vals.ai/benchmarks/srebench |
| `goc` | Sonnet° (CC) | Sonnet° high (CC) > Opus° high (CC) > Sol° high (Codex) > DeepSeek Flash high (bedava-api) | ayrışık (lider bandın dışında) | https://www.vals.ai/benchmarks/code-migration-v1-1 |
| `refaktor` | Opus° (CC) | Opus° high (CC) > Sonnet° high (CC) > Sol° high (Codex) | ayrışık (lider bandın dışında) | https://labs.scale.com/leaderboard/swe-atlas |
| `ui` | Opus° (CC) | Opus° high (CC) > Sonnet° xhigh (CC) > Sol° max (Codex) > Helium° high (agy, elle) | ayrışık (lider bandın dışında); Haiku verme | https://arena.ai/leaderboard/webdev |
| `ekran_hata` | Opus (CC) | Opus max (CC) > Sonnet max (CC) > Haiku max (CC) > Astra max (Codex) > Luna max (Codex) | ayrışık (lider bandın dışında); Opus açık önde | https://www.vals.ai/benchmarks/swebench-multimodal |
| `algoritma` | Opus (CC) | Opus max (CC) > Astra max (Codex) > Sonnet max (CC) > Luna max (Codex) > Haiku max (CC) | bant içinde: kapasiteye göre | https://www.vals.ai/benchmarks/ioi |
| `otomasyon` | Helium° (agy, elle) | Helium° high (agy, elle) > Sonnet° high (CC) > Opus° high (CC) > DeepSeek Flash high (bedava-api) | bant içinde: kapasiteye göre; otomatik yolda Sonnet/Opus | https://artificialanalysis.ai/evaluations |

## Araştırma ve olgu

| Alt alan | Lider | Sıra | Bant içi eşitlik / not | Kaynak |
|---|---|---|---|---|
| `kaynak` | araç | araç: pubmed > araç: cochrane > araç: consensus | ayrışık (lider bandın dışında); DOI/PMID doğrula; alana özgü sıra kişisel yama katmanında | yerleşik ilke: model belleği olgu kaynağı değil; birincil veri tabanı ve sistematik derleme |
| `web` | Opus° (CC) | Opus° high (CC) > Sol° high (Codex) > Sonnet° high (CC) | bant içinde: kapasiteye göre; Gemini ailesi için ölçüm yok | https://www.vals.ai/benchmarks/web_search |
| `sentez` | Astra (Codex) | Astra max (Codex) > Opus max (CC) > Sonnet max (CC) > Neon max (agy, elle) > Sol max (Codex) > Haiku max (CC) > Luna max (Codex) | ayrışık (lider bandın dışında); Astra önde; sonraki sıralar birbirine yakın: kapasiteye göre dağıt | https://www.vals.ai/benchmarks/science_index |
| `akil_yurutme` | Opus° (CC) | Opus° xhigh (CC) > Sol° xhigh (Codex) > Helium° xhigh (agy, elle) | ayrışık (lider bandın dışında); Opus açık önde | https://artificialanalysis.ai/evaluations/hle-diamond |
| `olgu_teyit` | Helium° (agy, elle) | Helium° high (agy, elle) > Opus° max (CC) > Sol° xhigh (Codex) | ayrışık (lider bandın dışında); otomatik yolda Opus/Sol + dış kanıt şart | https://artificialanalysis.ai/evaluations/omniscience |
| `klinik` | Opus° (CC) | Opus° high (CC) > Sonnet° high (CC) > Sol° high (Codex) | bant içinde: kapasiteye göre; Opus üretir, başka aile çapraz bakar; kaynak PubMed; hasta verisi buluta gitmez | https://artificialanalysis.ai/evaluations/omniscience |
| `uzun_belge` | Sonnet° (CC) | Sonnet° high (CC) > Sol° high (Codex) > Haiku xhigh (CC) | bant içinde: kapasiteye göre | https://artificialanalysis.ai/evaluations/mlcr-aa |
| `finans_hukuk` | Neon (agy, elle) | Neon max (agy, elle) > Helium high (agy, elle) > Opus max (CC) > Haiku max (CC) > Astra max (Codex) > Sonnet max (CC) > Sol max (Codex) > Luna max (Codex) > Terra max (Codex) | ayrışık (lider bandın dışında); Neon açık önde; Sol bu işte zayıf | https://www.vals.ai/benchmarks/tax_agent_bench |
| `tablo` | Astra (Codex) | Astra max (Codex) > Opus max (CC) > Neon max (agy, elle) > Sonnet max (CC) > Sol max (Codex) > Helium xhigh (agy, elle) > Terra medium (Codex) > Luna max (Codex) > Haiku max (CC) | bant içinde: kapasiteye göre; eşit kalite kümesi: ucuz olan yeter | https://www.vals.ai/benchmarks/emb-v1-1 |

## Görsel analiz

| Alt alan | Lider | Sıra | Bant içi eşitlik / not | Kaynak |
|---|---|---|---|---|
| `ekran_kod` | Opus (CC) | Opus max (CC) > Sonnet max (CC) > Haiku max (CC) > Astra max (Codex) > Luna max (Codex) | ayrışık (lider bandın dışında); Opus açık önde | https://www.vals.ai/benchmarks/swebench-multimodal |
| `ocr_sayma` | Helium° (agy, elle) | Helium° medium (agy, elle) > Terra high (Codex) > Opus° high (CC) > Sol° high (Codex) | bant içinde: kapasiteye göre; otomatik yolda Terra 1. | https://playground.roboflow.com/leaderboard |
| `grafik` | Helium° (agy, elle) | Helium° high (agy, elle) > Opus° high (CC) > Terra high (Codex) > Sonnet° high (CC) | bant içinde: kapasiteye göre; satıcı beyanı | https://deepmind.google/models/model-cards/gemini-4-argon/ |
| `uzun_pdf` | Helium° (agy, elle) | Helium° medium (agy, elle) > Sol° high (Codex) > Opus° high (CC) > Sonnet° high (CC) | bant içinde: kapasiteye göre; yüksek efor zararlı: medium | https://artificialanalysis.ai/evaluations/gdp-pdf |
| `bilgisayar_kontrol` | Opus° (CC) | Opus° high (CC) > Sonnet° high (CC) > Sol° high (Codex) > Helium° high (agy, elle) > Terra high (Codex) | bant içinde: kapasiteye göre; satıcı beyanları, alt kümeler farklı | https://www.anthropic.com/news/claude-sonnet-5-5 |
| `tibbi` | Helium° (agy, elle) | Helium° high (agy, elle) > Terra high (Codex) | bant içinde: kapasiteye göre; güncel nesil ölçüm yok; insan doğrulaması şart; yalnız anonim görsel | DY |
| `toplu_sinif` | Haiku (CC) | Haiku medium (CC) | bant içinde: kapasiteye göre; doğrulanan iş; bedava platformda görsel model (istek başı görsel sınırı platform kataloğundan) | DY |

**`ocr_sayma` rotası** (sırayla):
1. bedava-api: görev: ocr (OCR (kamu verisi, ücretsiz); veri genel)

## Video analiz

**`konusmali` rotası** (sırayla):
1. agy, elle: neon medium (video+ses analizi (duygu, telaffuz, yutulan kelime, referans video); accept-edits kipi şart; çalışma klasöründe yalnız okunacak dosya; >45 dk parçala; kullanıcı kuralı: aksi söylenmedikçe Neon)
2. agy, elle: Helium high (video+ses analizi, yedek (aynı agy havuzu; bağımsız ikinci görüş sayılmaz); Neon sonucu yetersizse)
3. uygulama, elle: gemini-uygulamasi (tek seferlik uzun video; abonelik sınırı: süre ve dosya boyutu)
4. otomatik: Opus + ffmpeg+faster-whisper-large-v3 (kare + döküm + metin modeli; Gemini yolu yoksa, gizli içerik ya da kullanıcı yoksa; kare başına ~300-2.700 token)

**`saf_gorsel` rotası** (sırayla):
1. agy, elle: neon medium (görsel video analizi; accept-edits kipi şart; çalışma klasöründe yalnız okunacak dosya; >45 dk parçala; kullanıcı kuralı: aksi söylenmedikçe Neon)
2. otomatik: Terra + ffmpeg (kare çıkar + görsel okuma; ucuz kare okuma)
3. otomatik: Opus + ffmpeg (kare çıkar + ayrıntılı okuma)

**`uzun` rotası** (sırayla):
1. agy, elle: neon high (uzun video; accept-edits kipi şart; çalışma klasöründe yalnız okunacak dosya; >45 dk parçala; kullanıcı kuralı: aksi söylenmedikçe Neon)
2. agy, elle: Helium high (uzun video; Neon sonucu yetersizse)
3. uygulama, elle: gemini-uygulamasi (uzun video)
4. otomatik: Sonnet high + ffmpeg+faster-whisper-large-v3 (parçala + kare + döküm)

## Ses

**`dokum` rotası** (sırayla):
1. yerel: faster-whisper-large-v3 (konuşma dökümü (otomatik varsayılan))
2. agy, elle: Helium low (konuşma anlama)
3. bedava-api: görev: asr (konuşma dökümü; veri genel)

**`tts` rotası** (sırayla):
1. yerel: chatterbox (Türkçe TTS)
2. yerel: kokoro (İngilizce TTS)
3. bedava-api: görev: tts (TTS; veri genel; Türkçe doğrulanmadı)

**`muzik` rotası** (sırayla):
1. yerel: ace-step (müzik)
2. uygulama, elle: codex-sound (enstrümantal müzik, en çok 180 sn (Codex Sound aracı; betikten çağrılır, vokal yok))
3. uygulama, elle: flow-music (müzik)

**`analiz_kusur` rotası** (sırayla):
1. yerel: faster-whisper-large-v3 (1. basamak, model çağrısı yok: dökümü senaryo metniyle karşılaştır (yutulan, tekrar, yanlış kelime); yanlış okumayı düzeltip yazabilir, telaffuz için tek başına yetmez; senaryo metni varsa)
2. uygulama, elle: codex-app-server (2. basamak, otomatik çağrılır (app-server localAudio, Astra): telaffuz, yutulan hece ve kelime, vurgu; bulgu adaydır, işaretlenen yeri doğrula; doğrulama kapısını geçtiyse ve Codex limiti açıksa; ≤20 dk, ≤64 MiB; Türkçe ölçümü yok)
3. agy, elle: neon high (3. basamak, otomatik çağrılır (agy -p): telaffuz, vurgu, düzlük; bulgu aday sayılır, işaretlenen saniyeyi dinleyerek doğrula; Astra kapalı ya da doğrulanmadıysa; kritik kararda ikinci görüş; ses ≤25 MB (16 kHz mono 32-48 kbps), parça ≤5 dk (uzun sesin zaman damgası kayar); low efor uydurmayı artırır; Türkçe ölçümü yok)
4. agy, elle: Helium high (4. basamak: Neon yetersizse (aynı agy havuzu, ikinci görüş sayılmaz); Neon sonucu yetersizse)

**`analiz_ton` rotası** (sırayla):
1. otomatik: ffmpeg (ön işleme: 16 kHz mono 32-48 kbps, parça ≤5 dk; aynı cümlenin farklı tonlu kopyalarını ayrı dosya olarak ver (model çoğu zaman tonu değil sözcüğü okur))
2. uygulama, elle: codex-app-server (2. basamak, otomatik çağrılır (app-server localAudio, Astra): duygu, vurgu, düzlük; beklenen duyguyu isteme yazma; doğrulama kapısını geçtiyse ve Codex limiti açıksa; ≤20 dk, ≤64 MiB; Türkçe ölçümü yok)
3. agy, elle: neon high (3. basamak, otomatik çağrılır (agy -p): duygu, ton, düzlük; beklenen duyguyu söyleme, etiketsiz sor; kanıt zayıf: bağımsız ölçüm yok; Astra kapalı ya da doğrulanmadıysa; kritik kararda ikinci görüş; ses ≤25 MB (16 kHz mono 32-48 kbps), parça ≤5 dk (uzun sesin zaman damgası kayar); low efor uydurmayı artırır; Türkçe ölçümü yok)
4. agy, elle: Helium high (4. basamak: Neon yetersizse (aynı agy havuzu, ikinci görüş sayılmaz); Neon sonucu yetersizse)

**`analiz_olay` rotası** (sırayla):
1. otomatik: ffmpeg (ön işleme: parça ≤5 dk; zaman damgası gerekiyorsa sesi zamanlı videoya sar (300 sn'de 0,2 sn hata, topluluk ölçümü))
2. uygulama, elle: codex-app-server (2. basamak, otomatik çağrılır (app-server localAudio, Astra): efekt, müzik, çevre sesi, olay saniyesi; kısa efektte ikinci kaynak al; doğrulama kapısını geçtiyse ve Codex limiti açıksa; ≤20 dk, ≤64 MiB; Türkçe ölçümü yok)
3. agy, elle: neon high (3. basamak, otomatik çağrılır (agy -p): ses efekti, müzik, çevre sesi; kısa efektte güvenme (3/24, topluluk); Astra kapalı ya da doğrulanmadıysa; kritik kararda ikinci görüş; ses ≤25 MB (16 kHz mono 32-48 kbps), parça ≤5 dk (uzun sesin zaman damgası kayar); low efor uydurmayı artırır; Türkçe ölçümü yok)
4. agy, elle: Helium high (4. basamak: Neon yetersizse (aynı agy havuzu, ikinci görüş sayılmaz); Neon sonucu yetersizse)

**`efekt` rotası** (sırayla):
1. otomatik: ses-kutuphanesi (1. basamak, model yok: lisansı kayıtlı yerel kitaplıkta ara (CC0 önce); uygun kayıt varsa)
2. uygulama, elle: codex-sound (2. basamak, otomatik çağrılır (codex exec, sound.generate_audio): kâğıt, su, adım, ortam gibi doğal ses; kitaplıkta uygun kayıt yoksa; limit sayısı yayımlanmadı; ses klonlama ve referans ses yok)
3. otomatik: Opus medium (kodla sentez (numpy/scipy): pop, tık, whoosh, riser gibi arayüz ve hareket sesi; süre ve vuruş anı kareye oturacaksa)

## Yazım

| Alt alan | Lider | Sıra | Bant içi eşitlik / not | Kaynak |
|---|---|---|---|---|
| `rapor` | Sonnet° (CC) | Sonnet° xhigh (CC) > Opus° xhigh (CC) > Opus° high (CC) > Helium° xhigh (agy, elle) | ayrışık (lider bandın dışında); Claude açık önde: kalite önce kuralı Claude seçer | https://artificialanalysis.ai/evaluations/aa-briefcase |
| `uzun_turkce` | Opus° (CC) | Opus° high (CC) > Sonnet° high (CC) | bant içinde: kapasiteye göre; bağımsız Türkçe ölçüm yok; kendi A/B; küçük modellere uzun Türkçe verme; Claude tokenizer'ı aynı metne ~%30 fazla token | https://arena.ai/leaderboard/text/creative-writing |
| `yaratici` | Opus° (CC) | Opus° high (CC) > Helium° high (agy, elle) > Flash (yedek) high (agy, elle) | bant içinde: kapasiteye göre; CI örtüşür | https://arena.ai/leaderboard/text/creative-writing |
| `talimat_izleme` | Sol° (Codex) | Sol° high (Codex) > Opus° high (CC) | bant içinde: kapasiteye göre; ölçütler çelişiyor | https://labs.scale.com/leaderboard/multichallenge |

## Görsel üretim

**`t2i` rotası** (sırayla):
1. sabit: Sol high + codex:image_gen (görsel üretim (kullanıcı sabit kuralı varsa önce o))
2. uygulama, elle: chatgpt-uygulamasi (Codex kotası doluyken aynı GPT görsel ailesi (sabit kural: GPT); uygulama sınırı ayrı sayılabilir [DY])
3. uygulama, elle: gemini-uygulamasi (Codex kapalıyken, çok dilli metin, 4K)
4. agy, elle: agy:generate_image (dosya gerekiyorsa; model ve havuz doğrulanmadı; çıktı konuşma klasörüne düşer)

**`duzenleme` rotası** (sırayla):
1. sabit: Sol high + codex:image_gen (görsel düzenleme; girdi görselinde stdin kapatılır)
2. uygulama, elle: chatgpt-uygulamasi (Codex kotası doluyken aynı GPT görsel ailesi (sabit kural: GPT); uygulama sınırı ayrı sayılabilir [DY])
3. uygulama, elle: gemini-uygulamasi (Codex kapalıyken)

## Video üretim

**`t2v` rotası** (sırayla):
1. uygulama, elle: gemini-omni-flash (video üretim; Flow kredisi)
2. otomatik: Opus xhigh (kod olarak video (HyperFrames/Remotion; sade sahnede high))

**`i2v` rotası** (sırayla):
1. uygulama, elle: gemini-omni-flash (görselden video)

## Mekanik ve toplu

**`toplu` rotası** (sırayla):
1. otomatik: deterministik (önce deterministik araç (rg, AST, codemod, jq, pdftotext, ffmpeg))

Ölçümü olmayan alt alanlar (q = Z, δ × 1.5): `nobetci`, `dogrulayici`

## Görsel/video üretim modelleri (çağıran modelden ayrı)

| Yol | Sürüm doğrulama | Kalite kolları / not |
|---|---|---|
| `codex:image_gen` | DY | görsel modeli sürümü, quality, size, prompt (konu, kompozisyon, tırnak içinde metin, korunacak/değişecek ayrımı) |
| `gemini-uygulamasi:nano-banana` | R | - |
| `agy:generate_image` | DY | - |
| `gemini-omni-flash` | R | - |
