"""Brif gücü, ucuz işçi, yükseltme merdiveni ve E[C] (plan 2026-12-13 F5; §3, §7 test_brif_gucu, test_ucuz_isci,
test_merdiven, test_ec, test_subagent_force).

İlke: brif gücünün başlangıç değeri 0 (Δ = 0); ucuz model (Haiku/Luna/Terra) terfisi yalnız yerel ölçümle (Wilson alt
sınırı, n >= 20, örneklemde kaçak <= %5) ve mevcut geri bildirim mekanizmasıyla olur. Ucuz model işçidir, hakem değil;
yasak alanlarda ne seçilir ne doğrulayıcı olur. Ağ ve model yok."""
import copy
import json
import os
import unittest
from datetime import timedelta
from unittest import mock

import _ortak as O
from ork import araclar, secici

S = O.SIMDI
SINIF = json.loads((O.KOK / "data" / "siniflar.json").read_text(encoding="utf-8"))
ROLLER = json.loads((O.KOK / "data" / "modeller.json").read_text(encoding="utf-8"))["roller"]
UCUZ = {"haiku", "luna", "terra"}
HAIKU, SONNET = "claude-haiku-5-5", "claude-sonnet-5-5"


def _v(acik=None, **ucuz):
    """Örnek veri + gerçek siniflar F5 blokları (ucuz_isci, merdiven, kanıtlı kaskad) + Haiku rol tavanı."""
    def d(x):
        s = x["siniflar"]
        for k in ("ucuz_isci", "yukseltme_merdiveni", "kanitli_kaskad", "alan_sinyalleri", "zorluk_rubrigi"):
            s[k] = copy.deepcopy(SINIF[k])
        if acik is not None:
            s["ucuz_isci"]["acik"] = acik
        s["ucuz_isci"].update(ucuz)
        x["modeller"]["roller"]["haiku"] = dict(ROLLER["haiku"])
    return O.veri(d)


def _kayit(model, efor, kabul, sonuc=None, is_turu="arastirma_toplama", brif="B3", dakika=0):
    k = {"zaman": (S + timedelta(minutes=dakika)).isoformat(), "is_id": "t", "sinif": "arastirma",
         "alan": "arastirma", "model": model, "efor": efor, "havuz": "claude_max", "aile": "anthropic",
         "durum": "ok" if kabul else "hata", "is_turu": is_turu, "brif_duzeyi": brif, "deneme": 1,
         "ilk_deneme_kabul": kabul, "kapi": "gecti" if kabul else "kaldi"}
    if not kabul:
        k["yukseltme_nedeni"] = "alinti_yok"
    if sonuc:
        k["dogrulama"] = {"tur": "ornek", "sonuc": sonuc}
    return k


def _seri(model, efor, ok, n, brif="B3", orneklem=5, bas=0):
    """n kayıt: önce n - ok kalış, sonra ok kabul (sonda ardışık kalış yok); kabul edilenlerin ilk `orneklem` tanesi
    örneklemde doğrulanmış."""
    ilk = n - ok
    return [_kayit(model, efor, k >= ilk, "dogrulandi" if ilk <= k < ilk + orneklem else None, brif=brif,
                   dakika=bas + k) for k in range(n)]


def _hucre(kayitlar):
    return araclar.hucre_istatistik(kayitlar)


ADAY = f"{HAIKU}@high|arastirma_toplama|B3"
REF = f"{SONNET}@medium|arastirma_toplama|B2"
ISTEK = {"sinif": "arastirma", "alan": "arastirma", "veri": "genel"}


