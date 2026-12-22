"""Plan dalgaları (4.1): bağımlılık ve çakışma sırası, liderdeki işi bekleme, --tamam ile sürdürme, plan düzeyi bayraklar.
Sentetik veri; ağ ve model yok."""
import io
import json
import os
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import _ortak as O
from ork import dalga, secici
from test_suru import SAHTE_ANAHTAR, SahteTasiyici, _kos, _oge

S = O.SIMDI


def _durum(oz):
    return {x["id"]: x["durum"] for x in oz["isler"]}


class Dalgalar(unittest.TestCase):
    def test_bagimsiz_parcalar_tek_dalgada(self):
        r = dalga.dalgala([{"id": "a", "cikti": "x/a.md"}, {"id": "b", "cikti": "x/b.md"}])
        self.assertEqual((r["dalgalar"], r["sonra"], r["uyarilar"]), ([["a", "b"]], {}, []))

    def test_ayni_yere_yazanlar_siraya_girer(self):
        r = dalga.dalgala([{"id": "a", "yazar": ["Repo/Site"]}, {"id": "b", "cikti": "repo\\site\\src\\x.ts"},
                           {"id": "c", "yazar": ["repo/site2"]}, {"id": "d", "yazar": ["servis:takvim"]},
                           {"id": "e", "yazar": "servis:takvim"}])
        self.assertEqual(r["sonra"], {"b": ["a"], "e": ["d"]})
        self.assertEqual(r["dalgalar"], [["a", "c", "d"], ["b", "e"]])
        self.assertIn("a ve b aynı yere yazıyor", r["uyarilar"][0])

    def test_bagimli_zaten_siraliysa_ek_sira_yok(self):
        r = dalga.dalgala([{"id": "a", "cikti": "x"}, {"id": "b", "cikti": "y", "bagimli": ["a"]},
                           {"id": "c", "cikti": "x", "bagimli": ["b"]}])
        self.assertEqual((r["sonra"], r["dalgalar"]), ({}, [["a"], ["b"], ["c"]]))

    def test_dongu_yinelenen_ve_plan_disi(self):
        r = dalga.dalgala([{"id": "a", "bagimli": ["b"]}, {"id": "b", "bagimli": ["a"]}, {"id": "c", "bagimli": ["yok"]}])
        self.assertEqual(set(r["hatalar"]), {"a", "b"})
        self.assertEqual(r["dis"], {"c": ["yok"]})
        self.assertEqual(dalga.dalgala([{"id": "c", "bagimli": ["yok"]}], ["yok"])["dis"], {})
        self.assertIn("yinelenen", dalga.dalgala([{"id": "a"}, {"id": "a"}])["hatalar"]["a"])


class PlanSec(unittest.TestCase):
    KOD = {"alan": "kod", "alt_alan": "gunluk", "sinif": "kod", "veri": "genel"}

    def _sec(self, parcalar, **plan):
        return secici.plan_sec(dict(plan, parcalar=parcalar), O.veri71(), O.kota71(), {}, S)

    def test_claude_isi_oncekini_ve_dalgayi_tasir(self):
        r = self._sec([dict(self.KOD, id="a", cikti="s/a.ts"), dict(self.KOD, id="b", cikti="s/a.ts")])
        self.assertEqual(r["dalgalar"], [["a"], ["b"]])
        hepsi = {x["id"]: x for x in r["claude_isleri"] + r["suru_plani"]["isler"]}
        b = hepsi["b"]
        self.assertEqual(b.get("once") or b.get("sonra_basla"), ["a"])
        self.assertTrue(r["uyarilar"])

    def test_bilinmeyen_bagimli_hata_tamamlanan_gecer(self):
        p = [dict(self.KOD, id="b", bagimli=["eski"])]
        r = self._sec(p)
        self.assertEqual(r["parcalar"][0]["durum"], "hata")
        self.assertIn("planda olmayan parçaya bağlı: eski", r["parcalar"][0]["gerekce"])
        self.assertEqual(self._sec(p, tamamlanan=["eski"])["parcalar"][0]["durum"], "secildi")

    def test_plan_bayraklari_parcalara_uygulanir(self):
        import importlib.util
        yol = O.KOK / "scripts" / "ork.py"
        sp = importlib.util.spec_from_file_location("ork_cli_dalga", yol)
        cli = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(cli)
        import argparse
        ap = argparse.ArgumentParser()
        cli._istek_ekle(ap)
        a = ap.parse_args(["--plan", "p.json", "--zorla", "opus:xhigh", "--sinif", "zor"])
        plan = {"parcalar": [{"id": "a"}, {"id": "b", "zorla": "sonnet:high"}]}
        b = io.StringIO()
        with redirect_stdout(b):
            cli._plan_bayraklari(a, ap, plan)
        self.assertEqual([x["zorla"] for x in plan["parcalar"]], ["opus:xhigh", "sonnet:high"])
        self.assertIn("--zorla 1 parçaya uygulandı", b.getvalue())
        self.assertIn("kullanılmadı, parçanın kendisine yaz: --sinif", b.getvalue())


