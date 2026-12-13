"""F7 (plan 2026-12-13 §5, algoritma §7): `ork olc ozet --brif` hücre raporu ve `ork olc kalibre` s_p ölçümü.
Sentetik kayıt; gerçek olc.jsonl ve kota-gecmis.jsonl'a dokunulmaz (ORKESTRA_DIR geçici)."""
import io
import json
import unittest
from contextlib import redirect_stdout
from datetime import timedelta

import _ortak as O
from ork import araclar, kota
from test_brif_gucu import HAIKU, SONNET, _kayit, _seri, _v

S = O.SIMDI


class OzetBrif(unittest.TestCase):
    def test_ozet_brif_bos_dosyada_cokmez(self):
        y = araclar.olc_yolu()
        if y.exists():
            y.unlink()
        b = io.StringIO()
        with redirect_stdout(b):
            self.assertEqual(araclar.olc_main(["ozet", "--brif", "--kuru"]), 0)
        self.assertIn("veri yok", b.getvalue())

    def test_ozet_brif_terfi_eksik_indirme(self):
        kay = _seri(HAIKU, "high", 46, 50) + _seri(SONNET, "medium", 47, 50, brif="B2", bas=100)
        kay += [_kayit(HAIKU, "medium", True, dakika=300 + k) for k in range(5)]                 # eksik: 15 daha
        kay += [_kayit(HAIKU, "low", k < 22, dakika=400 + k) for k in range(25)]                 # sonda 3 kalış
        r = araclar.brif_raporu(_v(acik=True), kay)
        self.assertEqual([x["hucre"] for x in r["terfi"]], [f"{HAIKU}@high|arastirma_toplama|B3"])
        eksik = {x["hucre"]: x for x in r["eksik"]}
        self.assertEqual(eksik[f"{HAIKU}@medium|arastirma_toplama|B3"]["gerekli"], 15)
        self.assertEqual([x["hucre"] for x in r["indirilen"]], [f"{HAIKU}@low|arastirma_toplama|B3"])
        self.assertNotIn(f"{SONNET}@medium|arastirma_toplama|B2", {x["hucre"] for v in r.values()
                                                                   if isinstance(v, list) for x in v})

    def test_ozet_brif_bozuk_veride_terfi_yok(self):
        r = araclar.brif_raporu(_v(acik=True), _seri(HAIKU, "high", 46, 50) + [{"bozuk": 1}])
        self.assertEqual((r["hucre"], r["terfi"]), ({}, []))


def _g(dk, havuz, kalan, sif):
    return {"zaman": (S + timedelta(minutes=dk)).isoformat(), "havuz": havuz, "pencere": "5s", "kalan": kalan,
            "sifirlama": sif}


def _c(dk, model, efor, havuz="claude_max"):
    return {"zaman": (S + timedelta(minutes=dk)).isoformat(), "model": model, "efor": efor, "havuz": havuz}


class Kalibre(unittest.TestCase):
    SIF = (S + timedelta(hours=5)).isoformat()

    def _veri(self):
        def d(x):
            x["siniflar"]["ucuz_isci"] = {"s_p": {"claude": {"haiku@medium": 1, "sonnet@medium": 5}}}
        return O.veri(d)

    def test_kalibre_veri_yoksa_olculmedi(self):
        r = araclar.sp_kalibre(self._veri(), [], [])
        self.assertEqual(r["claude"]["sonnet@medium"], {"olculen": None, "etiket": "ÖLÇÜLMEDİ", "varsayilan": 5})

    def test_kalibre_saf_araliklardan_oran(self):
        g, c, kalan, t = [], [], 0.9, 0
        for model, efor, dus in [(HAIKU, "medium", 0.01)] * 3 + [(SONNET, "medium", 0.04)] * 3:
            g.append(_g(t, "claude_max", kalan, self.SIF))
            c.append(_c(t + 1, model, efor))
            kalan -= dus
            t += 10
        g.append(_g(t, "claude_max", kalan, self.SIF))
        c += [_c(t + 1, HAIKU, "medium"), _c(t + 2, SONNET, "medium")]                      # karışık aralık atlanır
        g.append(_g(t + 10, "claude_max", kalan - 0.2, self.SIF))
        r = araclar.sp_kalibre(self._veri(), g, c)
        self.assertEqual(r["claude"]["sonnet@medium"]["olculen"], 4.0)
        self.assertEqual(r["claude"]["haiku@medium"]["olculen"], 1.0)

    def test_kalibre_sifirlama_araligi_sayilmaz(self):
        g = [_g(0, "claude_max", 0.2, self.SIF), _g(10, "claude_max", 0.9, (S + timedelta(hours=10)).isoformat())]
        r = araclar.sp_kalibre(self._veri(), g, [_c(5, SONNET, "medium")])
        self.assertIsNone(r["claude"]["sonnet@medium"]["olculen"])

    def test_kalibre_cli_bos_veride_cokmez_ve_yazmaz(self):
        b = io.StringIO()
        with redirect_stdout(b):
            self.assertEqual(araclar.olc_main(["kalibre", "--json"]), 0)
        json.loads(b.getvalue())
        self.assertNotIn("s_p_kalibre", kota.durum_oku())


if __name__ == "__main__":
    unittest.main()
