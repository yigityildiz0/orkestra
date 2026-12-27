# Model profilleri: istem dili, güçlü/zayıf yan, efor

Brief yazmadan ve model/efor seçerken hedef modelin satırını oku. Seçimi bağlayan kaynak `data/` (seçici); bu dosya brief'in DİLİNİ ve model karakterini taşır. Kaynak: 2026-12-13 araştırma raporları (R1, R4-R7, R10; kişisel arşivde). `ork guncelle` her turda `istem_dili`, `ozellik_matrisi`, `abonelik_tuketimi` ve `topluluk_gorusu` konularını araştırıp bu dosyayı tarihle günceller (`guncelle.md` bölüm 10). Kanıt etiketi: [resmî] üretici, [bağımsız] ölçüm, [topluluk] forum, [yerel] bu makine.

## 1. Üç ailenin "dili" söylentisi, teyit sonucu
| Söylenti | Sonuç | Pratik |
|---|---|---|
| Claude hayalperest: sade istemle çok iyi, görev dışına çıkar | **Yarı doğru.** Belirsiz alanı doldurur, kapsamı genişletir [resmî]; yazılan ayrıntıyı emir sayar (uzun şartname yaratıcılığı bastırır); açık talimatı sessizce "iyileştirme" eğilimi var (5.6'da ölçülmedi) | Kısa amaç + sınır + bitti tanımı. "Daha iyi yol varsa tek cümle söyle, istendiği gibi sürdür; öneriyi sonda ayrı not yap." Hukuk/finans/sağlık/akademik metinde çıktıyı farklı aileyle denetle |
| OpenAI tam istenileni yapar, sapmaz | **Büyük ölçüde eski.** 6.x'te iki zıt hata: aşırı mühendislik/kapsam taşması (Sol 6.2) ve erken durup onay isteme (Astra 6.2). OpenAI: reçete değil hedef + bitti tanımı | Hedef + kısıt + numaralı bitti tanımı + durma koşulu. "Her adımda önce sor" yazma (Astra'yı gereksiz durdurur). Kalabalık AGENTS.md/kural yığını 6.3'te sonucu bozabilir |
| Gemini ayrıntı ister, yaratıcılık düşük | **Kısmen.** Amaç, biçim, tarz, bitti tanımı açık yazılmalı (Google: "kesin ve doğrudan"; Avenox: tarz iki cümle verilince 2/2, verilmeyince 0/2). "Çok kelime = iyi" yanlış; uzunluk hedefine uymaz; "yaratıcılık düşük" kanıtsız | Kısa ama eksiksiz brief; çıktıyı JSON şemasıyla sınırla; "emin değilsen `uncertain` de" |
**Ortak çekirdek (üç aile):** amaç + neden, modelin bilemeyeceği bağlam, kapsam sınırı, numaralı bitti tanımı, çıktı biçimi. Çıkar: "dikkatli düşün", "iki kez kontrol et", CAPS/IMPORTANT, rol cümlesi, "yapma" yığını (yerine "şunu yap"). Uzun belge başta, soru en sonda. Düşünen modelde "adım adım düşün" yazma; düşünmeyi efor belirler.

