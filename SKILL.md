---
name: orkestra
description: "Alt ajan, paralel, uzun ya da görsel/video/ses işinde devreye gir: model, efor ve platformu önce kaliteye, sonra kota kapasitesine göre seçer; işi böler, brief yazar, doğrulatır. Routes multi-step and sub-agent work across Claude, Codex, Gemini and free/local pools by quality first, then quota."
when_to_use: "alt ajan, paralel iş, büyük okuma/yazma/çeviri, görsel/video/ses işi, 'hangi model', 'kota', 'Codex'e yaptır', 'Claude harcama', 'en iyisiyle yap', 'orkestra güncelle'"
argument-hint: "[görev | kota | hafif | ultra | neden <model> <sınıf> | rol <rol> <sınıf> | aç | kapat | guncelle [kip]]"
---

Argüman: "$ARGUMENTS"

# Orkestra

Lider (oturumun modeli) planlar, böler, seçiciye model seçtirir, brief yazar, çıktıyı doğrular. İlke: **önce kalite, sonra kapasite**: kota baskısı Q'yu düşürmez, bolluk büyük model seçtirmez.

Bu metinde **`ORK`** = `python -I "${CLAUDE_SKILL_DIR}/scripts/ork.py"`. Betiği her zaman bu mutlak yolla çağır.

## Anahtarlar

Argümanın ilk sözcüğüne göre:

| İlk sözcük | Ne olur |
|---|---|
| boş, `kota` | Kotayı oku (`ORK kota`): kalan yüzde, sıfırlama, alt sayaçlar, `TAHMİN` |
| `guncelle`, `güncelle`, `update` | `references/guncelle.md` (`hizli`/`tam`/`platform`/`platform-ekle`/`model`/`uygula --web`) |
| `hafif` / `ultra` | Görevi bu kipte yürüt (hafif: Q'yu karşılayan en ucuz, ≤ 2 işçi; ultra: üst kademe serbest, farklı aile doğrular; Q, taban, gizlilik aynı) |
| `neden <model> <sınıf>` | Seçim ya da eleme dökümü (`ORK neden`) |
| `rol <rol> <sınıf>` | Yardımcı rol için model (`ORK rol`) |
| `plan` | Hafta planı (`ORK plan`) |
| `aç` / `kapat` | Bu oturumda her esaslı işi orkestrayla yürüt / bırak |
| başka her şey | Görev: aşağıdaki akış |

`/orkestra-guncelle [kip]` aynı akışı çağırır. Sözlü yönlendirme geçerli: "4 ajan çalıştır", "bunu Codex'e yaptır" (`--zorla`).

## Öncelik (çelişkide üstteki geçer)

1. Kullanıcının bu konuşmadaki açık isteği (model, platform, işçi sayısı, kip). Yasağı, gizliliği geçemez; taban yalnız SOR T1 yanıtında kullanıcının açık sözüyle delinir.
2. Kullanıcı kuralları: kişisel `kullanici-kurallari.json` (yasak, taban, rezerv, sabit alan).
3. Proje kuralı: çalışma dizininden yukarı aranan `.orkestra.json` (okunamazsa hata).
4. Seçici: `data/` + `references/algoritma.md`.
5. Lider kararı: seçiciyi gerekçeyle geçersiz kılabilir; gerekçe satırına `LİDER KARARI: ...` yazar.

## Değişmezler

- **Beklenen maliyet:** tek denklem: kota fiyatı × görev maliyeti + hata riski × bedeli (`algoritma.md` §2-3).
- **Q taban, tavan değil.** Kabul edilen çıktı Q'yu karşılayan modelden ya da tam dış kanıttan (kanıtlı kaskad) geçer.
- **Ucuz işçi** (Haiku, Luna, Terra) dar parçada B3 brif ve kapıyla çalışır (`ORK kapi --tur arastirma|sayim|sema|kapsam`); doğrulayıcı kapı ya da en az bir kademe üst model. Klinik, sentez, esaslı kod, doğrulayıcıda asla (`is-turleri.md`).
- **Ölçüm olmadan üstünlük yok.** Alan ölçümü olmayan aday, ölçülen aday varken kalite kümesine girmez.
- **Tabanlar kalan yüzdedir** (`tabanlar`; 0 ise soru yok); sıfır üstü taban yalnız SOR T1 ile delinir (`algoritma.md` 8), kullanıcı yoksa delinmez.
- **Claude limiti en değerlisi:** azaldıkça önce efor/model küçülür (Q korunur), sonra iş dış havuza kayar.
- **Sessiz devir yok (fallback):** model reddederse eski/zayıfa geçme: istemi sadeleştir, AYNI modelle bir kez dene, olmazsa bildir; `--fallback-model` yok (`platform-notlari.md` §1).
- **Dış platform erişim hatası:** sınıfla, iki çözüm dene, gerekirse havuz değiştir, bildir (`platform-notlari.md`).
- **Uzun bekleme:** açılış > `bekle_esik_dk` (kişisel 120 dk) ise sessiz BEKLE yok, SOR T5 (`algoritma.md` §8).
- **Dış işçi Claude alt ajanına sarılmaz.**
- **CLI yerleşik `/goal`, `/swarm`, `/boost` vb.** seçicinin yerine geçmez; zarfsız açılmaz (`suru.md` §8).
- **Hız kipi kapalı:** Claude `/fast` ve Codex `service_tier=priority` (yeni adı `fast`, `/ultrafast`) kendiliğinden açılmaz; istense bile gerekçeli teyit al (`platform-notlari.md` Hız kipi kapısı).
- **Yasak** sağlayıcı/hat düzeyindedir, gelecek sürümler dahil; `yasak.kimlik` tek eski sürümü kapatır (ör. halefi çıkan sürüm); yeni hat (`onay_bekliyor`) seçilemez.
- **Önce sor** (`once_sor`): hat otomatik seçilmez, gerekliyse SOR T7. Ek ücret, yayın, gizlilik dışı gönderim onaysız olmaz; kullanıcı yokken (`ORK yok ac`) soru ERTELENİR (çıkış 5).
- **Gizlilik fail-closed:** veri sınıfı belirtilmemişse `bilinmiyor`; kamu ve dış havuzlar (bedava API; istemi ürün iyileştirmede kullanan platform, ör. agy) yalnız `genel` veride. `saglik`/`gizli` veri yalnız host ve yerelde; başka sağlayıcıya yalnız bu konuşmadaki açık onayla (`--dis-onay`). Ayrıntı: `references/gizlilik.md`.
- **Kimlik:** metin rol adı kullanır (Opus, Sol, Neon...); rol, ailenin ERİŞİLEBİLİR en yeni sürümüdür. CLI'a seçicinin **kesin kimliği** gider, çıplak rol adı asla; katalogda yoksa ya da reddedilirse dur.
- **Claude istisnası:** Agent yalnız `opus`/`sonnet`/`haiku` takma adı alır (en son sürüm); kesin kimlik `ORK olc kaydet`e. Workflow `agent()`ta `model`+`effort` açık ver. Okuma/tarama Sonnet ya da Haiku; tasarım, zor kod, sentez Opus olabilir (`brief-rehberi.md`).
- **Efor her çağrıda açık yazılır.** Zekâ yetmiyorsa modeli yükselt. Opus kapısı (`--ciddi`), max ve yaratıcı iş tabanı: `algoritma.md`.
- **Kota okuma** model çağırmaz, yalnız lider, 10 dk önbellek. 45 dk'dan eski, penceresi dolmuş ya da 429 sonrası sıfır ölçüm `bilinmiyor`dur: paralel iş açma, teslim rezervini koru.
- Kredili API kullanmadan önce `references/platform-notlari.md` §5a bölümünü oku.
- **Günlük kotalı dış havuz (`alt_ajan_katman: 0`, ücretsiz/kredili API):** dar işlerde (`mekanik`/`basit`/`arastirma`, sır/sağlık hariç) aboneliği korur; yoğunlukta yalnız denk kardeşe düşer (`platform-notlari.md` §5).
- Ek ücretli servis, kart, hesap açma yok (bedava ya da kredili istisna hariç; anahtarlar yalnız ortam değişkeninde). **Claude API kredisi** (`claude_api.acik`): önce `claude -p` + API anahtarı, kredi bitince aynı model abonelikte (`platform-notlari.md` 9).

## Ne zaman devreye girer

Alt ajanlı, paralel, uzun ya da görsel/video/ses işinde kendiliğinden. Küçük iş: lider yapar.

## Akış

Çalışma döngüsü (`references/calisma-dongusu.md`) her işte geçerlidir. Orkestra adımları:

1. **Sınıfla:** `sinif` (`mekanik`/`basit`/`arastirma`/`normal`/`kod`/`zor`/`kritik`; belirsizse bir üst), `alan`/`alt_alan`, `kipler`, `veri` (`genel`/`kisisel`/`gizli`/`saglik`/`bilinmiyor`), boyut, düzenleme, süre. Geçerli adlar: `ORK alanlar`; alt alan taban koymaz. Dış kanıt (`--dis-kanit`, `--dogrulayici-var`) işi ucuzlatır; deterministik araç yeterse model yok.
2. **Kota oku:** Claude kalanı (100 - percentUsed; yalnız görünen pencereler) `get_usage` aracıyla (`ToolSearch select:mcp__ccd_session_mgmt__get_usage`); yoksa durum satırı gözlemi (`ORK kota`); yoksa kullanıcıdan `/usage` yüzdeleri, yoksa "bilinmiyor".
3. **Seç:** (uygun skill/MCP/CLI varsa önce o) `ORK sec --sinif <s> --alan <a> --alt-alan <aa> --veri <v> --claude hafta=<kalan>[,5s=<kalan>] [...]` (`ORK sec -h`); çok parçalı işte `--plan`. Çıktı: seçim, gerekçe, `ÇAĞRI`, `OLC_TASLAK`, doğrulayıcı, `NOT`. **`durum=sor`** ya da onay gerekli (çıkış 4; T0-T8: `algoritma.md` 8) gelirse tek soru sor, yanıtsız ilerleme; yanıt `--sor-yanit <kod>`. **`bekle`/`ertelendi`** (çıkış 5): en erken açılışı ya da bekleyen soruyu söyle.
4. **Böl:** iş türünün kartı `references/is-turleri.md`. Bağımsız iş paralel, bağımlı zincir sıralı; `--parca N` planına uy.
5. **Brief:** önce hedef modelin satırını `references/model-profilleri.md`'den oku, sonra `references/brief-rehberi.md` şablonu ve adaptör (`references/aile-promptlama.md`). `ORK brief --rol <hedef> --efor <efor> [--hafif]` şablonu doldurur; aile cümleleri yalnız yeterli kanıtla eklenir. **Rol ayrımı:** inşa eden ve hata bulan AYRI ajan (şablon: `model-profilleri.md` §5).
6. **Yürüt:** Claude işçisi = Agent (takma ad + `effort`, satır hazır); dış işçiler (Codex, günlük-kotalı API, agy açıksa) tek Bash'te `ORK suru calistir`; agy kapalıysa hazır komut + elle köprü. Taktik ve tuzaklar: `references/platform-notlari.md`.
- **Kontrol noktaları:** ortada, sonda, alt ajan/parça öncesi kota+kalite+hata yokla; kalanda model/efor/platform değiştir (`references/suru.md`).
7. **Doğrula:** dış kanıt (test, şema, tip, bağlantı/DOI sorgusu) > farklı aile + farklı kanıt > farklı aile LLM > aynı aile farklı model (zayıf doğrulama, çıktıda işaretli); öz-denetim sayılmaz. `DIŞ KANIT ZORUNLU` varsa dış kanıtsız teslim etme. Her işçi dönüşünde `ORK olc kaydet --taslak '<OLC_TASLAK>' --durum ok ...` (zorunlu; token ve süre ile).
8. **Bildir (şef yorumu):** başta `orkestra: <sınıf> -> <rol@efor> (<platform>), N işçi`. Alt ajan açıldığı anda **kadro tablosu** (`ajan | model@efor | platform | görev`) + tek cümle yorum; kadro değişince güncelle, sessiz ajan açma (`suru.md` Kadro bildirimi). Sonda zorunlu **işçi dökümü** (`suru.md`). İlerleme: `ORK devam --is <is_id>`.
9. **Kesinti ve yoklama (işten önce de):** `ORK devam` yarım, engelli, bekleyen işleri gösterir; havuzu açılanı `ORK suru calistir --devam <is_id>` sürdürür (otomatik başlatma yok; `suru.md`).
10. **Geri bildirim:** kullanıcı Orkestra hakkında yeni/değişen istek söylerse lider kişisel defteri (`defter.yol`, yoksa atla) tarihli satırla günceller.

## Çok ajanlı iş (ince lider)

Lider planlar ve doğrular; ağır okuma/yazma dış işçide: böl, parça başına sınıfla, tek `ORK sec --plan parcalar.json --suru-plani suru.json`, tek Bash `ORK suru calistir --plan suru.json` (Claude parçaları aynı turda Agent ile), yalnız özet JSON'u oku, "Claude tasarrufu" bildir. Adımlar: `suru.md` 0, örnek: `is-turleri.md` 14, gece işi: `suru.md` 8.

## Kapasite

`references/algoritma.md` §§5–8. Zor işte eleştirmen üretenden ayrıdır (`suru.md` §3).

## Özel alanlar

- **Sabit alan kuralı** (`sabit_kurallar`, ör. görsel üretim) seçicinin önündedir; havuzu kapalıysa düşüş elle yollara gider, daha zayıf modele değil. Görselde metni modele çizdirme: metinsiz üret, yazıyı lider ekler; her görseli açıp bak.
- **Video/ses:** bu kipleri alan aile ya da ön işleme hattı (kare, yerel döküm, metin modeli); yol yoksa yapılamaz de. Hat, ses analizi sırası (`ses.analiz_*`): `references/medya.md`.
- **Alan öncelikleri:** `references/alanlar.md`.
- **Kaynaklı soru-cevap** (büyük kaynak): işçi `nlm`; kart 15 `is-turleri.md`.

## Kurulum ve güncelleme

`ORK kur` komut/kişisel dosyaları (`~/.orkestra`) kurar (yoksa örnek veriyle çalışmaz). Güncelleme/yayın (`ORK disa-aktar --kuru`): `references/guncelle.md`.

## Dosya haritası

`references/*.md` (konu başına ayrıntı; adlar klasörde). Veri: `data/*.json`; kişisel `~/.orkestra/`.

Sınama: `ORK kontrol`. Kaynak koruma: `ORK temizle` (kuru). Durumu tabloyla göster. *(Avenox, MIT)*
