"""Brife ek ücret yasağı her zaman girer: serbest bırakılan bir model kendi başına ücretli kaynak (GPU) kiralayabilir
(Maymun Aklı 2026). Lider kendi 'ARAÇLAR / YASAKLAR' değerini verse bile yasak eklenir; verilmezse varsayılan gelir.
Sentetik veri; ağ ve model yok."""
import json
import unittest

import _ortak as O
from ork import araclar as A

ROLLER = json.loads((O.KOK / "data" / "modeller.json").read_text(encoding="utf-8"))["roller"]


def _v():
    return O.veri(lambda d: d["modeller"]["roller"].update({k: ROLLER[k] for k in ("opus", "astra", "sonnet", "sol")}))


class HarcamaYasagi(unittest.TestCase):
    def test_bos_birakilirsa_varsayilan_yasaklar_gelir(self):
        for rol in ("astra", "sol", "sonnet"):
            m = A.brief_uret({}, _v(), rol, efor="high", is_turu="kod_insa")["metin"]
            self.assertIn("ücretli servis", m, rol)
            self.assertIn("GPU kiralama", m, rol)
            self.assertIn("yıkıcı git", m, rol)

    def test_lider_kendi_yasagini_verirse_harcama_yasagi_eklenir(self):
        r = A.brief_uret({"A": {"ARAÇLAR / YASAKLAR": "yalnız Read ve Bash; ağ yok."}}, _v(), "astra", efor="high",
                         is_turu="kod_insa")
        self.assertIn("yalnız Read ve Bash; ağ yok; ücretli servis", r["metin"])

    def test_yasak_zaten_varsa_ikinci_kez_eklenmez(self):
        kendi = "ücretli servis kullanma; dosya yazma"
        m = A.brief_uret({"A": {"ARAÇLAR / YASAKLAR": kendi}}, _v(), "astra", efor="high", is_turu="kod_insa")["metin"]
        self.assertEqual(m.count("ücretli servis"), 1)


if __name__ == "__main__":
    unittest.main()
