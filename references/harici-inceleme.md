# Harici inceleme

- Bir inceleme raporundaki her bulgu için ilgili güncel dosya ve satırı aç. İddiayı kodda veya bir yerel regresyon kontrolünde doğrula. Kararı ve kanıtı bulgunun yanında bir satırla kaydet. Geçersiz veya eski bulguyu uygulama.
- Paket ayrıca istenirse önce hedef dosyaları say. Git deposunda `git ls-files -z` çıktısından gerekli dosyaları seç, çalışma dizinini ve yok sayılan yolları topluca arşivleme. `.git`, `node_modules`, `.env`, kimlik bilgileri, ham medya, kişisel yollar ve girdiler paket dışında kalır. Seçili dosyalarda sır ve özel veri taraması yap. Kökten çıkacak veya bağ üzerinden yönlenecek dosyayı alma.
- Yerelde `zipfile` ile yalnız taranan seçim listesini arşivle. Arşiv listelemesini seçimle karşılaştır. Dışarı gönderme ayrı açık yetki gerektirir.

Kaynak mantık: Avenox (MIT)