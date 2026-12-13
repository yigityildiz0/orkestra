"""Eski model arşivi (plan 2026-12-13 §8): kullanılmayan, yeni halefi olan eski kayıtlar silinmez; data/arsiv/modeller-eski.json
dosyasına taşınır. Arşiv canlı kural değildir: Veri yüklemez, seçici görmez. Yasak (Fable/Carbon/Argon) hat düzeyindedir:
arşive taşınan eski kayıt ve gelecekteki sürümler yine seçilemez. Sentetik kural; gerçek kişisel dosya yalnız okunur."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import _ortak as O
from ork import guncelle as G
from ork.veri import Veri, json_oku, sema_dogrula
from test_guncelle import _cm, _kaynak, _veri_dizini

ARSIV = O.KOK / "data" / "arsiv" / "modeller-eski.json"
TASINAN = ("claude-fable-5-1", "gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna")
YASAK = {"saglayici_hat": ["anthropic/fable", "google/carbon", "google/argon"], "takma_ad": ["fable", "carbon", "argon"]}


def _genel():
    return json_oku(O.KOK / "data" / "modeller.json")


def _arsiv():
    return json_oku(ARSIV)


class ArsivDosyasi(unittest.TestCase):
    def test_arsiv_var_ve_sema_uygun(self):
        self.assertTrue(ARSIV.exists(), "data/arsiv/modeller-eski.json yok")
        sema = json_oku(O.KOK / "data" / "sema" / "modeller.schema.json")
        self.assertEqual(sema_dogrula(_arsiv(), sema), [])

    def test_tasinanlar_arsivde_canlida_yok(self):
        a, g = _arsiv()["modeller"], _genel()["modeller"]
        for k in TASINAN:
            self.assertIn(k, a, k)
            self.assertNotIn(k, g, k)

    def test_kayit_kaybi_yok_ve_gecmise_islendi(self):
        for k, m in _arsiv()["modeller"].items():
            self.assertEqual(m["durum"], "eski_nesil", k)
            son = m["gecmis"][-1]
            self.assertIn("arşive", son.get("not", ""), k)
            self.assertTrue(son.get("halef"), k)

    def test_arsivdeki_halefler_canlida_aktif(self):
        g = _genel()["modeller"]
        for k, m in _arsiv()["modeller"].items():
            self.assertEqual(g[m["gecmis"][-1]["halef"]]["durum"], "aktif", k)

    def test_canli_kuralda_adi_gecmez(self):
        g = _genel()
        for bolum in ("roller", "liderler", "rotalar", "gorsel_modeller"):
            metin = json.dumps(g.get(bolum), ensure_ascii=False)
            for k in _arsiv()["modeller"]:
                self.assertNotIn(k, metin, f"{bolum} içinde {k}")
        for ad in ("siniflar", "imzalar", "platformlar.ornek"):
            metin = (O.KOK / "data" / f"{ad}.json").read_text(encoding="utf-8")
            for k in _arsiv()["modeller"]:
                self.assertNotIn(k, metin, f"{ad}.json içinde {k}")

    @unittest.skipUnless(O.GERCEK_VAR, O.GERCEK_NEDEN)
    def test_kisisel_katmanda_adi_gecmez(self):
        for ad in ("platformlar.json", "kullanici-kurallari.json"):
            metin = (O.KISISEL / ad).read_text(encoding="utf-8-sig")
            for k in _arsiv()["modeller"]:
                self.assertNotIn(k, metin, f"~/.orkestra/{ad} içinde {k}")


class ArsivSeciciyeGirmez(unittest.TestCase):
    def test_veri_arsivi_yuklemez(self):
        v = Veri.yukle(O.KOK / "data", O.GECICI)
        for k in _arsiv()["modeller"]:
            self.assertNotIn(k, v.model_kayitlari)

    def test_kaynak_kodda_arsive_yalniz_guncelle_dokunur(self):
        for f in sorted((O.KOK / "scripts").rglob("*.py")):
            if f.name == "guncelle.py":
                continue
            self.assertNotIn("modeller-eski", f.read_text(encoding="utf-8"), f.name)


def _gercek_veri():
    v = Veri.yukle(O.KOK / "data", O.GECICI)           # kaynaklar["modeller"] -> data/modeller.json (arşiv komşu dizinde)
    v.kurallar = {"yasak": YASAK}
    return v


class YasakArsivdenSonra(unittest.TestCase):
    def test_arsive_giden_fable_yine_yasak(self):
        v = _gercek_veri()
        self.assertNotIn("claude-fable-5-1", v.model_kayitlari)
        self.assertTrue(v.yasak_mi("claude-fable-5-1")[0])
        self.assertTrue(G.siniflandir("claude-fable-5-1", v, {"gorev": "chat"})["yasak"])

    def test_yasak_aileye_ait_hayali_yeni_kimlik_secilemez(self):
        v = _gercek_veri()
        for slug in ("claude-fable-9-9", "claude-fable-6", "gemini-5-carbon", "gemini-9-argon", "claude-fable-5-1-max"):
            self.assertTrue(v.yasak_mi(slug)[0], slug)
        for slug in ("claude-fable-9-9", "claude-fable-6", "gemini-5-carbon", "gemini-9-argon"):
            self.assertEqual(G.siniflandir(slug, v, {"gorev": "chat"})["tur"], "yasak", slug)

    def test_yasak_olmayan_eski_kimlik_yasak_sayilmaz(self):
        self.assertFalse(_gercek_veri().yasak_mi("gpt-5.6-sol")[0])


class GuncelleArsivdeKimligiYenidenEklemez(unittest.TestCase):
    def test_siniflandir_arsiv_kimligini_arsiv_sayar(self):
        v = _gercek_veri()
        for k in TASINAN:
            c = G.siniflandir(k, v, {"gorev": "chat"})
            self.assertEqual(c["tur"], "arsiv", k)
            self.assertEqual(c["yasak"], k.startswith("claude-fable"), k)

    def test_katalogda_hala_gorunen_arsiv_kimligi_yeni_kayit_olarak_geri_gelmez(self):
        # yasak hattın arşive taşınan eski kaydı katalogda görünse de "yeni model" diye yeniden açılmaz
        with tempfile.TemporaryDirectory() as d:
            _veri_dizini(d)
            Path(d, "arsiv").mkdir()
            shutil.copy(ARSIV, Path(d, "arsiv", "modeller-eski.json"))
            kat = {"client_version": "0.170.0", "models": [_cm(k) for k in TASINAN]}
            r = G.calistir("hizli", kuru=True, vdir=d, kaynaklar=_kaynak(kat), simdi=O.SIMDI)
        self.assertEqual([x for x in r["model"] if "+ " in x], [])
        self.assertEqual([x for x in r["rol"] if "claude-fable-5-1" in x or "5.6" in x], [])


if __name__ == "__main__":
    unittest.main()
