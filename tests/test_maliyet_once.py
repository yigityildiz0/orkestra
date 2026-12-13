"""Maliyet önce (2026-11-20): işi Q'da en ucuza yapan seçilir. Daha zeki ama görev başı daha ucuz aday A_K penceresi,
fazla zekâ cezası ya da sığmayan çıpa yüzünden elenmez; ikinci geçiş asla daha pahalıya götürmez (maliyet koruması).
Önce-sor hattı (Astra) maliyet-kalite dengesinde öndeyse her listelenen sınıfta sorulur. Ağ ve model yok."""
import unittest

import _ortak as O
from ork import secici

S = O.SIMDI
ISLER = [
    {"alan": "kod", "alt_alan": "gunluk", "sinif": "kod", "veri": "genel"},
    {"alan": "kod", "alt_alan": "gunluk", "sinif": "normal", "veri": "genel"},
    {"alan": "kod", "alt_alan": "zor_ajan", "sinif": "zor", "veri": "genel"},
    {"alan": "arastirma", "alt_alan": "sentez", "sinif": "arastirma", "veri": "genel"},
    {"sinif": "basit", "veri": "genel"},
    {"sinif": "normal", "veri": "genel"},
    {"sinif": "kritik", "veri": "genel"},
]
KOTALAR = [O.kota71(), O.kota71(codex=(0.9, 0.25)), O.kota71(agy_gemini=(1.0, 0.12)), O.kota71(claude=(0.5, 0.4))]


def _kapali(d):
    d["siniflar"]["maliyet_once"] = {"acik": False}


def _c(r, v):
    s = r.get("secim")
    if not s:
        return None
    return 0.0 if secici.havuz_sira(s, v) == 0 else float(s.get("c") or 0)


class MaliyetKorumasi(unittest.TestCase):
    def test_ikinci_gecis_asla_pahali_degil(self):
        v1, v0 = O.veri71(), O.veri71(_kapali)
        for k in KOTALAR:
            for ist in ISLER:
                r1 = secici.sec(dict(ist), v1, k, {}, S)
                r0 = secici.sec(dict(ist), v0, k, {}, S)
                if r0.get("secim") and r1.get("secim"):
                    self.assertLessEqual(_c(r1, v1), _c(r0, v0) + 1e-9, (ist, r1["secim"]["id"], r0["secim"]["id"]))
                if r0.get("secim"):
                    self.assertTrue(r1.get("secim"), ist)       # seçebilen ilk geçiş varken soruya/beklemeye dönmez

    def test_deterministik(self):
        v = O.veri71()
        for ist in ISLER:
            a = secici.sec(dict(ist), v, O.kota71(), {}, S)
            b = secici.sec(dict(ist), v, O.kota71(), {}, S)
            self.assertEqual((a["durum"], (a.get("secim") or {}).get("id")), (b["durum"], (b.get("secim") or {}).get("id")))

    def test_ultra_tek_gecis(self):
        v = O.veri71()
        r = secici.sec({"sinif": "normal", "veri": "genel", "kip": "ultra"}, v, O.kota71(), {}, S)
        self.assertFalse(any(u.startswith(("MALİYET ÖNCE", "SIĞAN ÇIPA")) for u in r["uyarilar"]))


class PencereMuafiyeti(unittest.TestCase):
    def test_pencere_disindaki_zeki_ve_ucuz_aday_alinir(self):
        v = O.veri71()
        i = secici.istek_hazirla({"sinif": "basit", "veri": "genel"}, v)
        adaylar, _ = secici.adaylari_uret(i, v, {}, S)
        A_K = [a for a in adaylar if a["z_etkin"] <= i["Q"] + 10]
        ek = secici._maliyet_baskin_disi(adaylar, A_K, v, 0.10)
        ic = {a["id"] for a in A_K}
        for a in ek:
            self.assertNotIn(a["id"], ic)
            self.assertTrue(any(a["z_etkin"] >= b["z_etkin"] and secici._maliyet(a, v) <= 0.9 * secici._maliyet(b, v)
                                for b in A_K))
        # pahalı ve pencere dışı aday eklenmez
        pahali = [a for a in adaylar if a["id"] not in ic and all(secici._maliyet(a, v) > secici._maliyet(b, v)
                                                                  for b in A_K)]
        self.assertFalse({a["id"] for a in pahali} & {a["id"] for a in ek})

    def test_bedava_maliyet_sifir(self):
        v = O.veri71()
        i = secici.istek_hazirla({"sinif": "basit", "veri": "genel"}, v)
        adaylar, _ = secici.adaylari_uret(i, v, {}, S)
        for a in adaylar:
            if secici.havuz_sira(a, v) == 0:
                self.assertEqual(secici._maliyet(a, v), 0.0)


class FazlaZekaMuafiyeti(unittest.TestCase):
    def _iki(self):
        v = O.veri71()
        i = secici.istek_hazirla({"sinif": "basit", "veri": "genel"}, v)
        adaylar, _ = secici.adaylari_uret(i, v, {}, S)
        grup = {}
        for a in adaylar:
            grup.setdefault(a["havuz"], []).append(a)
        for L in grup.values():
            zler = sorted({a["z"] for a in L})
            if len(zler) >= 2:
                alt = next(a for a in L if a["z"] == zler[0])
                ust = next(a for a in L if a["z"] == zler[-1])
                return v, i, dict(alt), dict(ust)
        self.skipTest("aynı havuzda farklı Z'li iki aday yok")

    def _hazirla(self, a, c):
        a.update({"katman": 2, "S": c, "c_cap": c, "dk": 1.0, "q": 50.0})
        a.pop("elle", None)
        return a

    def test_daha_zeki_ve_ucuz_cezasiz(self):
        v, i, alt, ust = self._iki()
        Q = ust["z"] - 30                                   # üst aday çok fazla zeki: ceza tavanda olurdu
        self.assertGreater(secici._fazla_zeka(ust, Q, v.siniflar), 1.0)
        sira = secici.sirala([self._hazirla(alt, 1.0), self._hazirla(ust, 0.9)], v, Q, {}, "t", {})
        self.assertEqual(sira[0]["id"], ust["id"])
        self.assertAlmostEqual(ust["P"], 0.9 * (1 + 1.0 / float(secici.ayar(v)["sure_cezasi_dk"])))

    def test_daha_zeki_ve_pahali_cezali(self):
        v, i, alt, ust = self._iki()
        Q = ust["z"] - 30
        secici.sirala([self._hazirla(alt, 1.0), self._hazirla(ust, 1.05)], v, Q, {}, "t", {})
        self.assertGreater(ust["P"], 1.05 * (1 + 1.0 / float(secici.ayar(v)["sure_cezasi_dk"])))


@unittest.skipUnless(O.GERCEK_VAR, O.GERCEK_NEDEN)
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
