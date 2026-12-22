"""Yayın paketi: genel veri kişisel yama olmadan geçerli mi, indirilen kopya eksiksiz ve izsiz mi. Ağ ve model yok."""
import contextlib
import io
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _ortak as O
from ork import araclar as A
from ork import disk, guncelle, temizle, veri as VR
from ork.veri import Veri


class GenelVeri(unittest.TestCase):
    """Kişisel katman hatayı gizleyebilir: genel veri tek başına sınanır (4.0'da Argon kaydı şemayı böyle bozdu)."""
    @classmethod
    def setUpClass(cls):
        cls.bos = tempfile.TemporaryDirectory()
        cls.v = Veri.yukle(O.KOK / "data", Path(cls.bos.name))

    @classmethod
    def tearDownClass(cls):
        cls.bos.cleanup()

    def test_sema_ve_tutarlilik(self):
        self.assertEqual(self.v.denetle(O.KOK / "data" / "sema"), [])

    def test_uretilen_tablo_guncel(self):
        t = (O.KOK / "references" / "alanlar.md").read_text(encoding="utf-8")
        self.assertEqual(t, guncelle.alanlar_md(self.v))
        self.assertIn("önceki neslinden", t)

    def test_ornek_kisisel_dosyalarla_da_gecerli(self):
        with tempfile.TemporaryDirectory() as d:
            for ad in ("kullanici-kurallari", "platformlar"):
                Path(d, f"{ad}.json").write_text((O.KOK / "data" / f"{ad}.ornek.json").read_text(encoding="utf-8"),
                                                 encoding="utf-8")
            self.assertEqual(Veri.yukle(O.KOK / "data", Path(d)).denetle(O.KOK / "data" / "sema"), [])


class Paket(unittest.TestCase):
    def test_izin_listesi_eksiksiz(self):
        izinli = {p for d in A.IZIN for p in O.KOK.glob(d) if p.is_file()}
        self.assertEqual(A.izin_disi_dosyalar(O.KOK, izinli), [])
        for ad in ("data/temizlik.json", "data/arsiv/modeller-eski.json", ".gitattributes", "scripts/ork/surum.py"):
            self.assertIn(O.KOK / ad, izinli, ad)

    def test_yeni_dosya_unutulursa_soylenir(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "data").mkdir()
            Path(d, "SKILL.md").write_text("x", encoding="utf-8")
            Path(d, "data", "yeni.json").write_text("{}", encoding="utf-8")
            Path(d, "data", "platformlar.json").write_text("{}", encoding="utf-8")      # bilerek dışarıda
            Path(d, "docs", "img").mkdir(parents=True)                                   # yalnız depoda duran belge ve görsel
            Path(d, "docs", "img", "a.png").write_bytes(b"x")
            Path(d, "README.tr.md").write_text("x", encoding="utf-8")
            self.assertEqual(A.izin_disi_dosyalar(d, {Path(d, "SKILL.md")}), ["data/yeni.json"])

    def test_surucu_yolu_ve_kendi_adresi(self):
        t = chr(67) + ":"
        self.assertTrue(A._surucu_yollari(f"`{t}\\Isler\\Video\\betik.ps1`", "references/x.md"))
        self.assertTrue(A._surucu_yollari(f'"{t}/Isler/a.py"', "scripts/x.py"))
        for serbest in (f"{t}\\Windows\\System32", f"{t}\\Program Files\\App", "https://ornek.org/a", "a:b", "sinif:kod/genel"):
            self.assertEqual(A._surucu_yollari(serbest, "references/x.md"), [], serbest)
        self.assertEqual(A._surucu_yollari(f"{t}/Paket/x", "tests/x.py"), [])
        with tempfile.TemporaryDirectory() as d:
            p = Path(d, "SKILL.md")
            on = '---\nmetadata:\n  repository: "https://github.com/yayinci77/beceri"\n  version: "1.0.0"\n---\n'
            p.write_text(on + "https://api.github.com/repos/yayinci77/beceri/releases\n", encoding="utf-8")
            r = A.disa_aktar(None, kok=d, veri=O.veri(), ek_sozluk=["yayinci77"])
            self.assertEqual(r["bulgular"], {})                              # deponun kendi adresi herkese açık
            p.write_text(on + "yayinci77 burada çalışıyor\n", encoding="utf-8")
            self.assertIn("SKILL.md", A.disa_aktar(None, kok=d, veri=O.veri(), ek_sozluk=["yayinci77"])["bulgular"])

    def test_belge_ve_betikte_yazarin_duzeni_yok(self):
        """İndiren kişide olmayan not sistemi, betik ya da projeye gönderme kalmasın."""
        for p in [O.KOK / "SKILL.md", *(O.KOK / "references").rglob("*.md"), *(O.KOK / "scripts").rglob("*.py")]:
            t = p.read_text(encoding="utf-8")
            for iz in ("Beyin", "senkronize_et", "mcp_esitle", "evo" + "X"):
                self.assertNotIn(iz, t, p.name)
            self.assertEqual(A._surucu_yollari(t, "belge"), [], p.name)

    def test_belgedeki_yollar_var(self):
        """Belgede adı geçen data/ ve references/ dosyası gerçekten pakette olmalı."""
        for p in [O.KOK / "SKILL.md", O.KOK / "AGENTS.md", *(O.KOK / "references").rglob("*.md")]:
            for yol in re.findall(r"`((?:data|references|scripts)/[A-Za-z0-9_./-]+\.(?:json|md|py))`", p.read_text(encoding="utf-8")):
                self.assertTrue((O.KOK / yol).is_file(), f"{p.name}: {yol}")


