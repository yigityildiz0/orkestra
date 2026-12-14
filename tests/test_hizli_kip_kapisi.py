"""Hız kipi kapısı (2026-12-14): hiçbir işte, alt ajanda ya da işçide kendiliğinden açılmaz.
Kod hız kipini hiçbir komuta yazmaz; kural SKILL.md ve platform-notlari.md'de, açmadan önce teyit sorusu şart."""
import re
import unittest

import _ortak as O
from ork.veri import service_tier_temizle_argv, service_tier_temizle_metin


class KodHizKipiVermez(unittest.TestCase):
    def test_priority_ve_kardesleri_komuttan_atilir(self):
        for deger in ('"priority"', "'priority'", "priority", '"fast"', '"flex"', '"default"'):
            s = 'codex exec -m {kimlik} -c service_tier=%s -s {sandbox}' % deger
            self.assertNotIn("service_tier", service_tier_temizle_metin(s), deger)
            a = ["{ikili}", "exec", "-c", "service_tier=%s" % deger, "-s", "x"]
            self.assertEqual(service_tier_temizle_argv(a), ["{ikili}", "exec", "-s", "x"], deger)

    def test_kodda_ve_sablonlarda_hiz_kipi_yok(self):
        """service_tier yalnız atan düzenli ifadede/belgede, fastMode hiçbir yerde komut olarak geçmez."""
        kok = O.KOK
        for p in list((kok / "scripts").rglob("*.py")) + list((kok / "data").glob("*.json")) + \
                list((kok / "references" / "komut-sablonlari").glob("*")):
            metin = p.read_text(encoding="utf-8")
            self.assertNotIn("fastMode", metin, p.name)
            if p.name != "veri.py" and p.suffix == ".json" or p.parent.name == "komut-sablonlari":
                self.assertNotIn("service_tier", metin, p.name)


class KuralYazili(unittest.TestCase):
    def test_skill_md_kapiyi_soyler(self):
        s = (O.KOK / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Hız kipi kapalı", s)
        self.assertRegex(s, r"gerekçeli teyit")
        self.assertIn("Hız kipi kapısı", s)

    def test_platform_notlari_kapi_bolumu(self):
        m = (O.KOK / "references" / "platform-notlari.md").read_text(encoding="utf-8")
        self.assertRegex(m, r"## \d+\. Hız kipi kapısı")
        bolum = m.split("Hız kipi kapısı (2026", 1)[1]
        for parca in ("Kendiliğinden yok", "İstese bile teyit", "Evet sonrası", "❓❓❓", "bitince kapatırım",
                      "set_session_fast_mode", "service_tier=\"priority\""):
            self.assertIn(parca, bolum, parca)
        # 'hızlı yap' hız kipi sayılmaz
        self.assertTrue(re.search(r"Hızlı yap.*hız kipi demek değildir", bolum))


if __name__ == "__main__":
    unittest.main()