class Kosucu(unittest.TestCase):
    def setUp(self):
        os.environ["ORNEK_TEST_API_KEY"] = SAHTE_ANAHTAR
        self.d = Path(O.GECICI) / "dalga-cikti"
        self.d.mkdir(exist_ok=True)

    def tearDown(self):
        os.environ.pop("ORNEK_TEST_API_KEY", None)

    def _claude(self, id_, **ek):
        return dict(_oge(id_, **ek), hedef={"yol": "claude-agent", "platform": "claude", "havuz": "claude_max",
                                            "model": "claude-sonnet-5-5", "kimlik": "claude-sonnet-5-5", "takma": "sonnet",
                                            "efor": "medium"})

    def test_lider_isine_bagli_oge_bekler_ve_yol_soylenir(self):
        tas = SahteTasiyici()
        isler = [self._claude("lider"), _oge("b", bagimli=["lider"]), _oge("c", bagimli=["disarida"]), _oge("d")]
        oz = _kos(isler, tas).calistir()
        self.assertEqual({k: v for k, v in _durum(oz).items()}, {"b": "bekle", "c": "bekle", "d": "ok"})
        self.assertIn("--tamam lider", next(x["ozet"] for x in oz["isler"] if x["id"] == "b"))
        self.assertEqual(len(tas.istekler), 1)

    def test_tamam_bagli_ogeyi_acar(self):
        tas = SahteTasiyici()
        ks = _kos([self._claude("lider"), _oge("b", bagimli=["lider"]), _oge("c", bagimli=["disarida"])], tas)
        ks.plan["tamamlanan"] = ["lider", "disarida"]
        oz = ks.calistir()
        self.assertEqual(_durum(oz), {"lider": "ok", "b": "ok", "c": "ok"})
        self.assertEqual(oz["claude_isleri"], [])

    def test_tamam_ciktisi_yoksa_kabul_edilmez(self):
        ks = _kos([self._claude("lider", cikti=str(self.d / "yok.md")), _oge("b", bagimli=["lider"])], SahteTasiyici())
        ks.plan["tamamlanan"] = ["lider"]
        self.assertEqual(_durum(ks.calistir()), {"lider": "bekle", "b": "bekle"})

    def test_ayni_cikti_sirayla_yurur_basarisizlik_sirayi_kesmez(self):
        tas = SahteTasiyici()
        ayni = str(self.d / "ortak.txt")
        oz = _kos([_oge("a", cikti=ayni), _oge("b", cikti=ayni)], tas).calistir()
        self.assertEqual(_durum(oz), {"a": "ok", "b": "ok"})
        self.assertTrue(any("aynı yere yazıyor" in n for n in oz["notlar"]), oz["notlar"])

    def test_dongu_hata_yazar(self):
        oz = _kos([_oge("a", bagimli=["b"]), _oge("b", bagimli=["a"])], SahteTasiyici()).calistir()
        self.assertEqual(_durum(oz), {"a": "hata", "b": "hata"})


class Sema(unittest.TestCase):
    def test_plan_alanlari_semada(self):
        for ad, liste in (("sec-plan", "parcalar"), ("suru-plan", "isler")):
            s = json.loads((O.KOK / "data" / "sema" / f"{ad}.schema.json").read_text(encoding="utf-8"))
            self.assertIn("tamamlanan", s["properties"], ad)
            for k in ("bagimli", "sonra_basla", "yazar"):
                self.assertIn(k, s["properties"][liste]["items"]["properties"], ad)


ANA = sorted(O.veri71().ana_havuzlar())


