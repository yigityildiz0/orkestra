# İş türleri (yolak kartları)

Hangi iş için hangi katman, model, brif düzeyi ve doğrulama. Lider dosyayı baştan sona okumaz: işe uyan kartı okur. Model adları bugünkü veriyle tipik sonuçtur; somut model ve eforu her seferinde seçici verir (`ORK sec`, `ORK rol`). Kullanıcının açık isteği her kartı geçer. Eski 54 senaryoluk kılavuz 2026-12-13'te bu kartlara indirildi (arşiv: `~/.orkestra/arsiv/`).

Katmanlar: **L** lider (bu oturum) · **İ** işçi · **T** toplayıcı (yalnız olgu ve birebir alıntı çıkarır, yorum yapmaz) · **S** sentezci · **D** doğrulayıcı · **Y** yerel/deterministik. Brif düzeyleri B1/B2/B3 ve iş türü modülleri: `brief-rehberi.md` §6. Kapı: `ORK kapi --tur arastirma|sayim|sema|kapsam` (üç değerli: doğrulandı / çürütüldü / doğrulanamadı).

## Ortak kurallar

- **Öncelik:** Q'yu geçenler arasında beklenen maliyeti (kota fiyatı + hata riski) en düşük olan; sırayı seçici verir (`algoritma.md` §3F). Kartlardaki model adı tipik sonuçtur, kural değil.
- **Ucuz işçi** (`siniflar.json` `ucuz_isci.hatlar`: Haiku, Luna, Terra, Helium ve açık ağırlıklı küçük modeller) yalnız dar, bağımsız parçada, `ORK brief`in verdiği düzeyde brif ve deterministik kapıyla çalışır. Kendi çıktısını onaylamaz; doğrulayıcı kapı ya da en az bir kademe üst modeldir. Asla: klinik/akademik yorum, sayısal sonucun yorumu, esaslı kod, mimari, ana plan, sentez, doğrulayıcı rolü, Türkçe son metin, geri alınamaz eylem.
- **Doğrulama sırası:** dış kanıt (test, şema, kapı, DOI sorgusu) > farklı aile + farklı kanıt > farklı aile LLM > aynı aile farklı model (zayıf, işaretli). Öz denetim sayılmaz.
- **Devir ve bölme:** iş varsayılan olarak işçiye gider, ama yalnız bağımsız parça bölünür; bağımlı karar tek ajanda kalır. Her işçi brif + bağlam + kontrol maliyeti getirir: aynı konuya birden çok işçi, jüri ya da tekrar turu açma. Aynı dosyaya, depoya ya da hizmete dokunan parçalar sırayla yürür.
- **Kapıdan kalınca** (merdiven, `algoritma.md` §7): deterministik hatada aynı model bir kez daha ("denendi" notuyla), sonra bir basamak üst; en çok 2 basamak, sonra lider. Her adım olc'ye (`deneme`, `kapi`, `yukseltme_nedeni`).
- **Havuz dolu:** kısa dolu → üstel bekleme; model dolu → aynı Z bandında kardeş; havuz dolu → soğuma, sıradaki havuz (eşik aynı). Kısa pencere ≤ `bekle_esik_dk` BEKLE, daha uzunsa SOR T5. Taban ve Q düşürülmez.

| Kalıp | Ne zaman | Değil |
|---|---|---|
| Kanıtlı kaskad (ucuz ilk deneme + kapı) | çok sayıda benzer dar parça, net kapı | tek büyük bölünmez iş, baştan zor iş |
| Harita-indirgeme (N × T + S) | envanter, özet, etiketleme | parçalar arası bağımlılık yüksek |
| İnşa eden ≠ hata bulan | esaslı kod, altyapı, kritik çıktı | basit iş, tasarım/arayüz (kullanıcı test eder) |
| Çapraz aile doğrulama | her esaslı çıktı | betik kesin doğruluyorsa |
| Muhalif / keşif turu | mimari, geri alınamaz karar, fikir uzayı | rutin, tek doğru cevaplı iş |
| Bilgi ajanı önce (salt okuma) | bilinmeyen kod tabanı/klasör | lider zaten biliyorsa |

