"""Beklenen maliyet (2026-12-21): Q'yu karşılayan adaylar tek ölçekte yarışır: BM = λ·c + L·p. Kıtlaşan havuz pahalanır,
yetersiz çıktı riski parayla ölçülür. Önce-sor hattı (Astra) dengede öndeyse sorulur. Ağ ve model yok."""
import unittest
from datetime import timedelta

import _ortak as O
from ork import secici

S = O.SIMDI
ISLER = [
    {"alan": "kod", "alt_alan": "gunluk", "sinif": "kod", "veri": "genel"},
    {"alan": "kod", "alt_alan": "zor_ajan", "sinif": "zor", "veri": "genel"},
    {"alan": "arastirma", "alt_alan": "sentez", "sinif": "arastirma", "veri": "genel"},
    {"sinif": "basit", "veri": "genel"},
    {"sinif": "normal", "veri": "genel"},
    {"sinif": "kritik", "veri": "genel"},
]


def _aday(id_, z, c, **ek):
    return {"id": id_, "platform": "codex", "yol": "codex-exec", "havuz": "codex_plus", "efor": "high", "aile": "openai", "z_etkin": z, "q": z,
            "c": c, "g": c, "dk": 1, "katman": 1, "rho": 1.0, "pay": 0.0, "m": 1.0, **ek}


class BeklenenMaliyet(unittest.TestCase):
    def _sira(self, adaylar, v=None, delta=2, olcut="z", **i):
        return secici.sirala(adaylar, v or O.veri71(), {"Q": 41, "sinif": "kod", "kip": "normal", **i}, delta, olcut)

    def test_elle_hesap(self):
        # codex tempo ağırlığı w: λ = 1/w; L(kod) = 8, p = 0,25·2^(-(z-41)/5)
        a = self._sira([_aday("x", 46, 1.0)])[0]
        self.assertAlmostEqual(a["p_hata"], 0.125)
        self.assertAlmostEqual(a["P"], a["lam"] * 1.0 + 8 * 0.125)

    def test_kucuk_zeka_farki_pahaliyi_haklamaz_buyuk_fark_haklar(self):
        self.assertEqual(self._sira([_aday("ucuz", 46, 0.4), _aday("pahali", 48, 3.0)])[0]["id"], "ucuz")
        self.assertEqual(self._sira([_aday("ucuz", 41, 0.4), _aday("zeki", 56, 1.0)])[0]["id"], "zeki")

    def test_dis_kanit_ucuza_ciddi_is_zekiye_kaydirir(self):
        ad = lambda: [_aday("ucuz", 41, 0.4), _aday("zeki", 46, 1.6)]
        self.assertEqual(self._sira(ad(), dis_kanit="test")[0]["id"], "ucuz")
        self.assertEqual(self._sira(ad(), ciddi=True)[0]["id"], "zeki")

    def test_devralinan_olcum_asagi_cekmez(self):
        ek = dict(q_kaynak="vals:x")
        a = self._sira([_aday("yeni", 58, 1, **{**ek, "q": 40, "devralinan": True}), _aday("eski", 50, 1, **{**ek, "q": 60})], olcut="vals:x")
        self.assertEqual(next(x for x in a if x["id"] == "yeni")["z_son"], 58)

    def test_kitlasan_havuz_pahalanir(self):
        lam = [self._sira([_aday("x", 46, 1.0, rho=r)])[0]["lam"] for r in (5.0, 1.0, 0.5, 0.1, 0.0)]
        self.assertEqual(lam, sorted(lam))
        self.assertLess(lam[0], lam[-1])

    def test_kampanya_yalniz_araliginda(self):
        h = {"kampanya": {"carpan": 0.5, "baslangic": (S - timedelta(days=1)).isoformat(), "bitis": (S + timedelta(days=1)).isoformat()}}
        self.assertEqual([secici.kampanya_carpani(h, S + timedelta(days=g)) for g in (-2, 0, 2)], [1.0, 0.5, 1.0])
        self.assertEqual(secici.kampanya_carpani({}, S), 1.0)

    def test_uzun_istem_fiyat_katmani(self):
        m = {"fiyat": {"katman": {"istem_ustu": 100000, "carpan": 5}}}
        self.assertEqual([secici._fiyat_katmani(m, {"baglam_gerek": b}) for b in (None, 100000, 100001)], [1.0, 1.0, 5.0])

    def test_yasak_surum_secilmez_ailesi_serbest(self):
        def d(x):
            x["kullanici-kurallari"]["yasak"]["kimlik"] = ["claude-opus-5-5"]
        v = O.veri71(d)
        self.assertTrue(v.yasak_mi("claude-opus-5-5")[0])
        self.assertFalse(v.yasak_mi("claude-opus-5-6")[0])
        r = secici.sec({"sinif": "kritik", "veri": "genel"}, v, O.kota71(), {}, S)
        self.assertNotEqual((r.get("secim") or {}).get("kimlik"), "claude-opus-5-5")

    def test_q_tabani_ve_belirlenim(self):
        v = O.veri71()
        for k in (O.kota71(), O.kota71(codex=(0.9, 0.25)), O.kota71(agy_gemini=(1.0, 0.12)), O.kota71(claude=(0.5, 0.4))):
            for ist in ISLER:
                a, b = (secici.sec(dict(ist), v, k, {}, S) for _ in range(2))
                self.assertEqual((a.get("secim") or {}).get("id"), (b.get("secim") or {}).get("id"))
                if a.get("secim"):
                    self.assertGreaterEqual(a["secim"]["z_etkin"], a["istek"]["Q"], ist)


