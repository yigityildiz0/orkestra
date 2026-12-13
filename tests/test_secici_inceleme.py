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
        for k in ("ucuz_isci", "yukseltme_merdiveni", "kanitli_kaskad", "alan_sinyalleri", "zorluk_rubrigi"):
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
    """Klinik ve finans/hukuk ayrı sınıf değildir (kullanıcı kararı 2026-12-13): q_min varsayılan boş; alt alan genel sinyal
    taşır, sınıfı rubrik belirler, ucuz çit alan etiketine değil sinyale bakar."""

    def test_q_min_bos_alan_etiketi_taban_koymaz(self):
        v = _v()
        q = SINIF["q"]
        self.assertEqual(SINIF["ucuz_isci"]["q_min"], {})
        for alt in ("klinik", "finans_hukuk", "web"):
            i = secici.istek_hazirla({"sinif": "basit", "alan": "arastirma", "alt_alan": alt, "veri": "genel"}, v)
            self.assertEqual(i["Q"], q["basit"], alt)
            self.assertFalse(i["kritik"], alt)

    def test_kisisel_q_min_mekanizmasi_calisir(self):
        v = _v(q_min={"klinik": "kritik"})
        i = secici.istek_hazirla({"sinif": "basit", "alan": "arastirma", "alt_alan": "klinik", "veri": "genel"}, v)
        self.assertEqual(i["Q"], SINIF["q"]["kritik"])
        self.assertTrue(i["kritik"])

    def test_sinif_sinyalden_gelir_hata_maliyeti_x_dogrulanabilirlik(self):
        v = _v()
        q = SINIF["q"]
        ist = {"alan": "arastirma", "alt_alan": "klinik", "veri": "genel"}
        kanitli = secici.istek_hazirla(dict(ist, dis_kanit="kaynak_kapisi"), v)
        self.assertEqual(kanitli["sinif"], "arastirma")               # olgu_riski + alan_uzmanligi = 2 sinyal
        self.assertNotIn("test_yok", kanitli["sinyaller"])
        kanitsiz = secici.istek_hazirla(dict(ist), v)
        self.assertEqual(kanitsiz["sinif"], "zor")                    # + test_yok = 3 sinyal
        self.assertEqual(kanitsiz["Q"], q["zor"])
        kritik = secici.istek_hazirla(dict(ist, sinyaller=["geri_alinamaz"]), v)
        self.assertEqual((kritik["sinif"], kritik["Q"]), ("kritik", q["kritik"]))   # 4 sinyal: yalnız bindiğinde
        fin = secici.istek_hazirla({"alan": "arastirma", "alt_alan": "finans_hukuk", "veri": "genel"}, v)
        self.assertEqual(fin["sinif"], "zor")                         # finans da aynı genel yoldan
        web = secici.istek_hazirla({"alan": "arastirma", "alt_alan": "web", "veri": "genel"}, v)
        self.assertEqual(web["sinif"], "arastirma")                   # sinyalsiz alan değişmez
        self.assertNotIn("sinyaller", web)

    def test_ucuz_cit_alan_etiketine_degil_sinyale_bakar(self):
        v = _v()

        def yasak(**k):
            return secici.ucuz_yasak_nedeni(secici.istek_hazirla(dict({"alan": "arastirma", "veri": "genel"}, **k), v), v)
        self.assertIn("sinyal=olgu_riski", yasak(sinif="basit", alt_alan="klinik"))
        self.assertIn("sinyal=olgu_riski", yasak(sinif="basit", alt_alan="finans_hukuk"))
        self.assertIn("sinyal=olgu_riski", yasak(sinif="basit", alt_alan="web", sinyaller=["olgu_riski"]))
        self.assertIsNone(yasak(sinif="basit", alt_alan="klinik", dis_kanit="kaynak_kapisi"))     # dış kanıt var
        self.assertIsNone(yasak(sinif="basit", alt_alan="klinik", dogrulayici_var=True))
        self.assertIsNone(yasak(sinif="mekanik", alt_alan="klinik"))   # mekanik: çıktı betikle doğrulanır
        self.assertEqual(yasak(sinif="mekanik", alt_alan="web", sinyaller=["geri_alinamaz"]), "sinyal=geri_alinamaz")
        self.assertEqual(yasak(sinif="basit", alt_alan="klinik", dis_kanit="kaynak_kapisi", sinyaller=["geri_alinamaz"]),
                         "sinyal=geri_alinamaz")                       # geri alınamaz kanıtla da açılmaz
        self.assertIsNone(yasak(sinif="basit", alt_alan="web"))        # alan etiketi tek başına yasak değil
        self.assertIn("alt_alan=olgu_teyit", yasak(sinif="basit", alt_alan="olgu_teyit"))   # iş türü yasakları sürer

    def test_veri_tutarli_sinyaller_rubrikte_alt_alanlar_taksonomide(self):
        bilinen = set(SINIF["zorluk_rubrigi"]["sinyaller"])
        asn = SINIF["alan_sinyalleri"]
        self.assertIn(asn["kanitsiz_sinyal"], bilinen)
        alts = {a for x in SINIF["alanlar"].values() for a in x}
        for alt, sinyaller in asn["alt_alan"].items():
            self.assertIn(alt, alts, alt)
            self.assertTrue(set(sinyaller) <= bilinen, (alt, sinyaller))
        y = SINIF["ucuz_isci"]["yasak_alanlar"]
        self.assertTrue(set(y["sinyal"] + y["sinyal_kanitsiz"]) <= bilinen)
        self.assertFalse({"klinik", "finans_hukuk"} & set(y["alt_alan"]))   # alan etiketi çiti kalktı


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