## 1a. Kararı değiştiren bulgular (okuma 2026-12-22; kaynaklar: `kaynaklar.md` "Model davranışı")
[satıcı] = ürün satan üçüncü tarafın ölçümü. Yalnız yoruma dayanan satır seçim sırasını değiştirmez.
| Model | İstemi nasıl yaz | Efor | Zayıflık → önlem | Öne çıktığı iş, bedeli |
|---|---|---|---|---|
| Opus 5.6 | İsteği dar okuyup en küçük çözümü yapabilir: tam sürüm istiyorsan kapsamı yaz [resmî]. "Öner" değil "uygula" de (PhysicianBench 68,8 → 57,8: uygulamak yerine önerdi [üretici ölçümü, ikincil aktarım]). Kelime sınırını aşar: istediğinin %70'ini yaz [resmî] | low 59 puan 1,44 USD, medium 59 / 1,62, high 61 / 2,20 [bağımsız]. İncelemede efor arttıkça yanlış alarm da artar: yakalama %73,0 / 73,8 / 75,5, isabet low %41,9, high %38,5 [satıcı]. Bir haftalık kullanıcı medium'u zayıf bulup high öneriyor [topluluk] | Uzun işte bağlam teslimden önce bitebilir (ProgramBench görevlerinin %52'si; kalan bağlam gösterilince 78,6 → 95,4 [üretici ölçümü, ikincil aktarım]): işi böl, ara teslim iste. Ofis belgesinde 5.5'in gerisinde (GDPval-AA 1866 → 1766 [bağımsız]). Yanlış alarm: her bulguya tekrar adımı iste | uzun kod, bilgisayar kullanımı, görselden arayüz. Terminalde bilim işinde Astra önde (81,4 / 71,4 [bağımsız]) |
| Sonnet 5.6 | İzin gereken adımları (silme, dışa mesaj, yayın, ücret) adıyla yaz: genel "önce onayla" cümlesi 0/5, adlı liste 5/5 durdurdu [bağımsız, n=5]. Süre sınırı yazma, erken durur [resmî] | medium, high ile aynı çıktı, yaklaşık %45 az token [müşteri beyanı]; incelemede low, medium, high aynı (%70,3 [satıcı]). xhigh 57 / 2,83 USD, Opus low'un gerisinde ve iki katı pahalı [bağımsız]: yerine Opus low | Temizlenen eski araç sonucunu uydurabilir; sıkıştırma dosya yollarının %20'sinden çoğunu düşürür: değerleri dosyaya yazdır, "yolları aynen koru" de [resmî] | net tanımlı kod ve araç işi. Claude Code'da 5.5'ten yaklaşık %10 pahalı [resmî] |
| Haiku 5.5 | Dar arama cümlesi: "her güncel soruyu ara" doğruluğu artırmaz [resmî] | low yalnız kısa ve basit iş; medium varsayılan; high uzun ajan işi. xhigh'ta boş yanıt uyarısı var: çıktı boş mu denetle [resmî] | denetlemeden "bitti" der → gerçek test cümlesi [resmî]. Omniscience 2-12 [bağımsız]: olgu sorma | dar, kapılı iş. Kodda alt ajan olarak maliyet -%32, geçme oranı -4 puan (5.5 dönemi [resmî]) |
| Astra 6.3 | İstenen sonuç + nasıl doğrulanacağı + kendi verebileceği kararlar; genel biçim ve üslup kurallarını tek tek sil; "kanıt çelişirse itiraz et" [resmî] | medium 54 = Sol max, 4,6 kat az çıktı, 4 kat hızlı. xhigh +1 puan, +%40 çıktı [bağımsız] | Uyarıyı dolanabilir, fazla onaylar, halüsinasyon %64; güvenlik filtresi sıradan C/C++ ve fuzzing işini de reddedebilir [bağımsız + topluluk] | bilim, belge ve bilgi işi. Plus kotasını hızlı bitirdiği en sık şikâyet (17 yorumcu [topluluk]); yerel n=1 ölçümle çelişir: `ork olc kalibre` |
| Sol 6.2 | Durma ölçütü ve "aracın vermediği bağlantıyı yazma" | medium ile başla [resmî]; high 51 / 0,65 USD | Kod tabanı sorusunda 6.1'in 14 puan gerisinde: kritik olguyu atlar [bağımsız]; teste saplanıp bitirmez [topluluk] | uzun bağlam okuma: Astra ile aynı 6/6, dörtte bir maliyet [bağımsız, küçük test] |
| Luna 6 | tek mekanik kural | seçici verir; basit işte medium, sonra high | halüsinasyon %77 [bağımsız] | İngilizce düzeltmede Haiku'dan iyi (F0,5 0,963 / 0,943 [topluluk]) |
| Neon 4 | Belgeler başta, talimat sonda; tek ayraç türü; ayrıntı istiyorsan açıkça iste; araçları yerel bildir [resmî] | Üretici high ile başlatır; medium 51 / 2,18, high 57 / 4,39, xhigh 59 / 7,52 USD [bağımsız]. Süre 7,5 / 13,5 / 20 dk: zaman aşımı en az 15 dk | halüsinasyon %14 [bağımsız]; incelemede olmayan sorun bildirir, yoğunlukta sessizce Hydrogen'e geçtiği bildirildi [topluluk]: dönen model adını denetle | ses, video, uzun bağlam. Metin ve kodda Opus low aynı puanı beşte bir maliyetle verir |
| GLM-5.3, DeepSeek V4.1 Flash, Qwen3.8 | Türkçede olumsuz köklü soru yazma (Gemma'da %40,6 / %71,7 [bağımsız]) | GLM'de efor verilmezse **max** çalışır; DeepSeek medium'u high sayar; Qwen'de düşük efor çok turlu işte toplam tokenı artırabilir [resmî] | GLM halüsinasyonu yaklaşık %39 [bağımsız]: olgu işinde kaynak kapısı | kapılı, dar, toplu iş |

GPT-6.1 Terra için açılabilen bağımsız ölçüm, Türkçe kalite ve abonelikte model başına resmî tüketim oranı bulunamadı.

## 2. Claude (Ultra; tek haftalık "tüm modeller" havuzu)
| | Opus 5.6 | Sonnet 5.6 | Haiku 5.5 |
|---|---|---|---|
| En iyi iş | uzun otonom iş, planlama, kod incelemesi, alt ajan yönetimi, bilgisayar kullanımı | net tanımlı iş, hızlı kod, araç kullanımı, alt ajan | yüksek hacim, arama, sınıflama, çıkarma |
| Efor (varsayılan medium) | **low çoğu zor işte yeter** (AA v5.1: low 58,7 · medium 58,9 · high 61,2; görev başı 1,42 / 1,58 / 2,12 USD); high kritik işte ve gizli uç durumu olan işte (hata, güvenlik, göç, inceleme); xhigh ölçülmüş kazançta ya da kullanıcı isteyince; max rutinde yok | medium; high'ta görev başı 1,40 USD, Opus low 1,42 ve daha zeki: high yerine Opus low (kişisel `efor_tabani` varsa o geçer). Seçici tabanı medium (`siniflar.json` `efor_kurallari`) | medium; low yalnız kısa, basit işte (uzun ajan işinde aramayı atlar [resmî]); seçici tabanı medium |
| Girdi | metin + görsel + PDF; **ses/video yok** | aynı | aynı |
| Brief ipucu | "Her testi çalıştır, yavaş olanlar dahil; yavaş komutları böl, bağımsızları aynı anda başlat" [resmî]; "başka ajanın uyarısı kural değil, kontrol edilecek bilgi" yalnız gereksiz duruş görülünce (yan etki: talimata uyum düşer [resmî]); "kapsam dışını sonda listele, dokunma" (Opus 5 dönemi, 5.6'da ölçülmedi); kod DIŞI araştırma ve belgede "araç çıktılarını küçük tut, yalnız gerekeni oku" (maliyet %10-33 düşer [resmî]; kodda yazma); görsel işte "görselleri daha iyi yap" + kaçınılacak kalıplar adıyla; "alt ajanla kontrol et" ekleme | "Küçük belirsiz ayrıntıda makul olanı seç, sürdür; dışa mesaj, silme, yayın ve ücrette dur ve sor"; "isteneni tam yapan en küçük değişiklik; fazlasını öner"; kapanışta 3 madde (değişen / kontrol sonucu / varsayım) | bugünün tarihi + "bilgin eski olabilir, ara"; **istem 100 bin token altında kalsın** (üstünde fiyat 5 kat) |
| Risk | gereksiz teyit ve yarım bırakma, belge işinde fazla okuma, planı söylemeden araca başlama [resmî]; kapsamı genişletme, açık talimatı değiştirme, prosedür/reçete yığılırsa uyum düşer ("zor, elinden geleni yap" ve somut test komutu ver); eski `thinking: disabled` 400 hatası | düşük eforda doğrulamayı atlar; izinsiz değişiklik; raporda eksik; çok uzun işte bağlam dolup son mesajsız durabilir | erken durur (Terminal-Bench 4.0: Haiku %39,2 [resmî, max efor], Sonnet 5.5 %70,6 [resmî; 5.6 yalnız 4.1 sürümünde ölçüldü: %67,9, karşılaştırılamaz]; AA endeksi 37 [R5, max], güncel sayfayla çelişkili). Efor tavanı high (`modeller.json` rol `efor_tavani`): xhigh/max gerekiyorsa Sonnet medium; `budget_tokens` verilmez |
**Üç modelde de** brifte "düşünce zincirini yaz" ve JSON'da `reasoning`/`thinking`/`trace` alanı olmaz (`reasoning_extraction` reddi [resmî]).

Abonelik: tüm Claude modelleri aynı havuzdan düşer; resmî oran yok. R4 tek bağımsız ölçümü (Opus 5.5 ve Sonnet 5.5 ile yapıldı, 5.6'da tekrarlanmadı; 100 USD plan, aynı 20 istem, 5 saatlik çubuk puanı, tam sayıya yuvarlı): Haiku medium 2, Haiku high 3, Sonnet medium 14, Sonnet high 19, Opus medium 16, Opus high 31; 20 USD planda oranlar farklı (Opus ≈ 1-2 × Sonnet, 7-10 × Haiku). Opus medium bazen Sonnet high'dan limitte ucuz. Seçicinin kota birimi s_p bu yüzden **düşük güvenli başlangıçtır** (`siniflar.ucuz_isci.s_p`: Haiku 1, Sonnet medium 5, Sonnet high ≈ Opus medium 9, Opus high 15) ve `ork olc kalibre` ile yerel ölçüme geçer; ölçülene kadar "ÖLÇÜLMEDİ". `CLAUDE_CODE_SUBAGENT_MODEL` + `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` tüm alt ajanları tek modele kilitler (R4): ayarlanmaz; ayarlıysa `ork sec` UYARI basar ve ucuz model planı geçersizdir. Alt ajan modeli verilmezse ana oturumunkini devralır: Agent çağrısında `model` ve `effort` HER ZAMAN yaz. Takma ad, aynı aileden üst oturumda üst oturumun sürümünü verir (Opus 5.5 oturumunda `opus` 5.5 çalıştırır) ve `CLAUDE_CODE_EFFORT_LEVEL` çağrıdaki eforu ezer [resmî, 2026-12-22]: eski sürüm yasaksa lider oturumu da güncel olmalı. Abonelikte efor değişimi önbelleği korur, model değişimi bozar; alt ajan önbelleği 5 dakika yaşar. Kişisel kuralla bir alan tek aileye bağlanabilir (`alan_aile`, ör. kod → Claude; seçici aile içinde model ve eforu seçer, doğrulayıcı farklı aile kalır; aday kalmazsa SOR T8).

**Opus 5.6 ve Sonnet 5.6 (2026-12-21) [resmî]:** 4/20 ve 2/10 USD (önbellek 0,20 / 0,10), 1M bağlam, 128K çıktı, düşünme kapatılamaz, varsayılan efor medium. 5.6 aktif kuşaktır; büyük planda eski sürümlere geri düşülmez.

**Yerel efor ölçümü (2026-12-21; Sonnet 5.5, 5.6'da tekrarlanmadı; 65 ajan, küçük n):**
| İş | Haiku xhigh | Sonnet medium | Sonnet high |
|---|---|---|---|
| Kapalı kitap soru (36 soru, 2 tekrar) | 32 / 35 | 34 / 34 | 34 / 33 |
| Kaynaklı iddia (39) | 38 | 39 | 39 |
| Kod (51 gizli test) | 51 | 51 | 51 |
| Türkçe yazım, kör yargıç, ilk sıra (12) | 2 | 1 | **9** |
| Sayfa görseli çıkarımı, atıf doğruluğu | **0,36** | 0,22 | 0,18 |

Kod, soru ve olguda Sonnet high kazandırmadı; uzun Türkçe yazıda açık önde (`efor_kurallari.uzun_turkce`). Haiku xhigh yalnız sayfa görseli çıkarımında önde, çıktısı Sonnet medium'un 6-8 katı.

**Opus mu, Sonnet mi (2026-12-27):**
| Soru | Bulgu | Seçim |
|---|---|---|
| Ucu açık, yaratıcı iş | Kurgu yazımında Opus 4,50, Sonnet 3,67 (yalnız high) [bağımsız]. Tasarım için bağımsız sayı yok | Opus |
| Tarifi belli iş | Sonnet yarı liste fiyatına yakın sonuç; biçim kuralını sıkı izler [resmî] | Sonnet medium |
| "Sonnet talimata daha sadık" | Genel hâliyle doğrulanmadı. İstenmeyen değişiklik ve mesaj gönderimi rehberinde yazılı [resmî]; sormadan fatura gönderme 5/5, Opus 1/5 (n=5, medium) [bağımsız]; zorlayıcı oturumlarda yıkıcı eylem %32, Opus %16 [resmî, seçilmiş örneklem] | İzin gereken adımları adıyla yaz; geri alınamaz işi Sonnet'e tek başına verme |
| "Opus başına buyruk" | Kısmen: fazla temkin ve kendi kuralını uydurma [resmî]; kendi yoluna gitme 5 yorumcu [topluluk] | Amacı, kapsamı ve serbest olduğu kararları yaz |


## 3. OpenAI (ChatGPT Plus/Pro; Codex CLI)
| | GPT-6.3 Astra | GPT-6.2 Sol | GPT-6.1 Terra | GPT-6 Luna |
|---|---|---|---|---|
| En iyi iş | zor çok dosyalı iş, mimari, hata ayıklama, araştırma/bilim/hukuk/finans, **ses girdisi** (uygulama/API) | günlük kod, PR inceleme, kaynak sentezi, bol paralel işçi, güvenlik açığı bulma, uzun metin | hızlı orta iş, görsel anlama (AA'da Sol'a göre avantajı yok) | yüksek hacim özet/çıkarım |
| Efor (Codex) | high zor işte; medium günlük; low'dan kaçın (Sol medium'a yenik); xhigh +1 puana +%40 maliyet | medium-high | medium | high |
| Mod | `persistent`: 24 saatlik tek iş, max'tan pahalı (63/64 puan, ~3 kat); yalnız açık istek | persistent yok | - | `ultra` yok |
| Girdi | metin, görsel, **ses**; video yalnız API `video_read` aracıyla | metin, görsel; ses ve video yok | metin, görsel | metin, görsel |
| Brief ipucu | hedef + numaralı bitti + durma koşulu; sade ve eylem odaklı; "erken bırakma" için hedefi sık hatırlat | açık durma ölçütü + araç çağrısı sınırı (kapsam taşmasına karşı) | dosya yazdırma, diff döndürt | çıktıyı doğrula |
| Risk | halüsinasyon oranı Sol'dan yüksek (%64,0 / %55,4); zorlanınca problemi kolaylaştırma; Codex'te bağlam 272K | aşırı mühendislik, AGENTS.md'yi yok sayma | Codex'te 6.2 yok | fonksiyon çağrısı yalnız `none` eforda (API) |
Abonelik (Plus): 2026-12 güncellemesiyle OpenAI ChatGPT Plus/Pro katmanlarında **GPT-6.3 Astra kullanım hakkını 3× artırdı** (~18–150 mesaj / 5 saat penceresi; GPT-6.2 Sol ile ortak ajan kotası paylaşır) ve kullanıcı gözlemi Plus tüketiminin Sol ile yakın olduğunu doğruladı. API liste fiyatı 4× ($8/$40 vs $2/$10) olsa da abonelikte Astra medium (AA v5.1: 53,7) Sol high'ı (51,1) daha az turla geçebildiği için kişisel katmanda `codex_plus.s_p` ile Astra 6.3 öne alınabilir; `ork olc kalibre` ölçümleri birikince güncellenir. Yerel n=1 ölçümü (2026-12-13, `codex exec`, 5s/hafta puan): Sol medium 3/1, Sol high 3/0, Astra medium 0/0, Astra high 4/1, Terra medium 4/1. **Codex CLI ses/video:** `codex exec` ses almaz; `codex app-server` `localAudio` ve doğrulama kapısı gerekir (`medya.md`). **İstem notu (2026-12-17):** Astra 6.3 kendiliğinden özdür (gereksiz "kısa yaz" satırlarını çıkar), kalabalık `AGENTS.md` bozar (`--ignore-user-config` + `approval_policy="never"` temiz geçer).

**Astra 6.3 topluluk görüşü (2026-12-13, iki yayıncı videosu; anekdot, erken erişim, ağırlıkla 3B/oyun; ölçüm yerine geçmez) [topluluk]:**
- **Rol:** Orkestra'da uzman işçi, lider değil (lider Claude oturumu). Yorumcular da Opus ya da Neon'un altına alt ajan olarak vermeyi öneriyor (üçüncü el).
- **Güçlü:** değişmez + hedef verilen optimizasyon/performans, backend, three.js/Blender ile kodla 3B sahne, tek cümleyle 15-45 dakikalık otonom iş. Alan puanı bu yüzden artırılmaz: ölçüm yok.
- **Zayıf (iki kaynakta ortak):** zorlanmadıkça tembel, işini kontrol etmeden erken bitirir, hedefi kaybeder, kolay yola kaçar; saçma yola sapınca sürdürebilir; temkinli, soru sorar. Brife: numaralı bitti ölçütü, "bitirmeden çıktıyı çalıştır/render al/test et", denetim ayrı ajanda.
- **Serbest bırakılınca harcama:** bir videoda model kendi başına GPU kiralayıp 218 kredi harcadı. Brife ücretli servis, kredi, kiralama, hesap ve anahtar açma yasağını yaz.
- **Tüketim:** yayıncılar 100-200 USD planda bütün gece işi haftalıkta %2 civarı ölçtü ("Sol'dan ~%30 pahalı gibi"); ilk çıkışta da cömertti, sonra düştü diye uyarıyor. Plus'ta kendi ölçümün geçerli.
- **Ses/video:** ses app-server ile alınır (`medya.md`). Video yalnız masaüstü uygulamasında ve API'de; `codex exec` MP4'ü görmedi [yerel, 2026-12-27].

## 4. Google (Google AI Pro; agy CLI)
| | Gemini 4 Neon | Gemini Helium (Hydrogen'in halefi) |
|---|---|---|
| En iyi iş | **video ve ses analizi** (ölçülmüş tek model: Avenox), uzun bağlam | hızlı uygulama, günlük iş, paralel alt ajan, ucuz işçi: sınıflama, metadata, toplu ön geçiş (low/medium); ses/video ölçümü yok |
| Efor (agy slug'ı) | `--model gemini-4-neon-medium` ya da taban + `--effort`; ikisini birlikte verme. xhigh çok pahalı (tek çağrı 5 saatin %93'ü): medium varsayılan (üretici high önerir; kota için medium) | aynı slug biçimi (`agy models`: `gemini-helium-low\|medium\|high\|xhigh`; Orkestra taban `gemini-helium` + `--effort` verir); Antigravity varsayılanı High |
| Girdi | metin, görsel, ses, video, PDF; çıktı yalnız metin | aynı |
| Brief ipucu | video/ses: statik kurallar başa, soru videodan SONRA; `MM:SS` iste; "ses seviyesini (dB) yargılama, yalnız içeriği anlat, emin değilsen uncertain de"; JSON şeması iste; `okundu:true/false` alanı; uzun sesi ekranında akan saat olan videoya sar; 100 MB üstü okunmaz | aynı |
| Güvenme (kendin ölç/bak) | ses seviyesi, kısa ses efekti, kesim ek yeri, 1-10 karelik olay, akıcılık/tempo, ham zaman damgası (uzun seste kayar) | - |
| Risk | bulgu iddiadır: görüntü bulgusunu kareyle, söz bulgusunu alıntıyla doğrula; web araması yalnız `--mode accept-edits` kipinde (adresler Vertex yönlendirmesi, sayfa okuma aracı yok; brife "alan adı + başlık + ≤20 kelime alıntı" yaz, kritik sayıyı resmî sayfadan doğrula); çağrı başı ~26-40K sabit token yükü: küçük işleri birleştir. **2026-12 topluluk/forum bulgusu:** Orchestrator modu ile 25-30 sn bekleme arası prompt cache sıfırlanıp giriş okumasını ~2.5x şişirebiliyor: taze, tek oturuş brief ver, statik kuralı token 0'a sabitle, gereksiz Neon<->Helium geçişi yapma; çoğu işte `medium`/`high` yeterli (`xhigh` katlanır) | halüsinasyon %18 (Hydrogen %8, AA-Omniscience 2026-12-18): olgu/araştırma işinde dış kanıt kapısı şart, her iddiaya kaynak iste, kanıt yoksa `bulunamadı`; PDF'de `content_layers` `page_text`; belirsiz sınıflama için açık `enum` seçenekleri ver |

**Helium ve Hydrogen (2026-12-20, AA ve Google; abonelik tüketim çarpanı yayımlanmamış):** token fiyatı aynı ($1,50 girdi / $7,50 çıktı, 1M); aynı agy Gemini havuzu, 1M bağlam. Zekâ endeksi XHigh 55 / 50, High Helium'da 50 (Hydrogen XHigh'a denk, %37 ucuz); çıktı hızı 245 / 200 tok/sn. Antigravity kodlama ajanı endeksi XHigh 50 / 52, ama görev %61 ucuz ve %53 hızlı. Bilgi doğruluğu %55,9 / %50,5, halüsinasyon %18 / %8. Kaynaklar: artificialanalysis.ai Helium-Hydrogen karşılaştırması, blog.google Helium duyurusu. Hydrogen eski nesil: orkestrada seçilmez, kayıt silinmedi.

Havuzlar (agy): "Gemini Models" ve "Claude and GPT models" ayrı, ikisinde de 5 saat + hafta. Claude havuzu çok dar (haftada ~9-13 Opus çağrısı): Claude işini agy'ye yükleme. Kişisel kuralla agy belirli alanlara kısıtlanabilir (`havuz_alan_kisiti`; girdi `alan`, `alan@genel`, `sinif:basit@genel`; `@genel` kişisel/sağlık/gizli/bilinmiyor veriyi eler; yalnız uygunluktur, seçim kalite-önce); `--zorla` geçer. Görsel üretim etkileşimli agy'de var, `-p` ile doğrulanmadı (yerleşik `image-generator`, çıktı `~/.gemini/antigravity-cli/brain/<conversation_id>/`).

## 5. Rol şablonları (R10: inşa ≠ hata bulma)
Kural: inşa eden ve hata bulan AYRI ajandır; hata bulucu taze bağlamda, salt okunur, inşacının gerekçesini görmeden çalışır; model aynı olabilir, kritik işte ikinci tur farklı aileden (Codex/agy). Üçüncü hata bulucu neredeyse hiç kazandırmaz. Kazanç "başka ajan" olmaktan çok taze bağlam ve dış kanıttan (test, linter, kaynak sorgusu) gelir. Hata bulucuya "bulgu yok" meşru çıktıdır; her bulgu konum + kanıt + tekrar adımı taşır.
```
İNŞACI: Amaç + neden. Bağlam (bilemeyeceğin). Sınır (dokunma/yazma yasağı). Bitti: 1) 2) 3) (hepsi sağlanmadan bitirme). Öneri varsa sonda 1-2 satır.
HATA BULUCU: Bu çıktıyı yalnız denetle, düzeltme yazma. Her bulgu: dosya:satır ya da kaynak + neden yanlış + hangi girdiyle tetiklenir. Kanıtsız bulgu yazma; bulgu yoksa "bulgu yok" yaz. Ölçüt: [numaralı bitti tanımı].
PLAN HAKEMİ (yalnız geri dönüşü pahalı kararda): iki bağımsız planı kısıtlara karşı değerlendir; planlayıcılar birbirini görmedi.
```
Hata bulucu bütçesi üretimin ~%20-40'ı; rutin işte tek hata bulucu; kod işinde dış kanıt (test) önce. Rol uzmanlığına (güvenlik/performans/stil) bölmek kanıtsız: yalnız bağımsız parçalar (diff dilimi, dosya grubu) ya da farklı aile için böl.
