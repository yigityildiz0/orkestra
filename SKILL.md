---
name: orkestra
description: "Alt ajan, paralel, uzun ya da görsel/video/ses işinde devreye gir: model, efor ve platformu önce kaliteye, sonra kota kapasitesine göre seçer; işi böler, brief yazar, doğrulatır. Routes multi-step and sub-agent work across Claude, Codex, Gemini and free/local pools by quality first, then quota."
when_to_use: "alt ajan, paralel iş, büyük okuma/yazma/çeviri, görsel/video/ses işi, 'hangi model', 'kota', 'Codex'e yaptır', 'Claude harcama', 'en iyisiyle yap', 'orkestra güncelle'"
argument-hint: "[görev | kota | hafif | ultra | neden <model> <sınıf> | rol <rol> <sınıf> | aç | kapat | guncelle [kip]]"
---

Argüman: "$ARGUMENTS"

# Orkestra

Lider (bu oturumun modeli) planlar, böler, seçiciye model seçtirir, brief yazar, çıktıyı doğrular. İlke: **önce kalite, sonra kapasite**. Kota baskısı Q'yu düşürmez; kota bolluğu büyük model seçtirmez.

Bu metinde **`ORK`** = `python -I "${CLAUDE_SKILL_DIR}/scripts/ork.py"`. Betiği her zaman bu mutlak yolla çağır; çalışma dizini proje klasörüdür, skill klasörü değil.

## Anahtarlar

Argümanın ilk sözcüğüne göre:

