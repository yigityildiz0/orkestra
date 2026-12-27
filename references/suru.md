# Toplu koşucu (`ork suru`)

Dış işçileri (bedava API, otomatik agy, Codex) **tek Bash çağrısıyla** paralel yürütür. Lider yalnız ≤ 4 KB özet JSON'u ve gerekli çıktı dosyalarını okur. Dış işçi bir Claude alt ajanına sarılmaz: her sarmalayıcı kendi bağlamıyla (~15-25K sistem + araç + keşif) Claude 5s penceresini yakar. Platform ve model adı kodda yoktur; sınırlar, şablonlar ve kardeşler kişisel `platformlar.json` içindeki `suru` bloklarındadır.

## 0. İnce lider akışı (SKILL.md "Çok ajanlı iş")

Lider planlar ve doğrular; ağır okuma/yazma dış işçide. Uçtan uca örnek: `references/is-turleri.md` 14.

1. **Böl ve çakışmayı ayır:** her parçaya `cikti` (yazacağı dosya), düzenliyorsa `yazar` (dosya, klasör ya da `**` ile biten yol listesi; depo ya da hizmet adı da olur) ve beklediği parça varsa `bagimli` yaz. Yolları kesişen parçalar kendiliğinden sıraya girer.
2. **Sınıfla:** parça başına `sinif, alan, alt_alan, veri, boyut, duzenle, dis_kanit`; kişisel parçayı kamu parçadan ayır. Brief'in içeriği (hedef, sınır, bitti ölçütü) modelden bağımsız yazılır; biçimi seçimden sonra `ORK brief` verir.
   **Ajan sayısı:** sabit sınır yoktur; dalganın genişliğini lider o anki kotaya, işe ve boş belleğe göre seçer. Ağır dalgadan önce taahhüt edilen belleğe (RAM + sayfalama dosyası) ve diğer açık oturumların yüküne de bak; darsa önce kendi işini kıs, başka oturumun sürecini kapatma. Kullanıcı sabit sayı isterse kişisel `es_zamanli_ajan` yazılır; o varsa dalgalar buna göre bölünür; Claude parçaları ile dış işçiler aynı sınırı paylaşır, dış pay `suru.json` `es_zamanli` alanına yazılır. Lider bir dalga bitmeden sonrakini açmaz. Açık `--paralel N` koşucuda sınırı aşar (toplu, küçük API işi için).
3. **Seç (tek çağrı):** `ORK sec --plan parcalar.json --suru-plani suru.json --claude hafta=..[,5s=..] [--sef rol:efor]` → parça seçimleri (brief boyutundan token tahmini, kota rezervasyonu, şef tavanı açıksa), `CLAUDE` satırları, birleşik `SOR`, tasarruf, `DALGA` satırları (aynı dalgadakiler paralel, dalgalar sırayla) ve `ÖNCE` satırları (hangi parça neyi bekliyor). Plan düzeyi `sef` koşucu planına (`suru.json`) taşınır.
4. **Yürüt:** tek Bash `ORK suru calistir --plan suru.json`; aynı turda Claude seçilen ve öncülü bitmiş parçalar Agent ile paralel ("çıktıyı <dosya>'ya yaz, ≤ 10 satır özet dön"). Claude parçası biten dış öğeyi açmak için: `ORK suru calistir --devam <is_id> --tamam <parça kimliği>`.
5. **Doğrula:** dış kanıt koşucuda ya da liderde; lider yalnız özet JSON'u (≤ 4 KB) ve başarısız öğelerin çıktısını okur.
6. **Bildir:** mevcut biçim + "Claude tasarrufu ≈ X USD-e (%Y)"; delege edilen kısımda Claude maliyeti ~%75-98 düşer.

## 1. Komutlar

