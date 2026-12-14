# Platform notları

Çağrı şablonlarının tek kaynağı `data/platformlar.json` `cagri` alanıdır; seçici (`ork sec`) satırı doldurur. Bu belge şablonların arkasındaki tuzakları ve hata davranışını anlatır. `{kimlik}` her zaman seçicinin verdiği kesin model kimliğidir; rol adı CLI'a verilmez.

## 1. Claude Code (lider ve Claude işçisi)

- **İşçi = Agent aracı:** `model` (yalnız takma ad: opus, sonnet, haiku; kesin kimlik kabul edilmez, takma ad ailenin en son sürümüne kendiliğinden kayar) + `effort`. Kesin kimlik `ork olc kaydet` kaydına yazılır. **Oturum kimliğiyle `claude -p` işçi değildir:** masaüstü oturum kimliği alt sürece geçmez ("Not logged in"); Codex ya da agy host iken Claude işçi yolu yoktur. API anahtarlı `claude -p --bare` ayrı bir yoldur (bölüm 9).
- **Kota:** lider `get_usage` JSON'unu verir (`ork kota --claude '<json>'`; biçim `plan.windows[]`, `percentUsed`, `resetsAt`; modele özgü "Weekly · <model>" alt sayaçları havuz penceresi sayılmaz; `status` ok değilse bilinmiyor).
- **Model öncelik sırası:** çağrıdaki `model` > ajan tanımındaki `model` > `CLAUDE_CODE_SUBAGENT_MODEL` > ana model. Yalnız-zorlama değişkeni tüm alt ajanları tek modele kilitler: kullanma.
- **Yerleşik Explore** abonelikte ana modelde çalışabilir: `~/.claude/agents/Explore.md` (aynı adlı kullanıcı alt ajanı yerleşiği geçersiz kılar ve kendi `model` alanını korur) salt okuma araçları ve `kullanici-kurallari.json` `ajan_dosyalari.explore` eşlemesiyle `ork ajanlar --yaz` tarafından üretilir.
- **Ajan dosyaları** (`~/.claude/agents/*.md`) yönlendirme kaynağı değildir; `ork ajanlar --denetle` yasak hat, Q altı ve eski nesil sapmasını raporlar.
- **Efor:** Agent aracı çağrı başına `effort` alır (low, medium, high, xhigh, max; kurulu istemcide doğrulandı); tanım dosyasında `effort:` ve `CLAUDE_CODE_SUBAGENT_EFFORT` daha zayıftır. Seçicinin çağrı satırı eforu her zaman yazar. Önbellek: Claude Code resmî dokümanına göre (prompt-caching, 2026-11-22'de doğrulandı) abonelik/API anahtarıyla Fable 5.1+, Opus 5.5, Sonnet 5.5 ve Haiku 5.5'te eforu oturum içinde değiştirmek önbelleği bozmaz; Bedrock, Vertex, Claude apps gateway, `CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS` ya da HIPAA yapılandırmasında ve eski modellerde bozar. Model değiştirmek her zaman önbelleği sıfırlar (modelin kendi önbelleği var). Bu yüzden efor düşürme kararı bu modellerde lider oturumunda da serbesttir; yine de gereksiz sık değiştirme.
- **Önbellek:** ana oturum önbelleği uzun, alt ajan/workflow önbelleği kısa; aynı önek ≥3 kez okunacaksa uzun TTL ayarı değerlendirilir. Model değişimi önbelleği sıfırlar; `model:` alanlı skill/komut akış içinde kullanılmaz.
- **Limit davranışı:** yedek model bayrağı yalnız aşırı yük/erişilemezlikte tetiklenir, kullanım limitinde tetiklenmez. Haftalık ve oturum limiti tüm modellerde ortaktır (`/model` değiştirmek işe yaramaz). Etkileşimli oturum sıfırlamayı bekleyebilir; print modu ve arka plan beklemez.
- **Araç çıktısı:** test/derleme çıktısını `tail` ya da hata deseniyle süz; araç yanıtı varsayılan sınırı aşan çıktı dosyaya.
- **Hızlı (fast) kip** ek kullanım kredisi ister: ek ücret yasağı varsa kullanma.

## 2. Codex

```
{ikili} exec -m {kimlik} -c model_reasoning_effort="{efor}" -s {sandbox} --skip-git-repo-check --ephemeral --ignore-user-config --json -o {cikti} - < {brief_dosyasi}
```

- **Brief stdin'den:** `-` ile brief dosyadan okunur; uzun brief komut satırı sınırına, tırnak ve `$` kaçışına takılmaz. `{sandbox}` seçicide dolar (düzenleme varsa `sandbox_duzenleme`, yoksa `sandbox_varsayilan`); dolmayan alanlar çıktıdaki `bos_alanlar` listesindedir.

- **İkili yolu sürüm taşır:** birden çok kurulum yolu olabilir (PATH, masaüstü uygulama paketi); keşif Appx paket kökünü kayıt defterinden (`PackageRootFolder`, yönetici gerekmez) bulur, `--version` ile en yeniyi seçer (`ikili_coz`).
- **`--ignore-user-config` (service_tier verilmez):** kullanıcı yapılandırmasındaki hızlı kip ve varsayılan yüksek efor işçiye geçmez; `service_tier` komutta HİÇ verilmez (`default` ve `flex` ikisi de 400 verir; kodda `service_tier_temizle_*` eski şablonlardan da atar). Bayrakla kimlik doğrulama ilk çağrıda doğrulanacak [DY]: 401'de bir kez bayraksız denenir (`auth_yedek_cikar`).
- **Web araması:** `codex exec -c 'web_search="live"' …` kullan. Sürü planında öğeye `"web_arama": "live"` ekle. `cached` önbellekten arar, `disabled` aramayı kapatır. [Codex yapılandırması](https://learn.chatgpt.com/docs/config-file/config-reference)
- **Windows keşfi:** Codex için Appx paket kökü, yerel sürüm klasörleri, yerel `bin/codex.exe` ve PATH aranır. Seçimde paket klasörü sürümü yerine CLI'ın `--version` çıktısı karşılaştırılır.
- **Kota:** app-server `account/rateLimits/read`; `usedPercent 0` olan pencerede sıfırlama zamanı yoktur (kayan); `ordinaryUsageAllowed:false` havuzu kota soğumasına alır. **Sıfırlama kredisi** (`ek.reset_kredisi`) geri alınamaz: yalnız SOR T3 ile, kullanıcı onayıyla. Plan/deney kaydı bırakan uygunluk okumaları onaysız yapılmaz.
- **Efor her çağrıda yazılır;** katalog varsayılanı düşük olabilir.
- **`-s` (sandbox) asla atlanmaz.** Salt okuma işte `read-only`; yazdıran işte `workspace-write -C <klasör>` (klasör dışı için `--add-dir`).
- **Windows'ta yazdıran iş:** `--ignore-user-config` kullanıcının `[windows] sandbox` ayarını da düşürür; varsayılan kum havuzu dosya yazmayı ve komut çalıştırmayı reddeder ("ortam politikası engelledi"). Yazdıran işte `-c 'windows.sandbox="elevated"'` ekle (kullanıcı bu kipi bir kez kurmuş olmalı; değilse `"unelevated"` dene). İlk çağrıda tek satırlık yazma + komut denemesiyle doğrula.
- **Ses girdisi (2026-12-14):** `codex exec` ses almaz (yalnız `-i` görsel). Codex uygulamasıyla gelen yeni CLI'ın `app-server`'ı (stdio, satır satır JSON-RPC, `jsonrpc` alanı yok) kullanıcı girdisinde `{"type": "localAudio", "path": ...}` kabul eder: `initialize` (clientInfo zorunlu) → `initialized` bildirimi → `thread/start` (`sandbox: read-only`, `approvalPolicy: never`, `ephemeral`) → `turn/start` → `item/completed` (agentMessage) → `turn/completed`; sunucunun onay/araç istekleri hata yanıtıyla reddedilir. Şema: `codex app-server generate-json-schema --out <klasör>` (0.177.4: `thread/start` `config`, `turn/start` `outputSchema`, `model/rerouted` bildirimi var). ChatGPT hesabıyla Codex'te model `model/list`'te olmalıdır: listede olmayan kimlik "modelNotFound" ya da "not supported when using Codex with a ChatGPT account" verir. **Sürüm şartı (2026-12-14):** 6.3 Astra ChatGPT girişiyle codex-cli ≥ 0.177.1 ister; uygulamanın gömülü 0.167'si reddetti, `npm i -g @openai/codex` 0.177.4'te 6.3 varsayılan ve `inputModalities` `text, image, audio`. Keşif en yeni ikiliyi seçer (`imzalar.json`'a npm yolu eklendi). Açılım kademeli olduğu için sesin gerçekten duyulduğu bilinen metinli klipte doğrulanmadan rapor kullanılmaz; turda `model/rerouted` ya da araç öğesi görülürse rapor atılır. Limit dolu iken tur `usageLimitExceeded` döner (sıfırlama saatiyle).
- **Görsel girdisi** `-i <dosya>` verilirken brief yine stdin'den gelir; stdin boş bırakılırsa (`< /dev/null`) brief'i argüman olarak ver, yoksa süreç asılı kalır.
- **Yapılandırılmış çıktı:** `--output-schema f.json -o sonuc.json` yalnız son iletiyi yazar. `--json` olay akışında `turn.completed.usage` (girdi, önbellekli, çıktı, akıl yürütme) bedava ölçümdür: `olc` kaydı buradan beslenir.
- **Kısa model adı** (yalnız rol adı) istemcide sessiz kabul edilip sunucuda yanıltıcı hata verebilir: daima tam kimlik.
- **Profil:** `codex -p <ad>` ayrı yapılandırma dosyası okur. Bedava OpenAI uyumlu platformla profil yolu, kullanıcı düzeyindeki ajan talimat dosyasının (AGENTS.md) kamu havuza gitmediği doğrulanana kadar **kapalıdır**.
- **Görsel üretim:** çağıran model sabit kuraldaki rol ve efordur; brief "görsel üretim aracınla üret ve şu klasöre kaydet" der, tek seferde. Kalite kolları görsel modelin kendisi, `quality`, `size` ve prompt'tur (konu, kompozisyon, tırnak içinde yazılacak metin, korunacak/değişecek ayrımı). Görselli tur kotayı metin turundan hızlı tüketir.
- **Görsel kabul kapısı (Avenox codex-fleet):** brief'e "görsel aracınla üret; PIL/çizim koduyla taklit etme" yaz ve tek istemde tek varlık iste. Hedefte dosya yoksa `~/.codex/generated_images` altındaki en yeni dosyayı kopyala; plan öğesine `gecerli: {"bicim": "png", "min_bayt": 100000}` koy; paralel üretimde özetteki yinelenen-çıktı uyarısına bak. `danger-full-access` ve `--dangerously-bypass-approvals-and-sandbox` alınmaz.
- **Güvenlik kesmesi:** Codex otomatik onayı, istek modele gitmeden "siber güvenlik riski" diye kesebilir (kendi kodunun beyaz listesi bile tetikleyebilir; Avenox 2026). Bağlamı açık yaz (kendi projen, savunma amaçlı) ve bir kez yeniden dene; yine kesilirse işi başka aileye ver, kuralı aşmaya çalışma.
- **Hedef takıntısı:** sayısal eşik verince ("1 dk altı") Codex saatlerce optimize edebilir (Avenox: 11 sa 50 sn). Brief'te "yeterince iyi" eşiği + deneme/süre tavanı birlikte yazılır.
- **Hızlı kip** kotayı katlar; varsayılan değil, kendiliğinden açılmaz: §10 Hız kipi kapısı.
- **Hızlı katman nasıl istenir (ölçüldü 14.12.2026, codex-cli 0.177.4):** `gpt-6.3-astra` kataloğunda `priority` ("Fast: 2x speed, increased usage") ilan edilir, varsayılan katman yoktur. Tek çağrıda `-c service_tier="priority"` kabul edildi (400 yok; yapılandırma dosyasına yazılmaz). 40 satırlık kısa işte ortalama 23,5 sn → 20,2 sn (≈%14): süreyi kurulum baskılar, 2x yalnız uzun üretimde beklenir (ölçülmedi). Kullanım kredisi artar; Codex haftalık kotası sıkıysa kullanma. Orkestra bunu hiç vermez (kodda `service_tier_temizle_*` her değeri atar, `priority` dahil); yalnız §10 kapısından sonra elle.
- **Claude'da hızlı kip yalnız oturum düzeyindedir** (`/fast`, `fastMode`): Opus 5.5, Opus 5 ve Fable 5.2 destekler (Sonnet'te `/fast` Opus'a geçirir); abonelikte yalnız kullanım kredisiyle, abonelik limitine dahil değil; Agent aracında ve alt ajan tanımında hız alanı yoktur, alt ajanın oturumdan devralıp devralmadığı belgelerde yazmaz. Ayrı işçi için tek yol `claude -p --settings '{"fastMode": true}' --model <opus>` (v2.1.205+); bu da yalnız §10 kapısından sonra.
- **Uzun oturumu bölmek** efor düşürmekten çok kota kurtarır (maliyeti bağlam uzunluğu × çağrı sayısı belirler).
- **Efor (Sol ailesi):** en son Sol sürümünde `low` uçurumdur (Z ve alt testler sert düşer), `medium` sonrası kazanç küçüktür; taban `medium`, olağan iş `medium`/`high`. `max` yalnız açık istekte. Katalogdaki `ultra` bir mod, efor değil: Z'si yoktur, seçilmez.
- **Bağlam:** modelin API bağlamı CLI varsayılanından büyük olabilir (Codex varsayılanı kısa pencere; uzun pencere `model_context_window` ister ve uzun bağlam eşiğinin üstünde girdi ücreti artar). Seçici CLI kataloğundaki değeri kullanır.
- **Kredi:** modelin Codex kredi oranı resmî fiyat sayfasından `kredi_carpani` olarak tutulur; yeni sürümde orana güvenme, sayfadan oku.

## 3. Antigravity (agy) ve otomatik çağrı izni olmayan platformlar

```
{ikili} -p "{istem}" --model {taban} --effort {efor} --mode {plan|accept-edits} --output-format json --print-timeout {sure}
```

- **Otomatik yol (`agy-oto`)** yalnız kişisel `agy_otomatik.acik` ve yalın işçi profili doğrulanmış (ya da kişisel bağlam kabul edilmiş: kişisel kayıt ya da oturumdaki SOR T4 `agy_kabul`) iken; yürütücü `ork suru` (`references/suru.md`). Güvenceler: kapı her çağrıda, eşzamanlılık ve tavan süreçler arası kilitle, başlatma aralığı, ilk 403'te ve 2 ardışık kalıcı/kota hatasında kapanış, değişmemiş ikili (sha256), sırsız alt süreç ortamı; kod agy kimlik dosyalarını açmaz.
- **`--model` ve `--effort` zorunlu:** model verilmezse varsayılan (çoğu kez en pahalı) model yanar; tam slug + `--effort` birlikte çıkış 1 verir. İstem argv'dedir (≤ 28 000 karakter; `-p -` stdin okumaz).
- **Başarı ölçütü `response` dolu:** `SUCCESS` + boş yanıt ya da `denied_actions` hatadır (bir kez "araç kullanma" önekiyle yeniden).
- **Kişisel bağlam:** her `-p` çağrısı kullanıcının MCP sunucularını, oturum kancasını ve GEMINI.md'yi yükler (~26-40K sabit token + kişisel bağlam): yalın profil doğrulanmadan otomatik yol kapalı (fail-closed).
- **Ek ücret:** `/config` `useG1Credits:true` ise havuz kapalı sayılır.
- **Konuşma DB'si** çağrı başına birikir: `ork suru temizle --agy` (Geri Dönüşüm Kutusu, kullanıcı çalıştırır).
- **agy çağrı tavanı araştırması (2026-12-14):** Antigravity gerçek sınırı kota pencereleridir (5 saatte bir yenilenen taban + haftalık sınır; resmî plan sayfası). Başsız `agy -p` aynı hesap kotasından harcar. Google forumundaki ekip yanıtlarına göre tek kullanıcının betikle çağırdığı değişmemiş `agy -p` desteklenen kullanımdır; risk eşzamanlı ya da sık yoklayan süreçlerin dakikalık belirteç/istek (TPM/RPM) sınırını patlatması ve üçüncü taraf ajan sarmalayıcıdır. Kesin askı eşiği yayımlanmamıştır, Google teyidi yoktur. Sonuç: sayı tavanı yalnız patlama yedeğidir; esas sınırlayıcı kota ve haftalık taban (SOR T1). Teyitsiz profilde makul başlangıç: eşzamanlı 1, saatlik 20, günlük 60 (kayan 24 saat); `teyit_edildi` gerçek bir teyit olmadan `true` yapılmaz. Kaynaklar: discuss.ai.google.dev (agy headless, rate limits başlıkları), antigravity.google/docs/plans.
- **Geçici tavan yükseltme:** uzun bir gece işinde `kullanici-kurallari.json` içindeki agy çağrı tavanı ve eşzamanlılık kullanıcı onayıyla geçici yükseltilebilir; bir denemede 6 saatte 31 çağrı (Neon, ses partileri 60-80 klip) askı ya da 403 almadan geçti. Önce dosyayı yedekle (`kullanici-kurallari.yedek-<tarih>.json`), iş bitince yedekten geri yükle; kalıcı yükseltme değildir.

- **Elle köprü:** platformun şartları üçüncü taraf ajandan otomatik çağrıyı desteklemiyorsa (`imzalar.json` `otomatik_cagri_izni: false`, `kullanici-kurallari.json` `agy_otomatik: false`) orkestra brief + hazır komut satırı üretir, kullanıcı kendi terminalinde çalıştırır, çıktı dosyasını orkestraya okutur. Kullanıcı yoksa seçimin otomatik alternatifi yürür, elle öneri rapora yazılır.
- **Kip ve izin (headless):** başsız modda onay isteyen araç sessizce reddedilir (çıkış 0); `--mode auto` bu hesapta yok. Headless modda izin için `--settings` ile `permissions.allow` (ör. `read_file(<klasör>/**)`, `run_command(cargo *)`) verilir; medya/dosya okuyan işte `--mode accept-edits` (ve yalnız okunacak dosyalar), salt düşünmede `--mode plan`.
- **Efor ayrı bayrakla** (`efor_bayragi: true`): slug taban kimliktir; liste platformun model komutundan, eforlar `/effort`. Koşucu `--model` değerini erişim kaydındaki slug kümesiyle doğrular: rol adı ya da bilinmeyen slug çağrıya gitmez (kalıcı hata; tavan boşa harcanmaz). Efor adı olmayan yönlendirici (`*-orchestrator-*`) `kapsam_disi` kaydedilir, seçilmez.
- **Kova yapısı:** `/usage` birden çok kova döndürebilir; bir model birden çok kovadan düşebilir (iç içe). Erişim kaydı `ek_havuzlar` ile zinciri tanımlar; ilişki bilinmiyorsa güvenli tarafta iç içe sayılır. Hiçbir havuza bağlı olmayan yeni kova `aday-kovalar.json`'a yazılır ve `ork guncelle` raporunda `HAVUZ YENİ KOVA` olarak görünür.
- **Her iş yeni çağrı** (oturum sürdürme yok); küçük işleri ayrı çağrılarla gönderme: boş çağrı bile on binlerce token sabit yük taşır, tek brief'te topla.
- **Kota okuma:** `/usage` kovaları (`agy_kovalar` ile havuz penceresine eşlenir; eşleme yoksa bilinmiyor); okuma ±0.01 oynar: varsayılan 1 okuma (`--taze` ile 3, en düşüğü). Kapı açıkken 10 dk önbellek dışında; kapı kapalı ama kişisel karar açıkken oturum (5 sa) başına bir kez; 403 kapanışında hiç. Her okuma `agy-cagri.jsonl`'a yazılır ve kendi saatlik tavanına (`saatlik_okuma_tavani`, varsayılan 6) sayılır. Git Bash'te slash komutları için `MSYS_NO_PATHCONV=1` gerekir (yoksa `/usage` bir dosya yoluna çevrilir ve gerçek model çağrısı olur; alternatif: PowerShell ya da Python alt süreci).
- **Görsel üretim aracı** çıktıyı çalışma klasörüne değil platformun konuşma klasörüne yazar.
- **JSON zarfı:** `response`, `status`, `usage`, `conversation_id`, `duration_seconds`; `status` başarı değilse sonucu kullanma.
- **Gizlilik:** istem ve kod platform iyileştirmesinde kullanılabilir: havuz `dis` sayılır (`gizlilik.md`).
- **Canlı web araması yok (başsız mod):** `-p` çağrısında web aracı onay ister ve sessizce reddedilir (çıkış 0, boş ya da kaynaksız yanıt). Platform kaydında `yetenekler.web_arama: false`; seçici `web` alt alanında agy'yi aday yapmaz. Araştırma briefinde 'emin değilsen boş bırak' cümlesi bu durumu gizler: boş dönen araştırma çıktısı başarı sayılmaz.

## 4. Gemini ailesi (agy içinde ya da API)

- Video girdisini doğrudan alan aile budur; ses Astra 6.3'te de var (Codex app-server `localAudio`, §2), diğer ailelerde ön işleme hattı gerekir.
- **Gemini CLI** bireysel (ücretsiz/AI Pro) kullanıcılar için 18.06.2026'da kapandı (ikincil kaynak; resmî duyuru okunmadı); başsız yol `agy -p`. Gemini API ücretsiz katmanı görsel üretimi (Nano Banana 3) vermez; abonelikle görsel üretim yalnız uygulama içi (Flow, Gemini uygulaması, Slides/Docs) ve Antigravity'dir (agy `-p` ile görsel üretim doğrulanmadı).

## 4b. Abonelik × CLI yetenek haritası (2026-12-14; kullanıcı aboneliği: Claude Ultra, ChatGPT Plus, Google AI Pro)

| Yetenek | Claude Code | Codex CLI (ChatGPT) | agy (Google AI Pro) |
|---|---|---|---|
| Kod, araştırma, uzun iş | ✅ ana hat | ✅ `exec` (web: `-c web_search="live"`) | ⚠️ kod/araştırma için kullanılmaz (kişisel kural; başsız web yok) |
| Görsel girdi | ✅ | ✅ `-i` | ✅ `view_file` |
| Ses girdisi | ❌ | ✅ yalnız app-server `localAudio`, Astra 6.3, ≥ 0.177.1 | ✅ Neon, `view_file` (WAV/MP3) |
| Video girdisi | ❌ (kare + döküm hattı) | ❌ | ✅ Neon |
| Görsel üretim | ❌ | ✅ yerleşik `image_gen` (Images 2.x; genel limitten 3-5 kat hızlı düşer; başsız `exec` belgelenmemiş) | ⚠️ Nano Banana 3 uygulamada var, `-p` ile doğrulanmadı; elle yol: Flow (AI Pro günde 150×1K / 75×2K), Gemini uygulaması, Slides |
| Kota okuma | `get_usage` | app-server `account/rateLimits/read` | `/usage` kovaları |

Bu tablo erişim haritasıdır, kalite sıralaması değildir; kalite kararı `kullanici-kurallari.json` sabit kuralları ve `medya.md`'dedir.
- Sabit düşünme bütçesi, en düşük düşünme düzeyi ve aralık dışı sıcaklık hata verir ya da yok sayılır; düşünme kapatılamaz.
- Ham JSON araç çağrısı yerine yerel araç bildirimi.
- Açık önbellek yok, örtük önbellek var; ajan döngüsünde her istek yeterli yeni token eklemezse son kısım yeniden ücretlenir.

## 5. Bedava ve kredili OpenAI uyumlu platform eklentisi

- Ayrıntı (ad, taban URL, model listesi, bitiş tarihi, ortam değişkeni adı) yalnız `platformlar.json` ve `kullanici-kurallari.json` `bedava_istisna` içindedir; genel kodda platform adı yoktur.
- Metin işi doğrudan HTTP (`ork bedava ...`); dosya düzenleyen iş Codex profiliyle temiz kopyada. Göndermeden önce gizlilik taraması (`gizlilik.md`); taranamayan dosya varsa gönderim yok.
- Anahtar yalnız ortam değişkeninden; yalnız https taban adrese gider; yönlendirme izlenmez.
- Bitiş tarihi geçince havuz kendiliğinden `kapali`; kod hatasız çalışmaya devam eder.
- **Dayanıklılık:** 503 (sunucu dolu) geri çekilme + eş sınıf kardeş; 429 adil pay (model başına eşzamanlılık) deneme sayılmaz; 5 dk token penceresi dolunca bekleme; 400 kalıcı. Ayrıntı ve sınırlar kişisel `platformlar.json` `suru`, koşucu `references/suru.md`.
- **Efor tuzağı:** bazı modellerde efor verilmezse en yüksek efor çalışır: efor her istekte açık.
- **N paralel işçi (bol günlük kota):** aynı işi N parçaya bölüp N bedava işçiye dağıt (harita-indirgeme, `oy`); parça zorluğu modelin zekâsına göre: mekanik/çıkarım parçası en hızlı modele, Türkçe son metin ve sentez Q'yu karşılayan modele (`turkce_son_metin`). Sınır hesap eşzamanlılığı, model başına adil pay ve 5 dakikalık pencere sınırıdır (kişisel `suru` bloğu); planı `ork sec --plan` kurar.
- **Anahtar kurulumu (Windows):** anahtar yalnız kullanıcı ortam değişkenine yazılır, sohbete, dosyaya ya da koda yazılmaz. PowerShell 5.1/7'de kullanıcı düzeyi ortam değişkeni olarak `[Environment]::SetEnvironmentVariable(ad, değer, "User")` (ad `bedava_istisna` kaydındadır, değeri kullanıcı kendi terminalinde girer), sonra yeni terminal aç. Doğrulama değeri basmadan: `ork kota` (bedava havuz satırı okunuyorsa anahtar tanımlı).
- Efor takma adları tek varyant sayılır; dağıtım zamanı çıkış tarihi değildir; ağırlık hassasiyeti değişimi (ör. düşük hassasiyetten yükseğe) parmak izi değişikliğidir.
- **Ücretsiz dönemi biten ya da kredili ("kullandıkça öde") sağlayıcı:** `ucret: kredi` olarak işaretle, havuzu `bedava: false` yap, eski bitiş tarihini ve ücretsiz günlük tavanı sil ya da bayat işaretle. Kota `/quota` içindeki kredi bakiyesinden (`remaining_cr`, `held_cr`) okunur; platformun `kota` bloğuna `birim: kredi`, `kredi_tam_cr` (oran 1.0 sayılan bakiye) ve `kredi_taban_cr` (altında havuz kapanır) yaz (örnek: `data/platformlar.ornek.json` `kredili_ornek`). Bakiye okunamıyorsa havuz seçilmez; seçilirse de abonelik havuzlarından (Claude, Codex, agy) sonra gelir. Fiyat saatlere göre değişebilir (ör. mesai saatinde çarpan): bütçeyi buna göre koru. Sağlayıcının kredi kazanma kuralları (günlük giriş, katkı) kullanıcının işidir; Orkestra kredi kazandırmaz.
- **Kredili havuzda yalnız üst seviye model:** zayıf, küçük, OCR, gömme, guard ve ses modelleri `erisim` listesine girmez. Modeller `erisim`'de `yalniz_siniflar` (ör. mekanik, basit, arastirma) ile sınırlanır; ikinci görüş için tutulan model `tekil_secim: false` olur (yalnız sürüde oy/yargıç). Model adındaki "flash", "mini" gibi sözcük kaliteyi söylemez: ölçüm (Z) ve parametre sayısına bak.
- **Anahtar geçersiz (HTTP 401) ya da şart onayı eksik (403 `terms_not_accepted`):** `ork kota` havuzu `kapali` gösterir ve tek satır yönlendirme basar (`ANAHTAR GEÇERSİZ` / `ŞART ONAYI EKSİK`). Çözüm sırası: (1) sağlayıcı panelinde kullanım şartlarını onayla; (2) API Anahtarları sayfasında eski anahtarın durumuna bak (süresi dolmuş/silinmiş olabilir), yeni anahtar üret, **son kullanma tarihini boş bırak** (kısa tarihli anahtar sessizce 401'e döner), anahtar yalnız bir kez gösterilir; (3) değeri kendi terminalinde kullanıcı ortam değişkenine yaz (yukarıdaki Windows adımı), tüm terminal ve oturumları yeniden aç (işlem kapsamı eski değeri taşır); (4) `ork kota --taze`: bakiye (`kredi=... CR`) görünüyorsa platformlar.json'da `durum: aktif` yap. 401 sürerken platform `kapali` kalır: `ork bedava calistir` ve seçici hiç istek atmaz, kanıtsız "açık" yazılmaz. Sağlayıcıya özgü adım ve fiyat bilgisi kişisel katmanda (`platformlar.json` platform `notlar`/`anahtar_adimlari`) tutulur; genel pakete platform adı, hesap ya da anahtar yazılmaz.

## 6. Yerel

- Yerel araçlar (döküm, TTS, görsel/video üretim) kota yemez; sınır VRAM ve süredir, GPU aynı anda bir iş.
- Sunucu gerektiren araç kapalıysa önce başlat; indirme, ağırlık ve önbellek kullanıcı kuralındaki disk kısıtına tabidir.

## 7. Hata matrisi

| Belirti | Sınıf | Davranış |
|---|---|---|
| 429 + `retry-after` | gecici | bekle + jitter (±%25), aynı model |
| Kademeli artış sınırı | gecici | dakikada bir adım artır |
| Harcama sınırı (retry-after yok) | kota | yeniden deneme yok; havuz soğumaya, başka aday |
| 529 / aşırı yük | kapasite | kotaya yazılmaz; model başına kısa soğuma |
| "Selected model is at capacity" | kapasite | kısa bekleme, sonra aynı bant kardeş model |
| Havuz kovası %0 | kota | aynı platformda diğer havuz ya da sıradaki aday |
| Bedava API 429/503 | gecici/kapasite | soğuma kaydı; kardeş model (Q altına inmeden); günlük kotada `*` soğuma |
| 400 "model not supported" / kimlik yok | kalici | dur; sessiz düşüş yok; NOT satırı |
| Zaman aşımı, boş çıktı | bilinmiyor | doğrulanamadı etiketi; checkpoint'ten yeniden |

Kurallar: yeniden deneme tek katmanda (CLI'lar zaten dener); orkestra çıkışı sınıflar, `~/.orkestra/durum.json`'a soğuma yazar, havuz ya da model değiştirir. Yazan işçi hatada kaldığı yerden değil checkpoint'ten başlar; parça bitmeden havuz değiştirilmez. Toplu fan-out kademeli açılır (1, 2, 4, 8).

## 8. Kota kaynağı: Cetvel keşfi ve `ORKESTRA_KOTA_KAYNAGI`

`ork kota` (ve seçici) kalan kotayı şu sırayla alır; her adım geçmezse bir sonrakine düşer, bozuk veri sessizce kullanılmaz:

| Sıra | Kaynak | Not |
|---|---|---|
| 1 | `ork kota --servis <yol>` | Tek çağrılık elle yol. `kapali` bu çağrıda servisi kapatır |
| 2 | `ORKESTRA_KOTA_KAYNAGI` ortam değişkeni | Servis anlık dosyasının tam yolu. `kapali` (ya da `yok`, `off`, `false`, `0`) servisi ve keşfi tümüyle kapatır, yalnız kendi okuyucular çalışır |
| 3 | Kadran (eski adı Cetvel) keşfi (varsayılan) | `KADRAN_DIZINI` > `CETVEL_DIZINI` > `%LOCALAPPDATA%\Kadran` (varsa) > `%LOCALAPPDATA%\Cetvel` içinde `orkestra-uyum.json`, yoksa `anlik.json`. Servis kurulu değilse bu adım sessizce atlanır |
| 4 | Kendi okuyucular | Codex app-server, agy (izinliyse), bedava API, Claude için lider okuması (`--claude`) |

- **Kabul koşulu** (`servis_anligi`): `sema = 1`, `yazan = "rust-servis"`, her havuzda geçerli durum ve `kalan` ∈ [0, 1], `zaman` ≤ 10 dk eski. Cetvel'in `anlik.json` v2 belgesi (`sema = 2`) bu sözleşmenin dışındadır; orkestra pratikte `orkestra-uyum.json` okur.
- **Düşüş:** bayat, bozuk JSON, şema hatası ya da sözleşme dışı dosyada kendi okuyucular çalışır ve çıktının `notlar` alanına `KOTA KAYNAĞI: yedek (<neden>)` yazılır.
- **Kısmi kapsam:** serviste olmayan havuz (ör. bedava API) yalnız o havuz için kendi okuyucuyla okunur; servisin verdiği havuzlar için Codex/agy tekrar sorgulanmaz. Claude 5s ve haftalık değeri her durumda lider okumasından (`get_usage`) gelir.
- **Doğrulama:** `ork kota --json` çıktısında `yazan: "rust-servis"` ve notlarda `KOTA KAYNAĞI: Cetvel (otomatik keşif)` görülür. Cetvel olmadan hiçbir davranış değişmez.

## Erişim hatası çözüm tablosu (25.11.2026, evoX işinde yaşandı)
| Belirti | Neden | Çözüm |
|---|---|---|
| `engel: agy ikilisi doğrulanandan farklı` | agy güncellendi, ikili özeti değişti | `ORK kesif --agy` durum.json'daki `agy_ikili.sha256`'yı YENİLEMEZ (29 Kasım ve 11 Aralık 2026'da görüldü). Çözüm (13.12.2026'dan beri tek komut): `ORK agy-sabitle` (Authenticode Google LLC + Valid doğrular, yeni sha256'yı sabitler; `--kuru` yalnız gösterir), sonra yeniden çalıştır; imza geçersizse Codex'e geç, bildir. agy güncellemesinden (`agy update`) sonra hep bunu çalıştır |
| `engel: gönderim öncesi tarama: anahtar ataması` | brief'te anahtar/token benzeri satır (ör. uygulama kaynağı kesiti) | tetikleyen satırları çıkar (regex: api key, secret, token, password, bearer, `...key =`), yeniden gönder |
| Çıktı yalnız açıklama (dosya içeriği yok, "komut engellendi" der) | Codex dosya yazmaya/çalıştırmaya yeltendi | briefin başına "KRİTİK: dosya sistemi ve komut erişimin YOK; cevabın kendisi dosyaların tam içeriği" ekle, yeniden çalıştır |
| `hata` (agy tek parça) | geçici/oturum | bir kez yeniden dene; sürerse aynı brief'i Codex'e ver, farkı bildir |
| `SOR T1` claude tabanı | Claude hafta kalanı taban altı | işi Codex'e `parçada "zorla":"terra:max"` ile ver (kullanıcı isteği), Claude yalnız doğrular |
Bildirim biçimi: "ulaşılamadı, çözdüm (neden, çözüm)" / "ulaşıldı ama çözemedim (neden, denenenler)" / "ulaşılamadı, çözemedim (neden, denenenler, sonraki adım)".

## Erişim hatasından dönüş

- **Dış platform erişim hatası (Codex, agy, bedava API, diğerleri):** erişim/iletişim sorununda bırakma: hatayı sınıfla, bilinen çözümü uygula (agy ikili: `ORK kesif --agy`; gizlilik süzgeci: tetikleyen satırı çıkar, yeniden gönder; boş/açıklama çıktı: briefe "dosya ve komut erişimin YOK, cevabın kendisi dosyalar" ekle; kesinti: `ORK suru calistir --devam`; kota: `ORK kota`), en az iki yol dene, sonra gerekçeyle başka platforma geç (Claude tabanı sorulmadan delinmez). Sonunda tek satır bildir: "ulaşılamadı, çözdüm (neden, çözüm)", "ulaşıldı ama çözemedim (neden, denenenler)" ya da "ulaşılamadı, çözemedim (neden, denenenler, sonraki adım)"; yeni çözümü `references/platform-notlari.md`ye yaz. Sessizce bırakma yok.


- **Codex model_not_found (2026-12-06):** `%LOCALAPPDATA%\OpenAI\Codex\bin\codex.exe` (0.130) `gpt-6.2-sol`'u "model is not supported when using Codex with a ChatGPT account" ile reddetti; Appx paketindeki `%PROGRAMFILES%\WindowsApps\OpenAI.Codex_*\app\resources\codex.exe` (0.173) aynı modeli kabul etti. Çözüm: her zaman en yeni `--version`'lı ikiliyi kullan. `service_tier` "default" ve "flex" ikisi de 400 verdi: komutta service_tier verme.

- **Codex ikili seçimi (2026-12-06, doğrulandı):** `kesif.ikili_coz` Appx paketindeki `codex.exe` dahil tüm adayları `--version` ile sürümler ve en yükseğini seçer (kesif çıktısı: codex 0.173.0; eski LOCALAPPDATA kopyası 0.130 `gpt-6.2-sol`'u reddeder). Elle yol sabitleme; her koşuda `ork kesif` ile doğrula.
- **Model güncelliği (2026-12-06):** Rol adı (sol, astra, terra, luna, neon, opus, sonnet, haiku...) çağrıda ailenin ERİŞİLEBİLİR en yeni nesline çözülür (`Veri.roller`, `secici.en_yeni_surum_suz`); eski nesil yalnız en yenisi erişilemezken yedektir. Canlı kaynaklar: Codex `models_cache.json` (gizli olmayan slug'lar), `agy models`, Claude takma adları; `ork kesif` çıktısında `MODEL YENİ` (kayıtta olmayan daha yeni slug) ve `MODEL ERİŞİLEMİYOR` satırları. Kontrol 2026-12-06: Codex astra 6.2, sol 6.2, terra 6.1, luna 6; Claude opus/sonnet/haiku 5.5; agy neon, carbon, hydrogen (Gemini 4), argon agy listesinde yok ve resmî kaynakta kullanımdan kalkıyor (15 Aralık 2026'dan sonra carbon'a yönlenir).

- **Codex sıfırlama hakkı (6 Ara 2026):** Haftalık limiti açar, 5 saatlik pencereyi açmaz. Sıfırlamadan önce `ork kota` ile 5s penceresine bak; doluysa yarım işi Claude Sonnet devralır, sıradaki işler pencere açılışına kuyruklanır.


## 9. Claude API kredisi (claude_api)

Max (100 USD) ve Ultra (200 USD) planları ayda API kredisi verir. Kredi tek bir Konsol kuruluşuna bağlanır; o kuruluştaki TÜM anahtarlar tek bakiyeden harcar, kart gerekmez, devretmez, dönem sonunda söner; önce dahil kredi, sonra satın alınmış bakiye harcanır. Kredi bitince (satın alınmış bakiye ya da otomatik yükleme yoksa) istekler "Your credit balance is too low to access the Anthropic API" hatasıyla durur; abonelikten ASLA düşmez. Orkestra bu krediyi `claude_api` havuzuyla kullanır: **Claude modeli seçilince iş ÖNCE API kredisiyle, kredi bitince ya da anahtar yoksa aynı modelle Claude aboneliğiyle (Agent) yürür.**

**Kapsam.** Kredi YALNIZ Messages/Batches API, Agent SDK, Managed Agents ve kullanıcının KENDİ çalıştırdığı, bağlı kuruluşun API anahtarıyla yürüyen `claude -p` için geçer. İnteraktif Claude Code, IDE/masaüstü uygulaması ve Agent aracı (abonelik oturumu) için GEÇMEZ. Claude Code `ANTHROPIC_API_KEY` ortam değişkenini aboneliğe tercih eder: bu yüzden anahtar küresel `ANTHROPIC_API_KEY` olarak ASLA kullanılmaz (interaktif Claude Code API faturasına geçerdi; `ork kontrol` küresel ayar görürse UYARI verir). Anahtar `ORKESTRA_CLAUDE_API_KEY` adıyla tutulur ve yalnız bu havuzun çocuk sürecine `ANTHROPIC_API_KEY` olarak verilir; diğer bütün alt süreçlerden (agy, Codex, test yargıcı) `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN` ve `ORKESTRA_CLAUDE_API_KEY` temizlenir.

**Kurulum (kullanıcı yapar; anahtar değeri hiçbir dosyaya, sohbete ya da koda yazılmaz).**
1. claude.ai → Ayarlar → Faturalama → API kredisi → Kuruluşu bağla (kredi tek bir Konsol kuruluşuna bağlanır).
2. Konsol → API anahtarları → o kuruluşta kişisel anahtar oluştur (değer yalnız bir kez görünür). Bitiş tarihi verdiysen not et.
3. Anahtarı kendi terminalinde kullanıcı ortam değişkeni `ORKESTRA_CLAUDE_API_KEY` olarak kaydet (PowerShell: `[Environment]::SetEnvironmentVariable("ORKESTRA_CLAUDE_API_KEY", "<anahtar>", "User")`), tüm terminal ve oturumları yeniden aç.
4. `~/.orkestra/kullanici-kurallari.json` içine `claude_api` bölümünü ekle (örnek: `data/kullanici-kurallari.ornek.json`): `acik: true`, `aylik_kredi_usd` (200), `dongu_baslangic_gunu` (1-28; kredi döneminin başladığı gün), `anahtar_bitis_tarihi` (düz tarih, gizli değil; 7 gün kala `ork kota` ve `ork sec` uyarı satırı basar).
5. Doğrula: `ork claude-api durum`, `ork kota` (satır: `Claude API kredisi: ≈$X kalan / $200 (tahmin), dönem sonu <tarih>, anahtar: var`), `ork kontrol` (UYARI satırları). Kalan TAHMİNDİR: ilk canlı çağrıdan sonra Konsol bakiyesini görüp `ork claude-api defter --kalan <USD>` ile eşitle.

**Çalışma.**
- Platform ve havuz kayıtları kullanıcı kuralı açıkken bellekte, Claude platformunun erişim listesinden türetilir (aynı katalog, kesin kimlik; platformlar.json'a yazılmaz; Fable ve yasaklı hatlar yansımaz). Havuz penceresi `ay` (kredi dönemi, UTC gün sınırı), `K_p` = aylık kredi (USD-e), okuyucu `claude_api_defter` (ağ ve model yok).
- Sıralama dış havuz gibidir (tempo ÖNDE/GERİDE) ve Claude aboneliğinden (katman 3) ÖNCE gelir; Claude kullan-ya-da-kaybet kayması bu havuza uygulanmaz. Kalite kümesi ve Q değişmez, yalnız yol seçilir. Gizlilik, veri sınıfı, taban ve Fable yasağı aynen geçerli; aynı Anthropic sağlayıcısı olduğu için `saglik`/`gizli` veri host sağlayıcı gibi işlenir (`host_esdeger`).
- Yalnız araçsız metin işi: düzenleme, görsel/ses/video/pdf girdisi, web araması ve Codex/agy host'u aday dışıdır (abonelikte kalır).
- Yürütücü: `claude -p --bare --model <kesin kimlik> --output-format json --max-budget-usd <tavan> --no-session-persistence --permission-prompts none --tools "" [--effort <e>]`, istem stdin'den. `--bare` OAuth ve keychain okumaz: çağrı abonelikten düşemez. Bayrakların hepsi yerel `claude --help` ile doğrulanır (2.1.332); yardımda eksik zorunlu bayrak varsa çağrı yapılmaz, iş abonelikte yürür. `--max-turns` yardımda görünmez ama ikilide tanımlıdır: yalnız kullanıcı kuralı `claude_api.max_tur` verirse eklenir. `--fallback-model` asla kullanılmaz (sessiz kalite düşüşü).
- Bütçe: iş tahmini kalan krediyi aşıyorsa (ya da kalan `dusuk_kalan_usd` = 3 USD altındayken tahminin 2 katı kalanı aşıyorsa) API'ye hiç gidilmez, doğrudan abonelik (yarım işte çift ödeme olmasın, ucuz modele düşülmez). `--max-budget-usd` = min(kalan, max(tahmin × 3, 0.5)); eşzamanlı işlerin bütçesi rezerve edilir. Eşzamanlılık `paralel` (varsayılan 2; düşük API katmanında 429 sıktır).
- Defter `~/.orkestra/claude_api_defter.json` (korunan dosya, `ork temizle` silmez): dönem başlangıcı, dönem harcaması, son hata, tükenme/kilit, iş kayıtları. Dönem değişince harcama sıfırlanır. `ork claude-api defter --kalan USD` Konsol bakiyesine eşitler, `--kilit-ac` kilidi açar.
- Düşüş: `ork suru calistir` özetinde parça `abonelik_gerek` durumuyla (`sayac.abonelik_gerek`) ve `claude_isleri[]` altında hazır Agent satırıyla (aynı model ve efor) döner; lider aynı turda Agent ile sürdürür. Tek iş için `ork claude-api calistir` çıkış 6 verir. Aynı iş (`is_id:parça`) API'de ikinci kez ücretlenmez, abonelik işaretli parça `--devam`da API'ye dönmez, ücretli denemenin kısmi çıktısı atılır. claude-api parçaları dalga arası (R17) başka havuza yönlendirilmez.

**Hata sınıfları.**

| Belirti | Sınıf | Davranış |
|---|---|---|
| "credit balance is too low" (400/402) | kredi_bitti | havuz dönem sonuna ya da 24 saate (hangisi önceyse) kilitlenir; iş abonelikte; yeniden deneme yok |
| 401/403, "invalid x-api-key", "Not logged in", "disabled organization" | anahtar | 24 saat kilit, iş abonelikte; yeni anahtarı yaz, `ork claude-api defter --kilit-ac` |
| 429 | hiz | Retry-After'a uy (yoksa 30 sn), en çok 2 yeniden deneme; kilit yok; tükenirse yalnız o iş abonelikte |
| 529, 5xx, ağ | yuk, ag | kısa bekleme ve en çok 1-2 yeniden deneme; kilit yok; sonra yalnız o iş abonelikte |
| `error_max_budget_usd` | butce | ücret deftere yazılır; iş abonelikte |
| zaman aşımı | ag | ücret belirsiz: tahmin harcanmış sayılır; yeniden deneme yok |
| model/bayrak reddi, boş çıktı | model, bayrak, bos_cikti | iş abonelikte; havuz kapanmaz |

**Kapatma.** `claude_api.acik: false` (varsayılan; bölümü silmek de aynı) ya da ortam değişkenini sil: havuz kapanır, iş akışı eskisi gibi sürer. Kart, otomatik yükleme ve ek ücret kurulumu yoktur; "ek ücret yasağı" geçerlidir: kredi bitince ödeme yoluna geçilmez. Anahtarı iptal etmek için Konsol'dan sil. Bu bölüm yazıldığında gerçek API çağrısı denenmedi: ilk canlı çağrıda kredi düşüşünü Konsol'dan teyit et.
- **Codex görsel üretimi, Windows (08.12.2026):** PATH'te codex yok; güncel ikili `C:\Program Files\WindowsApps\OpenAI.Codex_<sürüm>\app\resources\codex.exe` (Python glob WindowsApps'i göremez, yolu PowerShell ile bul). `AppData\Local\OpenAI\Codex\bin\codex.exe` eski ikilidir ve gpt-6.2-sol'u 'ChatGPT hesabında desteklenmiyor' diye reddeder. Görsel: `codex exec -C <iş> --skip-git-repo-check -s read-only -c model_reasoning_effort="low" <istem>`, stdin kapalı; çıktı `~/.codex/generated_images/<oturum>/exec-*.png`. Görsel başına yaklaşık %1 haftalık + %2 5 saatlik Codex kotası, ~95 sn.
- **Codex "sessiz ölüm", Windows (13.12.2026):** Günlükte yalnız SessionStart kancaları, çıktı dosyası yok, çıkış 1: neden eski ikili. `AppData\Local\OpenAI\Codex\bin\codex.exe` (v0.130.0-alpha.5) `gpt-6.1-sol` için "model not supported when using Codex with a ChatGPT account" döner ve modeller önbelleğinde `max` değerini çözemez. Çözüm: güncel ikili `C:\Program Files\WindowsApps\OpenAI.Codex_<sürüm>\app\resources\codex.exe` (sürümü PowerShell `Get-ChildItem ... -Filter 'OpenAI.Codex_*'` ile bul). Ek: git deposu dışında `--skip-git-repo-check` şart (yoksa "Not inside a trusted directory" ile hemen çıkar); komutu `&`/`nohup` olmadan doğrudan arka plan görevi olarak ver.

- **Codex `-s read-only` (Windows, 13.12.2026):** dosyaları okuyamadı ("listeye erişilemedi"; boşluklu/Türkçe yol, sandbox). Çözüm: içeriği briefe tam metin göm ve "dosya ve komut erişimin YOK" yaz; yazma gereken işte `-s workspace-write` + `windows.sandbox="elevated"` çalışıyor.
- **Codex kota okuması bayat olabilir, Windows (14.12.2026):** `ork kota` codex_plus 5 saatlik pencereyi kalan %18 gösterirken sürü işleri "çıkış 1 (kota)" ile döndü; güncel ikiliyle küçük `codex exec ... "Sadece tamam yaz."` denemesi gerçek durumu verdi: "You've hit your usage limit ... try again at 9:37 AM". Çözüm: kota hatasında önce bu denemeyle kesin açılış saatini oku, sonra o saate kadar bekle ya da izinli başka havuza geç. Ayrıca gizlilik süzgeci derleme brief'indeki dergi örneği "Ad Soyad: Çalışma dizaynı" satırına takıldı; e-posta ve "Ad Soyad:" etiketi maskelenince (yerel `araclar.tara` temiz) geçti.


## 10. Hız kipi kapısı (2026-12-14)

Kullanıcı onaylamadıkça hiçbir işte, alt ajanda ya da işçide hız kipi açılmaz; limit yanlışlıkla hızlı bitmesin. Hız kipi = Claude `/fast`, ayarlarda `fastMode`, oturum aracı `set_session_fast_mode`, `claude -p --settings '{"fastMode": true}'`; Codex `-c service_tier="priority"` ya da yapılandırmada hızlı katman. Orkestra bunları kodla da vermez (`service_tier_temizle_*`).

1. **Kendiliğinden yok:** seçici, brief, sürü planı, Workflow `agent()` ve lider hız kipini açmaz. "Hızlı yap", "çabuk bitir" hız kipi demek değildir; bunlar kısa efor ya da küçük kapsam sayılır, hız kipi için ayrıca sorulur.
2. **İstese bile teyit:** Kullanıcı açıkça "hız kipini aç" dese de açmadan önce tek soru sor ve yanıtı bekle (kullanıcı yokken soru ertelenir, açılmaz). Soru kalıbı:
   > ❓❓❓ Hız kipini <hangi iş ve platform> için açayım mı? Doğru anladığım: <isteğin tek cümlesi>. Hız kipi yanıtı yaklaşık 2x hızlı verir ama <Claude: yalnız kullanım kredisinden gider, abonelik limitine dahil değil | Codex: haftalık kotayı daha hızlı yakar>; şu an <güncel kalan kota>. Evet dersen yalnız bu iş için açar, bitince kapatırım; hayır dersen kapalı kalır. Önerim: <evet ya da hayır, gerekçe>.
3. **Evet sonrası:** kapsam yalnız o iş; açan komutu ve zamanı bildir, iş bitince kapat (Claude: `/fast` kapat ya da `set_session_fast_mode` kapalı; Codex: tek çağrılık `-c` bayrağıdır, yapılandırmaya yazma). Alt ajan devralması belgelenmemiştir: Claude'da açıkken alt ajan açacaksan bunu söyle.
4. **Kontrol:** orkestra işine başlarken oturumun `fastMode` durumuna bak (`get_session`: `state`); onaysız açık görürsen kullanıcıya bildir ve kapatmayı öner.
5. **Sessiz yok:** hata, kota ya da yavaşlık hız kipini açma gerekçesi sayılmaz; yavaşsa seçici alt efor ya da başka havuz önerir, hız kipini değil.
