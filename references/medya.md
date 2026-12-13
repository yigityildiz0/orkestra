# Medya analizi yönlendirmesi (ses, video)

Hat, medyanın kaynağına göre seçilir: model çağrısı kota harcar ve gizliliği etkiler; her medyayı modele vermek yanlıştır. Belirsizse tek soru sor (❓❓❓), kullanıcı yokken ucuz hat.

| Medya | Hat | Soru |
|---|---|---|
| Sohbet medyası (WhatsApp/Telegram sesli mesaj, video; başkasının sesi) | Yerel döküm (faster-whisper large-v3; model çağrısı yok). Sohbette duygu ve ton çoğunlukla önemsizdir | Yok; kullanıcı duygu, ton ya da görüntü isterse model |
| Kullanıcının verdiği dış video/ses (YouTube, ders, podcast) | İçerik bilgiyse yerel döküm; görüntü, tarz, duygu ya da ilham ise model | Evet, tek soru: "döküm mü, model mi? duygu/görüntü önemli mi?" |
| Kullanıcının kendi ürettiği sesler (klon/TTS çıktısı) | Doğrudan model analizi: duygu, telaffuz, yutulan kelime, tek düzelik; sonuca göre yeniden üret. Döküm bunları yakalamaz | Hayır |
| Kullanıcının kendi sesli notu | Yerel döküm | Hayır |
| `saglik` / `gizli` veri | Yalnız yerel; dış model yok | Hayır |

**Video ve karma analiz:** model sırası ölçüme göre, karar abonelik tüketimiyle verilir. Şu an Neon (agy); Astra 6.3 sesi/videoyu `codex exec` ile alamaz (yalnız görsel girdi `-i`), yedek Hydrogen. Neon havuzu doluyken seçici bunu uygular: ≤ 60 dk BEKLE, 1-5 sa SOR T5 (bekle / kişisel `yedek_yollar`: ön işleme hattı, Astra elle / elle), haftalık doluysa ELLE; Hydrogen aynı Gemini havuzunda olduğu için yedek sayılmaz (`algoritma.md` §8 yedek zincirleri). Argon ve Carbon kullanılmaz.

## Ses analizi: tercih sırası (`ses.analiz_kusur`, `ses.analiz_ton`, `ses.analiz_olay`)

Kullanıcının kendi ürettiği ses (klon/TTS) için: `ORK sec --alan ses --alt-alan analiz_kusur|analiz_ton|analiz_olay --veri genel` (çıktı sırayı verir). Üçünde de sıra aynıdır: **ön geçit → Neon (otomatik) → Astra (elle, ikinci görüş) → Hydrogen (yedek)**.

| Alt iş | 1. basamak (model yok) | 2. Neon@high (`agy -p`) | 3. Astra 6.3 (ChatGPT/Codex uygulaması, elle) | Kanıt |
|---|---|---|---|---|
| **Kusur:** telaffuz, yutulan hece/kelime, tekrar, vurgu | Whisper dökümü ↔ senaryo metni farkı | ilk model geçişi | karar kritikse ya da Neon ile Whisper çelişirse | düşük: yalnız Astra ölçülü (EARS-bench TTS hatası 0,902; İngilizce; ölçen PolyAI, kendi modelleri üstte) |
| **Ton:** duygu, düzlük | ffmpeg ön işleme; aynı cümleyi farklı tonlarda ayrı dosya yap | ilk geçiş; beklenen duyguyu söyleme | karar kritikse ya da Neon düz çıkardıysa | düşük: Astra ses duygusu 0,743, transkript kaskadı 0,417; Neon ölçümü yok |
| **Olay:** efekt, müzik, çevre sesi, sayma | ffmpeg; zaman damgası için sesi zamanlı videoya sar | ilk geçiş; kısa efektte güvenme | kısa efekt ya da sayma | düşük: Astra zamanlama 0,840, sayma 0,685, müzik 0,618; Neon: topluluk 15/16 ve 3/24 |

1. **Bulgu kesin değildir.** Model çıktısı "aday" sayılır; işaretlenen saniye dinlenerek ya da ikinci kaynakla (Whisper farkı, öbür model) doğrulanır. İki kaynak ±2 sn içinde aynı yeri işaretlerse güçlü, tek kaynak aday. Tek modelin "kusur yok" demesi temiz sayılmaz (kusur yakalama oranı düşük: GPT-4o ses modeli telaffuz hatasında kesinlik %52,7, duyarlılık %41,3).
2. **Üstünlük iddiası yok.** Astra ile Neon'u aynı ses testinde ölçen bağımsız çalışma bulunmadı (13.12.2026 taraması): EARS-bench yalnız Astra'yı, Scale AudioMultiChallenge ve MedTerm-90 yalnız Neon'u ölçer, Hearing Bench ses değil spektrogram görüntüsüdür (Neon 45, Astra 44). Sıra erişime, maliyete ve ölçümün varlığına dayanır; yeni ölçüm çıkarsa `ork guncelle` sırayı yeniden değerlendirir.
3. **Sınırlar.** Neon (`agy -p`): 100 MB üstü okunmaz, ~25 MB üstü ses hata verebilir (16 kHz mono 32-48 kbps yeniden kodla), 5 dk üstü sesin zaman damgası kayar (parçala), low efor uydurmayı artırır (medium/high). Astra: kayıt başı 20 dk, 64 MiB; `codex exec` ses bayrağı yok. Codex'te araç çıktısıyla ses verilebildiği topluluk issue'larında görülür (belgesiz, denenmedi, 64 MiB üstü istek şişer): kullanma.
4. **Türkçe ve karışık dil:** iki model için de ölçüm yok; çıktıda bunu söyle ve karar kritikse ikinci kaynağı al.
5. **Veri:** agy ve ChatGPT dış havuzdur, yalnız `genel` veri; sağlık/gizli ses yalnız yerel.
6. Sohbet medyası ve dökümlük iş bu tabloya girmez (yukarıdaki tablo: yerel Whisper).

**Güncelleme:** `orkestra güncelle` her çalıştığında yeni modellerin ses/video girdisini (`ozellik_matrisi`) ve bu tablodaki hatları yeniden değerlendirir; yeni model bu işi daha iyi/ucuz yapıyorsa SOR kuralıyla kullanıcıya önerilir.

Betikler kişisel katmandadır (kullanıcının kural dosyası ve proje kılavuzu); burada yol yazılmaz.
