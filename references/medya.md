# Medya analizi yönlendirmesi (ses, video)

Hat, medyanın kaynağına göre seçilir: model çağrısı kota harcar ve gizliliği etkiler; her medyayı modele vermek yanlıştır. Belirsizse tek soru sor (❓❓❓), kullanıcı yokken ucuz hat.

| Medya | Hat | Soru |
|---|---|---|
| Sohbet medyası (WhatsApp/Telegram sesli mesaj, video; başkasının sesi) | Yerel döküm (faster-whisper large-v3; model çağrısı yok). Sohbette duygu ve ton çoğunlukla önemsizdir | Yok; kullanıcı duygu, ton ya da görüntü isterse model |
| Kullanıcının verdiği dış video/ses (YouTube, ders, podcast) | İçerik bilgiyse yerel döküm; görüntü, tarz, duygu ya da ilham ise model | Evet, tek soru: "döküm mü, model mi? duygu/görüntü önemli mi?" |
| Kullanıcının kendi ürettiği sesler (klon/TTS çıktısı) | Doğrudan model analizi: duygu, telaffuz, yutulan kelime, tek düzelik; sonuca göre yeniden üret. Döküm bunları yakalamaz | Hayır |
| Kullanıcının kendi sesli notu | Yerel döküm | Hayır |
| `saglik` / `gizli` veri | Yalnız yerel; dış model yok | Hayır |

**Model sırası (ses/video analizi):** ölçüme göre, karar abonelik tüketimiyle verilir. Şu an Neon (agy): Astra 6.3 sesi/videoyu Codex CLI'dan betikle alamıyor (yalnız görsel girdi `-i`), yedek Hydrogen. Astra için yol açılırsa A/B yapılır; fark küçükse iyi olanla başla, limit azalınca diğerine geç, fark büyükse bekle (yenilenmeye 1 saatten fazla varsa SOR). Neon havuzu doluyken seçici bunu uygular: ≤ 60 dk BEKLE, 1-5 sa SOR T5 (bekle / kişisel `yedek_yollar`: ön işleme hattı, Astra elle / elle), haftalık doluysa ELLE; Hydrogen aynı Gemini havuzunda olduğu için yedek sayılmaz (`algoritma.md` §8 yedek zincirleri). Argon ve Carbon kullanılmaz.

**Güncelleme:** `orkestra güncelle` her çalıştığında yeni modellerin ses/video girdisini (`ozellik_matrisi`) ve bu tablodaki hatları yeniden değerlendirir; yeni model bu işi daha iyi/ucuz yapıyorsa SOR kuralıyla kullanıcıya önerilir.

Betikler kişisel katmandadır (kullanıcının kural dosyası ve proje kılavuzu); burada yol yazılmaz.
