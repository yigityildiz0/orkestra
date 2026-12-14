"""Yeniden tasarım bölüm 3 artıkları (2026-12-13 doğrulayıcı bulguları): keşif yoksay, yasak havuz, kısıtlı havuz
plan sırası, kredisi biten claude_api BEKLE tarihi, defter kimlik tekrarı, menü komutu kaynağı, Neon T5 yolu.
Sentetik veri; gerçek kişisel katman yalnız okunur."""
import json
import os
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

import _ortak as O
from ork import guncelle, kesif, kota, secici


def _argon_yasak(x):
    x["kullanici-kurallari"]["yasak"] = {"saglayici_hat": ["google/argon"], "takma_ad": ["argon"]}


class KesifYoksay(unittest.TestCase):
    SONUC = {"platformlar": {"hf-yerel": {"durum": "aday-platform", "ucret": "yerel", "kayitli": False}},
             "modeller": {}, "notlar": [],
             "sinyaller": [{"tur": "path", "ad": "gpg-agent", "guven": "dusuk", "not": "x"},
                           {"tur": "path", "ad": "yeni-cli", "guven": "dusuk", "not": "x"}]}

    def test_kesif_yoksay_listesi_uygulanir(self):
        s = "\n".join(kesif.rapor_satirlari(self.SONUC, yoksay={"gpg-agent", "hf-yerel"}))
        self.assertNotIn("gpg-agent", s)
        self.assertNotIn("YENİ PLATFORM hf-yerel", s)
        self.assertIn("yeni-cli", s)                      # yoksayılmayan sinyal görünmeye devam eder

    def test_kesif_yoksay_dosyadan_okunur(self):
        yol = Path(os.environ["ORKESTRA_DIR"], "platform-karar.json")
        eski = yol.read_bytes() if yol.exists() else None
        try:
            yol.write_text(json.dumps({"yoksay": ["gpg-agent"], "kabul": []}), encoding="utf-8")
            s = "\n".join(kesif.rapor_satirlari(self.SONUC))
            self.assertNotIn("gpg-agent", s)
            self.assertIn("yeni-cli", s)
        finally:
            yol.unlink()
            if eski is not None:
                yol.write_bytes(eski)


class YasakHavuz(unittest.TestCase):
    def test_yasak_havuz_kota_ve_planda_yok(self):
        v = O.veri71(_argon_yasak)
        self.assertEqual(v.yasak_havuzlar(), {"agy_argon"})
        self.assertEqual(O.veri71().yasak_havuzlar(), set())          # yasak yoksa havuz yerinde
        p = secici.hafta_plani(v, O.kota71(), {}, O.SIMDI)
        self.assertNotIn("agy_argon", [x["havuz"] for x in p["havuzlar"]])
        self.assertNotIn("agy_argon", p["sira"])
        an = kota.oku(v, O.SIMDI, onbellek=False, yaz=False, claude="hafta=80",
                      adaptor={"codex": lambda: None, "agy": lambda: None, "bedava": lambda *x: (None, None)})
        self.assertNotIn("agy_argon", an["havuzlar"])
        self.assertIn("agy_gemini", an["havuzlar"])


class KisitliHavuzPlan(unittest.TestCase):
    def test_kisitli_havuz_onde_sirada_gosterilmez(self):
        def d(x):
            x["kullanici-kurallari"]["havuz_alan_kisiti"] = {"agy_claude_gpt": ["video_analiz", "ses"]}
        p = secici.hafta_plani(O.veri71(d), O.kota71(), {}, O.SIMDI)
        satir = next(x for x in p["havuzlar"] if x["havuz"] == "agy_claude_gpt")
        self.assertEqual(satir["durum"], "KISITLI")
        self.assertNotIn("agy_claude_gpt", p["sira"])
        self.assertTrue(any("agy_claude_gpt" in n and "video_analiz" in n for n in p["notlar"]))
        p2 = secici.hafta_plani(O.veri71(), O.kota71(), {}, O.SIMDI)    # kısıt yoksa eski davranış
        self.assertIn("agy_claude_gpt", p2["sira"])


