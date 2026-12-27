# Medya: ses ve video analizi, ses üretimi

Hat, medyanın kaynağına göre seçilir: model çağrısı kota harcar ve gizliliği etkiler; her medyayı modele vermek yanlıştır. Belirsizse tek soru sor (❓), kullanıcı yokken ucuz hat.

| Medya | Hat | Soru |
|---|---|---|
| Sohbet medyası (WhatsApp/Telegram sesli mesaj, video; başkasının sesi) | Yerel döküm (faster-whisper large-v3; model çağrısı yok). Sohbette duygu ve ton çoğunlukla önemsizdir | Yok; kullanıcı duygu, ton ya da görüntü isterse model |
| Kullanıcının verdiği dış video/ses (YouTube, ders, podcast) | İçerik bilgiyse yerel döküm; görüntü, tarz, duygu ya da ilham ise model | Evet, tek soru: "döküm mü, model mi? duygu/görüntü önemli mi?" |
| Kullanıcının kendi ürettiği sesler (klon/TTS çıktısı) | Doğrudan model analizi: duygu, telaffuz, yutulan kelime, tek düzelik; sonuca göre yeniden üret. Döküm bunları yakalamaz | Hayır |
| Kullanıcının kendi sesli notu | Yerel döküm | Hayır |
| `saglik` / `gizli` veri | Yalnız yerel; dış model yok | Hayır |

**Video ve karma analiz:** model sırası ölçüme göre, karar abonelik tüketimiyle verilir. Şu an Neon (agy): MP4'ün görüntüsünü ve sesini birlikte alır. Astra videoyu ChatGPT/Codex masaüstü uygulamasında alır (MP4/WebM, ≤512 MB; elle), CLI'da almaz: `codex exec` "görmüyorum" dedi (2026-12-27). Videonun **sesi** önemliyse sesi ayır, Astra'ya da dinlet. Neon havuzu doluyken seçici bunu uygular: açılış ≤ `bekle_esik_dk` BEKLE, daha uzunsa SOR T5 (bekle / kişisel `yedek_yollar`: ön işleme hattı, Astra elle / elle), haftalık doluysa ELLE (`algoritma.md` §8 yedek zincirleri). Helium aynı Gemini havuzundadır: havuz doluysa yedek değildir, yalnız Neon modeli erişilemezse yedektir. Argon ve Carbon kullanılmaz.

## Ses analizi: tercih sırası (`ses.analiz_kusur`, `ses.analiz_ton`, `ses.analiz_olay`)

Kullanıcının kendi ürettiği ses (klon/TTS) için sıra (kullanıcı kuralı 2026-12-14: "ses analizini her daim Astra ile yapmaya çalış; limit yoksa Neon ya da ikinci kontrol"): **ön geçit → Astra (otomatik, doğrulama kapısını geçtiyse) → Neon (otomatik: Astra limiti dolu, ulaşılamıyor, doğrulanmadı ya da ikinci kontrol) → Helium (yalnız Neon modeli erişilemezse)**. `ORK sec --alan ses --alt-alan analiz_*` rota çıktısı yalnız ön geçidi verir; model sırası bu tablodur.

**Astra'nın ses yolu:** `codex exec` ses almaz; Codex app-server protokolünün (`codex app-server`, satır satır JSON-RPC) kullanıcı girdisi `{"type": "localAudio", "path": ...}` sesi ek olarak verir. Model, hesabın `model/list`'indeki en yeni Astra'dır. **Sürüm şartı (2026-12-14 ölçüldü):** ChatGPT girişiyle 6.3 Astra için codex-cli ≥ 0.177.1 gerekir (help.openai.com/en/articles/20001275). Codex uygulamasının gömülü 0.167'si 6.3'ü "not supported when using Codex with a ChatGPT account" ile reddetti ve listedeki modeller yalnız `text, image` bildirdi; `npm i -g @openai/codex` (0.177.4, PATH'te `codex`) ile `gpt-6.3-astra` varsayılan ve `inputModalities` `text, image, audio`. Keşif ve proje betikleri kurulu ikililerin EN YENİ sürümünü seçer (`imzalar.json` `ikili_secim`); güncelleme `npm i -g @openai/codex@latest`. Açılım kademeli, model gün içinde kaybolup dönebiliyor (github.com/openai/codex/issues/67287): bu yüzden **doğrulama kapısı** zorunlu kalır: bilinen metinli kısa klip yazdırılır, benzerlik ≥ 0,75 değilse Astra "sesi duymuyor" sayılır ve Neon'a düşülür (sessiz uydurma rapor riski). 2026-12-14: 6.3 kapıyı 1,0 ile geçti. Tur akışında `model/rerouted` ya da araç öğesi (commandExecution, fileChange, mcpToolCall, webSearch, imageGeneration...) görülürse rapor atılır (Iris Studio `astra.mjs` dersi). Limit `account/rateLimits/read` ile okunur. Ses tüketimi 20 girdi tokeni/sn (1 dk ≈ 1.200 token); asıl tüketim akıl yürütme eforu (learn.chatgpt.com/docs/pricing).

