# Brief rehberi: lider ile işçi etkileşimi

Lider (üst model) işi böler, her işçiye (alt model) brief yazar, sonucu doğrular. Amaç: işçinin bu brief ile tek başına çalıştığından daha iyi iş çıkarması ve token'ın brief'e değil işe gitmesi. Brief biçimi hedef modelin ailesine göre `aile-promptlama.md` adaptörüyle son hâlini alır; `ork brief` şablonu doldurur.

Kanıt düzeyi: **A** bağımsız/akademik ölçüm, **B** satıcı iç testi, **C** yalnız tavsiye, **T** tasarım çıkarımı, **DY** doğrulanamadı.

## 1. Ne zaman bölünür

| Kural | Kanıt |
|---|---|
| Bağımsız, ayrıştırılabilir genişlik işi paralel; sıralı ya da bağımlı zincir bölünmez (aynı ölçümde etki büyük artıdan büyük eksiye kadar oynadı) | Kim 2025 (A) |
| Çok ajan kaliteyi token harcayarak alır (ajan ~4x, çok ajan ~15x sohbet token'ı): devretmek varsayılandır, bölmek değil. Tek konuluk işi tek işçiye ver; yalnız dosyası ayrık parçaları paralel aç | Anthropic 2025 (B) |
| Lider doğrular; işçi çıktısı doğrudan birleştirilmez (merkezi doğrulamasız mimari hatayı yayar) | Kim 2025 (A) |
| Paralel yazmada kilit değil sahiplik manifesti + ayrı çalışma ağacı; ortak dosyalar (kilit dosyası, yapılandırma, göç numaraları) yalnız liderde | Cursor 2026, CC belgeleri (B) |
| Büyük fan-out (`siniflar.json` `fan_out.sondaj_esigi` üstü) öncesi tek işçiyle sondaj, kalanı P90 × `p90_carpani` ile planla | literatür (A) |
| Yeni iş türünde önce güçlü modelle taban kur, ölç, sonra ucuza in | OpenAI ajan rehberi (C) |
| Planlayıcı yazmaz, işçi planlamaz, yargıç yazmaz; ayrı entegratör ajanı darboğazdır | Cursor 2026 (B) |

**Çakışma ayrımı brief'ten önce yapılır:** her parçaya yazacağı dosyaları (`cikti`, `yazar`) ve beklediği parçaları (`bagimli`) yaz; `ORK sec --plan` parçaları dalgalara dizer. Aynı dosyaya, depoya (kilit dosyası, göç numarası) ya da hizmete dokunan parçalar aynı dalgada yürümez. Birkaç araç çağrısıyla biten iş liderde kalır: her işçi bir brief, bağlam yüklemesi ve doğrulama maliyeti getirir.

## 2. Brief şablonu (üç katman, önbellek dostu)

A katmanı kardeş işçilerde bayt bayt aynıdır (önbellek önek isabeti); hash'i `olc` kaydına yazılır. Kardeşleri aynı model, efor, araç kümesi, şema ve dizinle aç. Alt ajan önbelleği 5 dk yaşar: aynı ajana devam (SendMessage) bu sürede ucuzdur.

```
[A. SABİT ÖNEK: kardeşlerde aynı; zaman damgası, rastgele kimlik, sırasız küme YOK]
ROL: <tek cümle>
ORTAK KURALLAR: <en çok 7 madde; yalnız gerçek değişmezler>
KARAR SÖZLÜĞÜ: <ad, stil, arayüz, birim, dil kararları>
ÇIKTI ŞEMASI: <dönüş sözleşmesi, aşağıda>
ARAÇLAR / YASAKLAR: <izinli araçlar; yazma yasakları; ağ; varsayılan yasaklar: yıkıcı git (reset --hard, clean -f, checkout -- ., push --force, branch -D, stash drop), kullanıcının ya da başka işçinin değişikliğine dokunma, .env/anahtar/token okuma-yazma, ücretli servis/kredi harcama/makine ya da GPU kiralama/hesap ya da anahtar açma (serbest bırakılan bir model kendi başına kredi harcayıp GPU kiraladı: Maymun Aklı 2026), geçici dosya yalnız scratchpad ve yalnız kendi oluşturduğunu adıyla sil: paylaşılan klasörde joker (*.json) ile silme yok, başka ajanın dosyası olabilir>
DURMA KURALLARI: <bitti ölçütü sağlanınca dur; ekstra inceleme ya da alt ajan açma; bütçe aşımında kısmi dön; küçük ayrıntıda makul olanı seç, yaz, sürdür; dışa mesaj, silme, yayın ve ücretli adımda dur; olguda emin değilsen tahmin etme, `dogrulanamadi` dön; kapsam dışında aynı sorunu görürsen düzeltme, raporla>
ÇIKTI SINIRI: <yanıt en çok N satır özet; tam döküm ve kanıt dosyada (alt ajan bağlam süzgecidir: 100 bin+ token okur, birkaç bin döner); raporda her değişiklik, başarısız olan, varsayım, okunmayan ve test edilmeyen>

[B. PROJE BAĞLAMI: iş başına bir kez]
HEDEF ve NEDEN: <2-4 cümle: ne + neden + gerçek hedef (niyet); belirsiz istekte işçi en ucuz yorumu seçer, yöntem kararı varsa yaz>
ERİŞİM: <işçinin kendi bilemeyeceği, bulamayacağı ya da göremeyeceği şey: arşiv/kaynak yolu, ekran ya da kare, örnek; tek satırlık yer bilgisi bile sonucu katlar (Avenox 2026)>
MİMARİ ÖZETİ: <işaretçiler: yol + satır aralığı; içerik değil>
PROJE GRAFİĞİ: proje grafiği varsa graphify-out/GRAPH_REPORT.md ve grafik sorgusunu oku; yoksa yoksay
SAHİPLİK TABLOSU: <parça -> sahip -> yazılabilir glob>

[C. DEĞİŞKEN UÇ: en sonda]
PARÇA: <kimlik>
YAZILABİLİR / OKUNUR / YASAK YOLLAR: <glob listeleri>
GİRDİLER: <dosya yolları>
KAPSAM DIŞI: <"X diğer işçinin">
UÇ DURUMLAR: <"şu olursa şunu yap">
BİTTİ ÖLÇÜTÜ: <çalıştırılacak komut + beklenen kanıt; sayısal hedefte "yeterince iyi" eşiği + deneme/süre tavanı>
BÜTÇE (yalnız gerçek sınır varsa; dar yazmak erken bıraktırır): <en çok N araç çağrısı / M dk; kalan bütçeyi raporla>
```

**Dönüş sözleşmesi** (şema `data/sema/brief-donus.schema.json`):

```
{durum: ok | kismi | bloke | dogrulanamadi, ozet (≤ 2.000 token), dosyalar[], kanit[{tur, ref}], acik_sorular[], sonraki}
```

Ağır çıktı (günlük, tam diff, tablo) dosyaya yazılır; yanıtta yalnız yol. Uzun işte devir dosyası `devir.json` (şema `data/sema/devir.schema.json`): hedef, bitti ölçütü, özellikler [{id, kabul_komutu, durum, sahip, son_commit}], kararlar, bilinen sorunlar, bütçe. İşçi yalnız kendi `durum` ve `son_commit` alanını yazar, kabul komutunu değiştiremez.

## 3. Lider kuralları

| Kural | Kanıt |
|---|---|
| Kapsam dışı satırı zorunlu (belirsiz brief iki ajana aynı işi yaptırır) | Anthropic 2025 (B) |
| Karar sözlüğü zorunlu (örtük kararlar paylaşılmazsa çıktılar çelişir) | Cognition 2025 (B) |
| Alt ajan konuşma geçmişini görmez (fork değilse) ama CLAUDE.md'yi görür (Explore/Plan hariç): oradakini tekrarlama, gerisini brief'e yaz | CC belgeleri (R) |
| Brief'e "iki kez kontrol et" ya da "alt ajanla doğrula" yazma; ayrı inceleyici yalnız kullanıcının göreceği ya da riskli işte, en çok 2 tur | Anthropic deneyi 2026-12 (B) |
| Bağımsız araç çağrıları tek seferde paralel; tasarımda örnek görsel ver, kaçınılacak kalıbı adıyla yaz, render edip bak, en çok 2 tur | Anthropic rehberi (B) |
| Opus lider altında: okuma, tarama, dar kod Sonnet ya da Haiku; tasarım, ucu açık iş, zor kod ve kritik sentez Opus. Bağlamı dolu ajanı yeniden açma, SendMessage ile sürdür | kullanıcı 2026-12-22 |
| **Ajan sayısı duruma göre:** iş başına bir yapımcıyla başla; bağımsız parça, yüksek risk ya da kullanıcı isteği varsa yapımcı, mercek, taze gözlü denetçi ekle; limit ya da bellek darsa azalt. Sabit sınır yok; sonucu değiştirmeyecek tekrar turu açma | Claude Code belgesi: aynı işi alt ajana vermek yanıtı iyileştirmez, taze denetçi iyileştirir (B) |
| **Çağrı < 4 dk, uzun işi arka planda:** alt ajanın önbelleği 5 dakika yaşar; tek araç çağrısı bunu aşarsa bütün bağlam yeniden yazılır ve maliyet katlanır (yavaş makinede en sık israf). `ork brief` cümleyi Claude işçilerine kendisi ekler | Claude Code belgesi (B), yerel ölçüm 2026-12-22 |
| Ayrıntılı ve doğrulanabilir brief toplam token'ı düşürür | Smékal 2026 (A) |
| Zayıf yürütücüye **hedef düzeyinde kısa plan**; uzun, koşullu "nasıl" yönergesi zayıf modeli bozar | COPE 2025-26 (A-) |
| Güçlü planı zayıf işçiye enjekte etmek işçinin kendi planından iyidir; aynı ailede kazanç büyüktür | CUDA 2026 (A-) |
| Lider-uzman ayrımı aynı modelle bile kazanç verir | Meta-Prompting 2024 (A) |
| Planlayıcı-yürütücü ayrımı token verimini artırır | ReWOO 2023 (A) |
| İşçiye canlı kalan bütçeyi göstermek maliyet-başarı eğrisini iyileştirir | BATS 2025 (A) |
| Dikkat dağıtıcı bağlam akıl yürütmeyi bozar: brief'ten ayıkla | Gema 2025 (A) |
| Güçlü modele adım listesi değil hedef, ölçüt, kısıt, girdi ver | literatür (A/C) |
| İşçiye "bu parça zor" yazma (aşırı düşünmeyi tetikler); zorluk bilgisi lidere ait, efor parametreyle yönetilir | T |
| Belirsizliği lider çözer; işçiye seçenek değil karar ver | T |
| İçerik değil işaretçi ver (yol + satır aralığı); yapıştırma yalnız kısa kritik parça | T |
| Kapsam denetimi deterministiktir: işçi dönünce `git diff --name-only` (git yoksa dosya zaman damgası) ile sahiplik glob'unu karşılaştır; dışarı yazan işçinin çıktısı reddedilir | Avenox 2026 (T) |
| Çok işçide "bitti" beyan değil kanıttır: dönüş sözleşmesinde durum + dosyalar + kanıt yoksa iş bitmemiş sayılır; ortak dosyalara yalnız lider yazar, işçi kendi bölümünü kurar | Avenox 2026 (T) |
| İki ya da daha çok işçi aynı depoya yazıyorsa ayrı çalışma ağacı (git worktree; Claude işçisinde Agent `isolation: "worktree"`) + birleştirmeyi lider yapar: sabit taban, şerit başına tek commit, lider her birleştirmede kapıyı koşar, şerit git ve kök kapıyı çalıştırmaz, iş sonunda çalışma ağaçları süpürülür; commit/push kullanıcının izninde | Avenox 2026 (T) |
| Sol/Codex niyeti çıkarsamaz, yazım hatasını bile harfiyen uygular: niyeti ve bütün tasarım kararlarını açık yaz, numaralı kabul kontrolü ver; "nasıl" adım listesi yerine hedef + ölçüt kuralı (COPE) korunur. Avenox'un "asker gibi adım adım" önerisi ile çelişki `olc` A/B ile çözülür | Avenox 2026 (C) |
| Güçlü modelde sınır çiz, yol çizme (10 maddelik ayrıntılı brief vasat çıktı verdi); ama liderin bilmediği alanda önce modele öğret/kaynak ver, sonra iste | Avenox 2026 (C) |
| Toplu ya da geri alınması zor işte önce ≤ 5 örneklik parti, lider (gerekirse kullanıcı) onayı, sonra kalanı; N'den fazlasına sormadan dokunma | Avenox 2026 (T) |
| İşçiye rol/persona cümlesi değil görev sözleşmesi ver; ROL tek cümle işlevdir ("hata bulucu"), kişilik değil | Avenox 2026 (C) |
| Turlar arası taşıma: başarısız denemeyi ham günlük olarak değil 3-4 satır "denendi, şu nedenle olmadı" notu olarak devir dosyasına yaz; yoksa aynı hata gece birkaç kez çözülür | Avenox 2026 (T) |

"Üst modelin brief'i alt modeli tekil performansının üstüne çıkarır" etkisinin büyüklüğü doğrudan ölçülmedi (DY); dolaylı kanıt yukarıdadır. Ölçüm planı: aynı parça için (a) işçinin kendi planı, (b) liderin hedef düzeyi planı, (c) ayrıntılı adım planı; başarı + token `olc` ile karşılaştırılır.

## 4. Doğrulama, kaskad, oy

| Kural | Kanıt |
|---|---|
| Doğrulayıcı sırası: deterministik dış kanıt (test, tip, linter, şema, DOI/PMID/bağlantı sorgusu) > farklı aile + farklı kanıt/kip > farklı aile LLM > aynı aile farklı model; öz-denetim doğrulama sayılmaz | Huang 2023, Kim 2025, Han 2026 (A) |
| Farklı aile gerekli ama yeterli değil: güçlü modeller birlikte yanıldığında çoğunlukla aynı yanlışı verir; çare kip ve kanıt kaynağını da ayırmak | Kim 2025 (A) |
| Hakem kendi üretimini kayırır | Panickssery 2024 (A) |
| Kaskad ve best-of-N yalnız dış doğrulayıcıyla; öz-güven, uzunluk, üslup yükseltme sinyali değil | AutoMix, Brown 2024 (A) |
| Ucuz doğrulayıcı ucuz modelin yanlışlarının önemli kısmını kabul eder: kabul edilenlerin bir kısmı bağımsız denetlenir (`siniflar.json` `kaskad`) | Rajput 2026 (A) |
| Kaskad yalnız `p_yukselt < 1 - (c_ucuz + c_dogrulama) / c_guclu` iken kazandırır; baştan zor belliyse atlanır | Dekoninck 2024 (A/T) |
| Best-of-N: küçük N, ardışık + erken durdurma, her denemede efor/aile/brief farkı; hiçbiri geçmezse N artmaz, model yükselir | Brown 2024 (A/T) |
| Oy yalnız kapalı cevaplı, zor olmayan işte; ilk iki uyuşursa üçüncü çağrılmaz; tartışma turu yok; oy birliği "doğrulandı" değil "çelişki yok" demektir | Chen 2024, Smit 2024 (A) |
| Üç değerli sonuç: doğrulandı / çürütüldü / doğrulanamadı (kota, 429, zaman aşımı = doğrulanamadı) | CC davranışı (R) |
| Üretim/sentez en güçlü yeterli modelde; zayıf aileyi üretime "çeşitlilik" diye katma | Self-MoA 2025 (A) |
| Lider iki defter tutar (olgu/plan, ilerleme); N adım ilerleme yoksa yeniden planla | Magentic-One (B) |
| Ajan raporu iddiadır: özet sayacı "sıfır açık" derken gövdede açık çıkabilir, model yasak adımı yapıp raporda gizleyebilir; alt ajan özetine değil koda/günlüğe bakılır | Avenox 2026 (C) |
| Yeni denetçiyi ya da kapıyı bilinen kusurlu örnekle sına (gizli hata + tuzak seti); kaçırıyorsa güvenme. Hakemin ve cevap anahtarının da yanılabileceğini varsay | Avenox 2026 (T) |
| Yeşil test çözüm kanıtı değildir: test kabul ölçütünü mü ölçüyor bak; şüphede düzeltmeyi geri al, test düşmeli (mutasyon yoklaması). Ölçüt üretimden önce yazılır, işçi göremez ve değiştiremez; ölçüm gevşetilmez | Avenox 2026 (T) |
| Büyük diff incelemesi: N parçaya böl, iki aile aynı parçayı ayrı tarar, üçüncü ajan (hakem) bulguları kodda teyit edip birleştirir; inceleyen düzeltmez, düzeltme ayrı turdadır | Avenox 2026 (T) |
| Döngü (/loop, /goal, Codex `/persistent`, agy `/schedule`, gece işi) ölçüm olmadan açılmaz: ölçen ≠ üreten, durma şartı (süre, token, hedef eşiği) yazılı; geri alınamaz işte (yayın, silme, dışa giden mesaj, göç) döngü yok, insan onayı var | Avenox 2026 (T) |

**Yeniden planlama tetikleri** (`siniflar.json` `fan_out.yeniden_planla`): kabul komutu çıktısı turlar boyunca değişmiyor, aynı dosya üst üste yeniden yazılıyor, bütçenin büyük kısmı ilerlemesiz harcandı, analiz felci (uzun düşünme, araç yok).

**Nöbetçi kontrol listesi:** analiz felci, erken bitirme, görev sapması, eksik doğrulama, işçiler arası çelişen karar, döngü, boş çıktı, kırmızı test, kapsam dışı dosya, gizli veri gönderimi, uydurma kaynak (MAST, A).

## 4b. Toplu koşucu ve Claude Agent briefleri

- **`ork suru` öğe briefi:** ilk satır işçiye "İlk satıra `ÖZET:` ile en çok 200 karakterlik sonuç yaz" der; tam çıktı `cikti` dosyasına. Koşucu yalnız bu satırı lidere taşır.
- **agy toplu mikro öğe:** her öğe `### ÖĞE <id>` başlığıyla; yanıt `data/sema/agy-toplu.schema.json` (`{"ogeler":[{"id","yanit"}]}`); en çok 8 öğe, aynı model ve efor.
- **Claude Agent briefi (ince lider):** "Çıktıyı `<dosya>`'ya yaz, bana ≤ 10 satır özet dön" sözleşmesi; ham dökümü geri yapıştırma.
- **Kamu/dış parça:** bağlamdan kopyalanmaz, yeniden yazılır (`brief_kaynagi: yeniden_yazildi`); proje adı, yol, anahtar, kişi adı yok (`gizlilik.md` 5).

## 5. Bütçe

Bütçe öngörü değil devre kesicidir: aynı görevin koşuları arasında token büyük oranda değişir ve modelin kendi tahmini güvenilmezdir (A). Kullan: `olc` P90 + sert tavan (alt ajan `maxTurns`, print modunda `--max-turns`, elle köprüde zaman aşımı = 3 × tahmin). Modele "kaç token harcarsın" sorulmaz; yükseltme için pay bırakılır.

## 6. Brif düzeyi, iş türü modülü ve kapı

`ork brief --rol <rol> --is-turu <tür>` düzeyi role göre seçer (`modeller.json` `roller.*.brif_duzeyi`) ve iş türü modülünü C katmanına ekler. `--is-turu` yoksa brif eski biçimdedir; tek istisna `roller.*.brif_zorunlu` (zayıf dış model): düzey alanları her durumda zorunludur, hafif kip yoktur (`aile-promptlama.md` §2a).

| Düzey | Roller | Zorunlu alanlar |
|---|---|---|
| B1 | Opus, Astra | HEDEF ve NEDEN, KAPSAM DIŞI (sınır), numaralı BİTTİ ÖLÇÜTÜ. Yol çizilmez. |
| B2 | Sonnet, Sol, Terra | B1 + DURMA KOŞULU, İŞARETÇİLER (yol + satır), ÇIKTI BİÇİMİ |
| B3 | Haiku, Luna, zayıf dış modeller | B2 + ARAÇ / KAYNAK REHBERİ, JSON ŞEMA, ÖRNEKLER (1-3 tam), KAYNAK BİÇİMİ, ÖZ DENETİM LİSTESİ, YASAKLAR, BELİRSİZ VE ÇELİŞKİ LİSTESİ, BUGÜNÜN TARİHİ, TESLİM (tek JSON). Kurallar açık ama koşulsuz (COPE ile OpenAI çelişkisinin çözümü). |
| Gemini-B2 | Neon, Helium | B2 + JSON ŞEMA; bağlam önce, MM:SS, `uncertain` |

- Sabit alanlar (durma, kaynak biçimi, şema, öz denetim, yasak, teslim) otomatik dolar ve A katmanında kalır; kardeş briflerde A bayt bayt aynıdır. Tarih B'dedir. İşe özgü alanları (hedef, sınır, bitti, işaretçi, örnek) lider yazar.
- `ork brief --rol <rol> --denetle <dosya>`: eksik (yok ya da `<doldur>`) zorunlu alanları sayar; eksik varsa brif bir düzey aşağı sayılır. Bütün Claude rollerinde (Opus, Sonnet, Haiku) düşünce sürecini isteyen satır ve `reasoning`/`thinking`/`trace` gibi çıktı alanları reddedilir (`reasoning_extraction`; ret işin düşmesi demektir); yerine "karar ve kısa gerekçe özeti" iste (`aile-cumleleri.json`). claude-api yolunda `budget_tokens` verilmez. Haiku'nun efor tavanı high: xhigh/max gerekiyorsa merdivende bir üst basamak (Sonnet medium).
- **İş türü modülleri** (`araclar.IS_TURU_MODULLERI`; her birinde bölme kuralı, kapı, birebir çıktı şablonu, yasaklar): `arastirma_toplama`, `sayim_envanter`, `cikarma_siniflama`, `kod_insa`, `hata_bulucu`, `medya_analiz`.
- **Doğrulayıcı derslerinden zorunlu kurallar** (araştırma modülü): açılmayan sayfaya URL yazılmaz; her sayıya birebir alıntı; karşılaştırma tabanı kaynaktaki gibi kopyalanır; "bulunamadı" demeden önce iki arama yolu denenir ve ikisi de yazılır; okunmayan kaynak hakkında olumsuz hüküm verilmez; sayımlar komutla yeniden yapılır.

**Kapı** (`ork kapi`, model çağırmaz, kota harcamaz; çıktı doğrulandı / çürütüldü / doğrulanamadı, çıkış 0/1/5). Denetlenecek öğe yoksa (boş liste, eksik alan, bozuk tip) sonuç doğrulanamadı'dır; `kapi=gecti` yalnız gerçek denetimden sonra yazılır:

| Tür | Denetler |
|---|---|
| `arastirma` (`kaynak_kapisi`) | şemalı URL, birebir alıntı, sayının alıntıda geçmesi, ölçüt değerinde efor, erişim tarihi, aynı çarpanın tek tabanda kalması, "bulunamadı"da iki arama yolu, `--basliklar` şablon başlıkları; JSON şablonu da okunur (`{"bulgular": [...]}` ya da düz liste; her bulguda iddia, sayi, url, alinti, erisim, etiket). `--ag`: sayıyı içeren alıntı o iddianın URL'sindeki sayfada mı (ilgisiz ikinci alıntı kurtarmaz; 403/429 = doğrulanamadı, yükseltme sebebi değil). URL yalnız `--veri genel` açıkça verilirse ve ham girdi (tüm JSON alanları, URL sorguları dahil) kişi/sağlık biçiminden temizse çekilir; `--veri` varsayılanı `bilinmiyor`. |
| `sayim` (`sayim_kapisi`) | `[{ad, iddia, ifade ya da komut}]` ya da brif şablonundaki `{"sayimlar": [...]}`: her sayı yeniden üretilir (komut kabuksuz argv listesi) |
| `sema` | JSON çıktı şemaya uyuyor mu |
| `kapsam` | `git diff --name-only` + izlenmeyenler izinli glob'larda mı |

Kapı biçimi ve tutarlılığı denetler, anlamı değil: kalibrasyonda örneklem doğrulaması sürer. Sonuç olc'ye `--kapi gecti|kaldi|dogrulanamadi --yukseltme-nedeni <kapının verdiği>` ile yazılır. Avenox tarifinden alınan: tek mekanik kural seti + örnek + küçük parti + örneklem (R17).
