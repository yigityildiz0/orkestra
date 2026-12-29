---
name: orkestra
description: "Alt ajan, paralel, uzun ya da görsel/video/ses işinde devreye gir: model, efor ve platformu önce kaliteye, sonra kota kapasitesine göre seçer; işi böler, brief yazar, doğrulatır. Routes multi-step and sub-agent work across Claude, Codex, Gemini and free/local pools by quality first, then quota."
when_to_use: "alt ajan, paralel iş, büyük okuma/yazma/çeviri, görsel/video/ses işi, 'hangi model', 'kota', 'Codex'e yaptır', 'Claude harcama', 'en iyisiyle yap', 'orkestra güncelle'"
argument-hint: "[görev | kota | hafif | ultra | neden <model> <sınıf> | rol <rol> <sınıf> | aç | kapat | guncelle [kip | surum]]"
metadata:
  repository: "https://github.com/yigityildiz0/orkestra"
  version: "4.4.0"
---

Argüman: "$ARGUMENTS"

# Orkestra

Lider (oturumun modeli) planlar, böler, seçiciye model seçtirir, brief yazar, çıktıyı doğrular. İlke: **önce kalite, sonra kapasite**: kota baskısı Q'yu düşürmez, bolluk büyük model seçtirmez.

**`ORK`** = `python -I "${CLAUDE_SKILL_DIR}/scripts/ork.py"`; hep bu mutlak yolla çağır.

## Anahtarlar

İlk sözcüğe göre:

