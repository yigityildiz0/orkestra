"""Kota senaryoları (karar c, d; 2026-11-20): Claude kalanı 5s/hafta 90/90, 60/60, 35/35, 20/32, 10/31 iken 10 iş
türünde seçim. Beklenen: kalan azaldıkça dış havuza ya da düşük efora kayma (Claude koruma), Claude-üstün işte Claude
sürer, taban yakınında SOR T1 (plan, pay, iş sonrası kalan, tahmini bitiş, sıfırlanma); tabanlar sorulmadan delinmez."""
import unittest
from datetime import timedelta

import _ortak as O
from ork import secici

S = O.SIMDI
KOTALAR = [(0.9, 0.9), (0.6, 0.6), (0.35, 0.35), (0.20, 0.32), (0.10, 0.31)]
ISLER = [("kod", "gunluk", "normal"), ("kod", "terminal", "kod"), ("kod", "zor_ajan", "zor"),
         ("arastirma", "akil_yurutme", "zor"), ("arastirma", "sentez", "arastirma"), ("yazim", "rapor", "normal"),
         ("yazim", "uzun_turkce", "normal"), ("mekanik", "toplu", "mekanik"), ("gorsel_analiz", "grafik", "normal"),
         ("kod", "ui", "zor")]
PLAN_ALANLARI = ("model", "efor", "isci", "havuz", "pencere", "kalan", "taban", "pay", "sonra_kalan", "sifirlama",
                 "tahmini_bitis", "hiz_kaynak")


def _sec(v, k, alan, alt, sinif, **ek):
    return secici.sec(dict({"alan": alan, "alt_alan": alt, "sinif": sinif, "veri": "genel"}, **ek), v, k, {}, S)


def _ana(r, v):
    return (r.get("secim") or {}).get("havuz") in v.ana_havuzlar()


class _Matris:
    """Ortak denetimler (sentetik ve gerçek veri)."""

    def matris(self):
        out = {}
        for c in KOTALAR:
            k = self.kota(c)
            out[c] = {(a, b, s): _sec(self.v, k, a, b, s) for a, b, s in ISLER}
        return out

    def test_claude_payi_kalan_azaldikca_artmaz(self):
        m = self.matris()
        n = [sum(1 for r in m[c].values() if r["durum"] == "secildi" and _ana(r, self.v)) for c in KOTALAR]
        for a, b in zip(n, n[1:]):
            self.assertGreaterEqual(a, b, n)

    def test_taban_altinda_claude_sessizce_secilmez(self):
        for c in KOTALAR[3:]:                        # 5s taban (15) + lider tamponu (10) altında
            for key, r in self.matris()[c].items():
                if r["durum"] == "secildi" and _ana(r, self.v):
                    self.fail(f"{c} {key}: Claude tabanda sessizce seçildi")
                if r["durum"] == "sor" and r.get("tetik") == "T1":
                    tp = r.get("taban_plani") or {}
                    for f in PLAN_ALANLARI:
                        self.assertIn(f, tp, (c, key))
                    self.assertEqual(r["varsayilan"], "bekle")
                    self.assertIn("tahmini bitiş", r["soru"])
                    self.assertIn("sıfırlanma", r["soru"])

    def test_q_dusmez_ve_fable_yok(self):
        for c, d in self.matris().items():
            for key, r in d.items():
                s = r.get("secim") or {}
                if s:
                    self.assertGreaterEqual(float(s.get("z_etkin") or 0), r["istek"]["Q"] - 1e-9, (c, key))
                    self.assertNotEqual(s.get("hat"), "fable")


