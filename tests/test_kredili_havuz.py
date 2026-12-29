"""Kredili (kullandıkça öde) OpenAI uyumlu API havuzu: kredi bakiyesi okuma, 401/403 durumu, kapalı platform, bakiye
bilinmiyorsa seçilmeme, abonelik havuzlarından sonra gelme, erişim düzeyinde sınıf sınırı (zayıf model üst sınıfa asla).
Ağ ve model yok (sahte G/Ç); sır sızıntısı denetlenir."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import _ortak as O
from ork import araclar as A
from ork import kota, secici

S = O.SIMDI
SAHTE_SIR = "SIR-kredili-0000-sentetik"
ENV = "ORNEK_TEST_API_KEY"


def kredili(durum="aktif", tam=100, taban=5, siniflar=("mekanik", "basit", "arastirma"), glm=True):
    """veri71 'bedava' platformunu kredili havuza çevirir: yalnız iki üst seviye model, sınıf sınırlı."""
    def d(x):
        p = x["platformlar"]["platformlar"]["bedava"]
        p["ucret"], p["durum"] = "kredi", durum
        p["kota"] = {"tur": "uc", "yol": "/quota", "birim": "kredi", "kredi_tam_cr": tam, "kredi_taban_cr": taban}
        p.pop("bitis", None)
        ys = list(siniflar)
        p["erisim"] = {"deepseek-v4.1-flash": {"slug": "deepseek-v4.1-flash", "eforlar": ["high"], "havuz": "bedava",
                                               "z_duzeltme": -2, "yalniz_siniflar": ys}}
        if glm:
            p["erisim"]["glm-5.3"] = {"slug": "glm-5.3", "eforlar": ["high"], "havuz": "bedava", "z_duzeltme": -2,
                                      "tekil_secim": False, "yalniz_siniflar": ys}
        h = x["platformlar"]["havuzlar"]["bedava"]
        h["bedava"], h["harcanabilir"] = False, False
        h.pop("bitis", None)
    return d


def kota_kredili(oran=0.8, durum="ok", **kw):
    k = O.kota71(**kw)
    k["havuzlar"]["bedava"] = {"durum": durum, "pencereler": {} if durum != "ok" else {
        "gun": {"kalan": oran, "sifirlama": (S + O.timedelta(hours=15)).isoformat(), "kaynak": "api_quota"},
        "5dk": {"kalan": 1.0, "sifirlama": (S + O.timedelta(minutes=5)).isoformat(), "kaynak": "api_quota"}}}
    return k


class KrediOkuma(unittest.TestCase):
    API = {"kota_birimi": "kredi", "kredi_tam_cr": 100, "kredi_taban_cr": 5, "gun_tavan": 25_000_000,
           "anahtar_env": ENV}

    def test_api_ayari_ucret_kredi_birimi_kredi(self):
        v = O.veri71(kredili())
        api = v.api_ayari("bedava")
        self.assertEqual(api["kota_birimi"], "kredi")
        self.assertEqual((api["kredi_tam_cr"], api["kredi_taban_cr"]), (100, 5))

    def test_bakiye_orani_ve_tutulan_dusulur(self):
        out = kota.bedava_kota_coz({"remaining_cr": 60, "held_cr": 10, "cap": 2_500_000, "used_tokens": 500_000,
                                    "window_minutes": 5}, {}, simdi=S, api=self.API)
        self.assertAlmostEqual(out["kalan"] / out["tavan"], 0.5)                  # (60 - 10) / 100
        self.assertEqual(out["kredi"]["kullanilabilir_cr"], 50)
        self.assertEqual(out["tavan"], 25_000_000)
        self.assertEqual(out["pencere_kalan"], 2_000_000)

    def test_taban_ve_alti_havuzu_kapatir(self):
        for cr, held in ((5, 0), (4.99, 0), (30, 26), (0, 0)):
            out = kota.bedava_kota_coz({"remaining_cr": cr, "held_cr": held}, {}, simdi=S, api=self.API)
            self.assertEqual(out["kalan"], 0.0, (cr, held))

    def test_bakiye_yoksa_bilinmiyor(self):
        self.assertIsNone(kota.bedava_kota_coz({"cap": 1, "used_tokens": 0}, {}, simdi=S, api=self.API))
        self.assertIsNone(kota.bedava_kota_coz({"remaining_cr": "x"}, {}, simdi=S, api=self.API))

    def test_gunluk_token_kalani_kucukse_o_gecer(self):
        out = kota.bedava_kota_coz({"remaining_cr": 100, "daily_limit_tokens": 1000, "daily_remaining_tokens": 100},
                                   {}, simdi=S, api=self.API)
        self.assertAlmostEqual(out["kalan"] / out["tavan"], 0.1)

    def test_tam_tanimsizsa_kapi_olarak_calisir(self):
        api = dict(self.API, kredi_tam_cr=None, kredi_taban_cr=None)
        self.assertAlmostEqual(kota.bedava_kota_coz({"remaining_cr": 0.5}, {}, simdi=S, api=api)["kalan"]
                               / 25_000_000, 1.0)
        self.assertEqual(kota.bedava_kota_coz({"remaining_cr": 0}, {}, simdi=S, api=api)["kalan"], 0.0)

    def test_ucretsiz_modda_kredi_alani_yok(self):
        out = kota.bedava_kota_coz({"daily_limit_tokens": 10, "daily_remaining_tokens": 5}, {}, simdi=S,
                                   api={"gun_tavan": 10})
        self.assertIsNone(out["kredi"])


class AnahtarDurumu(unittest.TestCase):
    API = KrediOkuma.API

    def setUp(self):
        for f in Path(O.GECICI).glob("*"):
            if f.is_file():
                f.unlink()

    def test_401_anahtar_gecersiz_tek_satir_yonlendirme(self):
        pen, neden = kota.bedava_limits("bedava", self.API, S, _get=lambda *a: (401, {}, {"error": "x"}),
                                        _anahtar=lambda: SAHTE_SIR)
        self.assertIsNone(pen)
        self.assertIn("ANAHTAR GEÇERSİZ", neden)
        self.assertIn("HTTP 401", neden)
        self.assertIn(ENV, neden)
        self.assertNotIn("\n", neden)
        self.assertTrue(kota.kapali_neden_mi(neden))
        self.assertNotIn(SAHTE_SIR, json.dumps([pen, neden, kota.durum_oku()], default=str))

    def test_403_sart_onayi(self):
        pen, neden = kota.bedava_limits("bedava", self.API, S, _anahtar=lambda: SAHTE_SIR,
                                        _get=lambda *a: (403, {}, {"error": {"code": "terms_not_accepted"}}))
        self.assertIsNone(pen)
        self.assertIn("ŞART ONAYI EKSİK", neden)
        self.assertTrue(kota.kapali_neden_mi(neden))

    def test_401_havuzu_kapali_yapar_bilinmiyor_degil(self):
        v = O.veri71(kredili())
        an = kota.oku(v, S, onbellek=False, claude="5s=80,hafta=60",
                      adaptor={"codex": lambda: None,
                               "bedava": lambda h, a, s: kota.bedava_limits(h, dict(self.API), s,
                                                                            _get=lambda *x: (401, {}, None),
                                                                            _anahtar=lambda: SAHTE_SIR)})
        hv = an["havuzlar"]["bedava"]
        self.assertEqual(hv["durum"], "kapali")
        self.assertTrue(any("ANAHTAR GEÇERSİZ" in n for n in hv["notlar"]), hv["notlar"])

    def test_kredi_modunda_bakiye_yoksa_tahmin_yok(self):
        # eski bir ücretsiz dönem durumu (sıfırlamadan önce) kredi modunda %100 tahminine dönüşmez
        kota.durum_guncelle(lambda dd: dd.setdefault("bedava", {}).__setitem__("bedava", {
            "zaman": S.timestamp() - 3 * 86400, "kalan": 1000.0, "tavan": 1000.0, "reset": None}))
        pen, neden = kota.bedava_limits("bedava", self.API, S, _get=lambda *a: (200, {}, {"cap": 1}),
                                        _anahtar=lambda: SAHTE_SIR)
        self.assertIsNone(pen)
        self.assertIn("kredi", neden)
        # aynı koşulda ücretsiz modda tahmin davranışı korunur
        pen2, _ = kota.bedava_limits("bedava", {"gun_tavan": 1000, "anahtar_env": ENV}, S,
                                     _get=lambda *a: (503, {}, None), _anahtar=lambda: SAHTE_SIR)
        self.assertEqual(pen2["gun"]["kaynak"], "tahmin")

    def test_kredi_okundu_pencere_ve_durum_kaydi(self):
        pen, neden = kota.bedava_limits("bedava", self.API, S, _anahtar=lambda: SAHTE_SIR,
                                        _get=lambda *a: (200, {}, {"remaining_cr": 55, "held_cr": 5}))
        self.assertIsNone(neden)
        self.assertAlmostEqual(pen["gun"]["kalan"], 0.5)
        self.assertEqual(kota.durum_oku()["bedava"]["bedava"]["kredi"]["kullanilabilir_cr"], 50)

    def test_metin_ciktisi_kredi_gosterir(self):
        v = O.veri71(kredili())
        an = kota.oku(v, S, onbellek=False, claude="5s=80,hafta=60",
                      adaptor={"codex": lambda: None,
                               "bedava": lambda h, a, s: kota.bedava_limits(
                                   h, dict(self.API), s, _anahtar=lambda: SAHTE_SIR,
                                   _get=lambda *x: (200, {}, {"remaining_cr": 40, "concurrency_limit": 8}))})
        metin = kota.metin(an) if hasattr(kota, "metin") else json.dumps(an)
        self.assertIn("40.0 CR", metin)

    def test_kapali_platformda_okuma_basariliysa_acma_notu(self):
        v = O.veri71(kredili(durum="kapali"))
        an = kota.oku(v, S, onbellek=False, claude="5s=80,hafta=60",
                      adaptor={"codex": lambda: None,
                               "bedava": lambda h, a, s: kota.bedava_limits(
                                   h, dict(self.API), s, _anahtar=lambda: SAHTE_SIR,
                                   _get=lambda *x: (200, {}, {"remaining_cr": 40}))})
        self.assertTrue(any("platform durumu 'kapali'" in n for n in an["havuzlar"]["bedava"]["notlar"]))


class KrediliSecim(unittest.TestCase):
    def sec(self, istek, kota_=None, veri=None, **kw):
        return secici.sec(dict(istek), veri or O.veri71(kredili(**kw)), kota_ if kota_ is not None else kota_kredili(),
                          {}, S)

    def test_kapali_platform_hic_aday_olmaz(self):
        r = self.sec({"sinif": "basit", "veri": "genel"}, durum="kapali")
        self.assertNotEqual(r["secim"]["havuz"], "bedava")
        self.assertFalse(any("deepseek" in k or "glm" in k for k in r["elenen"]) and
                         any(a.startswith("deepseek") for a in r["E"]))

    def test_bakiye_bilinmiyorsa_secilmez(self):
        for durum in ("bilinmiyor", "kapali"):
            r = self.sec({"sinif": "basit", "veri": "genel", "yalniz_havuz": ["bedava"]},
                         kota_kredili(durum=durum))
            self.assertNotEqual(r.get("durum"), "secildi", r.get("durum"))

    def test_bakiye_okunamayan_kapasite_gerekcesi(self):
        v = O.veri71(kredili())
        i = secici.istek_hazirla({"sinif": "basit", "veri": "genel"}, v)
        adaylar, _ = secici.adaylari_uret(i, v, {}, S)
        a = next(x for x in adaylar if x["havuz"] == "bedava")
        k = kota_kredili(durum="bilinmiyor")
        kap = secici.kapasite(a, i, v, k, {}, S, None, {})
        self.assertFalse(kap["uygun"])
        self.assertIn("kredili havuz bakiyesi okunamadı", kap["neden"])

    def test_okunan_kredili_havuz_abonelik_havuzlarindan_sonra(self):
        v = O.veri71(kredili())
        i = secici.istek_hazirla({"sinif": "basit", "veri": "genel"}, v)
        adaylar, _ = secici.adaylari_uret(i, v, {}, S)
        a = next(x for x in adaylar if x["havuz"] == "bedava")
        kap = secici.kapasite(a, i, v, kota_kredili(), {}, S, None, {})
        self.assertTrue(kap["uygun"])
        self.assertEqual(kap["katman"], secici.KREDI_KATMAN)
        self.assertGreater(kap["katman"], 3)                  # ana havuz (3) önde
        r = self.sec({"sinif": "basit", "veri": "genel"})
        self.assertNotEqual(r["secim"]["havuz"], "bedava")    # Claude/Codex/agy sığarken kredili havuz seçilmez

    def test_ucretsiz_havuz_hala_katman_sifir(self):
        r = secici.sec({"sinif": "basit", "veri": "genel"}, O.veri71(), O.kota71(), {}, S)
        self.assertEqual(r["secim"]["havuz"], "bedava")
        self.assertEqual(r["secim"]["katman"], 0)

    def test_yalniz_kredili_havuzda_basit_secilir_ust_siniflar_asla(self):
        r = self.sec({"sinif": "basit", "veri": "genel", "yalniz_havuz": ["bedava"]})
        self.assertEqual(r["durum"], "secildi")
        self.assertEqual(r["secim"]["rol"], "deepseek_flash")
        self.assertEqual(r["secim"]["efor"], "high")
        for sinif in ("normal", "kod", "zor", "kritik"):
            r = self.sec({"sinif": sinif, "veri": "genel", "yalniz_havuz": ["bedava"]})
            self.assertNotEqual((r.get("secim") or {}).get("havuz"), "bedava", sinif)

    def test_erisim_sinif_siniri_z_yetse_de_asilmaz(self):
        # Z (27) basit için yeter; erişim kuralı yalnız mekanik diyorsa basit işte yine seçilmez
        r = self.sec({"sinif": "basit", "veri": "genel", "yalniz_havuz": ["bedava"]}, siniflar=("mekanik",))
        self.assertNotEqual(r.get("durum"), "secildi")
        self.assertTrue(any("erişim kuralı: yalnız mekanik" in v for v in r["elenen"].values()), r["elenen"])
        r2 = self.sec({"sinif": "mekanik", "veri": "genel", "yalniz_havuz": ["bedava"]}, siniflar=("mekanik",))
        self.assertEqual(r2["durum"], "secildi")

    def test_zayif_model_erisimde_yoksa_hic_aday_degil(self):
        v = O.veri71(kredili())
        i = secici.istek_hazirla({"sinif": "mekanik", "alan": "mekanik", "alt_alan": "toplu", "veri": "genel"}, v)
        adaylar, elenen = secici.adaylari_uret(i, v, {}, S)
        modeller = {x["kimlik"] for x in adaylar if x["havuz"] == "bedava"}
        self.assertTrue(modeller <= {"deepseek-v4.1-flash"}, modeller)       # glm tekil değil
        for zayif in ("qwen3.8-flash-next", "gemma-4-31b", "dots-ocr"):
            self.assertNotIn(zayif, {x["kimlik"] for x in adaylar})
            self.assertFalse(any(zayif in k.split("|")[0] for k in elenen))
        self.assertNotIn("none", {x["efor"] for x in adaylar if x["havuz"] == "bedava"})   # yalnız yüksek efor

    def test_glm_yalniz_suru_icinde(self):
        v = O.veri71(kredili())
        i = secici.istek_hazirla({"sinif": "basit", "veri": "genel", "suru": True}, v)
        adaylar, _ = secici.adaylari_uret(i, v, {}, S)
        self.assertIn("glm-5.3", {x["kimlik"] for x in adaylar if x["havuz"] == "bedava"})
        i2 = secici.istek_hazirla({"sinif": "basit", "veri": "genel"}, v)
        adaylar2, elenen2 = secici.adaylari_uret(i2, v, {}, S)
        self.assertNotIn("glm-5.3", {x["kimlik"] for x in adaylar2})

    def test_hafta_plani_kredili_ana_havuzdan_sonra(self):
        v = O.veri71(kredili())
        plan = secici.hafta_plani(v, kota_kredili(), {}, S)
        durumlar = {x["havuz"]: x["durum"] for x in plan["havuzlar"]}
        self.assertEqual(durumlar["bedava"], "KREDİ")
        self.assertGreater(plan["sira"].index("bedava"), plan["sira"].index("claude_max"))

    def test_token_kotasi_payi_modelin_harcamasiyla_olceklenir(self):
        def pay(sp):
            def d(x):
                kredili()(x)
                if sp:
                    x["platformlar"]["havuzlar"]["bedava"]["s_p"] = {"deepseek-v4.1-flash": sp}
            v = O.veri71(d)
            i = secici.istek_hazirla({"sinif": "basit", "veri": "genel"}, v)
            adaylar, _ = secici.adaylari_uret(i, v, {}, S)
            a = next(x for x in adaylar if x["havuz"] == "bedava" and x["kimlik"] == "deepseek-v4.1-flash")
            return secici.kapasite(a, i, v, kota_kredili(), {}, S, None, {})["paylar"]["gun"]
        self.assertAlmostEqual(pay(2.0), 2 * pay(None))

    def test_alt_ajan_katman_kapsam_ici_once_kod_ve_saglik_disi(self):
        def d(x):
            kredili()(x)
            p = x["platformlar"]["platformlar"]["bedava"]
            h = x["platformlar"]["havuzlar"]["bedava"]
            p["gizlilik"] = h["gizlilik"] = "ozel"
            h["alt_ajan_katman"] = 0
            h["alt_ajan_siniflar"] = ["mekanik", "basit", "arastirma"]
            x["modeller"]["modeller"]["deepseek-v4.1-flash"]["varyantlar"]["high"]["z"] = 41
            x["kullanici-kurallari"]["bedava_istisna"] = [
                {"platform": "bedava", "havuz": "bedava", "bitis": None, "anahtar_env": ENV,
                 "veri": "kisisel", "gizlilik": "ozel"}
            ]
        v = O.veri71(d)
        k = kota_kredili(oran=0.9)
        r_basit = secici.sec(secici.istek_hazirla({"sinif": "basit", "veri": "kisisel"}, v), v, k, {}, S)
        self.assertEqual((r_basit.get("secim") or {}).get("havuz"), "bedava")
        r_aras = secici.sec(secici.istek_hazirla({"sinif": "arastirma", "veri": "kisisel"}, v), v, k, {}, S)
        self.assertEqual((r_aras.get("secim") or {}).get("havuz"), "bedava")
        r_kod = secici.sec(secici.istek_hazirla({"sinif": "kod", "veri": "genel"}, v), v, k, {}, S)
        self.assertNotEqual((r_kod.get("secim") or {}).get("havuz"), "bedava")
        r_sag = secici.sec(secici.istek_hazirla({"sinif": "basit", "veri": "saglik"}, v), v, k, {}, S)
        self.assertNotEqual((r_sag.get("secim") or {}).get("havuz"), "bedava")

    def test_alt_ajan_katman_kapsam_ici_soguma_yedege_gecer(self):
        def d(x):
            kredili()(x)
            p = x["platformlar"]["platformlar"]["bedava"]
            h = x["platformlar"]["havuzlar"]["bedava"]
            p["gizlilik"] = h["gizlilik"] = "ozel"
            h["alt_ajan_katman"] = 0
            h["alt_ajan_siniflar"] = ["mekanik", "basit", "arastirma"]
            x["modeller"]["modeller"]["deepseek-v4.1-flash"]["varyantlar"]["high"]["z"] = 41
            x["modeller"]["modeller"]["qwen3.8-flash-next"]["varyantlar"]["xhigh"] = {
                "z": 40, "z_kaynak": "aa", "gorev_usd": 0.57}
            p["erisim"]["qwen3.8-flash-next"] = {
                "slug": "qwen3.8-flash-next", "eforlar": ["xhigh"], "havuz": "bedava",
                "z_duzeltme": -2, "yalniz_siniflar": ["mekanik", "basit", "arastirma"]
            }
            x["kullanici-kurallari"]["bedava_istisna"] = [
                {"platform": "bedava", "havuz": "bedava", "bitis": None, "anahtar_env": ENV,
                 "veri": "kisisel", "gizlilik": "ozel"}
            ]
        v = O.veri71(d)
        k = kota_kredili(oran=0.9)
        dur = {"soguma": {"bedava:deepseek-v4.1-flash": {
            "busy_until": (S + O.timedelta(minutes=10)).isoformat(), "neden": "503"}}}
        r = secici.sec(secici.istek_hazirla({"sinif": "arastirma", "veri": "kisisel"}, v), v, k, dur, S)
        self.assertEqual((r.get("secim") or {}).get("kimlik"), "qwen3.8-flash-next")
        self.assertEqual((r.get("secim") or {}).get("havuz"), "bedava")


class KapaliPlatformCagri(unittest.TestCase):
    def _cagir(self, v, argv):
        tampon = io.StringIO()
        with redirect_stdout(tampon):
            kod = A.bedava_main(argv, _post=lambda r: self.fail("ağ çağrısı olmamalı"), _veri=v)
        return kod, tampon.getvalue()

    def _veri(self, durum):
        def d(x):
            kredili(durum=durum)(x)
            x["kullanici-kurallari"]["bedava_istisna"] = [{"platform": "bedava", "havuz": "bedava", "bitis": None,
                                                           "anahtar_env": ENV, "veri": "yalniz_genel"}]
        return O.veri71(d)

    def test_kapali_platform_istek_atmaz_kuru_tarama_calisir(self):
        v = self._veri("kapali")
        with tempfile.TemporaryDirectory() as dz:
            f = Path(dz, "i.txt")
            f.write_text("Fransa'nın başkenti neresidir?", encoding="utf-8")
            kod, cikti = self._cagir(v, ["calistir", "--model", "deepseek-v4.1-flash:high", "--istem", str(f),
                                         "--veri", "genel"])
            self.assertEqual(kod, 2)
            self.assertIn("platform kapalı (kapali)", cikti)
            kod2, _ = self._cagir(v, ["calistir", "--model", "x", "--istem", str(f), "--veri", "genel", "--kuru"])
            self.assertEqual(kod2, 0)


if __name__ == "__main__":
    unittest.main()
