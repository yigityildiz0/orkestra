"""Seçim kuralları (4.1): efor tabanı (genel, kişisel, ultra), max yasağı, yol girdisi, erişim önceliği, ölçümsüz adayların
kapasite boşalınca açılması, kapalı platform nedeni, okunamayan kota ve veri ile belgenin aynı şeyi söylemesi."""
import copy
import json
import re
import unittest

import _ortak as O
from ork import secici

S = O.SIMDI
SINIF = json.loads((O.KOK / "data" / "siniflar.json").read_text(encoding="utf-8"))
KOD = {"alan": "kod", "alt_alan": "gunluk", "sinif": "kod", "veri": "genel"}


def _v(degis=None):
    def d(x):
        x["siniflar"]["efor_kurallari"] = copy.deepcopy(SINIF["efor_kurallari"])
        if degis:
            degis(x)
    return O.veri71(d)


class EforTabani(unittest.TestCase):
    def test_genel_kisisel_ve_ultra_tabani(self):
        ek = {"efor_kurallari": {"_genel": {"opus": {"tavan": "high"}, "sonnet": {"taban": "medium"}}, "_ultra": {"opus": "xhigh"}}}
        self.assertEqual(secici.efor_kurali(ek, None, "sonnet")["taban"], "medium")
        self.assertEqual(secici.efor_kurali(ek, None, "sonnet", {"efor_tabani": {"sonnet": "high"}})["taban"], "high")
        self.assertEqual(secici.efor_kurali(ek, None, "sonnet", {"efor_tabani": {"sonnet": "low"}})["taban"], "medium")
        self.assertIsNone(secici.efor_kurali(ek, None, "opus").get("taban"))
        u = secici.efor_kurali(ek, None, "opus", {}, "ultra")
        self.assertEqual((u["taban"], u["tavan"]), ("xhigh", "xhigh"))      # tavan tabanın altında kalamaz

    def test_sonnet_low_kendiliginden_secilmez_ultra_dusuk_efor_vermez(self):
        i = secici.istek_hazirla(dict(KOD), _v())
        a, el = secici.adaylari_uret(i, _v(), {}, S)
        self.assertNotIn("low", {x["efor"] for x in a if x["rol"] == "sonnet"})
        u = secici.istek_hazirla(dict(KOD, kip="ultra"), _v())
        a, el = secici.adaylari_uret(u, _v(), {}, S)
        self.assertEqual({x["efor"] for x in a if x["rol"] == "opus"} - {"xhigh", "max"}, set())
        self.assertEqual({x["efor"] for x in a if x["rol"] == "sonnet"} & {"low", "medium"}, set())
        r = secici.sec(dict(KOD, zorla="sonnet:low"), _v(), O.kota71(), {}, S)
        self.assertEqual((r["secim"] or {}).get("efor"), "low")             # açık istek önce gelir

    def test_max_yasagi_ultrada_da_gecer(self):
        def d(x):
            x["kullanici-kurallari"]["max_efor_yasak"] = True
        r = secici.sec({"sinif": "kritik", "veri": "genel", "kip": "ultra"}, _v(d), O.kota71(), {}, S)
        self.assertNotEqual(r["secim"]["efor"], "max")
        self.assertTrue(all("max_efor_yasak" in v or "@max" not in k for k, v in r["elenen"].items() if "@max" in k and
                            "max efor" in v))


class YolVePlatform(unittest.TestCase):
    def test_codex_exec_ses_almaz(self):
        def d(x):
            for m in x["modeller"]["modeller"].values():
                m.setdefault("kipler", {})["girdi"] = ["metin", "gorsel", "ses"]
        i = secici.istek_hazirla({"alan": "medya", "sinif": "normal", "veri": "genel", "kipler": ["ses"]}, _v(d))
        a, el = secici.adaylari_uret(i, _v(d), {}, S)
        self.assertFalse([x for x in a if x["yol"] == "codex-exec"])
        self.assertTrue(any("yol girdisi eksik: codex-exec ses" in v for v in el.values()), el)

    def test_kapali_platform_nedeni_soylenir(self):
        def d(x):
            x["platformlar"]["platformlar"]["codex"]["durum"] = "kapali"
        r = secici.sec(dict(KOD, zorla="sol:high"), _v(d), O.kota71(), {}, S)
        self.assertIsNone(r.get("secim"))
        self.assertIn("durum: aktif yap", json.dumps(r, ensure_ascii=False, default=str))

    def test_hic_aktif_platform_yoksa_acik_hata(self):
        def d(x):
            for p in x["platformlar"]["platformlar"].values():
                p["durum"] = "kapali"
        with self.assertRaisesRegex(secici.SecimHatasi, "hiçbir platform aktif değil"):
            secici.sec(dict(KOD), _v(d), O.kota71(), {}, S)


