"""Codex incelemesi (Orkestra yeniden tasarım, G2): `guncelle hizli --kuru` yerel yamada olup genel kayıtla ayrışan
modeli görmezden gelip "MODEL değişiklik yok" diyordu. Artık YEREL YAMA satırı öneri üretir; hiçbir şey yazılmaz.
Sentetik veri ve geçici ORKESTRA_DIR; gerçek ~/.orkestra'ya dokunulmaz."""
import json
import os
import tempfile
import unittest
from pathlib import Path

import _ortak as O
from ork import guncelle as G
from test_guncelle_r15 import _kaynak, _veri_dizini

S = O.SIMDI
YAMA = {"sema": 7, "katman": "yerel", "aciklama": "test yaması"}


def _sol(nesil, **ek):
    m = {"saglayici": "openai", "hat": "sol", "rol": "sol", "nesil": nesil, "durum": "aktif",
         "kipler": {"girdi": ["metin"], "cikti": ["metin"]}, "gorev": "chat", "varyantlar": {}, "kanit": [],
         "gecmis": [{"tarih": "2026-12-13", "olay": "eklendi", "onay": "otomatik"}]}
    m.update(ek)
    return m


class _Ortam:
    """Geçici genel dizin + geçici kişisel dizin (ORKESTRA_DIR); yama yazar, kuru güncellemeyi koşar."""

    def calistir(self, yama_modeller=None, yama_roller=None):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as durum:
            eski = os.environ["ORKESTRA_DIR"]
            os.environ["ORKESTRA_DIR"] = durum
            try:
                _veri_dizini(d)
                for ad in ("kullanici-kurallari", "platformlar"):
                    Path(d, f"{ad}.json").replace(Path(durum, f"{ad}.json"))
                yama = dict(YAMA)
                if yama_modeller:
                    yama["modeller"] = yama_modeller
                if yama_roller:
                    yama["roller"] = yama_roller
                if len(yama) > len(YAMA):
                    Path(durum, "modeller.yerel.json").write_text(json.dumps(yama, ensure_ascii=False), encoding="utf-8")
                once = {p.name: p.read_bytes() for p in list(Path(d).iterdir()) + list(Path(durum).iterdir())}
                r = G.calistir("hizli", kuru=True, vdir=d, kaynaklar=_kaynak(), simdi=S)
                sonra = {p.name: p.read_bytes() for p in list(Path(d).iterdir()) + list(Path(durum).iterdir())}
                return r, once, sonra
            finally:
                os.environ["ORKESTRA_DIR"] = eski


class YerelYamaSatiri(_Ortam, unittest.TestCase):
    def test_yalniz_yerelde_olan_model_oneri_satiri_uretir(self):
        r, once, sonra = self.calistir({"gpt-6.9-sol": _sol("6.9")},
                                       {"sol": {"saglayici": "openai", "hat": "sol", "aktif": "gpt-6.9-sol"}})
        self.assertEqual(len(r["yerel_yama"]), 1)
        self.assertEqual(r["yerel_yama"][0], "YEREL YAMA: gpt-6.9-sol yalnız modeller.yerel.json'da; genel kayıtta "
                         "gpt-6.1-sol aktif → öneri: genel kayda taşı")
        self.assertIn("YEREL YAMA: gpt-6.9-sol yalnız modeller.yerel.json'da", G.rapor_metni(r))
        self.assertEqual(once, sonra)                                   # öneri; otomatik yazma yok

    def test_genel_kayitta_olup_farkli_surum_aktif_denmisse_de_satir(self):
        r, _, _ = self.calistir(None, {"sol": {"saglayici": "openai", "hat": "sol", "aktif": "gpt-6-sol"}})
        self.assertEqual(len(r["yerel_yama"]), 1)
        self.assertIn("gpt-6-sol", r["yerel_yama"][0])
        self.assertIn("gpt-6.1-sol aktif", r["yerel_yama"][0])
        self.assertTrue(r["yerel_yama"][0].endswith("öneri: genel kayda taşı"))

    def test_yamada_rol_yuvasi_degismeden_yeni_surum_de_gorulur(self):
        r, _, _ = self.calistir({"gpt-7-sol": _sol("7")})                # rol yuvası değişmedi, yeni sürüm yalnız yerelde
        self.assertEqual(len(r["yerel_yama"]), 1)
        self.assertIn("gpt-7-sol yalnız modeller.yerel.json'da", r["yerel_yama"][0])

    def test_ayni_surum_ya_da_yama_yoksa_sessiz(self):
        r, _, _ = self.calistir()                                       # yama dosyası yok
        self.assertEqual(r["yerel_yama"], [])
        r, _, _ = self.calistir({"gpt-6.1-sol": _sol("6.1")},
                                {"sol": {"saglayici": "openai", "hat": "sol", "aktif": "gpt-6.1-sol"}})
        self.assertEqual(r["yerel_yama"], [])
        self.assertNotIn("YEREL YAMA", G.rapor_metni(r))

    def test_arac_ve_gozlem_kayitlari_gurultu_uretmez(self):
        arac = {"saglayici": "x", "hat": None, "rol": None, "nesil": None, "durum": "aktif", "gorev": "tts",
                "kipler": {"girdi": ["metin"], "cikti": ["ses"]}, "varyantlar": {}, "kanit": [], "gecmis": []}
        goz = dict(_sol("9"), durum="gozlem", rol=None)
        r, _, _ = self.calistir({"tts-x": arac, "gpt-9-sol": goz})
        self.assertEqual(r["yerel_yama"], [])


if __name__ == "__main__":
    unittest.main()