| İlk sözcük | Ne olur |
|---|---|
| boş, `kota` | Kotayı oku (`ORK kota`): kalan yüzde, sıfırlama, alt sayaçlar, `TAHMİN` |
| `guncelle`, `güncelle`, `update` | `references/guncelle.md` (kip: `hizli`, `tam`, `platform`, `platform-ekle <ad>`, `model <ad>`, `uygula --web`, `--kuru`). Her kip (platform hariç) araştırma planı verir; sonuç `uygula --web` |
| `hafif` / `ultra` | Görevi bu kipte yürüt (hafif: Q'yu karşılayan en ucuz, ≤ 2 işçi; ultra: üst kademe serbest, farklı aile doğrular; Q, taban, gizlilik aynı) |
| `neden <model> <sınıf>` | Seçim ya da eleme dökümü (`ORK neden`) |
| `rol <rol> <sınıf>` | Yardımcı rol için model (`ORK rol`) |
| `plan` | Hafta planı (`ORK plan`) |
| `aç` / `kapat` | Bu oturumda her esaslı işi orkestrayla yürüt / bırak |
| başka her şey | Görev: aşağıdaki akış |

`/orkestra-guncelle [kip]` aynı akışı çağırır. Sözlü yönlendirme de geçerli: "4 ajan çalıştır" (işçi sayısı), "bunu Codex'e yaptır" (`--zorla`), "Claude harcama" (hafif), "en iyisiyle yap" (ultra).

## Öncelik (çelişkide üstteki geçer)

1. Kullanıcının bu konuşmadaki açık isteği (model, platform, işçi sayısı, kip). Yasağı ve gizliliği geçemez; taban yalnız SOR T1 yanıtında kullanıcının açık sözüyle delinir (`bu_is` ya da `sifirlanana_kadar:<havuz>`).
2. Kullanıcı kuralları: kişisel `kullanici-kurallari.json` (yasak aileler, tabanlar, rezervler, `havuz_alan_kisiti`, `alan_aile`, sabit alan kuralları, ek ücret yasağı, bedava istisna).
3. Proje kuralı: çalışma dizininden yukarı aranan `.orkestra.json` (okunamazsa hata, sessiz geçme yok).
4. Seçici: `data/` + `references/algoritma.md`.
5. Lider kararı: seçiciyi gerekçeyle geçersiz kılabilir; gerekçe satırına `LİDER KARARI: ...` yazar.

## Değişmezler

- **Maliyet önce:** işi kalite kümesinde en ucuza yapan seçilir (görev başı maliyet); daha zeki ama ucuz model "fazla zekâ" diye elenmez. Şef tavanı (R16) kişisel kuralla kapatılır (`sef_tavani.acik=false`; açıksa `--sef rol:efor`, aşımda SOR T6).
- **Q taban, tavan değil.** Kabul edilen çıktı Q'yu karşılayan modelden ya da tam dış kanıttan (kanıtlı kaskad) geçer.
- **Ucuz işçi** (Haiku, Luna, Terra) dar parçada B3 brif ve kapıyla çalışır (`ORK kapi --tur arastirma|sayim|sema|kapsam`); doğrulayıcı kapı ya da en az bir kademe üst model. Klinik, sentez, esaslı kod ve doğrulayıcı rolünde asla (`is-turleri.md`).
- **Ölçüm olmadan üstünlük yok.** Alan ölçümü olmayan aday, ölçülen aday varken kalite kümesine girmez.
- **Tabanlar kalan yüzdedir** (`tabanlar`; 0 ise soru yok); sıfır üstü taban yalnız SOR T1 ile delinir (`algoritma.md` 8), kullanıcı yoksa delinmez. Okunamayan havuz öne geçmez.
- **Claude limiti en değerlisi:** kalanı azaldıkça önce efor düşer (Q korunur), sonra iş dış havuza kayar; Claude-üstün işte Claude sürer.
- **Dış platform erişim hatası:** hatayı sınıfla, iki çözüm dene, gerekirse havuz değiştir ve sonucu bildir. Adımlar: `references/platform-notlari.md`.
- **Dış işçi Claude alt ajanına sarılmaz** (kotayı boşa yakar).
- **Yasak** sağlayıcı/hat düzeyindedir, gelecek sürümler dahil; yeni hat (`onay_bekliyor`) seçilemez.
- **Önce sor** (`once_sor`): hat otomatik seçilmez, gerekliyse SOR T7. Ek ücret, yayın, gizlilik dışı gönderim asla kendiliğinden onaylanmaz; kullanıcı yokken (`ORK yok ac`) soru ERTELENİR (çıkış 5).
- **Gizlilik fail-closed:** veri sınıfı belirtilmemişse `bilinmiyor`; kamu ve dış havuzlar (bedava API; istemi ürün iyileştirmede kullanan platform, ör. agy) yalnız `genel` veride. `saglik`/`gizli` veri yalnız host ve yerelde; başka sağlayıcıya yalnız bu konuşmadaki açık onayla (`--dis-onay`). Elle yol önerileri de süzgeçten geçer; ayrıntı `references/gizlilik.md`.
- **Kimlik:** metin rol adı kullanır (Opus, Sol, Neon...); rol, ailenin ERİŞİLEBİLİR en yeni sürümüdür. CLI'a seçicinin **kesin kimliği** gider, çıplak rol adı asla; katalogda yoksa ya da reddedilirse dur.
- **Claude istisnası:** Agent yalnız takma ad alır (`opus`, `sonnet`, `haiku`; ailenin en son sürümüne çözülür); kesin kimliği `ORK olc kaydet`e yaz. Workflow `agent()`ında da `model` + `effort` açık ver (yoksa ana model miras). Araştırma, tarama, doğrulama ve kod okuma işçisi Opus olmaz: Sonnet ya da Haiku (brief ayrıntısı: `brief-rehberi.md`). Akış başında aşama başına model ve eforu kullanıcıya tek satırda bildir.
- **Efor her çağrıda açık yazılır** Zekâ yetmiyorsa eforu değil modeli yükselt. Claude kotası kıymetli: eşit kalitede Codex (agy yalnız video/ses), Claude içinde önce Sonnet/Haiku, Opus yalnız zor/kritikte. Ciddi zor işte (`--ciddi`) Opus kapısı: ölçülü eşdeğer yoksa Opus ≥ high. max yalnız ultra, `--zorla` ya da doğrudan ölçülmüş kazanç > δ; yaratıcı işte taban high.
- **Kota okuma** model çağırmaz, yalnız lider, 10 dk önbellek. 45 dk'dan eski, penceresi dolmuş ya da 429 sonrası sıfır ölçüm `bilinmiyor`dur: onunla paralel iş açma, teslim rezervini koru.
- Ek ücretli servis, kart, hesap açma yok (bedava ya da kredili istisna hariç; anahtarlar yalnız ortam değişkeninde). **Claude API kredisi** (`claude_api.acik`): önce `claude -p` + API anahtarı, kredi bitince aynı model abonelikte (çıkış 6; `platform-notlari.md` 9).

## Ne zaman devreye girer

Alt ajanlı, paralel, uzun ya da görsel/video/ses işinde çağrılmasa da devreye girer. Küçük iş: lider yapar.

## Akış

Çalışma döngüsü (`references/calisma-dongusu.md`) her işte geçerlidir. Orkestra adımları:

1. **Sınıfla:** `sinif` (mekanik, basit, arastirma, normal, kod, zor, kritik; belirsizse bir üst), `alan` + `alt_alan`, `kipler`, `veri` (genel, kisisel, gizli, saglik, bilinmiyor), boyut, düzenleme var mı, süre bütçesi. Geçerli adlar: `ORK alanlar`. Alan sınıf değildir: klinik ve finans/hukuk alt alanı ayrı taban koymaz, genel sinyal taşır (`olgu_riski` + `alan_uzmanligi`; dış kanıt yoksa `test_yok`) ve sınıfı rubrik belirler. Dış kanıt varsa söyle (`--dis-kanit`, `--dogrulayici-var`): iş ucuzlar; yoksa zora çıkar. Deterministik araç çözüyorsa model yok.
2. **Kota oku:** Claude kalanı (100 - percentUsed; yalnız görünen pencereler) `get_usage` aracıyla (`ToolSearch select:mcp__ccd_session_mgmt__get_usage`); yoksa durum satırı gözlemi (`ORK kota`); yoksa kullanıcıdan `/usage` yüzdeleri, yoksa "bilinmiyor".
3. **Seç:** (uygun skill/MCP/CLI varsa önce o) `ORK sec --sinif <s> --alan <a> --alt-alan <aa> --veri <v> --claude hafta=<kalan>[,5s=<kalan>] [...]` (`ORK sec -h`); çok parçalı işte `--plan`. Çıktı: seçim, gerekçe, `ÇAĞRI`, `OLC_TASLAK`, doğrulayıcı, `NOT`. **`durum=sor`** ya da onay gerekli (çıkış 4; T0-T8: `algoritma.md` 8) gelirse tek soru sor, yanıtsız ilerleme; yanıt `--sor-yanit <kod>`. **`bekle`/`ertelendi`** (çıkış 5): en erken açılışı ya da bekleyen soruyu söyle.
4. **Böl:** iş türünün kartı `references/is-turleri.md`. Bağımsız iş paralel, bağımlı zincir sıralı; `--parca N` planına uy.
5. **Brief:** önce hedef modelin satırını `references/model-profilleri.md`'den oku, sonra `references/brief-rehberi.md` şablonu ve adaptör (`references/aile-promptlama.md`). `ORK brief --rol <hedef> --efor <efor> [--hafif]` şablonu doldurur; aile cümleleri yalnız yeterli kanıtla eklenir. **Rol ayrımı:** inşa eden ve hata bulan AYRI ajan (şablon: `model-profilleri.md` §5).
6. **Yürüt:** Claude işçisi = Agent (takma ad + `effort`, satır hazır); dış işçiler (Codex, bedava API, agy açıksa) tek Bash'te `ORK suru calistir`; agy kapalıysa hazır komut + elle köprü. Tuzaklar: `references/platform-notlari.md`.
- **Kontrol noktaları:** ortada, sonda, alt ajan/parça öncesi kota+kalite+hata yokla; kalanda model/efor/platform değiştir (`references/suru.md`).
7. **Doğrula:** dış kanıt (test, şema, tip, bağlantı/DOI sorgusu) > farklı aile + farklı kanıt > farklı aile LLM > aynı aile farklı model (zayıf doğrulama, çıktıda işaretli); öz-denetim sayılmaz. `DIŞ KANIT ZORUNLU` varsa dış kanıtsız teslim etme. Her işçi dönüşünde `ORK olc kaydet --taslak '<OLC_TASLAK>' --durum ok ...` (zorunlu; token ve süre ile).
8. **Bildir:** başta `orkestra: <sınıf> -> <rol@efor> (<platform>), N işçi`; sonda zorunlu **işçi dökümü** `platform | model kesin sürüm | efor | adet | amaç | sonuç`. İlerleme: `ORK devam --is <is_id>`.
9. **Kesinti:** `ORK devam` yarım işleri gösterir; `ORK suru calistir --devam <is_id>` kalanları yürütür (otomatik başlatma yok; `suru.md`).
10. **Geri bildirim:** kullanıcı Orkestra hakkında yeni/değişen istek söylerse lider kişisel defteri (`defter.yol`, yoksa atla) tarihli satırla günceller.

## Çok ajanlı iş (ince lider)

Lider planlar ve doğrular; ağır okuma/yazma dış işçide: böl, parça başına sınıfla, tek `ORK sec --plan parcalar.json --suru-plani suru.json`, tek Bash `ORK suru calistir --plan suru.json` (Claude parçaları aynı turda Agent ile), yalnız özet JSON'u oku, "Claude tasarrufu" bildir. Adımlar: `suru.md` 0, örnek: `is-turleri.md` 14, gece işi: `suru.md` 8.

## Kapasite

`references/algoritma.md` §§5–8. Zor işte eleştirmen üretenden ayrıdır (`suru.md` §3).

## Özel alanlar

- **Sabit alan kuralı** (`sabit_kurallar`, ör. görsel üretim) seçicinin önündedir; havuzu kapalıysa düşüş elle yollara gider, daha zayıf modele değil. Görselde metni modele çizdirme: metinsiz üret, yazıyı lider ekler; her görseli açıp bak.
- **Video/ses:** bu kipleri alan aile ya da ön işleme hattı (kare + yerel döküm + metin modeli); yol yoksa "yapılamaz" de. Hat seçimi: `references/medya.md`.
- **Alan öncelikleri:** `references/alanlar.md`.

## Kurulum ve güncelleme

`ORK kur` menü komutunu ve kişisel dosyaları (`~/.orkestra`) kurar; kişisel dosya yoksa seçici örnek veriyle çalışmaz. Ölçüm, yeni model, yama ve yayın öncesi `ORK disa-aktar --kuru`: `references/guncelle.md`.

## Dosya haritası

`references/*.md`: algoritma, guncelle, brief-rehberi, aile-promptlama, model-profilleri, is-turleri, suru, alanlar, medya, platform-notlari, gizlilik, kaynaklar, harici-inceleme. Veri: `data/*.json`; kişisel `~/.orkestra/`.

Sınama: `ORK kontrol`. Kaynak koruma: `ORK temizle` (kuru). Durumu tabloyla göster.

Kaynak mantık: Avenox (MIT)