## 1. Basit araştırma (tek olgu, ≤ 10 araç çağrısı)

- **İ:** seçicinin verdiği işçi (`arastirma` sınıfında tipik Helium medium, Sonnet medium, Terra high; Haiku ve Luna bu sınıfın tabanını karşılamaz) ya da günlük kotalı dış havuz. Yalnız verilen sayfadan alan toplama `--sinif basit`tir, orada ucuz kademe açılır. Brif B3 + `arastirma_toplama` modülü.
- **Doğrulama:** `ORK kapi --tur arastirma` (URL açıldı mı, birebir alıntı, sayı alıntıda mı, erişim tarihi, "bulunamadı"da iki arama yolu). Kalibrasyonda %10-20 örneklem Sonnet medium.
- **Değil:** URL'siz iddia; açılmayan sayfaya URL yazmak.

## 2. Orta araştırma

- **≥ 3 bağımsız parça:** T kart 1'deki işçi B3 → kapı → S Sonnet medium B2 (çelişki tablosu zorunlu); kritikse D Sol medium.
- **Bağımlı:** tek İ Sonnet medium (çelişki yoğunsa high) B2 + kapı + çelişki satırı.
- Paralel parçaların birbiriyle çelişme riski var: bağımsızlık gerçek değilse bölme.

## 3. Karmaşık araştırma

- **L** plan (Opus) → **T** kart 1'deki işçi B3 (parça başına kapı) → **S** Sonnet medium B2 (çelişki yoğunsa high) → son yargı Opus medium yalnız geri dönüşü pahalıysa.
- Birleşimden sonra **D** Sol medium (farklı aile, salt okunur): önemli iddiaların kaynağını açar.

## 4. Klinik, sağlık, akademik, tez araştırması

- `--sinif` verme: alan sinyali zorluğu yükseltir ve Opus kapısını açar. **T:** Sonnet medium + PubMed/PEDro/Cochrane araçları · **S:** Opus medium (kritikte bir üst efor). Brif B2/B1 + "uydurma DOI yok, p ile MCID ayrı".
- **Doğrulama:** PMID/DOI sorgusu; veri genelse Sol high; sağlık verisinde aynı aile farklı model (zayıf doğrulama işaretli). Sağlık verisi Claude dışına çıkmaz.
- **Asla:** ucuz işçi, kamu havuz, kanıtsız öneri; yayımlanmamış akademik metni dış havuza vermek.

## 5. Sayım ve envanter

- **Y önce:** betik (rg, jq, AST). Model yalnız sınıflama için (Haiku medium, B3 + `sayim_envanter` modülü).
- **Doğrulama:** `ORK kapi --tur sayim`: her sayı aritmetik ifadeyle ya da kabuksuz komutla yeniden üretilir.

## 6. Çıkarma, tablo doldurma, sınıflama, etiketleme

- **İ:** Haiku medium / Luna medium (sınıflamada tek tur, araçsız işte Haiku low). Parti ≤ 20; brif B3 + JSON şema + 1-3 tam örnek + etiket sözlüğü ve sınır örnekleri.
- **Doğrulama:** `ORK kapi --tur sema`; ilk 5 öğe lider onayıyla; %10 örneklem bir kademe üst modelde; sınıflamada 20-30 öğelik altın set.
- Karşılaştırma tablosunda hücre doldurucu kaynaklı yazar, hakem tutarlılığı denetler.

## 7. Özet (iç kullanım) ve uzun belge

- **İ:** kısa ve basit özette Haiku medium; uzun belgede seçicinin verdiği (tipik Sonnet medium). Bölüm özetleri → birleştirici (`arastirma/uzun_belge`). Uzun PDF'de efor orta.
- **Doğrulama:** başlık kapsamı, sayı-alıntı tutarlılığı (kapı). Gizli belge yalnız host/yerel.

## 8. Esaslı kod (çok dosya, altyapı, refaktör, yeni özellik)

- **İ:** günlük işte Sonnet medium, zor işte (`--sinif zor --ciddi`) Opus medium, kritikte bir üst efor; kod bir aileye bağlanabilir (kişisel `alan_aile.kod`). Brif B1 + test komutu + "testi gevşetme".
- **Doğrulama:** test/derleme kapısı; altyapı ve algoritmada D Sol medium + ayrı düzeltme turu. Test yoksa önce test yaz.
- Refaktörde plan + dosya listesi + sahiplik; her grupta test; hakem diff okur.