class SentetikSenaryo(_Matris, unittest.TestCase):
    def setUp(self):
        self.v = O.veri71()

    def kota(self, c):
        return O.kota71(claude=c)

    def test_t1_yaniti_bu_is_tabani_acar(self):
        k = self.kota((0.10, 0.31))
        for a, b, s in ISLER:
            r = _sec(self.v, k, a, b, s)
            bu = next((x for x in r.get("secenekler") or [] if x["kod"] == "bu_is"), None)
            if r.get("tetik") != "T1" or not bu:
                continue
            r2 = _sec(self.v, k, a, b, s, sor_yanit=f"bu_is:{bu['havuz']}")
            self.assertEqual(r2["durum"], "secildi", (a, b, s))
            self.assertTrue(r2["secim"].get("taban_delindi"))
            r3 = _sec(self.v, k, a, b, s, sor_yanit=f"bu_is:{bu['havuz']}", kullanici_yok=True)
            self.assertNotEqual(r3["durum"], "secildi")          # kullanıcı yokken önceden yazılmış yanıt da delmez
            return
        self.skipTest("bu kotada T1 bu_is çıkmadı")

    def test_harcama_hizi_tahmini_bitis(self):
        k = self.kota((0.10, 0.31))
        gec = [{"zaman": (S - timedelta(hours=h)).isoformat(), "havuz": "claude_max", "pencere": p, "kalan": x,
                "sifirlama": k["havuzlar"]["claude_max"]["pencereler"][p]["sifirlama"]}
               for h, p, x in ((3, "5s", 0.40), (1.5, "5s", 0.25), (3, "hafta", 0.37), (1.5, "hafta", 0.34))]
        durum = {"_kota_gecmis": gec}
        for a, b, s in ISLER:
            r = secici.sec({"alan": a, "alt_alan": b, "sinif": s, "veri": "genel"}, self.v, k, durum, S)
            if r.get("tetik") == "T1" and r.get("taban_plani"):
                tp = r["taban_plani"]
                self.assertEqual(tp["hiz_kaynak"], "kota geçmişi")
                self.assertIsNotNone(tp["tahmini_bitis"])
                self.assertIn("harcama hızı saatte", r["soru"])
                return
        self.skipTest("T1 çıkmadı")

    def test_sifirlanana_kadar_karari(self):
        k = self.kota((0.10, 0.31))
        kay = secici.taban_karari("sifirlanana_kadar:claude_max", self.v, k, S)
        self.assertEqual(kay["kapsam"], "havuz")
        self.assertEqual(kay["havuz"], "claude_max")
        sif = {secici.zaman_coz(x["sifirlama"]) for x in k["havuzlar"]["claude_max"]["pencereler"].values()}
        self.assertIn(secici.zaman_coz(kay["bitis"]), sif)
        i = {"_anahtar": "x"}
        self.assertEqual(secici._taban_izinleri(i, self.v, {"sor_kararlari": [kay]}, S), {"claude_max"})
        gecti = dict(kay, bitis=(S - timedelta(minutes=1)).isoformat())
        self.assertEqual(secici._taban_izinleri(i, self.v, {"sor_kararlari": [gecti]}, S), set())
        self.assertEqual(secici._taban_izinleri(dict(i, kullanici_yok=True), self.v,
                                                {"sor_kararlari": [kay]}, S), set())
        self.assertIsNone(secici.taban_karari("bu_is:claude_max", self.v, k, S))

    def test_claude_koruma_once_efor_sonra_dis(self):
        # u ≤ efor_u: aynı Claude modelinin düşük eforu; u ≤ dis_u: tolerans içindeki Claude dışı aday (karar d)
        k60 = self.kota((0.6, 0.6))
        r = _sec(self.v, k60, "kod", "terminal", "kod")
        self.assertTrue(_ana(r, self.v))
        self.assertTrue(any("efor düşürüldü" in u for u in r.get("uyarilar") or []))

        def genis(d):
            d["kullanici-kurallari"].setdefault("faz", {})["claude_koruma"] = {"dis_u": 0.5, "tolerans_delta": 3.0}
        v2 = O.veri71(genis)
        r2 = _sec(v2, k60, "kod", "terminal", "kod")
        self.assertFalse(_ana(r2, v2), r2.get("gerekce"))
        self.assertTrue(any("dış havuza kaydı" in u for u in r2.get("uyarilar") or []))
        self.assertGreaterEqual(float(r2["secim"]["z_etkin"]), r2["istek"]["Q"])

    def test_kullanici_yok_ertelenir(self):
        k = self.kota((0.10, 0.31))
        for a, b, s in ISLER:
            r = _sec(self.v, k, a, b, s, kullanici_yok=True)
            self.assertNotEqual(r["durum"], "sor", (a, b, s))
            if r["durum"] == "ertelendi":
                self.assertEqual(secici.CIKIS_KODU["ertelendi"], 5)
                self.assertIn("bekleyen_soru", r)
                self.assertNotIn("cagri", r)
            if r.get("secim"):
                self.assertFalse(r["secim"].get("taban_delindi"))