| İlk sözcük | Ne olur |
|---|---|
| boş, `kota` | Kotayı oku (`ORK kota`): kalan yüzde, sıfırlama, alt sayaçlar, `TAHMİN` |
| `guncelle`, `güncelle`, `update` | Model ve platform kaydı: `references/guncelle.md` (`hizli`/`tam`/`platform`/`platform-ekle`/`model`/`uygula --web`). Kip yoksa önce `ORK surum` |
| `guncelle surum`, "beceriyi güncelle" | Becerinin kendisi: `ORK surum` GitHub'daki son sürümle karşılaştırır; yenisi varsa `UPDATE.md` adımlarını izle |
| `hafif` / `ultra` | Görevi bu kipte yürüt (hafif: Q'yu karşılayan en ucuz, ≤ 2 işçi; ultra, "en iyisiyle yap": üst kademe ve çok yüksek efor serbest, farklı aile doğrular; taban ve gizlilik aynı) |
| `neden <model> <sınıf>` | Seçim ya da eleme dökümü (`ORK neden`) |
| `rol <rol> <sınıf>` | Rol için model (`ORK rol`) |
| `plan` | Hafta planı (`ORK plan`) |
| `aç` / `kapat` | Bu oturumda her esaslı işi orkestrayla yürüt / bırak |
| başka her şey | Görev: akış |

`/orkestra-guncelle [kip]` aynı akışı çağırır. Sözlü de olur: "4 ajan çalıştır", "bunu Codex'e yaptır" (`--zorla rol:efor`; `--plan` ile bütün parçalara, parçadaki `"zorla"` yalnız ona).

## Öncelik (çelişkide üstteki geçer)

1. Kullanıcının bu konuşmadaki açık isteği (model, platform, işçi sayısı, kip). Yasağı, gizliliği geçemez; taban yalnız SOR T1 yanıtında kullanıcının açık sözüyle delinir.
2. Kullanıcı kuralları: kişisel `kullanici-kurallari.json` (yasak, taban, rezerv, sabit alan).
3. Proje kuralı: çalışma dizininden yukarı aranan `.orkestra.json` (okunamazsa hata).
4. Seçici: `data/` + `references/algoritma.md`.
5. Lider kararı: seçiciyi gerekçeyle geçersiz kılabilir (`LİDER KARARI: ...` yazar).

## Değişmezler

- **Beklenen maliyet:** kota fiyatı × görev maliyeti (**harcanan token** dahil; elle de) + hata riski × bedeli (`algoritma.md` §2-4).
- **Q taban, tavan değil.** Kabul edilen çıktı Q'yu karşılayan modelden ya da tam dış kanıttan (kanıtlı kaskad) geçer.
- **Ucuz işçi** (`siniflar.json` `ucuz_isci.hatlar`) dar parçada `ORK brief`in verdiği düzeyde brif ve kapıyla çalışır (`ORK kapi --tur arastirma|sayim|sema|kapsam`); doğrulayıcı kapı ya da en az bir kademe üst model. Klinik, sentez, esaslı kod, doğrulayıcıda asla (`is-turleri.md`).
- **Ölçüm olmadan üstünlük yok.** Alan ölçümü olmayan aday, kotası yeten ölçülmüş aday varken seçilmez.
- **Tabanlar kalan yüzdedir** (`tabanlar`; 0 ise soru yok); sıfır üstü taban yalnız SOR T1 ile delinir (`algoritma.md` 8), kullanıcı yoksa delinmez.
- **Claude limiti en değerlisi:** azaldıkça önce efor/model küçülür (Q korunur), sonra iş dış havuza kayar.
- **Sessiz devir yok (fallback):** model reddeder ya da erişilemezse istemi sadeleştir, AYNI modelle bir kez dene, olmazsa seçiciyle denk başka aileye geç, bildir; eski/zayıfa inme; `--fallback-model` yok (`platform-notlari.md` §1).
- **Dış platform hatası:** `platform-notlari.md` §8a; iki çözüm dene, gerekirse havuz değiştir, bildir.
- **Uzun bekleme:** açılış > `bekle_esik_dk` ise SOR T5 (`algoritma.md` §8).
- **Dış işçi Claude alt ajanına sarılmaz.**
- CLI yerleşik `/goal`, `/swarm`, `/boost` seçicinin yerine geçmez; zarfsız açılmaz (`suru.md` §8).
- **Hız kipi kapalı:** Codex'te yalnız gerekçeli teyitle; Claude `/fast` eski modele geçirir, teklif etme (`platform-notlari.md` Hız kipi kapısı).
- **Yasak** sağlayıcı/hat düzeyindedir, gelecek sürümler dahil; `yasak.kimlik` tek sürümü kapatır; yeni hat (`onay_bekliyor`) seçilemez.
- **Önce sor** (`once_sor`): hat otomatik seçilmez, gerekliyse SOR T7. Ek ücret, yayın, gizlilik dışı gönderim onaysız olmaz; kullanıcı yokken (`ORK yok ac`) soru ERTELENİR (çıkış 5).
- **Gizlilik fail-closed:** veri sınıfı belirtilmemişse `bilinmiyor`; kamu ve dış havuzlar (bedava API, agy) yalnız `genel` veride. `saglik`/`gizli` veri yalnız host ve yerelde; başka sağlayıcıya yalnız bu konuşmadaki açık onayla (`--dis-onay`). Ayrıntı: `references/gizlilik.md`.
- **Kimlik:** metin rol adı kullanır (Opus, Sol, Neon...); rol, ailenin en yeni sürümüdür. CLI'a seçicinin **kesin kimliği** gider, çıplak rol adı asla; katalogda yoksa ya da reddedilirse dur.
- **Claude istisnası:** Agent yalnız `opus`/`sonnet`/`haiku` takma adı alır (en son sürüm); kesin kimlik `ORK olc kaydet`e. Workflow `agent()`ta `model`+`effort` açık ver.
- **Efor her çağrıda açık yazılır.** Zekâ yetmiyorsa modeli yükselt. Opus kapısı (`--ciddi`), max ve yaratıcı iş tabanı: `algoritma.md`.
- **Kota okuma** model çağırmaz, yalnız lider, 10 dk önbellek. Eski ya da okunamayan ölçüm `bilinmiyor`dur: paralel iş açma, teslim rezervini koru.
- **Günlük kotalı dış havuz:** `mekanik`/`basit`/`arastirma` işte (sır/sağlık hariç) **öneridir, zorunlu değil** (karar liderin); yalnız denk kardeşe düşer (`platform-notlari.md` §5, §5a).
- Ek ücretli servis, kart, hesap açma yok (bedava ya da kredili istisna hariç; anahtarlar yalnız ortam değişkeninde). **Claude API kredisi** (`claude_api.acik`): önce `claude -p` + API anahtarı, kredi bitince aynı model abonelikte (`platform-notlari.md` 9).

## Ne zaman devreye girer

**Varsayılan devirdir:** kullanıcı söylemese de okuma, yazma, kod, test ve araştırma işçiye gider; lider planlar, ayırır, birleştirir, doğrular. Liderde kalan: birkaç araç çağrısıyla biten iş ve kullanıcının "alt ajanda yapma" dediği. **Ajan sınırı sabit değil:** lider limite, işe, riske, kullanıcının sözüne göre seçer (`suru.md`); katkısız ajan, tur yok. Dosyası, deposu ve hizmeti ayrık parçalar paralel; ortak olan ya da birbirinin çıktısını bekleyen sıralı.

## Akış

Her işte: `references/calisma-dongusu.md`.

1. **Böl:** iş türünün kartı `references/is-turleri.md`. Her parçaya yazacağı dosyayı (`cikti`, `yazar`) ve beklediği parçayı (`bagimli`) yaz.
2. **Sınıfla:** parça başına `sinif` (`mekanik`/`basit`/`arastirma`/`normal`/`kod`/`zor`/`kritik`; belirsizse bir üst), `alan`/`alt_alan`, `kipler`, `veri` (`genel`/`kisisel`/`gizli`/`saglik`/`bilinmiyor`), boyut, düzenleme, süre. Geçerli adlar: `ORK alanlar`; alt alan taban koymaz. Dış kanıt (`--dis-kanit`, `--dogrulayici-var`) işi ucuzlatır; deterministik araç yeterse model yok. Klinik, hukuk/finans ve olgu teyidinde `--sinif` verme: zorluğu alan sinyali belirler.
3. **Kota oku:** Claude kalanı (100 - percentUsed; yalnız görünen pencereler) `get_usage` aracıyla (`ToolSearch select:mcp__ccd_session_mgmt__get_usage`); yoksa `ORK kota`; o da yoksa kullanıcıdan `/usage` yüzdeleri ya da "bilinmiyor".
4. **Seç:** (uygun skill/MCP/CLI varsa önce o) `ORK sec --sinif <s> --alan <a> --alt-alan <aa> --veri <v> --claude hafta=<kalan>[,5s=<kalan>] [...]` (`ORK sec -h`); çok parçalı işte `--plan` parçaları DALGA'lara dizer. Çıktı: seçim, gerekçe, `ÇAĞRI`, `OLC_TASLAK`, doğrulayıcı, `NOT`. **`durum=sor`** ya da onay gerekli (çıkış 4; T0-T8: `algoritma.md` 8) gelirse tek soru sor, yanıtsız ilerleme; yanıt `--sor-yanit <kod>`. **`bekle`/`ertelendi`** (çıkış 5): en erken açılışı ya da bekleyen soruyu söyle.
5. **Brief:** `ORK brief --rol <hedef> --efor <efor> [--is-turu <tür>] [--hafif]` modele göre şablon üretir; doldur. `brif_zorunlu` rolde her alan dolu. Belge yalnız gerekince okunur (`brief-rehberi.md`, `model-profilleri.md`, `aile-promptlama.md`). **Rol ayrımı:** inşa eden ve hata bulan AYRI ajan (şablon: `model-profilleri.md` §5).
6. **Yürüt:** Claude işçisi = Agent (takma ad + `effort`); dış işçiler (Codex, günlük-kotalı API, agy açıksa) tek Bash'te `ORK suru calistir`; agy kapalıysa hazır komut + elle köprü. Tuzaklar: `references/platform-notlari.md`. Ortada, sonda ve her yeni işçiden önce kota, kalite ve hatayı yokla; kalanda model, efor ya da platform değiştir (`suru.md` 7).
7. **Doğrula:** dış kanıt (test, şema, tip, bağlantı/DOI sorgusu) > farklı aile + farklı kanıt > farklı aile LLM > aynı aile farklı model (zayıf doğrulama, çıktıda işaretli); öz-denetim sayılmaz. `DIŞ KANIT ZORUNLU` varsa dış kanıtsız teslim etme. Agent işçisi dönünce `ORK olc kaydet --taslak '<OLC_TASLAK>' --durum ok ...` (zorunlu; token ve süre ile); `ORK suru` ve `ORK bedava` kendisi yazar.
8. **Bildir:** işçi açılınca tek satır kadro (`N işçi: <iş> <model@efor>, ...`), sonda en çok 3 satır işçi dökümü; sessiz ajan açma (`suru.md` Bildirim). Agent adı `kod: …` gibi türle başlar. Kullanıcıya soru `❓`, elle iş `👉`.
9. **Kesinti (işten önce de bak):** `ORK devam` yarım ve bekleyen işleri gösterir; havuzu açılanı `ORK suru calistir --devam <is_id>` sürdürür.
10. **Geri bildirim:** Orkestra hakkındaki yeni isteği kişisel deftere (`defter.yol`, yoksa atla) tarihli satır yaz.

## Çok ajanlı iş (ince lider)

Tek `ORK sec --plan parcalar.json --suru-plani suru.json`, tek Bash `ORK suru calistir --plan suru.json`; Claude parçaları kendi dalgasında Agent ile (bitince `--devam <is_id> --tamam <id>`). Lider yalnız özet JSON'u okur. Adımlar: `references/suru.md` 0, örnek: `is-turleri.md` 14, gece işi: `suru.md` 8.

## Özel alanlar

- **Sabit alan kuralı** (`sabit_kurallar`, ör. görsel üretim) seçicinin önündedir; havuzu kapalıysa düşüş elle yollara gider, daha zayıf modele değil. Görselde metni modele çizdirme: metinsiz üret, yazıyı lider ekler; her görseli açıp bak.
- **Video/ses** (`references/medya.md`): ses analizi Astra, video Neon; efekt için kitaplık, Codex Sound ya da kod. Yol yoksa söyle.
- **Opus / Sonnet:** ucu açık ve yaratıcı iş Opus; tarifi belli iş Sonnet, izin gereken adımlar brifte adıyla yazılır.
- **Kaynaklı soru-cevap** (büyük kaynak): işçi `nlm` (`is-turleri.md` 15). Alan öncelikleri: `references/alanlar.md`.

## Kurulum

`ORK kur` komut/kişisel dosyaları (`~/.orkestra`) kurar (yoksa örnek veriyle çalışmaz). Beceriyi güncelleme: `UPDATE.md`. Yayın: `ORK disa-aktar --kuru`.

Sınama: `ORK kontrol` (≈3 dk, arka planda). Kaynak koruma: `ORK temizle` (kuru). Dış rapor: `harici-inceleme.md`. *(Avenox, MIT)*
