"""Çıktı geçerliliği (Avenox dayanıklılık deseni, 2026-12-02): `exists` yetmez; boyut + biçim denetimi, atomik
yazım, devamda geçersiz çıktının yeniden yürütülmesi ve paralel öğelerde yinelenen (sha256) çıktı uyarısı.
Ağ ve model yok."""
import os
import unittest
from pathlib import Path

import _ortak as O
from ork import devam, suru
from test_suru import SAHTE_ANAHTAR, SahteTasiyici, _kos, _oge


class CiktiGecerli(unittest.TestCase):
    def setUp(self):
        self.d = Path(O.GECICI) / "cikti-gecerli"
        self.d.mkdir(exist_ok=True)

    def _yaz(self, ad, veri):
        p = self.d / ad
        (p.write_bytes if isinstance(veri, bytes) else lambda x: p.write_text(x, encoding="utf-8"))(veri)
        return str(p)

    def test_yok_bos_ve_min_bayt(self):
        self.assertEqual(devam.cikti_gecerli(str(self.d / "yok.txt")), (False, "dosya yok"))
        self.assertFalse(devam.cikti_gecerli(self._yaz("bos.txt", ""))[0])
        kucuk = self._yaz("kucuk.txt", "abc")
        self.assertTrue(devam.cikti_gecerli(kucuk)[0])
        self.assertFalse(devam.cikti_gecerli(kucuk, {"min_bayt": 100})[0])
        self.assertEqual(devam.cikti_gecerli(None), (True, ""))

    def test_bicimler(self):
        self.assertTrue(devam.cikti_gecerli(self._yaz("a.json", '{"x": 1}'), {"bicim": "json"})[0])
        self.assertEqual(devam.cikti_gecerli(self._yaz("b.json", "{yarım"), {"bicim": "json"})[1],
                         "json ayrıştırılamadı")
        self.assertFalse(devam.cikti_gecerli(self._yaz("c.md", "   \n"), {"bicim": "md"})[0])
        png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 200
        self.assertTrue(devam.cikti_gecerli(self._yaz("d.png", png), {"bicim": "png", "min_bayt": 100})[0])
        self.assertFalse(devam.cikti_gecerli(self._yaz("e.png", b"<html>hata</html>"), {"bicim": "png"})[0])
        self.assertTrue(devam.cikti_gecerli(self._yaz("f.webp", b"RIFF\x00\x00\x00\x00WEBPVP8 "),
                                            {"bicim": "webp"})[0])
        self.assertFalse(devam.cikti_gecerli(self._yaz("g.webp", b"RIFF\x00\x00\x00\x00WAVEfmt "),
                                             {"bicim": "webp"})[0])
        self.assertTrue(devam.cikti_gecerli(self._yaz("h.mp4", b"\x00\x00\x00\x18ftypmp42"), {"bicim": "mp4"})[0])
        self.assertEqual(devam.cikti_gecerli(self._yaz("i.bin", "x"), {"bicim": "exe"})[1], "bilinmeyen biçim: exe")

    def test_atomik_yaz_gecici_birakmaz(self):
        yol = suru._yaz(str(self.d / "atomik" / "o.md"), "içerik")
        self.assertEqual(Path(yol).read_text(encoding="utf-8"), "içerik")
        self.assertEqual(list((self.d / "atomik").glob("*.tmp")), [])

    def test_yinelenen_cikti_uyarisi(self):
        a, b, c = (self._yaz(f"y{x}.txt", "aynı") for x in "abc")
        farkli = self._yaz("yd.txt", "başka")
        notlar = suru.yinelenen_ciktilar([{"id": "a", "durum": "ok", "cikti": a}, {"id": "b", "durum": "ok", "cikti": b},
                                          {"id": "d", "durum": "ok", "cikti": farkli},
                                          {"id": "c", "durum": "hata", "cikti": c}])
        self.assertEqual(len(notlar), 1)
        self.assertIn("a, b aynı içerik", notlar[0])
        # aynı dosyayı paylaşan öğeler yineleme sayılmaz
        self.assertEqual(suru.yinelenen_ciktilar([{"id": "a", "durum": "ok", "cikti": a},
                                                  {"id": "b", "durum": "ok", "cikti": a}]), [])


class KosucuGecerli(unittest.TestCase):
    def setUp(self):
        os.environ["ORNEK_TEST_API_KEY"] = SAHTE_ANAHTAR
        self.d = Path(O.GECICI) / "kosucu-gecerli"
        self.d.mkdir(exist_ok=True)
        for f in devam.is_dizini().glob("gecerli-*.json") if devam.is_dizini().is_dir() else []:
            f.unlink()

    def tearDown(self):
        os.environ.pop("ORNEK_TEST_API_KEY", None)

    def test_gecersiz_cikti_ok_sayilmaz(self):
        o = _oge("j", cikti=str(self.d / "j.json"), gecerli={"bicim": "json"})     # sahte yanıt "tamam": json değil
        oz = _kos([o], SahteTasiyici()).calistir()
        r = oz["isler"][0]
        self.assertEqual(r["durum"], "hata")
        self.assertIn("geçersiz çıktı", r["ozet"])
        ok = _oge("k", cikti=str(self.d / "k.md"), gecerli={"bicim": "md", "min_bayt": 2})
        self.assertEqual(_kos([ok], SahteTasiyici()).calistir()["isler"][0]["durum"], "ok")

    def test_devam_gecersiz_ciktiyi_yeniden_yurutur(self):
        plan = {"is_id": "gecerli-t", "isler": [_oge("a", cikti=str(self.d / "a.json"), gecerli={"bicim": "json"})]}
        kayit = devam.IsKaydi(plan)
        (self.d / "a.json").write_text("{bozuk", encoding="utf-8")
        kayit.sonuc("a", {"durum": "ok", "cikti": str(self.d / "a.json")})
        onceki = devam.oku("gecerli-t")
        self.assertEqual(set(devam.tamamlanan_sonuclar(onceki)), {"a"})            # kural verilmezse yalnız boyut
        self.assertEqual(devam.tamamlanan_sonuclar(onceki, {"a": {"bicim": "json"}}), {})
        (self.d / "a.json").write_text('{"tamam": true}', encoding="utf-8")
        self.assertEqual(set(devam.tamamlanan_sonuclar(onceki, {"a": {"bicim": "json"}})), {"a"})
        devam.kapat("gecerli-t")


if __name__ == "__main__":
    unittest.main()
