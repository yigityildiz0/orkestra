"""Kova zinciri ve kova keşfi (havuz araştırması 2026-11-20): bir çağrı birden çok kovadan düşer (etkin kalan en
küçüğü, pay hepsine yazılır); kova/alt sayaç/limitId sabit listeden değil okumadan keşfedilir; bilinmeyen kova aday
olarak kaydedilir ve adı eşleşen model için güvenli tarafta iç içe sayılır. Güncelleme denetimleri (defter, havuz)."""
import json
import os
import tempfile
import unittest
from pathlib import Path

import _ortak as O
from ork import guncelle, kota, secici

S = O.SIMDI
IS = {"alan": "kod", "alt_alan": "otomasyon", "sinif": "normal", "veri": "genel", "yalniz_havuz": ["agy_gemini"]}


def _zincirli(d):
    d["platformlar"]["platformlar"]["agy"]["erisim"]["gemini-4-hydrogen"]["ek_havuzlar"] = [
        {"havuz": "agy_argon", "iliski": "bilinmiyor"}]


class KovaZinciri(unittest.TestCase):
    def test_zincir_pay_hepsine_yazilir(self):
        r = secici.sec(dict(IS), O.veri71(_zincirli), O.kota71(), {}, S)
        s = r["secim"]
        self.assertEqual(s["kimlik"], "gemini-4-hydrogen")
        self.assertIn("agy_argon:hafta", s.get("ek_paylar") or {})
        self.assertTrue(any("agy_argon" in z for z in s.get("zincir") or []))

    def test_zincir_uyesi_doluysa_aday_elenir(self):
        r0 = secici.sec(dict(IS), O.veri71(), O.kota71(agy_argon=0.0), {}, S)
        self.assertEqual(r0["secim"]["kimlik"], "gemini-4-hydrogen")       # zincirsiz: Argon kovası ilgisiz
        r = secici.sec(dict(IS), O.veri71(_zincirli), O.kota71(agy_argon=0.0), {}, S)
        self.assertNotEqual((r.get("secim") or {}).get("kimlik"), "gemini-4-hydrogen")
        self.assertTrue(any("zincir agy_argon" in str(x) for x in r["elenen"].values()))

    def test_ayri_iliski_zincire_girmez(self):
        def ayri(d):
            d["platformlar"]["platformlar"]["agy"]["erisim"]["gemini-4-hydrogen"]["ek_havuzlar"] = [
                {"havuz": "agy_argon", "iliski": "ayri"}]
        r = secici.sec(dict(IS), O.veri71(ayri), O.kota71(agy_argon=0.0), {}, S)
        self.assertEqual(r["secim"]["kimlik"], "gemini-4-hydrogen")

    def test_taban_onayi_zinciri_de_kapsar(self):
        def tabanli(d):
            _zincirli(d)
            d["kullanici-kurallari"]["tabanlar"]["agy_argon"] = {"hafta": 0.3}
        v, k = O.veri71(tabanli), O.kota71(agy_argon=0.6)        # pay ~%48 > taban üstü %30, < kalan %60
        r0 = secici.sec(dict(IS), v, k, {}, S)
        self.assertIn("zincir agy_argon", r0["elenen"]["hydrogen@high|agy"])
        r = secici.sec(dict(IS, sor_yanit="bu_is:agy_gemini"), v, k, {}, S)
        self.assertNotIn("zincir", r["elenen"].get("hydrogen@high|agy", ""))

    def test_aday_kova_adi_eslesen_modelde_ic_ice(self):
        k = O.kota71()
        k["aday_kovalar"] = [{"platform": "agy", "id": "gemini-hydrogen-weekly", "grup": "Gemini Hydrogen",
                              "kalan": 0.0}]
        r = secici.sec(dict(IS), O.veri71(), k, {}, S)
        self.assertNotEqual((r.get("secim") or {}).get("kimlik"), "gemini-4-hydrogen")
        self.assertTrue(any("aday kova" in str(x) for x in r["elenen"].values()))
        k["aday_kovalar"][0]["kalan"] = 0.9                                  # yeterliyse kullanılır, not düşer
        r2 = secici.sec(dict(IS), O.veri71(), k, {}, S)
        self.assertEqual(r2["secim"]["kimlik"], "gemini-4-hydrogen")
        self.assertIn("aday:agy/gemini-hydrogen-weekly", r2["secim"].get("ek_paylar") or {})

    def test_ilgisiz_aday_kova_etkisiz(self):
        k = O.kota71()
        k["aday_kovalar"] = [{"platform": "agy", "id": "baska-model-weekly", "grup": "Baska", "kalan": 0.0}]
        r = secici.sec(dict(IS), O.veri71(), k, {}, S)
        self.assertEqual(r["secim"]["kimlik"], "gemini-4-hydrogen")

    def test_kota_dus_zincir_paylari(self):
        k = O.kota71()
        a = {"havuz": "agy_gemini", "paylar": {"hafta": 0.1}, "ek_paylar": {"agy_argon:hafta": 0.2}}
        secici.kota_dus(k, a)
        self.assertAlmostEqual(k["havuzlar"]["agy_gemini"]["pencereler"]["hafta"]["kalan"], 0.8)
        self.assertAlmostEqual(k["havuzlar"]["agy_argon"]["pencereler"]["hafta"]["kalan"], 0.7)