@unittest.skipUnless(O.GERCEK_VAR, O.GERCEK_NEDEN)
class GercekSenaryo(_Matris, unittest.TestCase):
    """Gerçek katalog; dış havuzlar bol (Codex 0.6, agy 0.6-0.7, bedava 0.9)."""

    def setUp(self):
        self.v = O.gercek_veri()

    def kota(self, c):
        def pen(k5, kh, gun=2.0):
            o = {}
            if k5 is not None:
                o["5s"] = {"kalan": k5, "sifirlama": (S + timedelta(minutes=150)).isoformat()}
            if kh is not None:
                o["hafta"] = {"kalan": kh, "sifirlama": (S + timedelta(days=gun)).isoformat()}
            return {"durum": "ok", "pencereler": o}
        h = {"claude_max": pen(*c), "codex_plus": pen(0.9, 0.6), "agy_gemini": pen(1.0, 0.7),
             "agy_claude_gpt": pen(1.0, 0.6), "agy_argon": pen(None, 0.6)}
        for hid, x in self.v.havuzlar.items():
            if hid not in h and x.get("bedava"):
                h[hid] = {"durum": "ok", "pencereler": {
                    "gun": {"kalan": 0.9, "sifirlama": (S + timedelta(hours=15)).isoformat()},
                    "5dk": {"kalan": 1.0, "sifirlama": (S + timedelta(minutes=5)).isoformat()}}}
        return {"sema": 1, "yazan": "ork.kota", "zaman": S.isoformat(), "havuzlar": h}

    def test_taban_altinda_claude_sessizce_secilmez(self):
        # Kişisel kuralda Claude tabanı 0 ise (kullanıcı kararı, 2026-12-02) taban altı senaryosu yoktur.
        import json
        import os
        try:
            with open(os.path.expanduser("~/.orkestra/kullanici-kurallari.json"), encoding="utf-8") as f:
                tb = (json.load(f).get("tabanlar") or {}).get("claude_max") or {}
            if tb and max(float(x) for x in tb.values()) <= 0:
                self.skipTest("kişisel Claude tabanı 0: taban altı senaryosu geçersiz")
        except (OSError, ValueError):
            pass
        ana = next(iter(self.v.ana_havuzlar()))
        pencereler = {p.get("ad") for p in (self.v.havuz(ana) or {}).get("pencereler", [])}
        if "5s" in pencereler:
            return super().test_taban_altinda_claude_sessizce_secilmez()
        # 5 saatlik penceresi olmayan plan (ör. Ultra): yalnız haftalık taban (%30) altı sınanır
        for key in ISLER:
            r = _sec(self.v, self.kota((None, 0.20)), *key)
            if r["durum"] == "secildi" and _ana(r, self.v):
                self.fail(f"hafta 0.20 {key}: Claude tabanda sessizce seçildi")

    def test_claude_ustun_iste_claude_surer(self):
        m = self.matris()
        for c in KOTALAR[:3]:
            r = m[c][("yazim", "rapor", "normal")]
            self.assertTrue(r["durum"] == "secildi" and _ana(r, self.v), (c, r.get("gerekce")))

    def test_kalan_azalinca_once_efor_sonra_dis_havuz(self):
        m = self.matris()
        ui = [m[c][("kod", "ui", "zor")] for c in KOTALAR[:3]]
        ef = [secici.efor_sira(r["secim"]["efor"]) for r in ui if r.get("secim") and _ana(r, self.v)]
        self.assertEqual(ef, sorted(ef, reverse=True))           # efor kalan azaldıkça artmaz
        # Claude-üstün işte (ui: Opus, alan farkı > 2δ) Claude sürer; kalan azalınca önce efor düşer (Q korunur)
        self.assertTrue(_ana(ui[2], self.v))
        self.assertTrue(any("CLAUDE KORUMA" in u and "efor düşürüldü" in u for u in ui[2].get("uyarilar") or []))
        self.assertGreaterEqual(float(ui[2]["secim"]["z_etkin"]), ui[2]["istek"]["Q"])


class HarcamaHiziSaglamlik(unittest.TestCase):
    """Doğrulama turu düzeltmeleri: (1) hız ~0 iken tahmini bitiş taşmaz; (2) sıfırlama saati bilinmeyen manuel okumada
    arada yükselen kalan (pencere sıfırlandı) hızı bozmaz."""

    def _x(self, kalan):
        return {"k_ham": kalan, "sifirlama": None, "belirsiz": False}

    def test_sifirlanmis_pencere_hizi_bozmaz(self):
        gec = [{"zaman": (S - timedelta(hours=h)).isoformat(), "havuz": "claude_max", "pencere": "5s", "kalan": x,
                "sifirlama": None} for h, x in ((6.0 - 0.5, 0.10), (4.8, 0.22), (2.4, 0.16), (0.8, 0.12))]
        hiz, kay = secici.harcama_hizi("claude_max", "5s", self._x(0.10), {"_kota_gecmis": gec}, S)
        self.assertEqual(kay, "kota geçmişi")
        self.assertAlmostEqual(hiz, (0.22 - 0.10) / 4.8, places=4)      # yalnız son tekdüze dilim

    def test_cok_kucuk_hiz_tasmaz(self):
        gec = [{"zaman": (S - timedelta(hours=2)).isoformat(), "havuz": "claude_max", "pencere": "5s",
                "kalan": 0.10000000000001, "sifirlama": None}]
        k = O.kota71(claude=(0.10, 0.31))
        v = O.veri71()
        r = secici.sec({"alan": "yazim", "alt_alan": "rapor", "sinif": "normal", "veri": "genel"}, v, k,
                       {"_kota_gecmis": gec}, S)
        self.assertIn(r["durum"], ("sor", "secildi", "bekle"))          # OverflowError atmaz


if __name__ == "__main__":
    unittest.main()