class Oncelik(unittest.TestCase):
    def _a(self, id_, q, P, oncelik=None, havuz="bedava"):
        return {"id": id_, "havuz": havuz, "_grup": 0, "q": q, "P": P, "oncelik": oncelik}

    def test_ayni_havuzda_dengi_oncelikli_one_gecer(self):
        L = [self._a("x", 38, .01, 2), self._a("y", 39, .02, 1), self._a("z", 39, .02, 0, "baska")]
        self.assertEqual([a["id"] for a in secici._oncelikli(L, 2)], ["y", "x", "z"])

    def test_zayif_ya_da_onceliksiz_yer_degistirmez(self):
        self.assertEqual(secici._oncelikli([self._a("x", 40, .01, 2), self._a("y", 37, .02, 1)], 2)[0]["id"], "x")
        self.assertEqual(secici._oncelikli([self._a("x", 40, .01), self._a("y", 40, .02)], 2)[0]["id"], "x")

    def test_denk_adaylarda_az_token_harcayan_one_gecer(self):
        x, y = self._a("x", 40, .01), self._a("y", 40, .02)
        x["tuketim"], y["tuketim"] = 2.0, 1.0
        self.assertEqual(secici._oncelikli([x, y], 2)[0]["id"], "y")
        x["oncelik"] = 1                                   # elle yazılan öncelik ölçümden önce gelir
        self.assertEqual(secici._oncelikli([x, y], 2)[0]["id"], "x")


class ErisimAlanlari(unittest.TestCase):
    """Kişisel erişim kaydındaki alan seçiciye gerçekten ulaşır (yükleyici bilinmeyen alanı düşürür)."""
    MEK = {"sinif": "mekanik", "alan": "mekanik", "veri": "genel"}

    @staticmethod
    def _v(**alan):
        def d(x):
            e = x["platformlar"]["platformlar"]["bedava"]["erisim"]
            for kimlik, ek in alan.items():
                e[{"deepseek": "deepseek-v4.1-flash", "qwen": "qwen3.8-flash-next"}[kimlik]].update(ek)
        return _v(d)

    def test_secicinin_okudugu_her_alan_yuklenir(self):
        kod = (O.KOK / "scripts" / "ork" / "secici.py").read_text(encoding="utf-8")
        a = kod.index("for e in p.get(\"erisim\", []):", kod.index("def adaylari_uret"))
        okunan = set(re.findall(r'\be\.get\("([a-z_]+)"', kod[a:kod.index("\ndef ", a)]))
        self.assertTrue({"oncelik", "kipler_girdi", "yalniz_siniflar"} <= okunan)
        yuklenen = set(self._v().platformlar["bedava"]["erisim"][0])
        self.assertEqual(okunan - yuklenen - {"hat", "rol"}, set())

    def test_oncelik_uctan_uca(self):
        ilk = {}
        for ad, on in (("deepseek", (1, 2)), ("qwen", (2, 1))):
            v = self._v(deepseek={"oncelik": on[0]}, qwen={"oncelik": on[1], "eforlar": ["xhigh"]})
            r = secici.sec(dict(self.MEK), v, O.kota71(claude=(None, 0.6), bedava=0.9), {}, S)
            ilk[ad] = r["secim"]["kimlik"]
        self.assertTrue(ilk["deepseek"].startswith("deepseek"), ilk)
        self.assertTrue(ilk["qwen"].startswith("qwen"), ilk)

    def test_yolun_almadigi_kip_elenir(self):
        v = self._v(deepseek={"kipler_girdi": ["metin"]})
        r = secici.sec({**self.MEK, "kipler": ["gorsel"]}, v, O.kota71(claude=(None, 0.6), bedava=0.9), {}, S)
        self.assertFalse(str((r.get("secim") or {}).get("kimlik")).startswith("deepseek"))


class KapasiteVeKota(unittest.TestCase):
    def test_olcumlu_havuz_doluysa_olcumsuz_aday_acilir(self):
        """Alanda yalnız bir ailenin ölçümü var ve havuzu boş: genel Z'si Q'yu geçen öteki aile notla açılır."""
        def d(x):
            x["siniflar"]["kopru"] = {}
            for m in x["modeller"]["modeller"].values():
                if m.get("saglayici") != "anthropic":
                    (m.get("alanlar") or {}).pop("gunluk", None)
            x["platformlar"]["platformlar"] = {k: p for k, p in x["platformlar"]["platformlar"].items()
                                               if k in ("claude", "codex")}
        r = secici.sec(dict(KOD, sor_yanit="bekle"), _v(d), O.kota71(claude=(0.0, 0.0)), {}, S)
        self.assertEqual((r.get("secim") or {}).get("platform"), "codex", r.get("gerekce"))
        self.assertTrue(any("ölçümü olmayan" in u for u in r["uyarilar"]), r["uyarilar"])

    def test_okunamayan_kota_yuzde_uydurmaz(self):
        k = O.kota71()
        k["havuzlar"]["codex_plus"] = {"durum": "yok", "pencereler": {}}
        p = secici.hafta_plani(_v(), k, {}, S)
        x = next(x for x in p["havuzlar"] if x["havuz"] == "codex_plus")
        self.assertIsNone(x["kalan"])
        self.assertTrue(any("codex_plus: kota okunamadı" in n for n in p["notlar"]))


