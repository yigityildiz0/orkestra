# AGENTS.md

Bu depo bir Claude Code skill'idir (`SKILL.md`); başka ajanlar (Codex, Gemini) da aynı kuralla çalışır.

## Yapı

- `SKILL.md`: liderin okuduğu giriş; ayrıntı `references/` altında, ihtiyaç anında okunur.
- `scripts/ork.py`: tek giriş noktası, yalnız Python standart kitaplığı (3.10+). Model çağırmaz.
- `scripts/ork/`: `secici` (seçim), `dalga` (iş listesinde paralel ve sıralı ayrımı), `suru` (toplu işçi yürütücü), `kota` (kota okuma), `kesif` (platform keşfi), `claude_api` (aboneliğe dahil API kredisi: defter, çalıştırıcı, hata sınıfı), `guncelle` (model kaydını güncelleme), `surum` (becerinin kendi sürümünü GitHub ile karşılaştırma; salt okuma), `veri` (yükleme, şema, yerel katman), `araclar` (brief, ölçüm, tarama, dışa aktarma, kurulum).
- `data/`: genel veri (`modeller.json`, `siniflar.json`, `imzalar.json`, şemalar) ve kişisel dosya örnekleri (`*.ornek.json`). Kişisel dosyalar `~/.orkestra/` altındadır, depoya girmez.

## Kurallar

- Sınama: `python -I scripts/ork.py kontrol` (tüm testler + veri denetimi). Her değişiklikten sonra çalıştır; kırmızıyken teslim etme.
- Yeni davranışa test yaz (`tests/`, sentetik fikstür `tests/fixtures/ornek_veri.py`). Gerçek kişisel veriye dayanan testler `ORKESTRA_KISISEL` yoksa atlanır.
- Sayı ve eşik koda değil `data/` dosyasına yazılır; belge (`references/algoritma.md`) formülü anlatır.
- Yönlendirme kuralı rol adı kullanır; ölçüm, tarihli not ve bildirim sürüm taşır. Kesin kimlik `modeller.json` `roller` yuvasındadır.
- Kişisel veri (ad, yol, hesap, kota, yerel model envanteri) genel dosyalara yazılmaz. Yayın öncesi `python -I scripts/ork.py disa-aktar --kuru` temiz olmalı.
- Sır okunmaz, yazdırılmaz; anahtarlar yalnız ortam değişkeni adıyla bilinir.
- `SKILL.md` bütçesi 11.500 bayttır (`tests/test_butce.py`); yeni kural eklerken eskisini kısalt ya da `references/` altına taşı.
- Belgeler Türkçe; kod tanımlayıcıları mevcut Türkçe ASCII düzenini korur.

## Updating this copy

If the user asks to update this project, or whether it is current, follow [UPDATE.md](UPDATE.md): it names the repository, this copy's version and the safe steps. Kullanıcı "güncelle" derse aynı dosyayı izle.
