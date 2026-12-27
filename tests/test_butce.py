"""Karmaşıklık bütçesi (yeniden tasarım ilke 11): SKILL.md tavanı, references'ta yedek kalıntısı yok, kişisel kurallarda
çelişen "geçerli" taban kararı ve yasak havuz kaydı yok."""
import json
import re
import unittest

import _ortak as O

SKILL_TAVAN = 11500


def _gecerli(k):
    return str(k.get("durum") or "gecerli").startswith("gecerli")


class Butce(unittest.TestCase):
    def test_skill_md_tavan(self):
        # satır sonu LF sayılır: Windows'ta autocrlf ile klonlayan kişide dosya büyür, metin büyümez
        n = len((O.KOK / "SKILL.md").read_bytes().replace(b"\r\n", b"\n"))
        self.assertLessEqual(n, SKILL_TAVAN, f"SKILL.md {n} bayt; ayrıntı references'a")

    def test_references_yedek_kalintisi_yok(self):
        self.assertEqual([p.name for p in (O.KOK / "references").rglob("*") if ".yedek" in p.name], [])

    def test_skill_md_ucuz_isci_ve_kapi(self):
        s = (O.KOK / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Ucuz işçi", s)
        self.assertIn("en az bir kademe üst", s)
        self.assertIn("ORK kapi", s)

    def test_playbook_yerine_is_turleri(self):
        self.assertFalse((O.KOK / "references" / "playbook.md").exists())
        metin = (O.KOK / "references" / "is-turleri.md").read_text(encoding="utf-8")
        self.assertGreaterEqual(len(re.findall(r"^## ", metin, re.M)), 10)
        for p in list(O.KOK.glob("*.md")) + list((O.KOK / "references").glob("*.md")) + \
                list((O.KOK / "scripts").rglob("*.py")):
            self.assertNotIn("playbook.md", p.read_text(encoding="utf-8"), p.name)


@unittest.skipUnless(O.GERCEK_VAR, O.GERCEK_NEDEN)
class KisiselKuralButcesi(unittest.TestCase):
    def setUp(self):
        self.k = json.loads((O.KISISEL / "kullanici-kurallari.json").read_text(encoding="utf-8-sig"))

    def test_gecerli_taban_karari_guncel_degerle_celismez(self):
        degerler = {round(float(v) * 100) for h in self.k.get("tabanlar", {}).values() if isinstance(h, dict)
                    for v in h.values()}
        for k in self.k.get("kararlar") or []:
            if not _gecerli(k):
                continue
            for m in re.findall(r"taban\w*[^.;]{0,60}?%\s?(\d+)", k["karar"], re.I):
                self.assertIn(int(m), degerler, f"geçerli karar eski taban değeri taşıyor: {k['tarih']} %{m}")

    def test_yasak_havuz_kurallarda_yok(self):
        from ork.veri import Veri
        v = Veri.yukle(O.KOK / "data", O.KISISEL)
        faz = self.k.get("faz") or {}
        v.kurallar["yasak"] = dict(v.kurallar["yasak"], kimlik=[], en_eski_surum={})   # sürüm yasağı geçicidir: havuz ayarı kalır
        for hid in v.yasak_havuzlar():
            self.assertNotIn(hid, self.k.get("tabanlar") or {})
            self.assertNotIn(hid, faz.get("tempo_agirlik") or {})
            self.assertNotIn(hid, faz.get("dis_sira") or [])


if __name__ == "__main__":
    unittest.main()
