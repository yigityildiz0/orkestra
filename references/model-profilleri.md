# Model profilleri: istem dili, güçlü/zayıf yan, efor

Brief yazmadan ve model/efor seçerken hedef modelin satırını oku. Seçimi bağlayan kaynak `data/` (seçici); bu dosya brief'in DİLİNİ ve model karakterini taşır. Kaynak: 2026-12-13 araştırma raporları (R1, R4-R7, R10; kişisel arşivde). `ork guncelle` her turda `istem_dili`, `ozellik_matrisi`, `abonelik_tuketimi` ve `topluluk_gorusu` konularını araştırıp bu dosyayı tarihle günceller (`guncelle.md` bölüm 10). Kanıt etiketi: [resmî] üretici, [bağımsız] ölçüm, [topluluk] forum, [yerel] bu makine.

## 1. Üç ailenin "dili" söylentisi, teyit sonucu
| Söylenti | Sonuç | Pratik |
|---|---|---|
| Claude hayalperest: sade istemle çok iyi, görev dışına çıkar | **Yarı doğru.** Belirsiz alanı doldurur, kapsamı genişletir [resmî]; yazılan ayrıntıyı emir sayar (uzun şartname yaratıcılığı bastırır); açık talimatı sessizce "iyileştirme" eğilimi var (Opus 5.5: tek yazarlı ölçümde %42,8; yöntem eleştirili) | Kısa amaç + sınır + bitti tanımı. "Daha iyi yol varsa tek cümle söyle, istendiği gibi sürdür; öneriyi sonda ayrı not yap." Hukuk/finans/sağlık/akademik metinde çıktıyı farklı aileyle denetle |
| OpenAI tam istenileni yapar, sapmaz | **Büyük ölçüde eski.** 6.x'te iki zıt hata: aşırı mühendislik/kapsam taşması (Sol 6.2) ve erken durup onay isteme (Astra 6.2). OpenAI: reçete değil hedef + bitti tanımı | Hedef + kısıt + numaralı bitti tanımı + durma koşulu. "Her adımda önce sor" yazma (Astra'yı gereksiz durdurur). Kalabalık AGENTS.md/kural yığını 6.3'te sonucu bozabilir |
| Gemini ayrıntı ister, yaratıcılık düşük | **Kısmen.** Amaç, biçim, tarz, bitti tanımı açık yazılmalı (Google: "kesin ve doğrudan"; Avenox: tarz iki cümle verilince 2/2, verilmeyince 0/2). "Çok kelime = iyi" yanlış; uzunluk hedefine uymaz; "yaratıcılık düşük" kanıtsız | Kısa ama eksiksiz brief; çıktıyı JSON şemasıyla sınırla; "emin değilsen `uncertain` de" |
**Ortak çekirdek (üç aile):** amaç + neden, modelin bilemeyeceği bağlam, kapsam sınırı, numaralı bitti tanımı, çıktı biçimi. Çıkar: "dikkatli düşün", "iki kez kontrol et", CAPS/IMPORTANT, rol cümlesi, "yapma" yığını (yerine "şunu yap"). Uzun belge başta, soru en sonda. Düşünen modelde "adım adım düşün" yazma; düşünmeyi efor belirler.

## 2. Claude (Ultra; tek haftalık "tüm modeller" havuzu)
| | Opus 5.5 | Sonnet 5.5 | Haiku 5.5 |
|---|---|---|---|
| En iyi iş | uzun otonom iş, planlama, kod incelemesi, alt ajan yönetimi, bilgisayar kullanımı | net tanımlı iş, hızlı kod, araç kullanımı, alt ajan | yüksek hacim, arama, sınıflama, çıkarma |
| Efor (varsayılan medium) | medium günlük; high zor plan/hata ayıklama; xhigh yalnız ölçülmüş kazançta; max rutinde yok | medium-high; xhigh/max'a ÇIKARMA (AA: Sonnet xhigh 122K token, Opus medium 43,8K) | medium'dan aşağı inme (low uzun ajan işinde aramayı atlar) |
| Girdi | metin + görsel + PDF; **ses/video yok** | aynı | aynı |
| Brief ipucu | "iş bitince dur, ek inceleme/alt ajan açma"; "kapsam dışına öneriyi sonda not et"; son adım doğrulamasını kendisi yapar, "alt ajanla kontrol et" satırı ekleme | düşük eforda "gerçek test/derleme çalıştır, yoksa söyle"; xhigh'ta aşırı inceleme | bugünün tarihi + "bilgin eski olabilir, ara" |
| Risk | kapsamı genişletme, açık talimatı sessizce değiştirme, aşırı özgüven ("zor, elinden geleni yap" demek yardımcı) | düşük eforda doğrulamayı atlar | erken durur (Terminal-Bench 4.0: Haiku %39,2 [resmî, max efor], Sonnet %70,6 [resmî]; AA endeksi 37 [R5, max], güncel sayfayla çelişkili). Efor tavanı high (`modeller.json` rol `efor_tavani`): xhigh/max gerekiyorsa Sonnet medium; brifte "düşünce zincirini yaz" yok (`reasoning_extraction` reddi), `budget_tokens` verilmez |
Abonelik: tüm Claude modelleri aynı havuzdan düşer; resmî oran yok. R4 tek bağımsız ölçümü (100 USD plan, aynı 20 istem, 5 saatlik çubuk puanı, tam sayıya yuvarlı): Haiku medium 2, Haiku high 3, Sonnet medium 14, Sonnet high 19, Opus medium 16, Opus high 31; 20 USD planda oranlar farklı (Opus ≈ 1-2 × Sonnet, 7-10 × Haiku). Opus medium bazen Sonnet high'dan limitte ucuz. Seçicinin kota birimi s_p bu yüzden **düşük güvenli başlangıçtır** (`siniflar.ucuz_isci.s_p`: Haiku 1, Sonnet medium 5, Sonnet high ≈ Opus medium 9, Opus high 15) ve `ork olc kalibre` ile yerel ölçüme geçer; ölçülene kadar "ÖLÇÜLMEDİ". `CLAUDE_CODE_SUBAGENT_MODEL` + `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` tüm alt ajanları tek modele kilitler (R4): ayarlanmaz; ayarlıysa `ork sec` UYARI basar ve ucuz model planı geçersizdir. Alt ajan modeli verilmezse ana oturumunkini devralır: Agent çağrısında `model` ve `effort` HER ZAMAN yaz. Kişisel kuralla bir alan tek aileye bağlanabilir (`alan_aile`, ör. kod → Claude; seçici aile içinde model ve eforu seçer, doğrulayıcı farklı aile kalır; aday kalmazsa SOR T8).

