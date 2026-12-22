"""Haiku efor tavanı (plan 2026-12-13 F4; §2 efor kuralları, §7 test_haiku_efor_tavani).

Haiku'nun tavanı high: xhigh/max aday olmaz; gerekçe bir üst basamağı (yükseltme merdiveninde Sonnet medium) önerir.
--zorla (kullanıcı) tavanı aşabilir."""
import json
import unittest

import _ortak as O
from ork import secici

S = O.SIMDI
GERCEK = json.loads((O.KOK / "data" / "modeller.json").read_text(encoding="utf-8"))
SINIF = json.loads((O.KOK / "data" / "siniflar.json").read_text(encoding="utf-8"))


def _v():
    def d(x):
        x["modeller"]["roller"]["haiku"] = dict(GERCEK["roller"]["haiku"])
        x["siniflar"]["yukseltme_merdiveni"] = SINIF["yukseltme_merdiveni"]
    return O.veri(d)


class HaikuEforTavani(unittest.TestCase):
    def test_haiku_efor_tavani_veride(self):
        self.assertEqual(GERCEK["roller"]["haiku"].get("efor_tavani"), "high")

    def test_haiku_efor_tavani_xhigh_max_elenir(self):
        v = _v()
        i = secici.istek_hazirla({"sinif": "mekanik", "veri": "genel"}, v)
        A, el = secici.adaylari_uret(i, v, {}, S)
        haiku = {a["efor"] for a in A if a.get("rol") == "haiku"}
        self.assertTrue(haiku, "haiku adayı olmalı")
        self.assertFalse(haiku & {"xhigh", "max"})
        for ef in ("xhigh", "max"):
            neden = next(n for k, n in el.items() if k.startswith(f"haiku@{ef}|"))
            self.assertIn("efor tavanı high", neden)
            self.assertIn("sonnet@medium", neden)          # merdivende sonnet low yok: efor tabanı medium

    def test_haiku_efor_tavani_zorla_gecer(self):
        v = _v()
        i = secici.istek_hazirla({"sinif": "mekanik", "veri": "genel"}, v)
        A, _ = secici.adaylari_uret(i, v, {}, S, gevsek=True)
        self.assertIn("max", {a["efor"] for a in A if a.get("rol") == "haiku"})


if __name__ == "__main__":
    unittest.main()