class OnceSorMaliyet(unittest.TestCase):
    """Gerçek veri: önce-sor hattı (Astra) otomatik seçilmez; soruluyorsa seçenekler kabul/ret, metin tutarlı."""

    def setUp(self):
        self.v = O.gercek_veri_once_sor()               # mekanizma testi: yapay önce-sor kuralı
        hat = ((self.v.kurallar.get("once_sor") or {}).get("saglayici_hat") or [None])[0]
        if not hat:
            self.skipTest("kişisel kuralda önce-sor hattı yok")
        sag, h = hat.split("/")
        self.rol = next(r for r, x in self.v.roller.items() if x.get("saglayici") == sag and x.get("hat") == h)

    def test_asla_sessiz_secilmez_ve_soru_tutarli(self):
        for k in (O.kota71(), O.kota71(codex=(1.0, 1.0))):
            for ist in ISLER:
                r = secici.sec(dict(ist), self.v, k, {}, S)
                if r.get("secim"):
                    self.assertNotEqual(r["secim"]["rol"], self.rol, ist)
                if r.get("tetik") == "T7":
                    self.assertEqual([x["kod"] for x in r["secenekler"]], [secici.ONCE_SOR_KABUL, secici.ONCE_SOR_RET])
                    self.assertNotIn("+-", r["soru"])                   # negatif fark "açık önde" diye yazılmaz

    def test_ret_sonrasi_sorulmaz(self):
        k = O.kota71(codex=(1.0, 1.0))
        for ist in ISLER:
            r = secici.sec(dict(ist, sor_yanit=secici.ONCE_SOR_RET), self.v, k, {}, S)
            self.assertNotEqual(r.get("tetik"), "T7")


@unittest.skipUnless(O.GERCEK_VAR, O.GERCEK_NEDEN)
class AstraAdayCarbonYasak(unittest.TestCase):
    """Karar 2026-12-13: Astra 6.3 (openai/astra, gelecek sürümler) otomatik aday, önce-sor yok (2026-12-11 'aşırı nadir, sorarak'
    kararı yerini aldı); Carbon (google/carbon) ve Fable yasak."""

    def setUp(self):
        self.v = O.gercek_veri()
        self.rol = next((r for r, x in self.v.roller.items() if x.get("saglayici") == "openai"
                         and x.get("hat") == "astra"), None)
        if not self.rol:
            self.skipTest("katalogda Astra rolü yok")

    def test_astra_aday_carbon_yasak(self):
        self.assertFalse(self.v.once_sor_mi(self.v.roller[self.rol]["aktif"])[0])
        self.assertFalse(self.v.once_sor_mi("gpt-7-astra")[0])                  # gelecek sürüm de serbest
        self.assertTrue(self.v.yasak_mi("gemini-4-carbon")[0])
        self.assertTrue(self.v.yasak_mi("gemini-5-carbon")[0])                  # gelecek sürüm de yasak

    def test_fable_ve_carbon_secilmez(self):
        for k in (O.kota71(), O.kota71(codex=(1.0, 1.0))):
            for ist in ISLER:
                r = secici.sec(dict(ist), self.v, k, {}, S)
                self.assertNotIn((r.get("secim") or {}).get("hat"), ("fable", "carbon"), ist)
        self.assertTrue(self.v.yasak_mi("claude-fable-6")[0])


if __name__ == "__main__":
    unittest.main()
