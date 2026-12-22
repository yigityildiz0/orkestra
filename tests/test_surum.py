"""`ork surum`: becerinin kendi sürüm denetimi. Ağ taklittir; gerçek istek yok, dosya yazılmaz."""
import io
import json
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import _ortak as O
from ork import guncelle, surum

DEPO = "https://github.com/ornek/beceri"


def _kopya(d, s="4.1.0", depo=DEPO):
    Path(d, "SKILL.md").write_text(f'---\nname: x\nmetadata:\n  repository: "{depo}"\n  version: "{s}"\n---\n\ngövde\n',
                                   encoding="utf-8")
    return Path(d)


class Karsilastirma(unittest.TestCase):
    def test_anahtar_sirasi(self):
        sirali = ["4.0.9", "4.1.0-beta.2", "4.1.0-beta.10", "v4.1.0", "4.1.1", "4.10.0", "5.0"]
        self.assertEqual(sorted(sirali, key=surum.anahtar), sirali)
        self.assertEqual(surum.anahtar("v4.1"), surum.anahtar("4.1.0+yapi"))
        for x in ("", None, "son", "4", "4.x"):
            self.assertIsNone(surum.anahtar(x), x)

    def test_durumlar(self):
        with tempfile.TemporaryDirectory() as d:
            k = _kopya(d)
            for etiket, beklenen in (("v4.1.0", "guncel"), ("v4.2.0", "yeni_var"), ("v4.0.0", "yerel_yeni")):
                gelen = []
                r = surum.denetle(k, ag=lambda u: gelen.append(u) or {"tag_name": etiket})
                self.assertEqual(r["durum"], beklenen)
                self.assertEqual(gelen, ["https://api.github.com/repos/ornek/beceri/releases/latest"])
            self.assertIn("UPDATE.md", "\n".join(surum.satirlar({**r, "durum": "yeni_var"})))

    def test_update_md_yedek_kaynak(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "SKILL.md").write_text("---\nname: x\n---\n", encoding="utf-8")
            Path(d, "UPDATE.md").write_text(f'```json\n{{\n  "repository": "{DEPO}",\n  "version": "3.2.1", "tag": "v3.2.1"\n}}\n```\n',
                                            encoding="utf-8")
            self.assertEqual(surum.yerel(Path(d)), {"surum": "3.2.1", "depo": DEPO})


class Cevrimdisi(unittest.TestCase):
    def test_ag_yoksa_temiz_soyler(self):
        def yok(_):
            raise urllib.error.URLError("yok")

        def sure(_):
            raise TimeoutError()

        def bulunamadi(u):
            raise urllib.error.HTTPError(u, 404, "", None, None)
        with tempfile.TemporaryDirectory() as d:
            k = _kopya(d)
            for ag, parca in ((yok, "ulaşılamadı"), (sure, "ulaşılamadı"), (bulunamadi, "yayınlanmış sürüm yok"),
                              (lambda _: {"tag_name": "son"}, "etiketi okunamadı"), (lambda _: ["x"], "anlaşılamadı")):
                r = surum.denetle(k, ag=ag)
                self.assertEqual(r["durum"], "bilinmiyor")
                self.assertIn(parca, r["neden"])
                self.assertEqual(len(surum.satirlar(r)), 1)

    def test_depo_yoksa_ya_da_github_degilse_istek_yok(self):
        def patla(_):
            raise AssertionError("istek yapılmamalıydı")
        with tempfile.TemporaryDirectory() as d:
            for depo in ("", "https://baska.example/ornek/beceri", "https://github.com/a/b/../../c"):
                r = surum.denetle(_kopya(d, depo=depo), ag=patla)
                self.assertEqual(r["durum"], "bilinmiyor", depo)

    def test_komut_cikis_kodu_ve_guncelle_kisayolu(self):
        sonuc = {"yerel": "4.1.0", "son": None, "depo": DEPO, "durum": "bilinmiyor", "neden": "x", "sayfa": None}
        for cagri in (lambda: surum.main(["--json"]), lambda: guncelle.main(["surum", "--json"])):
            b = io.StringIO()
            with mock.patch.object(surum, "denetle", return_value=sonuc), redirect_stdout(b):
                self.assertEqual(cagri(), 5)
            self.assertEqual(json.loads(b.getvalue())["yerel"], "4.1.0")


class BuKopya(unittest.TestCase):
    def test_paket_kendi_deposunu_ve_surumunu_bilir(self):
        y = surum.yerel(O.KOK)
        self.assertRegex(y["depo"] or "", surum._DEPO)
        self.assertIsNotNone(surum.anahtar(y["surum"]))
        metin = (O.KOK / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("ORK surum", metin)
        self.assertIn("UPDATE.md", metin)


if __name__ == "__main__":
    unittest.main()