class BrifGucu(unittest.TestCase):
    def test_brif_gucu_a_delta_sifir_secim_eskisiyle_ayni(self):
        """Δ = 0 ve kalibrasyon boşken seçim bayt bayt aynı: blok açık ile kapalı arasında tüm sonuç (durum, seçim, E,
        elenen, gerekçe) aynı; blok hiç yokken (eski veri) seçilen aday aynı. E/elenen eskisinden yalnız ucuz işçi
        yasağı (acik'tan bağımsız güvenlik kuralı: ör. kod sınıfında Hydrogen) kadar ayrışabilir."""
        istekler = [dict(ISTEK), {"sinif": "basit", "alan": "arastirma", "alt_alan": "web", "veri": "genel"},
                    {"sinif": "normal", "alan": "yazim", "veri": "genel"}, {"sinif": "mekanik", "veri": "genel"},
                    {"sinif": "kod", "alan": "kod", "veri": "genel"},
                    dict(ISTEK, is_turu="arastirma_toplama", brif_duzeyi="B3")]
        eski = O.veri(lambda x: x["modeller"]["roller"].update(haiku=dict(ROLLER["haiku"])))
        kota = O.kota()
        def dok(r, alanlar):
            return json.dumps({k: r.get(k) for k in alanlar}, sort_keys=True, ensure_ascii=False, default=str)
        for ist in istekler:
            r_eski, r_kapali, r_acik = (secici.sec(dict(ist), v, kota, {}, S) for v in (eski, _v(acik=False),
                                                                                         _v(acik=True)))
            tum = ("durum", "secim", "E", "elenen", "gerekce", "dogrulayici", "kaskad")
            self.assertEqual(dok(r_kapali, tum), dok(r_acik, tum), ist)
            self.assertEqual(dok(r_eski, ("durum", "secim")), dok(r_kapali, ("durum", "secim")), ist)

    def test_brif_gucu_b_dar_b3_kapi_haiku_high_kaskad_ilk_deneme(self):
        ist = dict(ISTEK, dar=True, brif_duzeyi="B3", is_turu="arastirma_toplama", dis_kanit="kaynak_kapisi",
                   yalniz_havuz=["claude_max"])
        r = secici.sec(dict(ist), _v(acik=True), O.kota(), {}, S)
        self.assertEqual(r["durum"], "secildi", r.get("gerekce"))
        self.assertTrue(str(r["kaskad"]["basla"]).startswith("haiku@high"), r["kaskad"])
        self.assertIn("KANITLI KASKAD", r["gerekce"])
        self.assertNotEqual(r["secim"]["rol"], "haiku")                    # kabul yine Q'yu karşılayan modelde
        r2 = secici.sec(dict(ist), _v(acik=False), O.kota(), {}, S)          # kapalıyken ucuz başlangıç yok
        self.assertFalse(str((r2.get("kaskad") or {}).get("basla")).startswith("haiku"))
        r3 = secici.sec(dict(ist, dar=False), _v(acik=True), O.kota(), {}, S)   # dar değilse yok
        self.assertFalse(str((r3.get("kaskad") or {}).get("basla")).startswith("haiku"))

    def test_brif_gucu_c_terfi(self):
        """p1 %92 / %94 (n = 50): Wilson alt sınırı farkı 0,05 içinde, örneklemde kaçak yok -> terfi."""
        h = _hucre(_seri(HAIKU, "high", 46, 50) + _seri(SONNET, "medium", 47, 50, brif="B2", bas=100))
        r = secici.hucre_terfi(_v(acik=True), h, ADAY, REF)
        self.assertTrue(r["acik"], r)
        self.assertLess(r["p1_alt"], r["ref_alt"])

    def test_brif_gucu_c_terfi_secimde_z_yukseltir(self):
        """Terfi eden hücre geri bildirim mekanizmasıyla adayın Z'sini bir kademe içinde (tavan 8) yükseltir."""
        h = _hucre(_seri(HAIKU, "high", 46, 50) + _seri(SONNET, "high", 47, 50, brif="B2", bas=100))
        durum = {"hucre": h}
        ist = dict(ISTEK, is_turu="arastirma_toplama", brif_duzeyi="B3")
        for acik, beklenen in ((True, True), (False, False)):
            v = _v(acik=acik, referans={"claude": "sonnet@high"})
            A, el = secici.adaylari_uret(secici.istek_hazirla(dict(ist), v), v, durum, S)
            haiku = [a for a in A if a["kimlik"] == HAIKU and a["efor"] == "high"]
            self.assertEqual(bool(haiku), beklenen, el.get("haiku@high|claude"))
            if haiku:
                self.assertEqual(haiku[0]["z_etkin"], 38.0)                   # min(42 - 2, 30 + 8, K3 üstü)
                self.assertTrue(haiku[0].get("terfi"))

    def test_brif_gucu_d_p1_dusuk_terfi_yok(self):
        h = _hucre(_seri(HAIKU, "high", 35, 50) + _seri(SONNET, "medium", 47, 50, brif="B2", bas=100))
        self.assertFalse(secici.hucre_terfi(_v(acik=True), h, ADAY, REF)["acik"])

    def test_brif_gucu_e_n_19_terfi_yok(self):
        h = _hucre(_seri(HAIKU, "high", 19, 19) + _seri(SONNET, "medium", 47, 50, brif="B2", bas=100))
        r = secici.hucre_terfi(_v(acik=True), h, ADAY, REF)
        self.assertFalse(r["acik"])
        self.assertIn("n 19 < 20", r["neden"])

    def test_brif_gucu_f_b2_brif_terfi_yok(self):
        h = _hucre(_seri(HAIKU, "high", 50, 50, brif="B2") + _seri(SONNET, "medium", 47, 50, brif="B2", bas=100))
        r = secici.hucre_terfi(_v(acik=True), h, f"{HAIKU}@high|arastirma_toplama|B2", REF)
        self.assertFalse(r["acik"])
        self.assertIn("B3", r["neden"])

    def test_brif_gucu_g_kanitsiz_olgu_kritik_kod_asla(self):
        h = _hucre(_seri(HAIKU, "high", 50, 50) + _seri(SONNET, "medium", 47, 50, brif="B2", bas=100))
        v = _v(acik=True)
        for ist in ({"sinif": "normal", "alan": "arastirma", "alt_alan": "klinik", "veri": "genel"},
                    {"sinif": "kritik", "veri": "genel"}, {"sinif": "kod", "alan": "kod", "veri": "genel"},
                    {"sinif": "normal", "alan": "arastirma", "alt_alan": "finans_hukuk", "veri": "genel"}):
            r = secici.hucre_terfi(v, h, ADAY, REF, i=secici.istek_hazirla(ist, v))
            self.assertFalse(r["acik"], ist)
            self.assertIn("asla", r["neden"])

    def test_brif_gucu_h_ardisik_hatada_indirme(self):
        kay = _seri(HAIKU, "high", 46, 50) + _seri(SONNET, "medium", 47, 50, brif="B2", bas=100)
        v = _v(acik=True)
        self.assertTrue(secici.hucre_terfi(v, _hucre(kay), ADAY, REF)["acik"])
        kay += [_kayit(HAIKU, "high", False, dakika=200 + k) for k in range(3)]
        r = secici.hucre_terfi(v, _hucre(kay), ADAY, REF)
        self.assertFalse(r["acik"])
        self.assertIn("ardışık", r["neden"])

    def test_brif_gucu_kacak_ve_bozuk_kalibrasyon(self):
        kay = _seri(HAIKU, "high", 46, 50, orneklem=0) + _seri(SONNET, "medium", 47, 50, brif="B2", bas=100)
        kay[0]["dogrulama"] = {"tur": "ornek", "sonuc": "curutuldu"}       # örneklemde 1/1 kaçak
        kay[0]["kapi"] = "gecti"
        self.assertFalse(secici.hucre_terfi(_v(acik=True), _hucre(kay), ADAY, REF)["acik"])
        self.assertEqual(araclar.hucre_istatistik([{"bozuk": 1}]), {})          # fail-closed