class KovaKesfi(unittest.TestCase):
    def test_claude_oauth_alt_sayac_kesfi(self):
        p = kota.claude_coz({"five_hour": {"utilization": 81}, "seven_day": {"utilization": 53},
                             "seven_day_yenimodel": {"utilization": 4}})
        self.assertAlmostEqual(p["5s"]["kalan"], 0.19)
        self.assertAlmostEqual(p["hafta"]["kalan"], 0.47)
        self.assertEqual([x["ad"] for x in kota.SON_ALT_SAYACLAR], ["yenimodel"])

    def test_claude_pencere_etiketi_alt_sayac(self):
        p = kota.claude_coz({"windows": [{"label": "Current session", "used_percent": 81},
                                         {"label": "Weekly · all models", "used_percent": 53},
                                         {"label": "Weekly · Yenimodel", "used_percent": 4}]})
        self.assertAlmostEqual(p["hafta"]["kalan"], 0.47)                 # alt sayaç genel haftalık sayılmaz
        self.assertEqual([x["ad"] for x in kota.SON_ALT_SAYACLAR], ["yenimodel"])

    def test_codex_ek_limitid_aday_kova(self):
        pen, ek = kota.codex_coz({"rateLimits": {"limitId": "codex",
                                                 "primary": {"usedPercent": 10, "windowDurationMins": 300},
                                                 "secondary": {"usedPercent": 84, "windowDurationMins": 10080}},
                                  "rateLimitsByLimitId": {"codex": {}, "yeni-limit": {
                                      "secondary": {"usedPercent": 30, "windowDurationMins": 10080}}}})
        self.assertAlmostEqual(pen["hafta"]["kalan"], 0.16)
        self.assertEqual([x["id"] for x in ek["aday_kovalar"]], ["yeni-limit:hafta"])
        self.assertAlmostEqual(ek["aday_kovalar"][0]["kalan"], 0.7)

    def test_aday_kova_kaydi(self):
        an = {"aday_kovalar": [{"platform": "agy", "id": "yeni-kova", "grup": "G", "kalan": 0.5}], "notlar": []}
        kota.aday_kova_notlari(an)
        self.assertTrue(any("yeni kova: agy/yeni-kova" in n for n in an["notlar"]))
        d = kota.aday_kova_kaydet(an, S)
        d = kota.aday_kova_kaydet(an, S)
        self.assertEqual(d["agy/yeni-kova"]["bulgu_sayisi"], 2)


class GuncelleDenetimleri(unittest.TestCase):
    def _defter(self, metin):
        f = Path(tempfile.mkdtemp(prefix="ork-defter-")) / "Defter.md"
        f.write_text(metin, encoding="utf-8")
        return f

    def test_defter_sayimi(self):
        f = self._defter("| No | a | b |\n|---|---|---|\n| G01 | x | `scripts/ork/secici.py` | KARŞILANIYOR |\n"
                         "| G02 | x | y | KISMEN |\n| G03 | x | y | YOK |\n| G04 | x | `scripts/ork/yok_boyle.py` | "
                         "KARŞILANIYOR |\n| G69 | x | y | YOK (kapsam dışı) |\n")
        d = guncelle.defter_denetle(O.veri71(), yol=f)
        self.assertEqual((d["karsilanan"], d["toplam"]), (2, 4))
        self.assertEqual(d["eksikler"], ["G02 (KISMEN)", "G03 (YOK)"])
        self.assertEqual(d["kanit_eksik"], ["G04: scripts/ork/yok_boyle.py"])
        self.assertIn("DEFTER    2/4 karşılanıyor", guncelle.defter_satiri(d))

    def test_defter_yoksa_sessiz(self):
        v = O.veri71()
        self.assertIsNone(guncelle.defter_yolu(v))
        self.assertIsNone(guncelle.defter_denetle(v))
        self.assertIsNone(guncelle.defter_satiri(None))

    def test_havuz_denetimi_olcum_onerisi_ve_yeni_kova(self):
        def tahmin(d):
            _zincirli(d)
            d["platformlar"]["platformlar"]["agy"]["erisim"]["gemini-4-hydrogen"]["kova_zinciri_durum"] = "tahmin"
        kok = Path(os.environ["ORKESTRA_DIR"])
        (kok / "aday-kovalar.json").write_text(json.dumps({"agy/yeni-kova": {"grup": "G", "bulgu_sayisi": 1}}),
                                               encoding="utf-8")
        try:
            h = guncelle.havuz_denetimi(O.veri71(tahmin))
        finally:
            (kok / "aday-kovalar.json").unlink()
        self.assertTrue(any("gemini-4-hydrogen kova zinciri tahmin" in x for x in h["olcum_onerisi"]))
        self.assertTrue(any(x.startswith("YENİ KOVA agy/yeni-kova") for x in h["satirlar"]))

    def test_arastirma_plani_havuz_konulari(self):
        konular = {k for k, _ in guncelle.ARASTIRMA_KONULARI}
        self.assertTrue({"havuz_yapisi", "gorev_maliyeti", "yeni_model", "yeni_efor", "fiyat", "limit_kota"} <= konular)
        self.assertIn("kova", guncelle.WEB_LISTELERI)


if __name__ == "__main__":
    unittest.main()