class KrediBekle(unittest.TestCase):
    def test_bekle_kredisi_biten_claude_api_tarihini_vermez(self):
        from test_claude_api import S, kota_ca, veri_ca
        k = kota_ca(kalan=0.0, claude=(None, 0.0), codex=(None, 0.0), agy_gemini=(None, 0.0),
                    agy_claude_gpt=(None, 0.0), agy_argon=0.0, bedava=0.0)
        k["havuzlar"]["claude_api"]["pencereler"]["ay"]["sifirlama"] = (S + timedelta(days=2)).isoformat()
        r = secici.sec({"sinif": "normal", "alan": "arastirma"}, veri_ca(), k, {}, S)
        # 2026-12-14 (kullanıcı kararı): bekle_esik_dk üstü uzun beklemede sessiz BEKLE yok, SOR T5; kredi tarihi çözüm
        # olarak sunulmaz ve havuz listesinde yer almaz
        self.assertEqual((r["durum"], r.get("tetik")), ("sor", "T5"))
        self.assertNotIn("claude_api", [x["havuz"] for x in r["havuzlar"]])
        self.assertNotIn("claude_api", r["gerekce"])
        self.assertNotEqual(next(x for x in r["secenekler"] if x["kod"] == "bekle")["havuz"], "claude_api")


class DefterKimlik(unittest.TestCase):
    def test_defter_kimlik_tekrari_yakalanir(self):
        satirlar = ["| Kimlik | a | b |", "|---|---|---|",
                    "| G01 | x | y | KARŞILANIYOR |", "| G02 | x | y | KISMEN |", "| G01 | eski | z | YOK |"]
        with tempfile.TemporaryDirectory() as d:
            yol = Path(d, "defter.md")
            yol.write_text("\n".join(satirlar), encoding="utf-8")
            r = guncelle.defter_denetle(O.veri(), yol)
            self.assertEqual(r["tekrar"], ["G01"])
            self.assertIn("kimlik tekrarı", guncelle.defter_satiri(r))
            yol.write_text("\n".join(satirlar[:4]), encoding="utf-8")
            self.assertEqual(guncelle.defter_denetle(O.veri(), yol)["tekrar"], [])

    @unittest.skipUnless(O.GERCEK_VAR, O.GERCEK_NEDEN)
    def test_gercek_defterde_kimlik_tekrari_yok(self):
        v = O.gercek_veri()
        y = ((v.kurallar.get("defter") or {}).get("yol")) if isinstance(v.kurallar.get("defter"), dict) else None
        r = guncelle.defter_denetle(v, O.KISISEL / y) if y else None
        if r is None:
            self.skipTest("kişisel defter yok")
        self.assertEqual(r["tekrar"], [])


class MenuKomutuKaynagi(unittest.TestCase):
    def test_skill_kokunde_commands_klasoru_yok(self):
        # skill kökündeki commands/ ikinci bir "orkestra" girdisi gibi görünebiliyor: şablon references altında
        self.assertFalse((O.KOK / "commands").exists())
        self.assertTrue((O.KOK / "references" / "komut-sablonlari" / "orkestra-guncelle.md").is_file())


@unittest.skipUnless(O.GERCEK_VAR, O.GERCEK_NEDEN)
class NeonGercekKural(unittest.TestCase):
    """Gerçek kişisel kural + sentetik Neon kotası: sabit kural havuzu doluyken başka modele (Whisper hattı dahil)
    sessiz düşüş yok. Whisper yalnız SOR T5'te etiketli seçenek; varsayılan bekle."""
    ISTEK = {"alan": "video_analiz", "alt_alan": "konusmali", "sinif": "normal", "veri": "genel"}

    def sec(self, k, **ek):
        return secici.sec(dict(self.ISTEK, **ek), O.gercek_veri(), k, {}, O.SIMDI)

    def test_neon_kisa_pencere_bekle(self):
        r = self.sec(O.kota71(agy_gemini=(0.0, 0.9), t5={"agy_gemini": 30}))
        self.assertEqual(r["durum"], "bekle")
        self.assertIsNone(r.get("secim"))

    def test_neon_uzun_pencere_sor_t5_whisper_etiketli(self):
        r = self.sec(O.kota71(agy_gemini=(0.0, 0.9), t5={"agy_gemini": 180}))
        self.assertEqual((r["durum"], r["tetik"], r["varsayilan"]), ("sor", "T5", "bekle"))
        self.assertIsNone(r.get("secim"))
        self.assertNotIn("ÖN İŞLEME", r["gerekce"])
        yedek = [x["ne"] for x in r["secenekler"] if x["kod"] == "yedek"]
        self.assertTrue(any("Whisper" in y and "kaybolur" in y for y in yedek))

    def test_neon_haftalik_dolu_elle(self):
        for ek in ({}, {"kullanici_yok": True}):
            r = self.sec(O.kota71(agy_gemini=(0.9, 0.0)), **ek)
            self.assertEqual(r["durum"], "elle")
            self.assertIsNone(r.get("secim"))

    def test_neon_acikken_neon(self):
        r = self.sec(O.kota71())
        self.assertEqual((r["durum"], r["secim"]["rol"]), ("secildi", "neon"))


if __name__ == "__main__":
    unittest.main()