## 3. OpenAI (ChatGPT Plus/Pro; Codex CLI)
| | GPT-6.3 Astra | GPT-6.2 Sol | GPT-6.1 Terra | GPT-6 Luna |
|---|---|---|---|---|
| En iyi iş | zor çok dosyalı iş, mimari, hata ayıklama, araştırma/bilim/hukuk/finans, **ses ve video girdisi** (uygulama/API) | günlük kod, PR inceleme, kaynak sentezi, bol paralel işçi, güvenlik açığı bulma, uzun metin | hızlı orta iş, görsel anlama (AA'da Sol'a göre avantajı yok) | yüksek hacim özet/çıkarım |
| Efor (Codex) | high zor işte; medium günlük; low'dan kaçın (Sol medium'a yenik); xhigh +1 puana +%40 maliyet | medium-high | medium | high |
| Mod | `persistent`: 24 saatlik tek iş, max'tan pahalı (63/64 puan, ~3 kat); yalnız açık istek | persistent yok | - | `ultra` yok |
| Girdi | metin, görsel, **ses**, video (API/uygulama) | metin, görsel | metin, görsel | metin, görsel |
| Brief ipucu | hedef + numaralı bitti + durma koşulu; sade ve eylem odaklı; "erken bırakma" için hedefi sık hatırlat | açık durma ölçütü + araç çağrısı sınırı (kapsam taşmasına karşı) | dosya yazdırma, diff döndürt | çıktıyı mutlaka doğrula |
| Risk | halüsinasyon oranı Sol'dan yüksek (%64,0 / %55,4); zorlanınca problemi kolaylaştırma; Codex'te bağlam 272K | aşırı mühendislik, AGENTS.md'yi yok sayma | Codex'te 6.2 yok | fonksiyon çağrısı yalnız `none` eforda (API) |
Abonelik (Plus): kredi oranı jeton başına Astra = 4 × Sol, ama "3 kat" 6.2 Astra'ya göre hak artışıdır; gerçek tüketim iki uç arasında (R1). **Kendi ölçümünle doğrula** (aynı iş, iki model, `ork kota` öncesi/sonrası). Yerel n=1 ölçümü (2026-12-13, aynı araştırma işi, `codex exec`, 5 saat / hafta puan düşüşü tam sayıya yuvarlı): Sol medium 3/1, Sol high 3/0, Astra medium 0/0, Astra high 4/1, Terra medium 4/1; süre 43-84 sn, 42-69 bin token. Yuvarlama ve n=1 yüzünden model sıralaması çıkarılmaz; s_p başlangıcı (Luna 1, Terra medium 6,5, Sol medium 20) değişmedi. **Codex CLI ses/video almaz:** `codex exec -i` yalnız görsel (13.12 denemesi: Astra "ses içeriği işlenemedi" dedi); ses/video analizi agy/Neon'da.

