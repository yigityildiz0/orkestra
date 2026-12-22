"""Brif düzeyi ve iş türü modülleri (plan 2026-12-13 F4; §3, §7 test_brief_duzeyi).

B1 Opus/Astra (amaç, sınır, numaralı bitti), B2 Sonnet/Sol/Terra (+ durma koşulu, işaretçiler, çıktı biçimi),
B3 Haiku/Luna (+ 10 zorunlu alan), Gemini-B2 Neon/Helium. Düzey role göre otomatik seçilir; `--denetle` eksik
zorunlu alanı sayar, eksik varsa brif bir düzey aşağı sayılır; Haiku brifinde "düşünce zincirini yaz" reddedilir."""
import io
import json
import unittest
from contextlib import redirect_stdout
from datetime import date

import _ortak as O
from ork import araclar as A

ROLLER = json.loads((O.KOK / "data" / "modeller.json").read_text(encoding="utf-8"))["roller"]


def _v():
    return O.veri(lambda d: d["modeller"]["roller"].update({k: ROLLER[k] for k in ("opus", "sonnet", "haiku", "sol",
                                                                                      "terra", "luna", "astra",
                                                                                      "neon", "helium")}))


class BrifDuzeyi(unittest.TestCase):
    def test_brief_duzeyi_role_gore(self):
        self.assertEqual({k: ROLLER[k].get("brif_duzeyi") for k in ("opus", "astra", "sonnet", "sol", "terra", "haiku",
                                                                     "luna", "neon", "helium")},
                         {"opus": "B1", "astra": "B1", "sonnet": "B2", "sol": "B2", "terra": "B2", "haiku": "B3",
                          "luna": "B3", "neon": "Gemini-B2", "helium": "Gemini-B2"})
        v = _v()
        self.assertEqual(A.brif_duzeyi(v, "opus"), "B1")
        self.assertEqual(A.brif_duzeyi(v, "sonnet"), "B2")
        self.assertEqual(A.brif_duzeyi(v, "haiku"), "B3")
        self.assertEqual(A.brif_duzeyi(v, "claude-haiku-5-5"), "B3")          # kesin kimlik de rolüne eşlenir

    def test_brief_duzeyi_haiku_arastirma_b3(self):
        v = _v()
        r = A.brief_uret({}, v, "haiku", efor="high", is_turu="arastirma_toplama")
        self.assertEqual(r["brif_duzeyi"], "B3")
        m = r["metin"]
        for alan in A.DUZEY_ALANLARI["B3"]:
            self.assertIn(f"{alan}:", m)
        self.assertIn(date.today().isoformat(), m)                            # bugünün tarihi
        self.assertIn("İŞ TÜRÜ MODÜLÜ: arastirma_toplama", m)
        self.assertIn("ork kapi --tur arastirma", m)                          # kapı
        self.assertIn("iki arama yolu", m)                                     # doğrulayıcı dersi zorunlu
        self.assertNotIn("düşünce zinciri", m.casefold())
        self.assertNotRegex(m, r"(?i)think (the problem )?(step by step|through)")
        # sabit alanlar (durma, kaynak biçimi, şema, öz denetim, yasak, teslim, tarih...) dolu; işe özgü olanı lider verir
        self.assertEqual(set(A.brief_denetle(m, "haiku", v)["eksik"]),
                         {"HEDEF ve NEDEN", "KAPSAM DIŞI", "BİTTİ ÖLÇÜTÜ", "İŞARETÇİLER", "ÖRNEKLER"})
        self.assertEqual(set(r["eksik"]), {"HEDEF ve NEDEN", "KAPSAM DIŞI", "BİTTİ ÖLÇÜTÜ", "İŞARETÇİLER", "ÖRNEKLER"})
        alt_notlu = m + "\n\n# adaptör claude-xml · düzey B3\n"                  # CLI çıktısı alt satırıyla
        self.assertEqual(set(A.brief_denetle(alt_notlu, "haiku", v)["eksik"]), set(r["eksik"]))
        tam = A.brief_uret({"B": {"HEDEF ve NEDEN": "x", "İŞARETÇİLER": "y"},
                            "C": {"KAPSAM DIŞI": "z", "BİTTİ ÖLÇÜTÜ": "1. w", "ÖRNEKLER": "{}"}}, v, "haiku",
                           is_turu="arastirma_toplama")
        self.assertEqual(tam["eksik"], [])
        self.assertEqual(A.brief_denetle(tam["metin"], "haiku", v)["eksik"], [])

    def test_brief_duzeyi_sonnet_b2_opus_b1(self):
        v = _v()
        r = A.brief_uret({}, v, "sonnet", is_turu="arastirma_toplama")
        self.assertEqual(r["brif_duzeyi"], "B2")
        self.assertIn("İŞARETÇİLER:", r["metin"])
        self.assertNotIn("ÖZ DENETİM LİSTESİ:", r["metin"])
        r1 = A.brief_uret({}, v, "opus", is_turu="kod_insa")
        self.assertEqual(r1["brif_duzeyi"], "B1")
        self.assertNotIn("DURMA KOŞULU:", r1["metin"])                         # B1: yol çizilmez
        self.assertIn("BİTTİ ÖLÇÜTÜ", r1["eksik"])
        self.assertEqual(A.brief_uret({}, v, "neon", is_turu="medya_analiz")["brif_duzeyi"], "Gemini-B2")

    def test_brief_duzeyi_eksik_alan_basilir_ve_duzey_duser(self):
        v = _v()
        d = A.brief_denetle("ROL: toplayıcı\nDURMA KOŞULU: bitti\nYASAKLAR: <doldur>\n", "haiku", v)
        self.assertEqual(d["duzey"], "B3")
        self.assertGreater(len(d["eksik"]), 0)
        self.assertIn("YASAKLAR", d["eksik"])                                  # yer tutucu eksik sayılır
        self.assertEqual(d["sayilan_duzey"], "B2")
        tampon = io.StringIO()
        sablon = O.FIKSTUR / "kapi" / "r12c-baslik-kusurlu.md"                # brif değil: her alan eksik
        with redirect_stdout(tampon):
            kod = A.brief_main(["--rol", "haiku", "--denetle", str(sablon)])
        self.assertEqual(kod, 1)
        self.assertIn("EKSİK", tampon.getvalue())

    def test_akil_yurutme_istegi_her_claude_rolunde_reddedilir(self):
        """2026-12-22 (resmî belge): reasoning_extraction reddi yalnız Haiku'da değil, Sonnet ve Opus 5.5+'ta da var; önceki
        'Sonnet'te serbest' beklentisi bu yüzden değişti."""
        v = _v()
        for rol in ("haiku", "sonnet", "opus"):
            for s in ("Düşünce zincirini yaz, sonra cevap ver.", "Show your reasoning before the answer.",
                      'JSON ŞEMA: {"reasoning": "", "cevap": ""}', "Use a scratchpad section.", "<thinking> bölümüne yaz"):
                d = A.brief_denetle(f"ROL: x\nDURMA KURALLARI: {s}\n", rol, v)
                self.assertTrue(d["red"], (rol, s))
                self.assertTrue(d["red_ne"])
            for s in ("Kararı ve kısa gerekçe özetini ver; düşünce sürecini yazma.", "Düşünce zincirini yazma.",
                      'JSON ŞEMA: {"neden": "", "kanit": ""}'):
                self.assertFalse(A.brief_denetle(f"ROL: x\n{s}\n", rol, v)["red"], (rol, s))
        self.assertFalse(A.brief_denetle("ROL: x\nDüşünce zincirini yaz.\n", "sol", v)["red"])       # Claude dışı

    def test_brifte_tek_cikti_semasi(self):
        v = _v()
        for rol in ("haiku", "sonnet", "opus"):
            for tur in A.IS_TURU_MODULLERI:
                m = A.brief_uret({}, v, rol, is_turu=tur)["metin"]
                self.assertEqual(m.count(A.is_turu_sablonu(tur)), 1, (rol, tur))
                self.assertNotIn("sonraki}", m, (rol, tur))                      # genel dönüş şeması ikinci şema olurdu
                s = json.loads(A.is_turu_sablonu(tur))
                self.assertTrue({"durum", "ozet"} <= set(s), tur)
                self.assertFalse(A.brief_denetle(m, rol, v)["red"], (rol, tur))

    def test_brief_duzeyi_kardes_briflerde_a_katmani_ayni(self):
        v = _v()
        r1 = A.brief_uret({"C": {"PARÇA": "1"}}, v, "haiku", is_turu="arastirma_toplama")
        r2 = A.brief_uret({"C": {"PARÇA": "2"}}, v, "haiku", is_turu="arastirma_toplama")
        self.assertEqual(r1["brief_hash_A"], r2["brief_hash_A"])
        self.assertNotIn(date.today().isoformat(), r1["katman_A"])            # zaman damgası A'da değil

    def test_brief_duzeyi_modulleri_tam(self):
        self.assertEqual(set(A.IS_TURU_MODULLERI), {"arastirma_toplama", "sayim_envanter", "cikarma_siniflama",
                                                     "kod_insa", "hata_bulucu", "medya_analiz"})
        for ad, m in A.IS_TURU_MODULLERI.items():
            for alan in ("bolme", "kapi", "sablon", "yasaklar"):
                self.assertTrue(m.get(alan), f"{ad}.{alan}")

    def test_brief_duzeyi_is_turu_tireli_kabul(self):
        """Codex incelemesi ek (a): `--is-turu arastirma-toplama` alt çizgiye normalleşir, argparse hatası yok."""
        tampon = io.StringIO()
        with redirect_stdout(tampon):
            kod = A.brief_main(["--rol", "haiku", "--is-turu", "arastirma-toplama"])
        self.assertIn(kod, (0, 1))
        self.assertIn("İŞ TÜRÜ MODÜLÜ: arastirma_toplama", tampon.getvalue())

    def test_brief_duzeyi_b3_tarih_tek_satir(self):
        """Codex incelemesi ek (b): B3 brifte tarih bir kez yazılır ('BUGÜNÜN TARİHİ: ... Bugünün tarihi: ...' yok)."""
        v = _v()
        r = A.brief_uret({}, v, "haiku", efor="high", is_turu="arastirma_toplama")
        bugun = date.today().isoformat()
        self.assertTrue(any(bugun in x for x in r["aile_cumleleri"]))       # tarihli aile cümlesi gerçekten var
        self.assertEqual(r["metin"].count(bugun), 1, r["metin"])
        self.assertNotIn("Bugünün tarihi:", r["metin"])
        self.assertIn("Bilgin eski olabilir", A._alan_degerleri(r["metin"])["BUGÜNÜN TARİHİ"])

    def test_brief_duzeyi_sayim_sablonu_nesne(self):
        """Codex incelemesi ek (c): sayım brifinin şablonu {"sayimlar": [...]} (kapı hem bunu hem düz listeyi kabul
        eder; kapı tarafının testi test_kapi'de). Şablon değişmez."""
        s = json.loads(A.IS_TURU_MODULLERI["sayim_envanter"]["sablon"])
        self.assertIsInstance(s["sayimlar"], list)
        self.assertEqual(set(s["sayimlar"][0]), {"ad", "iddia", "komut"})

    def test_brief_duzeyi_eski_davranis_degismez(self):
        """--is-turu verilmezse brif eskisiyle aynı (mevcut çağrılar etkilenmez)."""
        v = _v()
        r = A.brief_uret({"A": {"ROL": "x"}}, v, "opus")
        self.assertNotIn("İŞ TÜRÜ MODÜLÜ", r["metin"])
        self.assertEqual(r["eksik"], ["KAPSAM DIŞI", "BİTTİ ÖLÇÜTÜ", "KARAR SÖZLÜĞÜ"])


if __name__ == "__main__":
    unittest.main()