class UcuzIsci(unittest.TestCase):
    def test_ucuz_isci_blogu(self):
        u = SINIF["ucuz_isci"]
        self.assertEqual((u["acik"], u["brif_delta"], u["en_az_ornek"], u["wilson_z"], u["fark_esigi"],
                          u["kesif_orani"]), (False, 0, 20, 1.64, 0.05, 0))
        self.assertIn("basit", SINIF["kanitli_kaskad"]["siniflar"])
        self.assertEqual(u["q_min"], {})                  # klinik/finans ayrı sınıf değil (alan_sinyalleri)

    def test_ucuz_isci_yasak_alanlarda_secilmez_dogrulamaz(self):
        v = _v()
        kota = O.kota()
        istekler = [{"sinif": "basit", "alan": "arastirma", "alt_alan": a, "veri": "genel"}
                    for a in ("klinik", "olgu_teyit", "finans_hukuk")]
        istekler += [{"sinif": s, "veri": "genel"} for s in ("kod", "zor", "kritik")]
        istekler += [{"sinif": "basit", "veri": vr} for vr in ("saglik", "gizli")]
        for ist in istekler:
            i = secici.istek_hazirla(dict(ist), v)
            A, el = secici.adaylari_uret(i, v, {}, S)
            self.assertFalse({a["hat"] for a in A} & UCUZ, ist)
            r = secici.sec(dict(ist), v, kota, {}, S)
            dm = ((r.get("dogrulayici") or {}).get("model") or {})
            self.assertNotIn(dm.get("hat"), UCUZ, ist)
        i = secici.istek_hazirla({"sinif": "basit", "veri": "saglik"}, v)
        self.assertIn("ucuz işçi yasak", secici.adaylari_uret(i, v, {}, S)[1].get("haiku|claude", ""))

    def test_ucuz_isci_hakem_olmaz(self):
        v = _v()
        i = secici.istek_hazirla({"sinif": "mekanik", "veri": "genel", "tur": "dogrulama"}, v)
        A, _ = secici.adaylari_uret(i, v, {}, S)
        self.assertFalse({a["hat"] for a in A} & UCUZ)
        i2 = secici.istek_hazirla({"sinif": "mekanik", "veri": "genel"}, v)
        self.assertTrue({a["hat"] for a in secici.adaylari_uret(i2, v, {}, S)[0]} & UCUZ)   # işçi olarak açık