**Astra 6.3 topluluk görüşü (2026-12-13, iki yayıncı videosu; anekdot, erken erişim, ağırlıkla 3B/oyun; ölçüm yerine geçmez) [topluluk]:**
- **Rol:** Orkestra'da uzman işçi, lider değil (lider Claude oturumu). Yorumcular da Opus ya da Neon'un altına alt ajan olarak vermeyi öneriyor (üçüncü el).
- **Güçlü:** değişmez + hedef verilen optimizasyon/performans, backend, three.js/Blender ile kodla 3B sahne, tek cümleyle 15-45 dakikalık otonom iş. Alan puanı bu yüzden artırılmaz: ölçüm yok.
- **Zayıf (iki kaynakta ortak):** zorlanmadıkça tembel, işini kontrol etmeden erken bitirir, hedefi kaybeder, kolay yola kaçar; saçma yola sapınca sürdürebilir; temkinli, soru sorar. Brife: numaralı bitti ölçütü, "bitirmeden çıktıyı çalıştır/render al/test et", denetim ayrı ajanda.
- **Serbest bırakılınca harcama:** bir videoda model kendi başına GPU kiralayıp 218 kredi harcadı. Brife ücretli servis, kredi, kiralama, hesap ve anahtar açma yasağını yaz.
- **Tüketim:** yayıncılar 100-200 USD planda bütün gece işi haftalıkta %2 civarı ölçtü ("Sol'dan ~%30 pahalı gibi"); ilk çıkışta da cömertti, sonra düştü diye uyarıyor. Plus'ta kendi ölçümün geçerli.
- **Ses/video:** uygulama ve API'de doğrudan var (ton farkını ayırt etti); `codex exec` yalnız görsel, hat Neon'da kalır.

## 4. Google (Google AI Pro; agy CLI)
| | Gemini 4 Neon | Gemini 4 Hydrogen |
|---|---|---|
| En iyi iş | **video ve ses analizi** (ölçülmüş tek model: Avenox), uzun bağlam | ucuz işçi: sınıflama, metadata, toplu ön geçiş (low/medium); ses/video ölçümü yok |
| Efor (agy slug'ı) | `--model gemini-4-neon-medium` ya da taban + `--effort`; ikisini birlikte verme. xhigh çok pahalı (tek çağrı 5 saatin %93'ü): medium varsayılan | aynı slug biçimi |
| Girdi | metin, görsel, ses, video, PDF; çıktı yalnız metin | aynı |
| Brief ipucu | video/ses: statik kurallar başa, soru videodan SONRA; `MM:SS` iste; "ses seviyesini (dB) yargılama, yalnız içeriği anlat, emin değilsen uncertain de"; JSON şeması iste; `okundu:true/false` alanı; uzun sesi ekranında akan saat olan videoya sar; 100 MB üstü okunmaz | aynı |
| Güvenme (kendin ölç/bak) | ses seviyesi, kısa ses efekti, kesim ek yeri, 1-10 karelik olay, akıcılık/tempo, ham zaman damgası (uzun seste kayar) | - |
| Risk | bulgu iddiadır: görüntü bulgusunu kareyle, söz bulgusunu alıntıyla doğrula; başsız `-p`'de web araması yok; çağrı başı ~26-40K sabit token yükü: küçük işleri birleştir | aynı; 200K+ jetonda düşünce sızıntısı raporu |
Havuzlar (agy): "Gemini Models" ve "Claude and GPT models" ayrı, ikisinde de 5 saat + hafta. Claude havuzu çok dar (haftada ~9-13 Opus çağrısı): Claude işini agy'ye yükleme. Kişisel kuralla agy yalnız belirli alanlara (ör. video_analiz + ses) kısıtlanabilir (`havuz_alan_kisiti`); `--zorla` geçer. Görsel üretim agy'de çalışır (yerleşik `image-generator`, çıktı `~/.gemini/antigravity-cli/brain/<conversation_id>/`).

## 5. Rol şablonları (R10: inşa ≠ hata bulma)
Kural: inşa eden ve hata bulan AYRI ajandır; hata bulucu taze bağlamda, salt okunur, inşacının gerekçesini görmeden çalışır; model aynı olabilir, kritik işte ikinci tur farklı aileden (Codex/agy). Üçüncü hata bulucu neredeyse hiç kazandırmaz. Kazanç "başka ajan" olmaktan çok taze bağlam ve dış kanıttan (test, linter, kaynak sorgusu) gelir. Hata bulucuya "bulgu yok" meşru çıktıdır; her bulgu konum + kanıt + tekrar adımı taşır.
```
İNŞACI: Amaç + neden. Bağlam (bilemeyeceğin). Sınır (dokunma/yazma yasağı). Bitti: 1) 2) 3) (hepsi sağlanmadan bitirme). Öneri varsa sonda 1-2 satır.
HATA BULUCU: Bu çıktıyı yalnız denetle, düzeltme yazma. Her bulgu: dosya:satır ya da kaynak + neden yanlış + hangi girdiyle tetiklenir. Kanıtsız bulgu yazma; bulgu yoksa "bulgu yok" yaz. Ölçüt: [numaralı bitti tanımı].
PLAN HAKEMİ (yalnız geri dönüşü pahalı kararda): iki bağımsız planı kısıtlara karşı değerlendir; planlayıcılar birbirini görmedi.
```
Hata bulucu bütçesi üretimin ~%20-40'ı; rutin işte tek hata bulucu; kod işinde dış kanıt (test) önce. Rol uzmanlığına (güvenlik/performans/stil) bölmek kanıtsız: yalnız bağımsız parçalar (diff dilimi, dosya grubu) ya da farklı aile için böl.