class KlinikKapi(unittest.TestCase):
    """Kritik klinik iş de Opus kapısındadır; Claude azaldığında kalite sessizce düşmez."""

    def _sec(self, kalan, sinif="kritik"):
        def d(x):
            x["siniflar"]["opus_kapisi"] = copy.deepcopy(SINIF["opus_kapisi"])
            x["siniflar"]["alan_sinyalleri"] = copy.deepcopy(SINIF["alan_sinyalleri"])
        return secici.sec({"alan": "arastirma", "alt_alan": "klinik", "sinif": sinif, "veri": "genel"}, _v(d),
                          O.kota71(claude=(kalan, kalan), agy_claude_gpt=(0.0, 0.0)), {}, S)

    def test_kota_bolken_ve_azken_kapi_acik(self):
        for kalan in (0.9, 0.6):
            r = self._sec(kalan)
            self.assertTrue(r.get("opus_kapisi"), (kalan, r.get("gerekce")))

    def test_kota_bitince_sorar_ya_da_bekler(self):
        for kalan in (0.1, 0.0):
            for sinif in ("zor", "kritik"):
                r = self._sec(kalan, sinif)
                if r["durum"] == "secildi":
                    self.assertGreaterEqual(r["secim"]["z_etkin"], r["istek"]["Q"], (kalan, sinif))
                else:
                    self.assertIn(r["durum"], ("sor", "bekle", "ertelendi"), (kalan, sinif, r.get("gerekce")))

    def test_dusuk_sinif_notu(self):
        r = self._sec(0.9, "basit")
        self.assertTrue(any("elle verilen sınıf basit" in u for u in r["uyarilar"]), r["uyarilar"])


class VeriBelgeTutarliligi(unittest.TestCase):
    """Belgede yazan eşikler veriyle aynı: eski sayı kalmaz."""

    def test_q_tabanlari_ve_kapi(self):
        m = (O.KOK / "references" / "algoritma.md").read_text(encoding="utf-8")
        q = SINIF["q"]
        self.assertIn(", ".join(f"{k} {q[k]}" for k in ("mekanik", "basit", "arastirma", "normal", "kod", "zor", "kritik")), m)
        k = SINIF["opus_kapisi"]
        self.assertIn(f"Opus kapısı ({' ve '.join(k['siniflar'])}", m)
        self.assertNotIn("Opus >= high", m + json.dumps(SINIF, ensure_ascii=False))



    def test_sonnet_efor_tavani_high_ve_xhigh_elendi(self):
        mod = json.loads((O.KOK / "data" / "modeller.json").read_text(encoding="utf-8"))
        self.assertEqual(mod["roller"]["sonnet"].get("efor_tavani"), "high")
        v = mod["modeller"]["claude-sonnet-5-6"]["varyantlar"]
        self.assertEqual(v["xhigh"].get("pareto"), "baskin")
        self.assertEqual(v["max"].get("pareto"), "baskin")

    def test_yaratici_yazim_opusta_kalir(self):
        k = SINIF["efor_kurallari"]
        self.assertTrue(k["yaratici"]["sonnet"]["kullanma"] and k["yaratici"]["sol"]["kullanma"])
        self.assertEqual(k["uzun_turkce"]["sonnet"]["taban"], "high")


class EnEskiSurum(unittest.TestCase):
    """yasak.en_eski_surum: tabandan eski bütün sürümler, kimlik hangi biçimde yazılırsa yazılsın kapalıdır."""

    ESKI = ("claude-opus-5-5", "claude-opus-5", "claude-opus-4-8", "claude-opus-4-20250514", "claude-3-opus-20240229",
            "claude-3-5-sonnet-20241022", "claude-sonnet-5-5-20260901", "claude-sonnet-5", "claude-opus-5-5-low",
            "claude-opus-5-5[1m]", "anthropic/claude-opus-5.5", "us.anthropic.claude-opus-4-8-v1:0", "Claude-Opus-4-1")
    ACIK = ("claude-opus-5-6", "claude-sonnet-5-6", "claude-opus-5-6[1m]", "claude-opus-5-10", "claude-opus-6",
            "claude-haiku-5-5", "opus", "sonnet", "gpt-6.2-sol", "gemini-4-neon")

    @staticmethod
    def _veri(taban):
        def d(x):
            x["kullanici-kurallari"]["yasak"] = {"saglayici_hat": [], "takma_ad": [], "en_eski_surum": taban}
        return O.veri(d)

    def test_eski_surumler_kapali_yeniler_acik(self):
        v = self._veri({"anthropic/opus": "5.6", "anthropic/sonnet": "5.6"})
        for k in self.ESKI:
            self.assertTrue(v.yasak_mi(k)[0], k)
        for k in self.ACIK:
            self.assertFalse(v.yasak_mi(k)[0], k)

    def test_taban_yoksa_kural_pasif(self):
        self.assertFalse(self._veri({}).yasak_mi("claude-opus-4-8")[0])


if __name__ == "__main__":
    unittest.main()
