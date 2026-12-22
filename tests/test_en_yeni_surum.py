"""Rol -> ailenin erişilebilir EN YENİ sürümü; yedek; service_tier; model güncelliği; Claude içi Opus tasarrufu."""
import copy
import tempfile
import unittest
from pathlib import Path

import _ortak as O
from ork import kesif, secici
from ork.veri import service_tier_temizle_argv, service_tier_temizle_metin


def _m_kopya(d, yeni, eski, nesil):
    """Fikstürdeki `eski` modelinden nesil değiştirilmiş `yeni` kaydı üretir (rol/hat aynı)."""
    m = copy.deepcopy(d["modeller"]["modeller"][eski])
    m["nesil"] = nesil
    d["modeller"]["modeller"][yeni] = m
    return m


def _erisim_ekle(d, yeni, eski):
    for p in d["platformlar"]["platformlar"].values():
        er = p.get("erisim")
        if isinstance(er, dict) and eski in er:
            er[yeni] = dict(er[eski], slug=yeni)


class EnYeniSurum(unittest.TestCase):
    def _veri_62(self, erisim=True):
        def d(x):
            _m_kopya(x, "gpt-6.2-sol", "gpt-6.1-sol", "6.2")
            if erisim:
                _erisim_ekle(x, "gpt-6.2-sol", "gpt-6.1-sol")
        return O.veri(d)

    def test_rol_en_yeni_erisilebilire_cozulur(self):
        v = self._veri_62()
        self.assertEqual(v.roller["sol"]["aktif"], "gpt-6.2-sol")
        self.assertEqual(v.roller["sol"]["kayit_aktif"], "gpt-6.1-sol")
        self.assertEqual(v.rol_coz("sol"), "gpt-6.2-sol")

    def test_en_yeni_erisilemezse_yedek_eski_kalir(self):
        v = self._veri_62(erisim=False)          # yeni model kayıtlı ama hiçbir platformda erişim yok
        self.assertEqual(v.roller["sol"]["aktif"], "gpt-6.1-sol")
        self.assertNotIn("kayit_aktif", v.roller["sol"])

    def test_zorla_rol_en_yeniye_cozulur(self):
        r = secici.sec({"sinif": "normal", "zorla": "sol:high"}, self._veri_62(), O.kota(), {}, O.SIMDI)
        self.assertEqual(r["cagri"]["model"], "gpt-6.2-sol")

    def test_secici_eski_surumu_secmez_yeni_varken(self):
        v = self._veri_62()
        for sinif in ("mekanik", "basit", "normal", "kod", "zor"):
            r = secici.sec({"sinif": sinif}, v, O.kota(), {}, O.SIMDI)
            self.assertNotEqual((r.get("secim") or {}).get("kimlik"), "gpt-6.1-sol", sinif)
        r = secici.sec({"sinif": "normal"}, v, O.kota(), {}, O.SIMDI)
        self.assertEqual(r["secim"]["kimlik"], "gpt-6.2-sol")
        self.assertTrue(any("eski sürüm" in x for x in r["elenen"].values()))

    def _yeni_elenmis(self, durum_eski=None):
        v = self._veri_62()
        M = v.modeller["modeller"]
        M["gpt-6.2-sol"]["kapanis"] = {"deger": "2026-11-16", "kapsam": "api", "tur": "en_erken"}
        if durum_eski:
            M["gpt-6.1-sol"]["durum"] = durum_eski
        return v

    def test_yeni_elenirse_eskiye_sessiz_dusulmez(self):
        r = secici.sec({"sinif": "normal"}, self._yeni_elenmis(), O.kota(), {}, O.SIMDI)
        self.assertNotEqual((r.get("secim") or {}).get("kimlik"), "gpt-6.1-sol")
        self.assertTrue(any("sessiz düşüş yok" in x for x in r["elenen"].values()))

    def test_zorla_yeni_elenirse_eskiye_sessiz_dusulmez(self):
        r = secici.sec({"sinif": "normal", "zorla": "sol:high"}, self._yeni_elenmis(), O.kota(), {}, O.SIMDI)
        self.assertEqual(r["durum"], "hata")
        self.assertIn("sessizce başka modele düşülmedi", r["gerekce"])

    def test_yedek_isaretli_onceki_nesil_uyariyla_acilir(self):
        v = self._yeni_elenmis("yedek")
        for p in v.platformlar_ham["platformlar"].values():      # ailede yalnız Sol kalsın
            if isinstance(p.get("erisim"), dict):
                p["erisim"] = {k: x for k, x in p["erisim"].items() if "-sol" in k}
        r = secici.sec({"sinif": "normal"}, v, O.kota(), {}, O.SIMDI)
        self.assertEqual((r.get("secim") or {}).get("kimlik"), "gpt-6.1-sol")
        self.assertTrue(any("yedek modeller açıldı" in u for u in r["uyarilar"]))

    def test_filtre_ile_kesin_sabitleme_dokunulmaz(self):
        r = secici.sec({"sinif": "normal", "zorla": "gpt-6.1-sol:high"}, self._veri_62(), O.kota(), {}, O.SIMDI)
        self.assertEqual(r["cagri"]["model"], "gpt-6.1-sol")


class AileBasinaEnYeni(unittest.TestCase):
    def test_en_yeni_surum_suz_saf(self):
        v = O.veri()
        a = [{"id": "x1", "kimlik": "gpt-6.1-sol"}, {"id": "x2", "kimlik": "gpt-6-sol"},
             {"id": "x3", "kimlik": "gpt-6.1-terra"}]
        elenen = {}
        out = secici.en_yeni_surum_suz(a, v, lambda k, n: elenen.setdefault(k, n))
        self.assertEqual([x["id"] for x in out], ["x1", "x3"])
        self.assertIn("x2", elenen)