**Yerel kanıt (2026-12-14, 5 dk klon sesi, 42 parça):** Astra 6.3 41/42'yi geçirdi, tek bulgusu ("daha **var**." sonundaki ötümsüz r'nin silinmesi) dalga formuyla doğrulandı ve gerçek bir nefes temizleme hatasıydı; Whisper bu parçada %0 hata vermişti (Whisper yutulan sesi metinden tamamlıyor). Bu, Astra'nın Whisper'ın göremediği kelime sonu kaybını duyduğunu gösteren tek örnektir; genelleme için yanlış alarm oranı ölçülmedi.

| Alt iş | 1. basamak (model yok) | 2. Astra (app-server `localAudio`) | 3. Neon@high (`agy -p`) | Kanıt |
|---|---|---|---|---|
| **Kusur:** telaffuz, yutulan hece/kelime, tekrar, vurgu | Whisper dökümü ↔ senaryo metni farkı | ilk model geçişi | Astra yoksa; karar kritikse ikinci kontrol | düşük: yalnız Astra ölçülü (EARS-bench TTS hatası 0,902; İngilizce; ölçen PolyAI, kendi modelleri üstte) |
| **Ton:** duygu, düzlük | ffmpeg ön işleme; aynı cümleyi farklı tonlarda ayrı dosya yap | ilk geçiş; beklenen duyguyu söyleme | Astra yoksa ya da düz çıkardıysa | düşük: Astra ses duygusu 0,743, transkript kaskadı 0,417; Neon ölçümü yok |
| **Olay:** efekt, müzik, çevre sesi, sayma | ffmpeg; zaman damgası için sesi zamanlı videoya sar | ilk geçiş; kısa efektte güvenme | Astra yoksa; kısa efekt ya da sayma | düşük: Astra zamanlama 0,840, sayma 0,685, müzik 0,618; Neon: topluluk 15/16 ve 3/24 |

1. **Bulgu kesin değildir.** Model çıktısı "aday" sayılır; işaretlenen saniye dinlenerek ya da ikinci kaynakla (Whisper farkı, öbür model) doğrulanır. İki kaynak ±2 sn içinde aynı yeri işaretlerse güçlü, tek kaynak aday. Tek modelin "kusur yok" demesi temiz sayılmaz (kusur yakalama oranı düşük: GPT-4o ses modeli telaffuz hatasında kesinlik %52,7, duyarlılık %41,3).
2. **Astra mı, Neon mu (2026-12-27).** Genel galip yok; işe göre ayrılır:
   | Ölçüm | Astra | Neon | Kaynak |
   |---|---|---|---|
   | Uzun toplantı, zaman damgalı döküm hatası (düşük iyi) | %22,8 | %74,3 | arXiv 2612.37240, ön baskı |
   | Aynı kayıt, zamansız hata | %22,1 | %25,8 | aynı |
   | Vuruş zamanı / modülasyon / efekt türü | 100 / 96 / 100 | 50 / 47 / 100 | tek kişi, 3 koşu [topluluk] |
   | Video yargıçlığı, insanla uyum | 0,862 | 0,842 | arXiv 2612.24019; fark çözülmemiş |
   | 4 bipin saniyesi ve perdesi | ≤0,2 sn, perde 4/4 | ≤0,3 sn, perde 2/4 | [yerel, n=1] |
   Zamanlama ve uzun sesin damgasında Astra, videoda Neon. Telaffuz ve duyguda ikisini birlikte ölçen çalışma bulunamadı.
