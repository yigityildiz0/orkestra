"""Codex incelemesi (2026-12-13) seçici bulguları: S1 ucuz işçi çiti zorlamada da, S3 alt alan q_min gerçek Q
tabanı, S7 sürü planına is_turu/brif_duzeyi/deneme/gecerli, S9 bozuk durum.hucre sayacında terfi yok; ek (a) ucuz
üretici NOT'u, (b) kaskad.merdiven başlangıcın altını listelemez. Sentetik veri; ağ ve model yok."""
import copy
import json
import unittest

import _ortak as O
from ork import secici

S = O.SIMDI
SINIF = json.loads((O.KOK / "data" / "siniflar.json").read_text(encoding="utf-8"))
ROLLER = json.loads((O.KOK / "data" / "modeller.json").read_text(encoding="utf-8"))["roller"]
UCUZ = {"haiku", "luna", "terra"}
HAIKU, SONNET = "claude-haiku-5-5", "claude-sonnet-5-5"
ADAY = f"{HAIKU}@high|arastirma_toplama|B3"
REF = f"{SONNET}@medium|arastirma_toplama|B2"


def _v(acik=None, **ucuz):
    def d(x):
        s = x["siniflar"]
        for k in ("ucuz_isci", "yukseltme_merdiveni", "kanitli_kaskad"):
            s[k] = copy.deepcopy(SINIF[k])
        if acik is not None:
            s["ucuz_isci"]["acik"] = acik
        s["ucuz_isci"].update(ucuz)
        x["modeller"]["roller"]["haiku"] = dict(ROLLER["haiku"])
    return O.veri(d)


def _iyi(n=50, ok=46, orneklem=5, kacak=0, son_hata=0):
    return {"n": n, "ok": ok, "orneklem": orneklem, "kacak": kacak, "son_hata": son_hata}


class S1UcuzCitiZorlamada(unittest.TestCase):
    """--zorla ve proje zorunluluğu (gevsek) ucuz işçi çitini aşamaz; Fable/Carbon/Argon yasağı ayrı kalır."""

    def test_zorla_haiku_klinikte_secilmez(self):
        v = _v()
        for ist in ({"sinif": "basit", "alan": "arastirma", "alt_alan": "klinik", "veri": "genel"},
                    {"sinif": "kod", "alan": "kod", "veri": "genel"},
                    {"sinif": "basit", "veri": "saglik"},
                    {"sinif": "mekanik", "veri": "genel", "is_turu": "sentez"},
                    {"sinif": "mekanik", "veri": "genel", "tur": "dogrulama"}):
            r = secici.sec(dict(ist, zorla="haiku:high"), v, O.kota(), {}, S)
            self.assertNotEqual((r.get("secim") or {}).get("hat"), "haiku", (ist, r.get("gerekce")))
            self.assertEqual(r["durum"], "hata", (ist, r.get("gerekce")))
            self.assertIn("ucuz işçi çiti", r["gerekce"], ist)
            self.assertIn("ucuz_isci.yasak_alanlar", r["gerekce"], ist)

    def test_gevsek_aday_uretimi_de_citi_uygular(self):
        v = _v()
        i = secici.istek_hazirla({"sinif": "basit", "alan": "arastirma", "alt_alan": "klinik", "veri": "genel"}, v)
        A, el = secici.adaylari_uret(i, v, {}, S, gevsek=True)
        self.assertFalse({a["hat"] for a in A} & UCUZ)
        self.assertIn("ucuz işçi çiti", el.get("haiku|claude", ""))

    def test_yasaksiz_iste_zorla_haiku_calisir(self):
        r = secici.sec({"sinif": "mekanik", "veri": "genel", "zorla": "haiku:high"}, _v(), O.kota(), {}, S)
        self.assertEqual(r["secim"]["rol"], "haiku", r.get("gerekce"))
        self.assertIn("ork kapi zorunlu", r.get("ucuz_uretici_not") or "")     # zorlamada da NOT düşer


class S3AltAlanQMin(unittest.TestCase):
    def test_basit_klinik_kritik_q_ile(self):
        v = _v()
        q = SINIF["q"]
        i = secici.istek_hazirla({"sinif": "basit", "alan": "arastirma", "alt_alan": "klinik", "veri": "genel"}, v)
        self.assertEqual(i["Q"], q["kritik"])
        self.assertTrue(i["kritik"])
        i2 = secici.istek_hazirla({"sinif": "basit", "alan": "arastirma", "alt_alan": "finans_hukuk",
                                   "veri": "genel"}, v)
        self.assertEqual(i2["Q"], q["kritik"])
        i3 = secici.istek_hazirla({"sinif": "basit", "alan": "arastirma", "alt_alan": "web", "veri": "genel"}, v)
        self.assertEqual(i3["Q"], q["basit"])                         # q_min olmayan alt alan değişmez
        r = secici.sec({"sinif": "basit", "alan": "arastirma", "alt_alan": "klinik", "veri": "genel"}, v,
                       O.kota(), {}, S)
        self.assertEqual(r["istek"]["Q"], q["kritik"])
        if r.get("secim"):
            self.assertGreaterEqual(r["secim"]["z_etkin"], q["kritik"], r.get("gerekce"))


class S7SuruPlaniAlanlari(unittest.TestCase):
    def test_parca_alanlari_plana_tasinir(self):
        ek = {"is_turu": "arastirma_toplama", "brif_duzeyi": "B3", "deneme": 2,
              "gecerli": {"tur": "json", "anahtarlar": ["a"]}}
        p = secici.plan_sec({"is_id": "t", "parcalar": [dict(id="a", alan="kod", alt_alan="gunluk", sinif="kod",
                                                             veri="genel", brief="x", cikti="o.md", **ek)]},
                            O.veri71(), O.kota71(), {}, S)
        isler = p["suru_plani"]["isler"]
        self.assertEqual(len(isler), 1, p["parcalar"])
        for k, deger in ek.items():
            self.assertEqual(isler[0].get(k), deger, k)