```
ork sec --plan parcalar.json --suru-plani suru.json --claude hafta=..[,5s=..]     # seçim + plan (tek çağrı)
ork suru calistir --plan suru.json [--paralel N] [--kuru] [--dusus izinli|yok] [--sef rol:efor] [--tavan-yok] [--json]
ork suru calistir --devam <is_id> [--tamam id,id]                                  # liderde ya da Agent'ta biten öncülleri bildir
ork suru durum --is <is_id>
ork suru temizle --agy [--gun 7] [--uygula]       # agy konuşma DB'si; --uygula: Geri Dönüşüm Kutusu
```

- `--kuru`: tarama + çözüm, sıfır istek, kota/durum dosyası yazılmaz. `--dusus yok`: kardeşe düşüş kapalı (kardeş tanımlı olsa da; hata olarak döner). Varsayılan `izinli`.
- Şemalar: girdi `data/sema/sec-plan.schema.json`, koşucu planı `suru-plan.schema.json`, özet `suru-ozet.schema.json`, agy toplu yanıt `agy-toplu.schema.json`.

## 2. Plan öğesi

`{id, brief, cikti, hedef: {yol, platform, havuz, model, kimlik, efor, kip} | {sec: {...istek}}, veri, desen?, bagimli?, sonra_basla?, yazar?, max_tokens?, zaman_asimi_sn?, dogrulama?: {tur: test|sema|yok, komut?}, gecerli?: {min_bayt?, bicim?}, boyut?, k?, cevap_deseni?, turkce?}`

- `gecerli` (Avenox dayanıklılık deseni, 2026-12-02): "dosya var" yetmez. `min_bayt` (varsayılan 1) ve `bicim` (`json` ayrıştırılır; `md`/`txt` boş olmayan UTF-8; `png`, `jpg`, `webp`, `wav`, `mp3`, `mp4`, `pdf`, `zip` dosya imzası) tutmayan çıktı `hata` (`gecersiz_cikti`) sayılır; `--devam` geçersiz çıktıyı yeniden yürütür. Görsel/ses toplu işte ver (ör. `{"bicim": "png", "min_bayt": 100000}`). Çıktılar atomik yazılır (`.tmp` → yeniden adlandır). Özette `UYARI yinelenen çıktı (sha256 ...)`: ayrı öğeler bayt bayt aynı dosya üretmiş (önbellek/kopya hatası); yineleneni tek başına yeniden üret.