class AjanSiniri(unittest.TestCase):
    """es_zamanli_ajan: aynı anda en çok N ajan (lider + koşucu birlikte)."""
    KOD = PlanSec.KOD

    def _veri(self, n):
        v = O.veri71()
        v.kurallar = dict(v.kurallar, es_zamanli_ajan=n)
        return v

    def test_pay_toplami_siniri_asmaz(self):
        self.assertIsNone(dalga.ajan_payi(None, 5, 5))
        for n in (2, 3, 5):
            for c in range(0, 8):
                for d in range(0, 8):
                    p = dalga.ajan_payi(n, c, d)
                    self.assertLessEqual(min(c, p["claude"]) + min(d, p["dis"]), n, (n, c, d))
                    self.assertTrue(p["claude"] >= 1 and p["dis"] >= 1)

    def test_plan_uc_ajani_asmaz_ve_parca_kaybetmez(self):
        parcalar = [dict(self.KOD, id=f"k{n}", cikti=f"s/{n}.ts", yalniz_havuz=ANA) for n in range(5)] + \
                   [{"id": f"m{n}", "alan": "mekanik", "alt_alan": "toplu", "sinif": "mekanik", "veri": "genel",
                     "cikti": f"m/{n}.md"} for n in range(4)]
        r = secici.plan_sec({"parcalar": parcalar}, self._veri(3), O.kota71(), {}, S)
        gonderilen = {x["id"] for x in r["claude_isleri"] + r["suru_plani"]["isler"]}
        self.assertGreater(len(gonderilen), 3)
        self.assertTrue(r["claude_isleri"] and r["suru_plani"]["isler"])
        for d in r["dalgalar"]:
            self.assertLessEqual(len(gonderilen & set(d)), 3, r["dalgalar"])
        self.assertEqual(sorted(x for d in r["dalgalar"] for x in d), sorted(p["id"] for p in parcalar))
        self.assertEqual(r["suru_plani"]["es_zamanli"], r["ajan_payi"]["dis"])
        self.assertEqual({x["id"]: x["dalga"] for x in r["claude_isleri"]},
                         {x: n + 1 for n, d in enumerate(r["dalgalar"]) for x in d
                          if x in {c["id"] for c in r["claude_isleri"]}})

    def test_sinir_yoksa_davranis_ayni(self):
        parcalar = [dict(self.KOD, id=f"k{n}", cikti=f"s/{n}.ts") for n in range(5)]
        r = secici.plan_sec({"parcalar": parcalar}, O.veri71(), O.kota71(), {}, S)
        self.assertEqual((len(r["dalgalar"]), r["ajan_payi"]), (1, None))
        self.assertNotIn("es_zamanli", r["suru_plani"])

    def test_sinir_bagimlilik_ve_cakisma_sirasini_bozmaz(self):
        p = [{"id": x} for x in "abcd"] + [{"id": "e", "bagimli": ["d"]}]
        r = dalga.dalgala(p, grup=dict.fromkeys("abcde", "claude"), pay=dalga.ajan_payi(3, 5, 0))
        self.assertEqual(r["dalgalar"], [["a", "b", "c"], ["d"], ["e"]])


    def test_dis_parca_beklemiyorsa_claude_payi_tamdir(self):
        p = [{"id": "p"}] + [{"id": x, "bagimli": ["p"]} for x in "abcd"]
        r = dalga.dalgala(p, grup={"p": "dis", **dict.fromkeys("abcd", "claude")}, pay=dalga.ajan_payi(3, 4, 1))
        self.assertEqual(r["dalgalar"], [["p"], ["a", "b", "c"], ["d"]])


class GorevAdi(unittest.TestCase):
    S = json.loads((O.KOK / "data" / "siniflar.json").read_text(encoding="utf-8"))     # yayınlanan sözlük, sentetik değil

    def test_sozluk_butun_alanlari_kapsar(self):
        s = self.S
        g = s["gorev_adlari"]
        self.assertEqual(set(g["alan"]), set(s["alanlar"]))
        self.assertLessEqual({*g["alan"].values(), *g["alt_alan"].values(), g["varsayilan"]}, set(g["adlar"]))
        self.assertLessEqual({"kod", "test", "denetim", "plan", "araştırma", "tasarım", "yazı", "görsel", "video"}, set(g["adlar"]))

    def test_agent_satiri_gorev_turuyle_baslar(self):
        s = self.S
        for sab in ("Agent(model={takma}, prompt={brief})", "Agent(model={takma}, description={aciklama}, prompt={brief})"):
            satir = secici.agent_aciklamali(sab, {"alan": "kod", "alt_alan": "ui"}, s)
            self.assertIn('description="tasarım: {kisa_ad}"', satir)
            self.assertIn('description="tasarım: giriş formu"', secici.agent_adi_yaz(satir, "giriş formu", s))
            self.assertIn('description="denetim: giriş formu"', secici.agent_adi_yaz(satir, "denetim: giriş formu", s))
        self.assertEqual(secici.agent_aciklamali("codex exec {brief}", {}, s), "codex exec {brief}")

    def test_plan_satiri_parca_adini_yazar(self):
        r = secici.plan_sec({"parcalar": [dict(PlanSec.KOD, id="p1", ad="giriş formu", cikti="a.ts", yalniz_havuz=ANA)]}, O.veri71(), O.kota71(), {}, S)
        self.assertEqual([x["id"] for x in r["claude_isleri"]], ["p1"])
        self.assertRegex(r["claude_isleri"][0]["cagri"], r'description="[^":{}]+: giriş formu"')


if __name__ == "__main__":
    unittest.main()