3. **Sınırlar.** Neon (`agy -p`): 100 MB üstü okunmaz, ~25 MB üstü ses hata verebilir (16 kHz mono 32-48 kbps yeniden kodla), 5 dk üstü sesin zaman damgası kayar (parçala), low efor uydurmayı artırır (medium/high); medya `read_file` ile alınır (eski adı `view_file`, agy 1.6.1 belgesinde kalkmış), FLAC reddedildi (WAV/MP3 kullan), çoklu WAV zaman aşımına düşebilir; Gemini API sesi 16 kbps'ye indirger (nefes/tık ayrıntısı kaybolabilir: çıkarım); agy günlük çağrı tavanı var (kişisel kural). Astra: kayıt başı 20 dk, istek 64 MiB, kılavuz 15 dk'lık parçalar önerir; zaman damgası 1-2 sn kayabilir (parça içi saniyeye güvenme, metinle eşleştir); `codex exec` ses bayrağı yok, ses yalnız app-server `localAudio` ile ve doğrulama kapısından sonra.
4. **EQ/mastering kararında model kulağı kullanılmaz (2026-12-14 ölçüldü):** Astra 6.3, gerçek ses referansıyla verilen 6 mastering adayını (2,5-10 kHz'te 1-3 dB farklı) kör dinledi ve ayırt edemedi, hepsine aynı puanı verdi; kullanıcı ise tizliği duyuyordu. Ton dengesi, tizlik ve sibilans kararı sayısal ölçümle (uzun dönem spektrum + 50 ms anlık tepe + dar tepe) verilir; model kulağı yalnız telaffuz, yutulan kelime, nefes ve duygu içindir.
5. **Türkçe ve karışık dil:** iki model için de ölçüm yok; çıktıda bunu söyle ve karar kritikse ikinci kaynağı al.
6. **Veri:** agy ve ChatGPT/Codex dış havuzdur, yalnız `genel` veri; sağlık/gizli ses yalnız yerel.
7. Sohbet medyası ve dökümlük iş bu tabloya girmez (yukarıdaki tablo: yerel Whisper).

## Ses efekti ve müzik üretimi (`ses.efekt`, `ses.muzik`)

| Ses | İlk seçim | Yedek | Neden |
|---|---|---|---|
| Doğal/fiziksel: kâğıt, su, adım, ortam | Yerel kitaplıkta uygun kayıt; yoksa Codex Sound | İkisini katmanla | Kodla sentez burada yapay kalır |
| Arayüz: pop, tık, onay, sayaç | Kodla sentez (Opus; hazır betik varsa o) | Kitaplık | Süre, perde ve vuruş anı kareye tam oturur; lisans derdi yok |
| Geçiş: whoosh, riser | Kitaplık ya da Sound + ince kod katmanı | Yalnız kitaplık | Karışım denemede en yüksek puanı aldı |
| Enstrümantal müzik | Yerel model ya da Codex Sound (≤180 sn) | Gemini uygulaması, Flow Music (elle) | Vokalli şarkı Sound'da yok |

**Deneme (2026-12-27; kaynak başına tek örnek, seviye eşitlenmiş, kör; Astra 2 tur + Neon 1 tur; hedef ve doğallık ortalaması, 10 üzerinden):**

| | Kitaplık | Opus kodu | Codex Sound | agy/Neon kodu | Karışım |
|---|---|---|---|---|---|
| Pop | 6,8 | 8,7 | 7,5 | 7,2 | **8,8** |
| Whoosh | 8,2 | 7,2 | 7,3 | 7,0 | **8,8** |
| Kâğıt yırtma | 7,7 | 3,3 | **9,0** | 6,7 | 8,0 |

Küçük deneme: yön gösterir, sıralama kanıtlamaz; Sound'un whoosh'unda yargıçlar ayrıştı (Astra 8,8, Neon 4,5). Son kararı kullanıcının kulağı verir.

- **Lisans:** CC0 (Kenney, Freesound'un CC0 kayıtları) serbest. CC BY atıf ister, CC BY-NC ticari işe girmez. Sonniss ve Mixkit videoda serbest, ses dosyası olarak dağıtılamaz; Sonniss kaydı yapay zekâya da verilmez. BBC arşivi ticari değil. Sesle birlikte kaynak ve lisansı yaz.
- **Yerel model:** Stable Audio 3 (small-sfx <2,5 GB, medium 5,5-6,5 GB VRAM; yıllık gelir 1 milyon USD altında ticari serbest, indirme onayı kullanıcıda). Woosh, MMAudio ve TangoFlux ağırlıkları ticari kullanıma kapalı.
- **agy'de** yerleşik ses üretimi yok; yalnız kod yazar, Opus'a üstünlüğü görülmedi: bu işe kota harcama.
- Çağrı ve dosyayı alma: `platform-notlari.md` §2 "Ses üretimi".

**Güncelleme:** `orkestra güncelle` her çalıştığında yeni modellerin ses/video girdisini (`ozellik_matrisi`) ve bu tablodaki hatları yeniden değerlendirir; yeni model bu işi daha iyi/ucuz yapıyorsa SOR kuralıyla kullanıcıya önerilir.

Betikler kişisel katmandadır (kullanıcının kural dosyası ve proje kılavuzu); burada yol yazılmaz.