- `hedef.sec` verilirse koşucu öğeyi kendisi seçtirir; öğeler sırayla ve kota rezervasyonuyla çözülür (N öğe aynı anlığı N kez saymaz, `plan_sec` kuralı).
- Açık hedefte `model` platformun tam çağrı kimliğidir. `kimlik`, katalogdaki temel kimliği taşır. Rol adı verilirse koşucu tam kimliği önerir. Claude Agent takma adları bu kuralın istisnasıdır.
- Codex öğesinde isteğe bağlı `web_arama` alanı `live`, `cached` veya `disabled` alır. Alanı belirtmezsen çağrı yapılandırması geçerli olur. Eski `--search` şablonları canlı arama ayarına çevrilir.
- **agy öğesinde `web_arama` (2026-12-20):** agy başsız web araması yalnız `accept-edits` kipinde çalışır; kip bu alana bağlıdır (`live`/`cached` = accept-edits, alan yok = plan kipi, web araması sessizce reddedilir). Koşucu `_web_kosulu`: işin alt alanı web istiyorsa (`siniflar.alan_olcutleri.<alt>.gerekli_yetenek` içinde `web_arama`; ör. `web`) ve hedef `agy-oto` ise alan yoksa öğeyi **`live` ile tamamlar** ve `UYARI <id>: web gerektiren iş ... web_arama=live ile tamamlandı` notu basar (hata değil varsayılan: plan yazarının unuttuğu alan işi öldürmesin ama sessiz kalmasın). Açık `disabled` kullanıcı tercihidir, değişmez ama UYARI basılır. Web'li öğe accept-edits'te de reddedilirse plan kipine yeniden denenmez (kaynaksız çıktı olurdu): öğe `hata` döner. `ork sec` ÇAĞRI satırı web alt alanında agy seçilirse `web_arama: live` ve `kip_notu` taşır. Brife yalnız `search_web`, dosya yazma yok yaz.
- Claude kullanım kaydında yalnız haftalık pencere görünüyorsa `--claude hafta=<kalan>` yeterlidir. 5 saatlik pencere raporlanırsa onu da ekle.
- Açık `hedef` (ör. elle yazılmış plan) de, kardeş, oy adayı ve yargıç da aynı sert denetimden geçer: yasak aile, şef tavanı (açıksa; plan `sef`; yoksa `--sef` > oturum kaydı > algılama; efor verilmemiş hedefte en yüksek Z'li varyant varsayılır), havuz bitişi/kapalı, soğuma, taban (CLI her koşuda kotayı taze okur), agy kapısı. Geçmeyen öğe `engel` ya da `bekle`, sıfır istek.
- Claude hedefli öğe **çalıştırılmaz**: özetin `claude_isleri[]` listesinde hazır Agent satırıyla döner; lider aynı turda Agent ile paralel başlatır.
- `claude-api` hedefli öğe (aboneliğe dahil API kredisi, `references/platform-notlari.md` 9) koşucuda `claude -p --bare` ile çalışır; kredi bitti, anahtar yok, bütçe yetmiyor ya da API hatası varsa öğe `abonelik_gerek` döner (`sayac.abonelik_gerek`, `claude_isleri[]` altında hazır Agent satırı + `neden`): lider aynı turda Agent ile sürdürür, model değişmez. Defter iş anahtarı `is_id:öğe`: aynı iş API'de ikinci kez ücretlenmez, `--devam` abonelik işaretli öğeyi API'ye döndürmez, kısmi çıktı atılır.
- `bagimli`: önce bağımlılar biter; başarısız bağımlılık öğeyi `bekle` yazar (yürütülmez). Öncül liderde ya da bir Agent'taysa öğe "önce liderdeki X bitmeli" notuyla bekler; `--tamam X` açar. Döngülü bağımlılık planı hata verir.
- `sonra_basla`: çıktısı beklenmeyen ama aynı anda yürümemesi gereken parça (aynı dosyaya yazan). `cikti` ya da `yazar` yolları kesişen öğelerde koşucu kendisi ekler; öncül başarısız olsa da sonraki başlar.

## 3. Güvenceler

- **İnşa ≠ eleştiri:** eleştirmen, inşa eden ajandan ayrı bir ajandır (ayrı bağlam, yalnız hata bulma görevi; model aynı olabilir). Gerekçe: hata bulmakla görevli ajan, kendi işini savunan inşacıdan daha çok hata yakalar (öz-düzeltme sınırı; ayrı doğrulayıcı üstünlüğü). Düzeltme mümkünse üçüncü bir ajanda yapılır: inşa → bağımsız eleştiri → düzeltme.

| Ne | Kural |
|---|---|
| Gizlilik | Her öğe gönderimden önce `araclar.tara()` + `kisi_saglik_tara()`. `kamu`/`dis` hedefte tam kişisel tarama + yalnız `veri=genel`; `ozel` dış hedefte sırlar (`SIR_DESENLERI`, yüksek entropi, ortam anahtar değerleri), kimlik/finans (TCKN/IBAN), `yasak_yol` ve kişi-düzeyi sağlık kaydı her zaman engellenir (`saglik`/`gizli` veri `--dis-onay` olmadan geçmez). Bulgu → `engel`, sıfır istek |
| Eşzamanlılık | Platform (`hesap_eszamanli_kullan`) ve model (`model_eszamanli`) semaforları |
| Bedava 5 dk penceresi | Token penceresi `pencere_5dk_tampon` altına inince HOLD (en çok 10 dk); boşalmazsa öğe `bekle` (rezervasyonsuz gönderim yok). Ağ hatası/zaman aşımı yeniden deneme dalına girer |
| 503 | `Retry-After` + jitter, geri çekilme listesi; `ardisik_503_kardese` kez üst üste → `kardes` listesindeki eş sınıf model (`kardes_kosul`: ör. Türkçe öğede İngilizce-only modele düşmez). Daha zayıf sınıfa asla |
| 429 adil pay | Model semaforu beklenir; deneme sayılmaz |
| agy | Kapı her çağrıda yeniden denetlenir (fail-closed: kapalıysa açık hedef de `engel`). Tavan ve eşzamanlılık semafor içinde, süreçler arası kilitle (`agy.lock`) ve BAŞLANGIÇ kaydıyla sayılır: tek koşu da paralel iki koşu da tavanı aşamaz. Başlatma aralığı, teyitsiz profilde daha sıkı tavan. Askı işareti (403, forbidden, suspend, PERMISSION_DENIED, restricted, banned) stderr'de her zaman, stdout/yanıtta yalnız başarısız çağrıda aranır; ilkinde `durum.agy_otomatik_kapali`. 2 ardışık kalıcı/kota hatasında (RESOURCE_EXHAUSTED dahil) bu koşuda agy durur. Değişmemiş ikili: ilk kullanımda sha256 kaydı, sonra karşılaştırma. Yalın profil dosyası `doğrulandı` iken yoksa `engel`. `--model` ve `--effort` her çağrıda zorunlu |
| Codex | efor açık (`service_tier` verilmez), `--ignore-user-config` (401'de bir kez bayraksız; sonraki koşular doğrudan yedekle ve özette NOT: kullanıcı yapılandırması ve AGENTS.md yüklendi), brief stdin'den |
| Test yargıcı | Komut listesi, `shell=False`, Python `-I`, zaman aşımı; model çıktısının geçici klasördeki KOPYASI üzerinde, o klasör çalışma dizini ve sırsız ortamla (anahtar/token değişkenleri düşer). Ağ kapatılamaz: test komutu çıktıyı o klasör dışında içe aktarmamalı |
| Alt süreç ortamı | agy, Codex ve test süreçlerine kayıtlı anahtar/taban değişkenleri, `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`, `ORKESTRA_CLAUDE_API_KEY` ve `*_KEY`, `*_TOKEN`, `*_SECRET`, `*_PASSWORD` gibi adlar geçmez; yalnız claude-api çocuğuna `ANTHROPIC_API_KEY` (bu havuzun anahtarı) eklenir |
| Kapı ve otomatik olc | Öğenin kapısı (`dogrulama: {tur: sema|test}`; araştırma/sayım/kapsam için lider `ork kapi --tur ...`) sonucu olc'ye `kapi=gecti|kaldi` olarak yazılır; kapı yoksa `kapi=yok`. Kayıt koşucuda otomatiktir ve boş yanıt ile kapı denetimi bitene kadar ertelenir: boş yanıt ya da JSON `null` `ok` sayılmaz (`durum=hata`, `yukseltme_nedeni=bos`). Her kayıtta `deneme`, `is_turu`, `brif_duzeyi`; kapıdan kalan öğe merdivenle (`algoritma.md` §7) bir kez aynı modelde, sonra bir basamak üstte denenir |
| Claude API (`claude-api`) | kredi kapısı tek yerde (`claude_api.is_yurut`): açık kural, anahtar, ikili, sağlam defter, kilit, kalan ≥ iş tahmini; bütçe tavanı `--max-budget-usd`; en çok `paralel` (2) eşzamanlı; 429/529/ağ yeniden denenir ama kilitlemez; "credit balance is too low" havuzu kilitler. Hata metinleri `sk-ant-` ve anahtar değerinden süzülür |

## 4. agy otomatik yol

- Kapı: kişisel `agy_otomatik.acik` + `durum.agy_otomatik_kapali` yok + (`isci_profili.dogrulandi` ya da `kisisel_baglam_kabul` ya da bu oturumdaki SOR T4 yanıtı `agy_kabul`). Kapalıysa seçici `agy-elle` (hazır komut) döner; seçim Claude'a düşecekse SOR T4 kabul/ret sorar (yanıt oturumda saklanır). Koşucu da kapıyı her çağrıda denetler.
- İstem argv ile gider (≤ 28 000 karakter; `-p -` stdin okumaz). Başarı ölçütü: `response` dolu. `SUCCESS` + boş yanıt ya da `denied_actions` → hata, bir kez "Araç kullanma; yalnız metin yanıt ver." önekiyle yeniden.
- Mikro öğeler aynı (model, efor) grubunda en çok 8'li tek çağrıda toplanır (`### ÖĞE <id>` başlıkları, yanıt `agy-toplu` şeması); çağrı sabit yükü (~26-40K token) öğelere bölünür.

## 5. Desenler (yalnız kalite kattığı yerde)

| Desen | Ne | Ne zaman |
|---|---|---|
| `oy` | `oy_adaylari` ile k yanıt; ilk iki uyuşursa üçüncü çağrı yok | Kapalı cevaplı, zor olmayan iş |
| `aday_yargic` | k aday + yargıç (test yargıcı varsa önce o) | Dış kanıtı olan kod/dönüşüm |
| `harita_indirgeme` | Parçalar ayrı öğeler (bedava işçi), indirgeme `bagimli` öğe olarak Q'yu karşılayan modelde (koşucuda ayrı yürütücü yok, plan biçimidir) | Uzun belge, çok dosya |
| `toplu` | Mikro öğe paketleme (agy-oto + `boyut: mikro` + bağımsız öğede kendiliğinden) | agy mikro iş |

## 6. Özet ve kayıt

- Özet (stdout, ≤ 4 KB, aşarsa `kirpildi: true`): `is_id, sure_sn, sayac{ok,kismi,engel,hata,bekle}, isler[{id, durum (ok, kismi, engel, hata, bekle, abonelik_gerek), model, havuz, cikti, ozet (işçinin "ÖZET:" satırı, ≤ 200 karakter), tok, deneme, dusus, dogrulama}], claude_isleri, kota_farki_tahmini, claude_tasarruf_usd_e, notlar`.
- Her çağrı `olc` kaydını kendisi yazar (yol `suru`, token, süre, durum, hata sınıfı, deneme, kapı, kardeş düşüşü, `yukseltme`); lider ayrıca `ork olc kaydet` çalıştırmaz. İş özeti `~/.orkestra/suru/<is_id>-ozet.json` (`ork suru durum`).
- Brief'in ilk satırı işçiye `ÖZET:` satırı yazdırır (`references/brief-rehberi.md`).

## 7. Kontrol noktaları ve sürekli yeniden değerlendirme (R17)

- **Lider kontrol noktaları:** iş başladıktan sonra seçim donmaz. Lider **işin ortasında**, **sonunda** ve **her yeni alt ajan/parça gönderiminden önce** kota anlığını, işçi dönüş kalitesini, hata/boş yanıt/yeniden deneme oranını ve kalan işi kontrol eder; gerekirse kalan parçalarda model, efor ya da platform değiştirir.
- **Hata olunca pes etme, izle ve alternatif dene (2026-12-17):** uzun veya paralel alt ajan koşusunda lider işi başıboş bırakmaz; arada canlılık, ilerleme ve hata durumunu yoklar. Herhangi bir işçi hata, zaman aşımı, sunucu yoğunluğu (500/502/503/504) ya da boş yanıt verirse ilk hatada asla pes edilmez: (1) önce aynı modelde en az bir kez daha (gerekirse farklı yöntem/parametreyle: ör. `max_tokens` artırarak, akışı bölerek veya yeniden bağlantı kurarak) denenir; (2) hata sürerse otomatik olarak sıradaki denk kardeş modele geçilir (`1. -> 2. -> 3.`), zayıf modele düşülmez; (3) ancak aynı havuzdaki tüm denk yedekler ve alternatif erişim yolları tüketildikten sonra başka havuza geçilir veya durulup neden raporlanır.
- **Dalga arası yeniden değerlendirme (`ork suru`):** her dalga (`wave`) arasında:
  1. Kota anlığını tazeler (`kota_okuyucu` ya da önbelleksiz canlı okuma `kota.oku(..., onbellek=False)`).
  2. Tamamlanan dalgadaki işçi dönüşlerini değerlendirir: başarısızlık, boş yanıt ya da yüksek yeniden deneme oranında (`>= 1 - histerezis` veya `deneme >= en_cok_deneme`) kalan parçalarda bir üst efora ya da bir üst modele (`delta.aa_z` anlamlı farkla) çıkar.
  3. Kullanılan havuz tabana yaklaşır (`kalan - taban <= esitlik_bandi`) ya da kapasite/kota hatası alırsa eşdeğer, anlamlı derecede daha rahat (`kova_adim`/`esitlik_bandi`) başka bir havuza geçirir.
  4. Otomatik `sec` parçalarında sağlıklı dalgada kota/katman anlamlı değişmişse (`P_yeni < histerezis * P_eski`) seçimi tazeler.
- **Histerezis ve değişmezler:** aynı parça için ardışık iki dalgada tersine geçiş (ör. yukarı→aşağı ya da A→B→A havuz zıplaması) yapılmaz; gürültü bandı içinde geçiş yok. Kalite tabanı (`Q`) ve (açıksa) şef tavanı (R16) her zaman korunur; açık yeni dalga kontrolünde hedef tabana inmişse `bekle` işaretlenir.
- **Kayıt:** her değişiklik gerekçesiyle `olc` kaydının `yukseltme` (`{"var": true, "neden": ...}`) alanına ve koşu özetindeki `notlar` listesine yazılır.

## Bildirim: kadro satırı ve işçi dökümü

- **Karar sorusu** en sonda, ayrı maddede tek `❓` ile: gerekçe, etki ve öneri.
- **Kullanıcının elle yapacağı iş** yalnız dolaylı yolla da yapılamıyorsa verilir: `👉 İş adı` başlığı, altında sıralı ve çok basit adımlar (nereyi aç, neye tıkla, ne görmelisin).

Kullanıcı kimin ne yaptığını görür, ama uzun okumaz. İki yer vardır, ikisi de kısadır:

- **Açılışta tek satır:** işçi açılmadan hemen önce ya da sonra `3 işçi: tarama-1, tarama-2 (Sonnet 5.6@medium), doğrulama (GPT 6.2 Sol@high, bunlar bitince)`. Model kesin sürümle, iş adı kısa ve anlamlı. Kadro değişirse (yeni işçi, kota ya da hata yüzünden aktarma) yine tek satır: "tarama-2: X'ten Y'ye aktarıldı, neden".
- **Ajan adı görev türüyle başlar:** Agent `description` alanı `kod: giriş formu`, `denetim: giriş formu` biçimindedir; arayüzler ajanı bu addan sınıflar. Geçerli türler yalnız `data/siniflar.json` `gorev_adlari` içindedir. `ORK sec` türü alandan yazar, `{kisa_ad}` yerini lider doldurur; planda ad parçanın `ad` alanından (yoksa `id`) gelir. Test, denetim ve plan işinde türü `ad` ile ver: `"ad": "denetim: giriş formu"`.
- **Sonda en çok 3 satır işçi dökümü (kaldırılamaz):** platform, model@efor × adet, amaç, sonuç (tamam / yarım / hata). Aynı model ve eforla aynı işi yapanlar tek kalemde. İşçi çalışmadıysa: "işçi çalıştırılmadı, lider yaptı".
- Dörtten fazla işçi grubu varsa ya da kullanıcı isterse satırlar yerine tablo: `platform | model kesin sürüm | efor | adet | amaç | sonuç`.

## 8. Uzun ya da gece işi zarfı (Avenox 2026-12-02)

- **Başlarken:** bitti tanımı + durma şartı (süre, token, "yeterince iyi" eşiği) yazılı; ölçen ≠ üreten; ölçüm yoksa döngü (`/loop`, `/goal`) açılmaz; geri alınamaz adımda (yayın, silme, dışa mesaj) döngü yok, onay kuyruğa yazılır. Uyku engeli: masaüstünde `request_keep_awake`, yoksa kişisel uyku engeli betiği (yolu kişisel kural dosyasında); kullanıcı yoksa `ork yok ac`.
- **Yerleşik karşılıklar:** Codex `/goal` + `/persistent` (0.178+; `exec` aktif goal'un ek turlarını bekler; slash adları kısmen doğrulanmadı), agy `/goal` (erken durmayı engeller, kanıtla tamamlar, tur sınırı yok) + `/schedule`. Orkestra zarfı (bitti tanımı, ölçen ≠ üreten, durma şartı) onlarda da geçerli; zarfsız `/goal` açılmaz. agy `/swarm`, `/teamwork`, `/boost`, `/run-workflow` kullanılmaz (`platform-notlari.md` §3).
- **Sürerken:** 30-40 dk'da bir `ork kota --taze`; Claude tabana yaklaşırsa kalan parça dış havuza, sıfırlanınca geri; haftalık hak boşa gidecekse kalanı bağlam toplamaya (plan, araştırma) harca. Her turun "denendi, neden olmadı" notu devir dosyasına 3-4 satır. Görsel/ses toplu işte plan öğesine `gecerli` (bölüm 2).
- **Gece 01:00 sonrası (kullanıcı kuralı, 2026-12-15):** havuz bitip yenilenmesi saatler sürecekse: kullanıcı yazışıyorsa tek soru ("acil mi?", acil tanımı algoritma.md T5); acilse kotası olan havuza (Claude dahil) aktar, değilse ya da yanıt yoksa bekle, kota açılınca kendiliğinden sürsün (bekçi betiği, `ork devam`). Bekleme sırasında Claude kotası harcanmaz; sabah tek satırlık durum raporu.
- **Sabah:** `ork devam --kisa`; özetteki `UYARI yinelenen çıktı` ve `geçersiz çıktı` satırları; kare/dalga formu kanıtı. Ajanın "bitti" beyanı kanıt değildir.

## Kesinti ve devam (karar h, 2026-11-20)

- Her koşu `~/.orkestra/is/<is_id>.json` kaydını tutar (atomik yazım): plan kopyası, öğe durumları (`bekliyor|suruyor|ok|hata|engel|bekle`), çıktı yolu, süreç kimliği ve başlama zamanı, bekleyen sorular. Öğe biter bitmez yazılır.
- `ork devam [--is X] [--kisa] [--json] [--kapat X]`: model çağırmadan yarım işleri, yüzdeyi, biten/kalan öğeyi, tahmini kalan süreyi ve bekleyen soruyu gösterir; ölü süreçteki `suruyor` öğeler yeniden kuyruğa alınır.
- `ork suru calistir --devam <is_id>`: tamamlanmış öğeleri (çıktı dosyası duruyor ve `gecerli` kuralına uyuyorsa) atlar, kalanları yürütür; kota taze okunur, seçim yeniden yapılır, bekleyen SOR yeniden sorulur.
- Açılış bildirimi kişisel oturum kancasıyla tek satırdır ("Orkestra: yarım iş var ... -> ork devam"). Zamanlanmış otomatik başlatma yoktur; kullanıcı ya da lider `--devam` ile sürdürür.
- Kullanıcı yokken (`ork yok ac`, `--kullanici-yok`): soru sorulmaz, güvenli varsayılan ya da ERTELE; taban, gizlilik dışı gönderim, ek ücret ve yayın asla kendiliğinden onaylanmaz. Bekleyen soru iş kaydına yazılır.
- Ayrı denetçi ajan açılmaz: limit, hata ve devir denetimi deterministiktir (`ork devam`, dalga arası kota tazeleme, `olc` kayıtları); model çağırmaz.