class ServiceTier(unittest.TestCase):
    def test_metin_ve_argv(self):
        s = 'codex exec -m {kimlik} -c model_reasoning_effort="{efor}" -c service_tier="default" -s {sandbox}'
        self.assertNotIn("service_tier", service_tier_temizle_metin(s))
        self.assertIn("-s {sandbox}", service_tier_temizle_metin(s))
        a = ["{ikili}", "exec", "-c", 'service_tier="flex"', "-s", "x"]
        self.assertEqual(service_tier_temizle_argv(a), ["{ikili}", "exec", "-s", "x"])

    def test_sablonlarda_service_tier_yok(self):
        kok = O.KOK
        self.assertNotIn("service_tier", (kok / "data" / "platformlar.ornek.json").read_text(encoding="utf-8"))

    def test_cagri_komutunda_eski_sablondan_atilir(self):
        def d(x):
            for p in x["platformlar"]["platformlar"].values():
                c = p.get("cagri")
                if isinstance(c, dict) and c.get("sablon"):
                    c["sablon"] += ' -c service_tier="default"'
        r = secici.sec({"sinif": "normal", "zorla": "sol:high"}, O.veri(d), O.kota(), {}, O.SIMDI)
        self.assertNotIn("service_tier", (r["cagri"].get("komut") or "") + (r["cagri"].get("sablon") or ""))


class IkiliVeModelGuncelligi(unittest.TestCase):
    def test_appx_0_173_eski_0_130_varken_secilir(self):
        from ork.veri import Veri
        imza = next(i for i in kesif.imza_listesi(Veri.yukle().imzalar) if i["id"] == "codex")
        with tempfile.TemporaryDirectory() as d:
            kok = Path(d, "WindowsApps", "OpenAI.Codex_26.1.0.0_x64__ornek")
            yeni = kok / "app/resources/codex.exe"
            yeni.parent.mkdir(parents=True)
            yeni.touch()
            eski = Path(d, "OpenAI", "Codex", "bin", "codex.exe")
            eski.parent.mkdir(parents=True)
            eski.touch()
            imza["ikili"] = [str(eski)]
            surum = lambda y: "codex-cli 0.173.0" if Path(y) == yeni else "codex-cli 0.130.0"
            r = kesif.ikili_coz(imza, which=lambda _: None, _appx=lambda _: [str(kok)], surum_al=surum)
            self.assertEqual(Path(r["yol"]), yeni)
            self.assertEqual(r["surum"], "0.173.0")

    def test_slug_ayir(self):
        self.assertEqual(kesif.slug_ayir("gpt-6.2-sol")[:2], ("openai", "sol"))
        self.assertEqual(kesif.slug_ayir("gemini-4-neon")[:2], ("google", "neon"))
        self.assertEqual(kesif.slug_ayir("claude-opus-5-5")[2], (5, 5))
        self.assertIsNone(kesif.slug_ayir("codex-auto-review"))

    def test_yeni_slug_algilanir_ve_kayip_bildirilir(self):
        v = O.veri()
        sonuc = {"modeller": {"codex": [{"slug": "gpt-6.2-sol", "gorunurluk": "list"},
                                        {"slug": "gpt-6.1-sol", "gorunurluk": "list"},
                                        {"slug": "gpt-9-luna", "gorunurluk": "hide"}],
                              "agy": [{"slug": "gemini-4-hydrogen-high", "model": "gemini-4-hydrogen"}]},
                 "claude_takma": {"opus": "claude-opus-5-6", "sonnet": "claude-sonnet-5-5",
                                  "fable": "claude-fable-5-2"}}
        g = kesif.model_guncelligi(v, sonuc)
        yeni = {x["slug"] for x in g["yeni"]}
        self.assertIn("gpt-6.2-sol", yeni)
        self.assertIn("claude-opus-5-6", yeni)
        self.assertNotIn("claude-fable-5-2", yeni)         # Fable asla
        self.assertNotIn("gpt-9-luna", yeni)               # gizli (hide) slug erişilebilir sayılmaz
        self.assertIn("gpt-6.1-sol", g["en_yeni"].values())

    def test_gercek_katalog_en_yeniyi_isaretler(self):
        # gerçek genel veri: agy listesinde carbon yok -> kayıp; emekli argon zaten biliniyor, kayıp sayılmaz
        from ork.veri import Veri
        v = Veri.yukle(O.KOK / "data", O.GECICI)
        sonuc = {"modeller": {"codex": [{"slug": s, "gorunurluk": "list"} for s in
                                        ("gpt-6.2-sol", "gpt-6.3-astra", "gpt-6.2-astra", "gpt-6.1-terra", "gpt-6-luna",
                                         "gpt-6.1-sol")],
                              "agy": [{"slug": f"gemini-4-{h}-high", "model": f"gemini-4-{h}"}
                                      for h in ("neon", "hydrogen")]}}
        g = kesif.model_guncelligi(v, sonuc)
        self.assertEqual(g["en_yeni"]["sol"], "gpt-6.2-sol")
        self.assertEqual(g["en_yeni"]["astra"], "gpt-6.3-astra")
        self.assertIn("gemini-4-carbon", g["kayip"])
        self.assertNotIn("gemini-4-argon", g["kayip"])


if __name__ == "__main__":
    unittest.main()
