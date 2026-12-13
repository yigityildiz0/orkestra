"""Kesinti dayanıklılığı (karar h, 2026-11-20): iş kaydı öğe başına yazılır; süreç ölünce `ork devam` yarım işi
bulur; --devam yalnız kalan öğeleri yürütür; bozuk kayda dayanıklı; ölü süreç ayrımı. Ağ ve model yok."""
import io
import json
import os
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import _ortak as O
from ork import devam
from ork.veri import durum_dizini
from test_suru import SAHTE_ANAHTAR, SahteTasiyici, _kos, _oge


class Devam(unittest.TestCase):
    def setUp(self):
        os.environ["ORNEK_TEST_API_KEY"] = SAHTE_ANAHTAR
        self.d = devam.is_dizini()
        if self.d.is_dir():
            for f in self.d.glob("*.json"):
                f.unlink()
        self.cikti = Path(O.GECICI) / "devam-cikti"
        self.cikti.mkdir(exist_ok=True)

    def tearDown(self):
        os.environ.pop("ORNEK_TEST_API_KEY", None)

    def _plan(self, is_id="devam-t"):
        isler = [_oge(x, cikti=str(self.cikti / f"{x}.txt")) for x in ("a", "b", "c")]
        isler[2]["bagimli"] = ["a"]
        return {"is_id": is_id, "isler": isler}

    def test_oge_basina_kayit_ve_bitti(self):
        plan = self._plan()
        kayit = devam.IsKaydi(plan)
        oz = _kos(plan["isler"], SahteTasiyici(), kayit=kayit).calistir()
        kayit.bitir(oz)
        k = devam.oku("devam-t")
        self.assertEqual(k["durum"], "bitti")
        self.assertEqual({x["durum"] for x in k["ogeler"].values()}, {"ok"})
        self.assertEqual(devam.yarim_isler(), [])

    def test_surec_olunce_yarim_is_ve_devam_yalniz_kalanlari_yurutur(self):
        plan = self._plan()
        kayit = devam.IsKaydi(plan)
        # yalnız 'a' bitti, 'b' sürüyordu ve süreç öldü (pid yok, açılış zamanı farklı)
        kayit.suruyor(["a", "b"])
        (self.cikti / "a.txt").write_text("dört", encoding="utf-8")
        kayit.sonuc("a", {"durum": "ok", "ozet": "dört", "cikti": str(self.cikti / "a.txt")})
        kayit.k.update(pid=999999, acilis=(devam.acilis_zamani() or 0) - 10_000)
        kayit.yaz()
        L = devam.yarim_isler()
        self.assertEqual(len(L), 1)
        self.assertEqual((L[0]["biten"], L[0]["toplam"], L[0]["yuzde"]), (1, 3, 33))
        self.assertFalse(L[0]["canli"])
        self.assertIn("--devam devam-t", L[0]["sonraki"])
        self.assertIn("yarım iş var", devam.kisa_satir(L))
        # devam: 'a' atlanır, 'b' ve 'c' yürür
        onceki = devam.oku("devam-t")
        tamam = devam.tamamlanan_sonuclar(onceki)
        self.assertEqual(set(tamam), {"a"})
        tas = SahteTasiyici()
        k2 = devam.IsKaydi(onceki["plan"], onceki=onceki)
        oz = _kos(onceki["plan"]["isler"], tas, kayit=k2, onceki_sonuc=tamam).calistir()
        k2.bitir(oz)
        self.assertEqual(len(tas.istekler), 2)                    # yalnız b ve c
        self.assertEqual(devam.oku("devam-t")["durum"], "bitti")
        self.assertEqual(devam.oku("devam-t")["devam_sayisi"], 1)
        self.assertEqual(devam.yarim_isler(), [])

    def test_cikti_kaybolduysa_yeniden_yurutur(self):
        plan = self._plan()
        kayit = devam.IsKaydi(plan)
        kayit.sonuc("a", {"durum": "ok", "cikti": str(self.cikti / "yok.txt")})
        self.assertEqual(devam.tamamlanan_sonuclar(devam.oku("devam-t")), {})

    def test_bozuk_kayit_atlanir_ve_kisa_sessiz(self):
        self.d.mkdir(parents=True, exist_ok=True)
        (self.d / "bozuk.json").write_text("{yarım", encoding="utf-8")
        self.assertEqual(devam.yarim_isler(), [])
        b = io.StringIO()
        with redirect_stdout(b):
            devam.main(["--kisa"])
        self.assertEqual(b.getvalue().strip(), "")

    def test_canli_surec_ayrimi(self):
        k = {"pid": os.getpid(), "acilis": devam.acilis_zamani(), "kalp": devam.simdi_utc().isoformat()}
        self.assertTrue(devam._canli_mi(k))
        self.assertFalse(devam._canli_mi(dict(k, pid=999999)))
        self.assertFalse(devam._canli_mi(dict(k, kalp="2020-01-01T00:00:00+00:00")))

    def test_kapat_listeden_cikarir(self):
        devam.IsKaydi(self._plan("kapat-t"))
        self.assertTrue(devam.kapat("kapat-t"))
        self.assertEqual([x for x in devam.yarim_isler() if x["is_id"] == "kapat-t"], [])

    def test_kuru_kip_yazmaz(self):
        devam.IsKaydi(self._plan("kuru-t"), kuru=True)
        self.assertIsNone(devam.oku("kuru-t"))
        self.assertTrue(str(devam.is_yolu("kuru-t")).startswith(str(durum_dizini())))


if __name__ == "__main__":
    unittest.main()
