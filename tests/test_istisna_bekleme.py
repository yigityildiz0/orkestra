"""Kullanıcı istekleri (2026-12-13): sabit kural havuzunun kısa penceresinde bekle/sor (T5), kısıt istisnası (T8),
alan_aile (kod yalnız Claude), yasak modelin `neden` dökümü. Sentetik veri; ağ ve model yok."""
import unittest

import _ortak as O
from ork import secici

S = O.SIMDI
GORSEL = {"alan": "gorsel_uretim", "alt_alan": "t2i", "sinif": "normal"}


def sec(istek, kota=None, veri=None, durum=None):
    return secici.sec(istek, veri or O.veri(), kota if kota is not None else O.kota(), durum or {}, S)


def kural(**ek):
    def d(x):
        x["kullanici-kurallari"].update(ek)
    return O.veri(d)


class SabitKuralKisaPencere(unittest.TestCase):
    def test_esik_icinde_bekle(self):
        r = sec(GORSEL, O.kota(codex=(0.0, 0.9), t5_dk=30))
        self.assertEqual(r["durum"], "bekle")
        self.assertIn("dk içinde açılıyor", r["gerekce"])

    def test_esik_ustunde_sor_t5_ve_yedek_yollar(self):
        def d(x):
            x["kullanici-kurallari"]["sabit_kurallar"]["gorsel_uretim"]["yedek_yollar"] = ["elle yedek A"]
        r = sec(GORSEL, O.kota(codex=(0.0, 0.9), t5_dk=180), veri=O.veri(d))
        self.assertEqual((r["durum"], r["tetik"], r["varsayilan"]), ("sor", "T5", "bekle"))
        kodlar = [x["kod"] for x in r["secenekler"]]
        self.assertEqual(kodlar[0], "bekle")
        self.assertIn("yedek", kodlar)
        self.assertIsNone(r["secim"])                      # sessizce başka modele düşülmez

    def test_haftalik_dolu_elle_kalir(self):
        r = sec(GORSEL, O.kota(codex=(0.9, 0.20)))
        self.assertEqual(r["durum"], "elle")

    def test_kullanici_yokken_soru_yok(self):
        r = sec(dict(GORSEL, kullanici_yok=True), O.kota(codex=(0.0, 0.9), t5_dk=180))
        self.assertNotEqual(r["durum"], "sor")


class AlanAileVeIstisna(unittest.TestCase):
    def test_kod_yalniz_claude(self):
        v = kural(alan_aile={"kod": ["anthropic"]})
        r = sec({"sinif": "kod", "alan": "kod"}, veri=v)
        self.assertEqual(r["durum"], "secildi")
        self.assertEqual(r["secim"]["aile"], "anthropic")
        self.assertNotEqual(r["dogrulayici"]["model"]["aile"], "anthropic")   # doğrulayıcı farklı aile kalır
        r2 = sec({"sinif": "kod", "alan": "kod", "zorla": "sol:high"}, veri=v)
        self.assertEqual(r2["secim"]["aile"], "openai")                      # --zorla geçer

    def test_t8_claude_dolu_codex_onerilir(self):
        v = kural(alan_aile={"kod": ["anthropic"]})
        k = O.kota(claude=(0.0, 0.0))
        r = sec({"sinif": "kod", "alan": "kod"}, k, veri=v)
        self.assertEqual((r["durum"], r["tetik"], r["varsayilan"]), ("sor", "T8", "kisit_ret"))
        kabul = [x for x in r["secenekler"] if x["kod"] == "kisit_kabul"]
        self.assertTrue(kabul and kabul[0]["yanit"].startswith("--zorla "))
        r2 = sec({"sinif": "kod", "alan": "kod", "sor_yanit": "kisit_ret"}, k, veri=v)
        self.assertNotEqual(r2.get("tetik"), "T8")
        r3 = sec({"sinif": "kod", "alan": "kod", "kullanici_yok": True}, k, veri=v)
        self.assertNotEqual(r3["durum"], "sor")                                # güvenli varsayılan: kurala uy

    def test_kisit_yoksa_t8_yok(self):
        r = sec({"sinif": "kod", "alan": "kod"}, O.kota(claude=(0.0, 0.0), codex=(0.0, 0.0), agy=0.0, bedava=0.0))
        self.assertNotEqual(r.get("tetik"), "T8")


class NedenYasak(unittest.TestCase):
    def test_yasak_model_neden_yasak_der(self):
        def d(x):
            x["kullanici-kurallari"]["yasak"] = {"saglayici_hat": ["openai/sol"], "takma_ad": ["sol"]}
        satirlar, _ = secici.neden("sol", "normal", O.veri(d), O.kota(), {}, S)
        self.assertTrue(satirlar[0].startswith("sol: YASAK"))


if __name__ == "__main__":
    unittest.main()