class Merdiven(unittest.TestCase):
    def test_merdiven_haiku_basamaklari(self):
        v = _v()
        self.assertEqual(secici.merdiven(v, "claude")[:3], ["haiku@medium", "haiku@high", "sonnet@medium"])
        k1 = secici.merdiven_karari(v, "claude", "haiku@medium", model_kalis=1, cikilan=0, neden="alinti_yok")
        self.assertEqual((k1["eylem"], k1["hedef"]), ("tekrar", "haiku@medium"))
        self.assertIn("denendi", k1["not"])
        k2 = secici.merdiven_karari(v, "claude", "haiku@medium", model_kalis=2, cikilan=0, neden="alinti_yok")
        self.assertEqual((k2["eylem"], k2["hedef"]), ("yukselt", "haiku@high"))
        k3 = secici.merdiven_karari(v, "claude", "haiku@high", model_kalis=2, cikilan=1, neden="sema")
        self.assertEqual((k3["eylem"], k3["hedef"]), ("yukselt", "sonnet@medium"))
        k4 = secici.merdiven_karari(v, "claude", "sonnet@medium", model_kalis=2, cikilan=2, neden="sema")
        self.assertEqual(k4["eylem"], "lider")                                   # en çok 2 basamak

    def test_merdiven_neden_olcye_yazilir(self):
        v = _v()
        k = secici.merdiven_karari(v, "claude", "haiku@medium", model_kalis=2, cikilan=0, neden="url_dogrulanamadi")
        self.assertEqual(k["olc"], {"deneme": 2, "kapi": "kaldi", "yukseltme_nedeni": "url_dogrulanamadi"})
        kay = dict(_kayit(HAIKU, "medium", False), **k["olc"])
        _, hatalar = araclar.olc_kaydet(kay, v)
        self.assertEqual(hatalar, [])
        k5 = secici.merdiven_karari(v, "claude", "haiku@medium", model_kalis=1, cikilan=0, neden="bos",
                                    deterministik=False)
        self.assertEqual(k5["eylem"], "yukselt")                                 # deterministik değilse tekrar yok

    def test_merdiven_s_p_ile_sira(self):
        v = _v()
        v.siniflar["yukseltme_merdiveni"] = dict(v.siniflar["yukseltme_merdiveni"], claude=[["sonnet@high", "opus@medium"]])
        self.assertEqual(secici.merdiven(v, "claude", s_p={"sonnet@high": 9, "opus@medium": 9}), ["sonnet@high"])
        self.assertEqual(secici.merdiven(v, "claude", s_p={"sonnet@high": 10, "opus@medium": 8}), ["opus@medium"])
        self.assertEqual(secici.merdiven(v, "codex"),
                         ["luna@medium", "terra@medium", "sol@medium", "sol@high", "astra@high"])


class EC(unittest.TestCase):
    def test_ec_ucuz_baslangic(self):
        v = _v()
        self.assertAlmostEqual(secici.ec_hesapla(1, 0.3, 5), 4.5)
        self.assertTrue(secici.ucuz_baslangic_mi(v, 1, 5, 0.3))              # 4,5 <= (1 - 0,1) x 5
        self.assertFalse(secici.ucuz_baslangic_mi(v, 1, 5, 0.1))             # 5,5 > 4,5: doğrudan üst model
        self.assertGreater(secici.ec_hesapla(1, 0.3, 5, c_orneklem=5, oran=0.2), 4.5)   # örneklem maliyeti girer


class SubagentForce(unittest.TestCase):
    def test_subagent_force_uyari(self):
        v = _v()
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SUBAGENT_MODEL_FORCE": "1"}):
            r = secici.sec(dict(ISTEK), v, O.kota(), {}, S)
        self.assertTrue(any("CLAUDE_CODE_SUBAGENT_MODEL_FORCE" in u for u in r["uyarilar"]), r["uyarilar"])
        r2 = secici.sec(dict(ISTEK), v, O.kota(), {}, S)
        self.assertFalse(any("SUBAGENT_MODEL_FORCE" in u for u in r2["uyarilar"]))


if __name__ == "__main__":
    unittest.main()