## 9. Mekanik kod (testli, tek dosya), göç, docstring

- **İ:** Sonnet medium. Brif B2/B3: tam yol, kabul komutu, kapsam dışı.
- **Doğrulama:** kabul komutu + `ORK kapi --tur kapsam` (`git diff --name-only`). Büyük mekanik değişiklikte önce codemod betiği küçük örneklemde.

## 10. Kod inceleme, hata bulucu, güvenlik triyajı

- **D:** Sol (kritikte + Sonnet high, taze bağlam), `codex exec -s read-only`. Brif B2 + `hata_bulucu` modülü (≤ 10 madde, "bulgu yok" meşru).
- Her bulgu dosya:satır + tetikleyen girdi; lider teyit eder. Hata avında önce minimal yeniden üretim betiği; ara sıra kırılan testte N tekrar + hipotez başına ayırt edici deney.
- **Değil:** kaynak kodu kamu havuza gönderip "sır var mı" sormak (önce `ORK gizlilik tara`).

## 11. Ana plan, mimari karar

- **L:** Opus high; geri dönüşü pahalıysa ikinci plan Sol high + hakem Opus (kısıt ve kod karşısında karar). Muhalif: en güçlü 5 itiraz + başarısızlık senaryosu.

## 12. Türkçe son metin, belge ve sunum

