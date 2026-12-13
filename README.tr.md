[English](README.md) · **Türkçe**

# Orkestra

Alt ajanlı ve çok adımlı işlerde model, efor ve platformu seçen bir Claude Code skill'i: **önce kalite, sonra kota**.

[![Son sürüm](https://img.shields.io/github/v/release/yigityildiz0/orkestra)](https://github.com/yigityildiz0/orkestra/releases/latest)
[![Lisans: MIT](https://img.shields.io/github/license/yigityildiz0/orkestra)](LICENSE)
[![Claude Code'da çalışır](https://img.shields.io/badge/runs%20in-Claude%20Code-D97757)](https://claude.com/claude-code)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](#kurulum)
[![Belgeler: EN | TR](https://img.shields.io/badge/docs-EN%20%7C%20TR-informational)](README.md)

[![orkestra.zip indir](https://img.shields.io/badge/%C4%B0ndir-orkestra.zip-2ea44f?style=for-the-badge&logo=github)](https://github.com/yigityildiz0/orkestra/releases/latest/download/orkestra.zip)
[![Sürümler](https://img.shields.io/badge/S%C3%BCr%C3%BCmler-t%C3%BCm%C3%BC-555?style=for-the-badge&logo=github)](https://github.com/yigityildiz0/orkestra/releases)
[![Değişiklik günlüğü](https://img.shields.io/badge/De%C4%9Fi%C5%9Fiklik%20g%C3%BCnl%C3%BC%C4%9F%C3%BC-ne%20de%C4%9Fi%C5%9Fti-8250df?style=for-the-badge)](#bu-sürümde-ne-değişti)

Claude Code'un yanında başka abonelikleri (Codex, Antigravity üzerinden Gemini, ücretsiz API, yerel modeller) de kullananlar için. Her alt görevde modeli elle seçmek ya da diğerleri boştayken tek kotayı bitirmek istemeyenlere yarar.

**Hızlı kurulum** (macOS / Linux / Git Bash):

```sh
git clone https://github.com/yigityildiz0/orkestra ~/.claude/skills/orkestra && python3 -I ~/.claude/skills/orkestra/scripts/ork.py kur
```

Windows (PowerShell), ZIP yolu ve kalan adımlar [Kurulum](#kurulum) bölümünde.

## İçindekiler

- [Özellikler](#özellikler)
- [Bir iş nasıl yönlendirilir](#bir-iş-nasıl-yönlendirilir)
- [Piksel Ofis ile kullanım](#piksel-ofis-ile-kullanım)
- [Kurulum](#kurulum)
- [Kullanım](#kullanım)
- [Güncelleme](#güncelleme) · [Yeni modeller: güncel tutun](#yeni-modeller-güncel-tutun)
- [Bu sürümde ne değişti](#bu-sürümde-ne-değişti)
- [Yardım ve ayrıntılar](#yardım-ve-ayrıntılar): SSS, sorun giderme, ayarlar, gizlilik, kaldırma
- [Depo yapısı](#depo-yapısı) · [Katkı](#katkı) · [Lisans](#lisans)

## Özellikler

| | Özellik | Sana ne kazandırır |
|---|---|---|
| 🎯 | **Kalite tabanı** | Her iş sınıfının bir kalite eşiği vardır. Eşiğin altındaki model sonucu üretmek için seçilmez; kota azalırsa iş zayıf modele düşmez, sıraya girer. |
| 📊 | **Kapasiteye duyarlı** | Abonelik havuzlarının (Claude, Codex, Gemini/Antigravity), isteğe bağlı ücretsiz API'lerin ve yerel modellerin kalanını okur. Havuz başına koyduğun tabanların altına inmez, son payı kritik işe ayırır. |
| 🧭 | **Şef tavanı** | İşçi, liderin kendi model ve eforunu aşmaz. İş daha fazlasını gerektiriyorsa sessizce düşürmez, sana sorar. |
| ✅ | **Kalabilen doğrulama** | Çıktıyı önce dış kanıt (test, şema, bağlantı sorgusu, araştırma kapısı `ork kapi`), sonra farklı bir model ailesi denetler. Lider kendi işine not vermez. |
| 📝 | **İşçiye göre brief** | Her model rolünün bir brief düzeyi vardır (B1-B3). Küçük model daha sıkı brief alır: sabit alanlar, bitti ölçütü, birebir çıktı şablonu. `ork brief --denetle` brief'i göndermeden önce denetler. |
| 🪜 | **Yükseltme merdiveni** | Başarısız sonuç önce aynı modelde bir kez denenir, sonra bir basamak yukarı çıkar (en çok iki basamak), sonra lidere döner. Her basamak gerekçesini kaydeder. |
| 🧱 | **Ucuz işçi, çitin içinde** | Küçük modeller (Haiku, Luna, Terra, Hydrogen) klinik, hukuk, kod ya da sağlık verisi işine girmez, başkasının çıktısını doğrulamaz. Ucuz başlamak ve ölçülmüş başarıdan sonra terfi **varsayılan olarak kapalıdır** (`data/siniflar.json` içinde `ucuz_isci.acik`). |
| 🔒 | **Varsayılan olarak gizlilik** | Veri sınıfı belirtilmemişse "bilinmiyor" sayılır. Sağlık ve gizli veri, sen açıkça onaylamadıkça yalnız host sağlayıcıda ve yerel modellerde kalır. |
| 🔄 | **Kendini güncelleyen kayıt** | `/orkestra-guncelle` yeni modelleri, halefleri ve emeklilikleri bulur; her puanı kaynak bağlantısıyla yazar. |
| 🪶 | **Ucuz çalışır** | Betikler yalnız Python standart kitaplığını kullanır, kendileri model çağırmaz; kota okumak ve model seçmek sıfır token harcar. |

## Bir iş nasıl yönlendirilir

```mermaid
flowchart TD
    T["Görevin"] --> C["Sınıfla: sınıf, alan, veri sınıfı, boyut"]
    C --> Q["Havuz başına kotayı oku"]
    Q --> S["ork sec: model, efor, platform"]
    S --> B["Hedef aileye göre B1 / B2 / B3 brief"]
    B --> W["İşçiler koşar, bağımsızsa paralel"]
    W --> G{"Kapı: şema, test, kaynak, sayım"}
    G -->|"geçti"| V["Farklı aile denetimi"]
    G -->|"kaldı"| L["Merdiven: bir kez tekrar, sonra bir basamak yukarı"]
    L --> W
    V --> R["Lider seçimi ve her işçiyi bildirir"]
```

1. **Sınıflama:** iş sınıfı (mekanik, basit, araştırma, normal, kod, zor, kritik), alan, veri sınıfı, boyut.
2. **Kota okuma:** havuz başına kalan pay; okunamayan havuz "bilinmiyor" sayılır ve öne geçmez.
3. **Seçim:** `ork sec` modeli, eforu, platformu, hazır çağrı satırını, yedekleri ve seçilmeyen her model için nedeni verir.
4. **Bölme ve brief:** bağımsız parçalar paralel koşar; her birine hedef model ailesine ve düzeye göre yazılmış bir brief gider.
5. **Yürütme, kapı ve doğrulama:** işçiler döner; mekanik olarak denetlenebilen şeyi deterministik bir kapı denetler, kalanını farklı bir aile.
6. **Bildirim:** lider seçimi başta söyler, sonda her işçiyi listeler.

Küçük işi bölmez: lider kendisi yapar.

**`ork sec` ne yanıt verebilir** (çıkış kodları):

| Çıkış | Anlamı | Sonra ne olur |
|---|---|---|
| `0` | Model seçildi (ya da rota / elle yol) | Lider işçiyi başlatır. |
| `4` | Yanıtın ya da onayın gerekiyor | Sana sorulur; örneğin bir taban delinmeden önce. |
| `5` | Bekle: hiçbir havuzda yer yok | Mesaj, en erken havuzun ne zaman açılacağını söyler. |
| `3` / `2` | Hata / geçersiz ad | Girdiyi düzelt; geçerli adları `ork alanlar` listeler. |

## Piksel Ofis ile kullanım

[Piksel Ofis](https://github.com/yigityildiz0/claude-pixel-office) (Pixel Office), oturumunu yan panelde canlı bir piksel ofis olarak çizen bir Claude Code modudur. Orkestra **kimin ne yapacağına** karar verir; Piksel Ofis bunu **olurken izletir**. İkisi birbirine bağımlı değildir, ama birlikte hangi alt görevin hangi platforma gittiğini tek bakışta görürsün.

[![Piksel Ofis'i edin](https://img.shields.io/badge/Edin-Piksel%20Ofis-f0883e?style=for-the-badge&logo=github)](https://github.com/yigityildiz0/claude-pixel-office/releases/latest)
[![Piksel Ofis deposu](https://img.shields.io/badge/Depo-claude--pixel--office-555?style=for-the-badge&logo=github)](https://github.com/yigityildiz0/claude-pixel-office)

```mermaid
flowchart TB
    BOSS["Patron masası: senin Claude Code sohbetin, lider"] --> ORK["Orkestra her alt görev için model, efor ve platform seçer"]
    ORK --> CL["Claude alt ajanları: her birine bir masa"]
    ORK --> CX["Codex koşuları: dış uzman masaları"]
    ORK --> AG["Antigravity koşuları: dış uzman masaları"]
    CL --> BACK["Sonuçlar patrona döner, patron kapıdan ve doğrulamadan geçirir"]
    CX --> BACK
    AG --> BACK
    PO["Piksel Ofis paneli"] -.->|"izler, model çağırmaz"| CL
    PO -.-> CX
    PO -.-> AG
```

![Kendi masasında bir Antigravity koşusu, yanında iki Claude alt ajanı; patron sayacı, göstergeler ve şerit](docs/img/piksel-ofis-dis-uzman.png)

- **1 numara, dış uzman:** kendi masasında bir Antigravity koşusu; etiketi *Dış Uzman*, plakasında model ve efor yazar. Codex koşusu da kendi rozetiyle aynı türden bir masa alır.
- **2 numara, şerit:** *Dış Uzman … başladı · Antigravity*: o platformda bir işçi başladı.
- **3 numara, patron sayacı:** *ALT AJAN 3 · Claude 2 · Codex 0 · Antigravity 1*: platform başına kaç işçi çalışıyor.
- **7 numara, Claude alt ajanları:** *Sonnet 5.5 · orta* masaları (orta kademe Claude modeli, orta efor): en güçlü modele gerek olmayan araştırma ya da okuma işinin oturduğu yer.

![Patronun altında masalarında çalışan altı Claude alt ajanı; skor tabelası ve gösterge rafı](docs/img/piksel-ofis-calisan-ekip.png)

Patron, lider oturumundur; her masa plakası seçicinin seçtiği model ve eforu gösterir. Böylece araştırmanın ucuz modele gittiğini, zor kısmın güçlü modelde kaldığını tek bakışta denetlersin.

> **Ekran görüntüleri hakkında.** Yazarın kendi ofis sürümünden alındı. O sürüm özel bir karakter seti çizer; resimlerde tabelası *Piksel Ofis* olarak yeniden boyandı, platform rozetleri yeniden çizildi. Model adları o sırada çalışanlardan yalnız örnektir. Prompt metinleri ve kişisel adlar bulanıklaştırıldı. Yayınlanan eklenti kendi özgün figürlerini çizer. Daha fazla resim ve her göstergenin turu: [Pixel Office README](https://github.com/yigityildiz0/claude-pixel-office#a-tour-in-pictures) (İngilizce; Türkçe sürüm aynı depoda `README.tr.md`).

**Piksel Ofis'i kur** (Claude Code içinde çalıştır):

```
/plugin install piksel-ofis --marketplace yigityildiz0/claude-pixel-office
```

Sonra açık sohbetlerde `/reload-plugins`, paneli açmak için `/ofis`. Orkestra'da bunun için ayar gerekmez: Ofis, dış koşuları bu sohbetin kabuk çağrılarından ve Codex ile Antigravity oturum dosyalarından bulur.

## Kurulum

**Gereksinim:** Python 3.10 ya da üstü (3.12'de doğrulandı) ve Claude Code. Codex, Antigravity ve ücretsiz API isteğe bağlıdır; kurulu olmayan platform keşifte kapalı kalır.

```mermaid
flowchart LR
    A["1. Skill'i ~/.claude/skills/orkestra altına koy"] --> B["2. ork kur: menü komutu + kişisel dosyalar"]
    B --> C["3. ~/.orkestra: kuralları ve platformları düzenle"]
    C --> D["4. ork kontrol, sonra yeni oturum"]
```

1. **Bu depoyu skill klasörüne koy.**

   ```sh
   # macOS / Linux / Git Bash
   git clone https://github.com/yigityildiz0/orkestra ~/.claude/skills/orkestra
   ```

   ```powershell
   # Windows PowerShell
   git clone https://github.com/yigityildiz0/orkestra "$HOME\.claude\skills\orkestra"
   ```

   Git yoksa son sürümden [orkestra.zip](https://github.com/yigityildiz0/orkestra/releases/latest/download/orkestra.zip) dosyasını indir ve `SKILL.md` dosyası `~/.claude/skills/orkestra/SKILL.md` konumuna gelecek biçimde aç.

2. **Kurulum betiğini çalıştır.** `/orkestra-guncelle` menü komutunu (`references/komut-sablonlari/` altında gelir) `~/.claude/commands` altına kopyalar, kişisel dosyalarını örneklerden `~/.orkestra` altında üretir. Zaten var olan dosyalara dokunmaz.

   ```sh
   python3 -I ~/.claude/skills/orkestra/scripts/ork.py kur
   ```

   ```powershell
   # Windows PowerShell
   python -I "$HOME\.claude\skills\orkestra\scripts\ork.py" kur
   ```

   Aşağıda `ork` bu komutun yerine geçer (`python3 -I ~/.claude/skills/orkestra/scripts/ork.py`). `ork kur --kuru` hiçbir şey yazmadan ne yapacağını gösterir.

3. **`~/.orkestra` altındaki iki kişisel dosyayı düzenle:**
   - `kullanici-kurallari.json`: kuralların (tabanlar, yasak model aileleri, gizlilik listeleri, ek ücret politikası).
   - `platformlar.json`: platformların ve havuzların. Codex ve Antigravity `"durum": "kapali"` olarak başlar; sahip olduklarını `"aktif"` yap. Hangi CLI'ların kurulu ve girişli olduğunu `ork kesif --giris` gösterir.

4. **Kurulumu sına, sonra yeni bir Claude Code oturumu aç.**

   ```sh
   ork kontrol
   ```

`~` ev klasörüdür (Windows'ta `%USERPROFILE%`). Kişisel dosyalar yalnız `~/.orkestra` altındadır, bu depoya girmez.

## Kullanım

| Komut | Ne yapar |
|---|---|
| `/orkestra <görev>` | Görevi sınıflar, seçer, böler, yürütür, doğrular. |
| `/orkestra kota` | Havuz başına kalan kota. |
| `/orkestra hafif <görev>` | Hafif: eşiği hâlâ karşılayan en ucuz model, en çok 2 işçi. |
| `/orkestra ultra <görev>` | Ultra: üst kademe serbest, farklı aile doğrular. Tabanlar ve gizlilik aynen geçerli. |
| `/orkestra neden <model> <sınıf>` | Bir modelin neden seçildiğini ya da elendiğini gösterir. |
| `/orkestra plan` | Hafta planı: havuz başına günlük hedef. |
| `/orkestra aç` / `kapat` | Bu oturumda her esaslı işi orkestrayla yürütür ya da bırakır. |
| `/orkestra-guncelle [hizli \| tam \| platform \| platform-ekle <ad> \| model <ad>]` | Model ve platform kaydını günceller. `tam` kipi, sahip olduğun platformlar için kaynaklı web araştırması planlar. |

Düz sözle de yönlendirebilirsin:

| Sen dersin | Orkestra yapar |
|---|---|
| "4 ajan çalıştır" | İşçi sayısını ayarlar. |
| "bunu Codex'e yaptır" | O platformu zorlar (`--zorla`); gizlilik kuralları yine geçerlidir. |
| "Claude harcama" | Hafif kipte yürütür. |
| "en iyisiyle yap" | Ultra kipte yürütür. |

Komut satırı yardımcıları (`ork <ad>`):

| Komut | Ne yapar |
|---|---|
| `ork sec --sinif … --alan …` | Tek başına seçici: model, efor, platform ve elenen her model için neden. |
| `ork brief --rol <rol> --is-turu <tür>` | Rolün düzeyinde brief; `--denetle <dosya>` kendi yazdığını denetler. |
| `ork kapi --tur arastirma --dosya <rapor>` | Araştırma kapısı: kaynaksız sayı, eksik alıntı, tutarsız taban, iki arama yolu denenmeden "bulunamadı". Çıkış 0 doğrulandı, 1 çürütüldü, 5 doğrulanamadı. |
| `ork olc ozet --brif` | Model, efor, iş türü ve brief düzeyi başına: ilk denemede kabul, terfi ve indirmeler. |
| `ork olc kalibre` | Bir çağrının plan kotasından ne kadar yediğini kendi kota geçmişinden ölçer; ölçemezse "ölçülmedi" der. |

<details>
<summary><b>Diğer komut satırı yardımcıları</b></summary>

| Komut | Ne yapar |
|---|---|
| `ork kota [--havuz <havuz>] [--claude hafta=<kalan>,5s=<kalan>]` | Tek başına kota okuma; `--claude` Claude payını elle verir. |
| `ork plan` | Hafta planı: havuz başına günlük hedef, önde mi geride mi. |
| `ork kesif --giris` | Hangi platform CLI'larının kurulu ve girişli olduğu. |
| `ork neden <rol\|kimlik> <sınıf>` | Bir modelin o sınıfta neden seçildiği ya da elendiği. |
| `ork alanlar` | Geçerli alan, alt alan ve sınıf adları. |
| `ork devam` | Yarım kalan işler ve ilerlemeleri; model çağırmaz. |
| `ork suru calistir --devam <is_id>` | Yarıda kalan dış işçi grubunu sürdürür; tamamlanan öğeler atlanır. |
| `ork gizlilik tara --dosya <dosya>` | Gizlilik taraması: bulgu türünü ve satırı verir, değeri asla basmaz. |
| `ork temizle` | Orkestra'nın kendi günlük ve geçici dosyalarını döndürür. Varsayılanı kuru çalışmadır; `--uygula` uygular. Yedekler, kişisel kurallar ve platform dosyaları asla silinmez. |
| `ork kur --denetle` | Kurulu menü komutunu ve kişisel dosyaları değiştirmeden denetler; eskimiş bir şey varsa 1 koduyla çıkar. |

`ork --help` tüm komut satırı başvurusunu verir.

</details>

## Güncelleme

- **Skill:** `git -C ~/.claude/skills/orkestra pull`, ardından menü komutunu tazelemek için bir kez daha `ork kur`. ZIP ile kurduysan [son orkestra.zip](https://github.com/yigityildiz0/orkestra/releases/latest/download/orkestra.zip) dosyasını indirip eski klasörün üstüne aç; `~/.orkestra` altındaki kişisel dosyalarına dokunulmaz.
- **Model ve platformlar:** `/orkestra-guncelle`. Yeni model çıkınca ya da ayda bir çalıştır.

## Yeni modeller: güncel tutun

> [!IMPORTANT]
> Kurulum tek başına yetmez. Orkestra modelleri kendi veri dosyalarından seçer; kurulumdan sonra çıkan bir model, güncelleme yapana kadar onun için yoktur. Yeni bir model ya da platform çıktığında `/orkestra-guncelle` komutunu çalıştırın, yeni sürümler için de beceriyi çekin (`git -C ~/.claude/skills/orkestra pull`). Bir model hâlâ eksik ya da yanlış puanlanmışsa yapay zekâ asistanınızdan `data/` içinde eklemesini ya da düzeltmesini isteyin; istendiğinde yapar.

## Bu sürümde ne değişti

- **3.0.1: klinik ve finans için ayrı kategori yok.** Klinik ve finans/hukuk işi için sabit en yüksek kalite tabanı kalktı. Alt alan artık yalnız genel zorluk sinyali taşır (`olgu_riski`, `alan_uzmanligi`, dış kontrol yoksa ayrıca `test_yok`); sınıfı rubrik belirler, ucuz işçi çiti de alan etiketine değil sinyale bakar. Dış kontrolü olan iş (`--dis-kanit`, `--dogrulayici-var`) ucuzlar; kimsenin doğrulayamadığı, olgu ağırlıklı iş güçlü modelde kalır. Brief rehberine ayrıca "işçi yalnız kendi oluşturduğu dosyayı adıyla siler" kuralı girdi. Paket 852 test.

<details>
<summary><b>3.0.0 değişiklikleri</b></summary>

- **Seçim yalnız yapılmıyor, açıklanıyor.** Seçilen model artık "elenenler" arasında görünmez; elenen her modelin nedeni ve kullanacağı erişim yolu yazılır (örneğin `sonnet@high|claude-agent`).
- **Claude kotası tasarrufu.** Bir iş Opus'ta kalmadan önce seçici, kalite bandı içindeki Claude dışı adaya, sonra Sonnet'e, sonra Haiku'ya bakar. Bunun için bandın dışına çıkmaz.
- **Doğrulayıcı kademesi.** Ucuz üreticiyi farklı bir aile ve en az bir kademe üstteki model doğrular; yoksa çıktı "kapı gerekli" der.
- **Araştırma kapısı** (`ork kapi`) ve her sayıyı yeniden üreten sayım kapısı; ayrıca şema ve kapsam kapıları.
- **Brief düzeyleri** B1-B3 ve altı iş türü modülü (araştırma toplama, sayım, çıkarma, kod inşa, hata bulucu, medya analizi).
- **Ölçüm alanları** günlükte (deneme, kapı sonucu, ilk denemede kabul, yükseltme nedeni) ve `ork olc ozet --brif`, `ork olc kalibre`. Bozuk günlük verisine güvenilmez, yok sayılır.
- **Düzen.** Menü komutu şablonu `references/komut-sablonlari/` altına taşındı (`ork kur` eskisi gibi kurar); uzun el kitabı yerine daha kısa `references/is-turleri.md`; yasaklı model aileleri kota okumalarında ve planlarda görünmez; paket 848 test.

</details>

Eski sürümler ve notları: [Sürümler](https://github.com/yigityildiz0/orkestra/releases).

## Yardım ve ayrıntılar

<details>
<summary><b>SSS</b></summary>

**Orkestra kendisi token harcar mı?**
Hayır. Betikler model çağırmaz; kota okumak ve model seçmek sıfır token harcar. Kotayı yalnız liderin başlattığı işçiler kullanır.

**Codex, Antigravity ya da ücretsiz API şart mı?**
Değil. Yalnız Claude Code ile de Claude alt ajanları için model ve efor seçer. Kurulu olmayan ya da hâlâ `"kapali"` olan platform hiçbir zaman aday olmaz.

**Kota biterse ne olur?**
İş, kalite tabanının altındaki bir modele düşmez, bekler. `ork sec` 5 koduyla çıkar ve en erken havuzun ne zaman açılacağını söyler.

**Bir modeli ya da platformu zorlayabilir miyim?**
Evet: düz sözle söyle ("bunu Codex'e yaptır") ya da `ork sec`'e `--zorla <rol>[:efor]` ver. Yasaklar ve gizlilik kuralları yine geçerlidir.

**Claude kotamı nereden biliyor?**
Claude kotasının programatik ucu yok. `--claude 5s=<kalan>,hafta=<kalan>` ile ver ya da lider kullanım ekranından okusun. Okunamayan havuz "bilinmiyor" sayılır, öne geçmez.

**Komutlar neden Türkçe?**
Skill'in kendisi ve başvuru belgeleri Türkçedir; skill açıklaması iki dillidir (Türkçe ve İngilizce).

</details>

<details>
<summary><b>Sorun giderme</b></summary>

| Belirti | Çözüm |
|---|---|
| `HATA kişisel dosya yok, örnek veri yüklendi` | Kişisel dosyalar yok. `ork kur` çalıştır, sonra düzenle. `--ornek-kabul` seçiciyi yalnız örnek veriyle dener. |
| `/orkestra-guncelle` `/` menüsünde yok | `ork kur` çalıştır, yeni oturum aç. |
| Bir platform hiç seçilmiyor | `platformlar.json` içinde hâlâ kapalı ya da girişi yok. `ork kesif --giris` ile bak. |
| Bir havuz "bilinmiyor" görünüyor | Kotası okunamıyor. Claude kotasının programatik ucu yok: `--claude 5s=<kalan>,hafta=<kalan>` ile ver ya da lider kullanım ekranından okusun. |
| `ork sec` 4 ya da 5 koduyla çıkıyor | 4: Seçici önce senin yanıtına ya da onayına ihtiyaç duyuyor. 5: Hiçbir havuzda yer yok; mesaj en erken ne zaman açılacağını söyler. |
| `ork kapi` 5 koduyla çıkıyor | Çürütülen bir şey yok ama bir kaynak denetlenemedi (engelli sayfa, ağ yok). Sonra yeniden çalıştır ya da kaynağı elle denetle. |
| `ork kontrol` hata veriyor | `python --version` ile sürümü bak (3.10 ya da üstü). Yine hata varsa çıktıyla birlikte issue aç. |

</details>

<details>
<summary><b>Ayarların ayrıntısı</b></summary>

Kurallar çeliştiğinde öncelik sırası (üstteki geçer):

1. **Sohbetteki açık isteğin** (model, platform, işçi sayısı, kip). Yasağı ve gizliliği geçemez.
2. **Senin kuralların:** `~/.orkestra/kullanici-kurallari.json` (yasak aileler, tabanlar, rezervler, ek ücret yasağı).
3. **Proje kuralı:** çalışma klasöründen yukarı doğru aranan `.orkestra.json`. `"gizli": true` ya da `"yasak_havuz": [...]` listelenen havuzları o projenin dışında tutar. Dosya okunamazsa Orkestra sessizce geçmez, hatayla durur.
4. **Seçici:** `data/` ve `references/algoritma.md`.
5. **Liderin kararı:** Seçiciyi geçersiz kılabilir ama gerekçesini `LİDER KARARI: ...` diye yazmak zorundadır.

| Ayar | Nerede | Not |
|---|---|---|
| Kişisel klasör | `ORKESTRA_DIR` ortam değişkeni | Varsayılan `~/.orkestra`. |
| Platform ve havuzlar | `~/.orkestra/platformlar.json` | `"durum": "aktif"` ya da `"kapali"`; her havuzun bir gizlilik etiketi vardır. |
| Ucuz işçi | `data/siniflar.json` içinde `ucuz_isci.acik` | Varsayılan kapalı. |
| Claude API kredisi | Kurallarında `claude_api.acik` + `ORKESTRA_CLAUDE_API_KEY` | Varsayılan kapalı; anahtar dosyadan değil, yalnız ortam değişkeninden okunur. |

Sayı ve eşikler koda değil `data/` dosyalarına yazılır; formülü `references/algoritma.md` anlatır.

</details>

<details>
<summary><b>Gizlilik</b></summary>

Her istek bir veri sınıfı taşır. Verilmezse `kullanici-kurallari.json` içindeki varsayılanın geçerli olur (tipik olarak `bilinmiyor`).

| Veri sınıfı | Anlamı | İzinli havuzlar |
|---|---|---|
| `genel` | Kamuya açık, kişisel olmayan | özel, dış, kamu |
| `bilinmiyor` | Beyan yok | yalnız özel |
| `kisisel` | Kişisel veri ya da not, üçüncü kişi verisi | yalnız özel |
| `gizli` | Sır, yayımlanmamış metin, finans ya da kimlik verisi | yalnız host sağlayıcı ve yerel model (başkası için `--dis-onay`) |
| `saglik` | Sağlık ya da klinik veri | yalnız host sağlayıcı ve yerel model (başkası için `--dis-onay`), ayrıca insan onayı |

- **Havuz etiketleri:** `ozel` = verisi eğitimde kullanılmayan kendi aboneliğin; `dis` = istemler platformu iyileştirmek için kullanılabilir; `kamu` = gönderilen her şey herkese açık sayılır (bedava platform).
- **Bedava platforma** (`ork bedava`) bir şey gitmeden önce anahtar, token, kimlik ve kart numarası, e-posta, telefon, sağlık terimi ve yasak yol taranır. Bir eşleşme bile çağrıyı durdurur; tek istek gitmez.
- **"Anonimleştirdim" demek** veriyi tek başına `genel` yapmaz: Tarama serbest metindeki her adı ya da adresi yakalayamaz, asıl kapı veri beyanıdır.
- Karışık iş bölünür: Kamu parçaları `genel` olarak koşar, hassas çekirdek özel kolda kalır.
- Sırlar okunmaz, yazdırılmaz; anahtarlar yalnız ortam değişkeni adıyla bilinir.

Kuralların tamamı: [references/gizlilik.md](references/gizlilik.md).

</details>

<details>
<summary><b>Kaldırma</b></summary>

1. `~/.claude/skills/orkestra` skill klasörünü sil.
2. `~/.claude/commands/orkestra-guncelle.md` menü komutunu sil.
3. İsteğe bağlı: Kurallarını, platform dosyanı ve ölçüm geçmişini de silmek istersen `~/.orkestra` klasörünü kaldır.

</details>

## Depo yapısı

| Yol | İçerik |
|---|---|
| `SKILL.md` | Liderin okuduğu giriş. |
| `references/` | İhtiyaç anında okunan ayrıntı: algoritma, brief, iş türleri, gizlilik, güncelleme akışı, platform notları. |
| `references/komut-sablonlari/` | `ork kur`'un kurduğu `/orkestra-guncelle` menü komutu şablonu. |
| `scripts/ork.py`, `scripts/ork/` | Komut satırı aracı: seçici, kota okuyucu, keşif, güncelleyici, araştırma kapısı. |
| `data/` | Genel model verisi, şemalar ve kişisel dosyaların `*.ornek.json` örnekleri. |
| `docs/img/` | Bu README'deki Piksel Ofis ekran görüntüleri. |
| `tests/` | Test paketi; `ork kontrol` çalıştırır. |

Skill'in kendisi ve başvuru belgeleri Türkçedir; skill açıklaması iki dillidir.

## Katkı

Her değişiklikten önce `ork kontrol` çalıştır, yeni davranışa test ekle. Yayından önce `ork disa-aktar --kuru` temiz çıkmalı (kişisel veri yok). Kurallar [AGENTS.md](AGENTS.md) içinde.

## Lisans

[MIT](LICENSE). Üçüncü taraf puanları ve lisans notları: [NOTICE.md](NOTICE.md). Claude, Codex, Antigravity ve Gemini yalnız platform etiketi olarak anılır; bu proje onların sahipleriyle bağlantılı değildir ve onlarca onaylanmamıştır.
