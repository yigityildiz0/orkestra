"""Durum satırı gözlemi (Avenox avenoxstatusline/limit deseni, 2026-12-02): Claude kotası lider `get_usage`
vermediğinde statusLine `rate_limits` gözleminden okunur; token okunmaz. 45 dk bayatlık, geçmiş sıfırlama ve liderin
daha yeni kaydı önceliği. Ağ ve model yok."""
import json
import unittest
from datetime import timedelta

import _ortak  # noqa: F401  (ORKESTRA_DIR geçici dizine)
from ork import kota
from ork.veri import simdi_utc


class Gozlem(unittest.TestCase):
    def setUp(self):
        self.simdi = simdi_utc()
        for p in (kota.claude_gozlem_yolu(), kota.claude_yolu()):
            if p.exists():
                p.unlink()

    def _yaz(self, yol, d):
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(json.dumps(d), encoding="utf-8")

    def _gozlem(self, yas_dk=5, **pencereler):
        d = {"zaman": (self.simdi - timedelta(minutes=yas_dk)).isoformat(timespec="seconds")}
        d.update(pencereler)
        self._yaz(kota.claude_gozlem_yolu(), d)

    def test_taze_gozlem_claude_coz_bicimine_uyar(self):
        gelecek = (self.simdi + timedelta(days=3)).isoformat(timespec="seconds")
        self._gozlem(seven_day={"utilization": 64.0, "resets_at": gelecek})
        g = kota.gozlem_sec(self.simdi)
        self.assertEqual(g["seven_day"]["utilization"], 64.0)
        cl = kota.claude_coz(g, self.simdi)
        self.assertAlmostEqual(cl["hafta"]["kalan"], 0.36, places=4)
        self.assertNotIn("5s", cl)                        # Ultra: 5 saatlik pencere bildirilmedi

    def test_bayat_bozuk_ve_gecmis_sifirlama(self):
        self._gozlem(yas_dk=50, seven_day={"utilization": 10})
        self.assertIsNone(kota.statusline_gozlemi(self.simdi))           # 45 dk'dan eski
        gecmis = (self.simdi - timedelta(minutes=1)).isoformat(timespec="seconds")
        self._gozlem(seven_day={"utilization": 99, "resets_at": gecmis})
        self.assertIsNone(kota.statusline_gozlemi(self.simdi))           # pencere sıfırlanmış: bayat
        self._gozlem(seven_day={"utilization": "çok"}, five_hour={"utilization": 140})
        self.assertIsNone(kota.statusline_gozlemi(self.simdi))           # sayı değil / aralık dışı
        kota.claude_gozlem_yolu().write_text("{yarım", encoding="utf-8")
        self.assertIsNone(kota.statusline_gozlemi(self.simdi))

    def test_liderin_daha_yeni_kaydi_kazanir(self):
        self._gozlem(yas_dk=20, seven_day={"utilization": 50})
        self._yaz(kota.claude_yolu(), {"zaman": (self.simdi - timedelta(minutes=2)).isoformat(timespec="seconds"),
                                       "pencereler": {"hafta": {"kalan": 0.9}}})
        self.assertIsNone(kota.gozlem_sec(self.simdi))
        self._yaz(kota.claude_yolu(), {"zaman": (self.simdi - timedelta(minutes=40)).isoformat(timespec="seconds"),
                                       "pencereler": {"hafta": {"kalan": 0.9}}})
        self.assertEqual(kota.gozlem_sec(self.simdi)["seven_day"]["utilization"], 50.0)


if __name__ == "__main__":
    unittest.main()