class Kullanim(unittest.TestCase):
    def test_utf8_her_iki_akis(self):
        out, err = mock.Mock(), mock.Mock()
        with mock.patch.object(VR.sys, "stdout", out), mock.patch.object(VR.sys, "stderr", err):
            VR.utf8_cikti()
        for a in (out, err):
            a.reconfigure.assert_called_once_with(encoding="utf-8", errors="replace")
        with mock.patch.object(VR.sys, "stdout", io.StringIO()), mock.patch.object(VR.sys, "stderr", io.StringIO()):
            VR.utf8_cikti()                                                  # reconfigure'u olmayan akışta düşmez

    def test_temizle_politika_yoksa_uyarir(self):
        err = io.StringIO()
        with tempfile.TemporaryDirectory() as d, mock.patch.object(disk, "politika", return_value={}), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            temizle.main(["--dizin", d])
        self.assertIn("politika dosyası yok", err.getvalue())

    def test_alan_tablosu_eski_olcekte(self):
        v = O.veri()
        z = str(v.modeller.get("z_olcek"))
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(guncelle.alanlar_bayat(d, v), [])               # kişisel tablo yok: sessiz
            p = Path(d, "alanlar.md")
            p.write_text(f"Ölçek kilidi: `z_olcek` = `{z}`.\n", encoding="utf-8")
            self.assertEqual(guncelle.alanlar_bayat(d, v), [])
            p.write_text("Ölçek kilidi: `z_olcek` = `eski-olcek`.\n", encoding="utf-8")
            self.assertIn("eski-olcek", guncelle.alanlar_bayat(d, v)[0])

    def test_kontrol_yardimi_testleri_calistirmaz(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("ork_cli_yardim", O.KOK / "scripts" / "ork.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        with mock.patch.object(m.unittest, "TextTestRunner", side_effect=AssertionError("testler başladı")), \
                contextlib.redirect_stdout(io.StringIO()) as b, self.assertRaises(SystemExit) as e:
            m.k_kontrol(["-h"])
        self.assertEqual(e.exception.code, 0)
        self.assertIn("3 dakika", b.getvalue())


class AileCumleleri(unittest.TestCase):
    """İş türüne özgü cümle yalnız o türde; kanıtsız cümle varsayılan brife girmez."""
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            cls.v = Veri.yukle(O.KOK / "data", Path(d))

    def cumle(self, rol, tur, deneme=False):
        return " ".join(A.aile_cumleleri(self.v, rol, "medium", is_turu=tur, deneme=deneme))

    def test_opus_test_cumlesi(self):
        kod, ara = self.cumle("opus", "kod_insa"), self.cumle("opus", "arastirma_toplama")
        self.assertIn("Her testi", kod)
        self.assertNotIn("Her testi", ara)
        self.assertIn("Araç çıktılarını küçük tut", ara)
        self.assertNotIn("Araç çıktılarını küçük tut", kod)
        for tur in ("kod_insa", "arastirma_toplama", None):
            self.assertNotIn("bir kez çalıştır", self.cumle("opus", tur, deneme=True))   # 5.6 rehberinin tersi
            self.assertNotIn("kural değil", self.cumle("opus", tur))                     # C: yalnız --deneme

    def test_medya_cumlesi_metin_isine_girmez(self):
        self.assertIn("MM:SS", self.cumle("neon", "medya_analiz"))
        self.assertNotIn("MM:SS", self.cumle("neon", "arastirma_toplama"))
        self.assertIn("MM:SS", self.cumle("neon", None))                                 # tür bilinmiyorsa cümle kalır


if __name__ == "__main__":
    unittest.main()