class S7SuruYenidenSecim(unittest.TestCase):
    """Dalga arası yeniden seçim isteği (suru.Kosucu._istek_oge_icin) is_turu ve brif_duzeyi taşır; tireli ad normalleşir."""

    def test_is_turu_ve_brif_duzeyi_yeniden_secime_tasinir(self):
        from ork import suru
        ks = suru.Kosucu({"is_id": "t", "isler": []}, O.veri71(), durum_yaz=False, olc_yaz=False)
        i, _, _ = ks._istek_oge_icin({"alan": "kod", "alt_alan": "gunluk", "sinif": "kod", "veri": "genel",
                                      "is_turu": "arastirma-toplama", "brif_duzeyi": "B3"})
        self.assertEqual(i.get("is_turu"), "arastirma_toplama")
        self.assertEqual(i.get("brif_duzeyi"), "B3")


class S9BozukHucre(unittest.TestCase):
    def test_bozuk_sayac_terfi_yok_istisna_yok(self):
        v = _v(acik=True)
        bozuklar = [dict(_iyi(), kacak=-1), {"n": 50, "orneklem": 5, "kacak": 0, "son_hata": 0},
                    dict(_iyi(), ok=60), dict(_iyi(), kacak=6), dict(_iyi(), n="50"), dict(_iyi(), ok=True),
                    dict(_iyi(), orneklem=-5, kacak=0), "bozuk", None]
        for b in bozuklar:
            h = {ADAY: b, REF: _iyi(ok=47)}
            r = secici.hucre_terfi(v, h, ADAY, REF)
            self.assertFalse(r["acik"], b)
            h2 = {ADAY: _iyi(), REF: b}
            self.assertFalse(secici.hucre_terfi(v, h2, ADAY, REF)["acik"], b)
            i = secici.istek_hazirla({"sinif": "arastirma", "alan": "arastirma", "veri": "genel",
                                      "is_turu": "arastirma_toplama", "brif_duzeyi": "B3"}, v)
            self.assertEqual(secici.hucre_terfileri(v, {"hucre": h}, i), {}, b)
        self.assertTrue(secici.hucre_terfi(v, {ADAY: _iyi(), REF: _iyi(ok=47)}, ADAY, REF)["acik"])

    def test_bozuk_hucre_kaskadda_istisna_atmaz(self):
        ist = {"sinif": "arastirma", "alan": "arastirma", "veri": "genel", "dar": True, "brif_duzeyi": "B3",
               "is_turu": "arastirma_toplama", "dis_kanit": "kaynak_kapisi", "yalniz_havuz": ["claude_max"]}
        for b in ({"n": 50}, {"n": 50, "ok": 70}, "x"):
            r = secici.sec(dict(ist), _v(acik=True), O.kota(), {"hucre": {f"{HAIKU}@high|arastirma_toplama|B3": b}}, S)
            self.assertEqual(r["durum"], "secildi", r.get("gerekce"))
        r = secici.sec(dict(ist), _v(acik=True), O.kota(), {"hucre": ["liste"]}, S)
        self.assertEqual(r["durum"], "secildi")


class EkNotVeMerdiven(unittest.TestCase):
    def test_ucuz_uretici_notu(self):
        r = secici.sec({"sinif": "mekanik", "veri": "genel", "yalniz_havuz": ["claude_max"]}, _v(), O.kota(), {}, S)
        self.assertEqual(r["secim"]["rol"], "haiku")
        notu = "ucuz üretici: B3 brif + ork kapi zorunlu, doğrulayıcı en az bir kademe üst"
        self.assertIn(notu, r.get("ucuz_uretici_not") or "")
        self.assertTrue(any(notu in u for u in r["uyarilar"]), r["uyarilar"])
        r2 = secici.sec({"sinif": "normal", "alan": "yazim", "veri": "genel", "zorla": "sonnet:high"}, _v(),
                        O.kota(), {}, S)
        self.assertNotIn("ucuz_uretici_not", r2)
        self.assertFalse(any("ucuz üretici:" in u for u in r2["uyarilar"]))

    def test_kaskad_merdiven_baslangicin_altini_listelemez(self):
        v = _v()
        claude = ["claude_max"]
        r = secici.sec({"sinif": "normal", "alan": "yazim", "veri": "genel", "yalniz_havuz": claude}, v,
                       O.kota(), {}, S)
        k = r["kaskad"]
        self.assertEqual(k["basla"], "sonnet@high", k)
        self.assertEqual(k["merdiven"], ["sonnet@high", "opus@high"], k)     # haiku ve sonnet@medium listelenmez
        r2 = secici.sec({"sinif": "mekanik", "veri": "genel", "yalniz_havuz": claude}, v, O.kota(), {}, S)
        self.assertEqual(r2["kaskad"]["merdiven"][:3], ["haiku@medium", "haiku@high", "sonnet@medium"])
        sec_a = dict(r["secim"], rol="opus", efor="medium")                   # iç liste seçeneği başlangıçsa o kalır
        self.assertEqual(secici.kaskad_merdiveni(v, "claude", sec_a), ["opus@medium", "opus@high"])
        sec_b = dict(r["secim"], rol="sonnet", efor="low")                    # merdivende yok: Z altı listelenmez
        self.assertNotIn("haiku@medium", secici.kaskad_merdiveni(v, "claude", sec_b))


if __name__ == "__main__":
    unittest.main()