- Kısa metinde lider; uzun metinde Sonnet high taslak (yerel kör ölçümde 12'de 9 birinci) + lider son geçiş (varsa Türkçe yazım becerisi). Olgu varsa kapı; ayrı üslup turu yok.
- Belge/sunumda iskelet → bölüm yazımı → görseller (sabit görsel kuralı, metinsiz) → taşma/yazım/kaynak denetimi.

## 13. Medya

- **Ses analizi:** Astra, olmazsa Neon; **ses efekti üretimi** kitaplık → Codex Sound ya da kod: `medya.md`.
- **Video analizi:** Neon (agy); kısa pencere dolu → BEKLE, 1-5 sa → SOR T5 (bekle / Whisper + ffmpeg kare + metin modeli, duygu kaybolur / elle yükleme), haftalık dolu → ELLE. Sessiz başka modele düşüş yok. Hat seçimi `medya.md`.
- **Sohbet medyası, sesli not:** yerel faster-whisper (Y), model yok.
- **Görsel analiz:** Haiku high (okuma) / Sonnet medium (yorum); Codex ÖNDE ise Terra medium; kritikte lider görüntüyü kendisi açar.
- **Görsel üretim:** sabit kural (Codex image_gen, Sol high); metinsiz üret, yazıyı lider ekler, her görseli aç. Havuz doluysa elle yol, daha zayıf modele düşüş yok.
- **Video üretimi:** kodla (HyperFrames, Remotion) ya da uygulama/elle; yapılamıyorsa "yapılamaz".

## 14. Çok ajanlı iş (ince lider, uçtan uca)

- **Örnek istek:** "6 modülün birim testlerini yaz, README'yi güncelle, 4 makaleyi özetle."
- **Böl ve sınıfla:** 6 × `kod` (`dis_kanit: test_tam`), 1 × `normal/yazim`, 4 × `arastirma/uzun_belge`; `parcalar.json` = `{is_id, parcalar: [...]}`.
- **Seç (tek çağrı):** `ORK sec --plan parcalar.json --suru-plani suru.json --claude hafta=<kalan>`; `SOR` satırı varsa önce tek soru.
- **Yürüt:** tek Bash `ORK suru calistir --plan suru.json`; `CLAUDE` satırı varsa kendi dalgasında Agent ("çıktıyı <dosya>'ya yaz, ≤ 10 satır özet dön"). Kapı ve olc kaydı sürüde otomatik (`suru.md` §3).
- **Doğrula ve bildir:** lider yalnız özet JSON'u ve başarısız öğeleri okur; makale özetinde DOI/künye denetimi liderde; sonda işçi dökümü + "Claude tasarrufu".
- **Karışık duyarlılık:** parçaları veri sınıfına böl; kamu parçası `--veri genel` (önce `ORK gizlilik tara --dosya`), gizli çekirdek host/yerel; birleştirme gizli koldaki modelde.
- **Uzun iş (> 30 dk):** CHECKPOINT + `devir.json`, kesintide `ORK suru calistir --devam <is_id>`; nöbetçi deterministik (`ORK devam`, `ORK kota`), model çağırmaz.

## 15. Kaynaklı soru-cevap ve çalışma materyali: NotebookLM (`nlm`)

- **Ne zaman:** büyük kaynaktan (≥ 30 sayfa PDF, uzun döküm, çok makale/slayt) olgu çıkarma, "bu kaynakta nerede, ne diyor" sorusu, ders çalışma materyali (quiz, kart, zihin haritası, ses özeti). Lider/işçi modelleri kaynağı baştan okumaz; token ve Claude/Codex kotası korunur.
- **Katman:** işçi bir model değil `nlm` çağrısıdır (platform kaydı `notebooklm`: `isci_yolu: arac`, model havuzu değil). Rol = **T** (yalnız olgu ve birebir alıntı, yorum yok): `nlm notebook query <defter> "<soru>" -s <2-5 kaynak-id> --new-conversation --json`; büyük döngü skill'in `nlm_tara.py --cikti <klasör>` betiği; lider yalnız gereken çıktı dosyalarını okur. Sayım, kök/şık eşlemesi ve sayfa bulma **Y** önce (grafın `ders_ara.py`'si); NotebookLM anlam ve ayrıntı içindir.
- **Kapı:** `references[].cited_text` boş olmasın; sayı, eşik, hoca sözü ve sınav sorusu yerel kaynakla (PDF sayfası, döküm satırı) sınanır; kritik çıktıda **D** farklı aileden (Codex, salt okunur) özgün dosyayla. Çelişkide hakem yerel kaynak, NotebookLM yanıtı taslaktır.
- **Yerleşim:** aynı anda en çok 3-4 sorgu; her büyük işten önce `nlm usage --json` (kayan `rolling` pencere, Google'a göre yaklaşık 5 saat + haftalık; Google AI Pro havuzu, Claude kotasından ayrı ama sınırsız değil). Quiz, flashcard, audio, mind map, rapor üretimi (Studio) kota yer: yalnız kullanıcı isteyince, `--language tr` ve Türkçe `--focus` ile.
- **Birleştirilmiş hazır sunum PDF'i:** tablet düzeni, sayfada 4 slayt (2x2; slayt no = 4×(sayfa−1)+sıra). Yüklemeden önce sor/öğren; 4'lüyse slayt envanteri sorusuyla ayrıştırmayı sına, atıf sayfasını slayta çevir. Bu düzen yalnız hazır sunumlarda geçerli, üretilen çalışma PDF'lerinde değil.
- **Gizlilik ve onay:** hasta/öğrenci verisi, kimlik, parola/anahtar içeren dosya yüklenmez. Yeni defter, kaynak yükleme, silme, paylaşım kullanıcı onayı ister. Literatür için `nlm research start --mode deep` yalnız aday toplar; kanıt PubMed/PEDro/Cochrane ile ayrıca sınanır (kart 4).
- **Değil:** kesin sayım/dağılım (çıkmış soru adedi gibi), OCR'ı bozuk kaynak, klinik yorum, son Türkçe metin, doğrulayıcı rolü. Ayrıntı: skill `notebooklm`.

## Yaratıcı mod

Uyan kart yoksa lider kendi yolağını tasarlar: (1) "bitti" neyle kanıtlanacak, önce yaz; (2) her parçaya dış ya da farklı aileden doğrulayıcı, yoksa güçlü modele; (3) üreten ve denetleyen farklı bağlam; (4) Q delinmez, maliyet seçiciyle ölçülür; (5) her adımın geri dönüşü (kardeş model, sıradaki havuz, bekle, sor) baştan yazılı. İşe yarayan yeni yolak kullanıcı onayıyla bu dosyaya kart olarak eklenir.
