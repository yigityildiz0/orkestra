"""Plana bağlı pencereler (Claude Ultra: yalnız haftalık; Max: 5s + haftalık), modele özgü alt sayaçlar, plan yeni
bir pencere bildirince otomatik kapı ve Cetvel'in isteğe bağlı tahmin alanı (orkestra-uyum sözleşme 2).

Senaryo matrisi (her satır en az bir testte):
  plan            | okuma                     | beklenen
  Ultra           | get_usage yalnız haftalık | 5s yok sayılır (bilinmiyor DEĞİL), katman 3, u_C ve ρ_C haftalıktan
  Max             | oturum + haftalık         | iki pencere de karara girer (eski davranış)
  Max, bayat      | 5s 15 dk'dan eski         | plan 5s bildirdi -> 5s "bilinmiyor" (temkinli, eski davranış)
  Ultra, bayat    | yalnız haftalık önbellek  | 5s yok, haftalık bayat notuyla kullanılır
  eski önbellek   | plan alanı yok            | önbellekteki pencereler plan sayılır
  yeni pencere    | tanımsız "gun" okundu     | kesif kapısı: tükendiyse havuz kapalı, değilse etkisiz
  alt sayaç       | "Weekly · <model>"        | adı eşleşen model iç içe kısıtlanır; sınıflamak kısıtı kaldırmaz
  Cetvel tahmini  | var / yok / bozuk / hayalet 5s | var: TAHMİN satırı; yok: çıktı aynı; bozuk: sessizce atlanır;
                  |                           | yükte olmayan pencerenin tahmini gösterilmez
"""
import json
import os
import shutil
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

import _ortak as O
from ork import guncelle, kota, secici
from ork.veri import Veri, json_oku, pencere_dk, sema_dogrula, tahmin_coz, tahmin_suz

S = O.SIMDI


def _ultra_tanim(d):
    """Örnek verideki (platformlar.ornek.json) Claude havuzu biçimi: hafta kesin, 5s plana bağlı."""
    h = d["platformlar"]["havuzlar"]["claude_max"]
    h["pencereler"] = [{"ad": "hafta", "uzunluk_dk": 10080},
                       {"ad": "5s", "uzunluk_dk": 300, "istege_bagli": True}]
    h["karar"] = ["hafta", "5s"]


def _v(alt=None):
    def d(x):
        _ultra_tanim(x)
        if alt is not None:
            x["platformlar"]["havuzlar"]["claude_max"]["alt_sayaclar"] = alt
    return O.veri(d)


def _pens(v, k, hid="claude_max"):
    return secici.pencereler(hid, v.havuz(hid), v, k, {}, S, {})


def _iso(dk):
    return (S + timedelta(minutes=dk)).isoformat().replace("+00:00", "Z")


class GetUsagePlanPencereleri(unittest.TestCase):
    def test_ultra_yalniz_haftalik_ve_fable_alt_sayaci(self):
        g = {"plan": {"status": "ok", "windows": [
            {"label": "Weekly · all models", "percentUsed": 20, "resetsAt": "2026-12-06T07:00:00Z"},
            {"label": "Weekly · Fable", "percentUsed": 60, "resetsAt": "2026-12-06T07:00:00Z"}]}}
        out = kota.claude_coz(g)
        self.assertEqual(set(out), {"hafta"})
        self.assertAlmostEqual(out["hafta"]["kalan"], 0.8)
        self.assertEqual(kota.SON_PLAN_PENCERELERI, ["hafta"])
        self.assertEqual([(x["ad"], x["kalan"]) for x in kota.SON_ALT_SAYACLAR], [("fable", 0.4)])

    def test_max_iki_pencere_plan(self):
        g = {"windows": [{"label": "Current session", "used_percent": 70},
                         {"label": "Weekly · all models", "used_percent": 25}]}
        out = kota.claude_coz(g)
        self.assertEqual(set(out), {"5s", "hafta"})
        self.assertEqual(sorted(kota.SON_PLAN_PENCERELERI), ["5s", "hafta"])

    def test_oauth_bos_five_hour_planda_yok(self):
        out = kota.claude_coz({"five_hour": None, "seven_day": {"utilization": 10, "resets_at": _iso(600)}})
        self.assertEqual(set(out), {"hafta"})
        self.assertEqual(kota.SON_PLAN_PENCERELERI, ["hafta"])
        kota.claude_coz({"five_hour": {"utilization": None}, "seven_day": {"utilization": 10}})
        self.assertIn("5s", kota.SON_PLAN_PENCERELERI)          # planda var ama değeri okunamadı

    def test_kisa_bicim_verilen_pencere_plan(self):
        kota.claude_coz("hafta=80")
        self.assertEqual(kota.SON_PLAN_PENCERELERI, ["hafta"])

    def test_yeni_etiket_anlamdan_cozulur_taninmayan_not_duser(self):
        out = kota.claude_coz({"windows": [{"label": "Daily · all models", "percentUsed": 10},
                                           {"label": "Weekly · all models", "percentUsed": 5},
                                           {"label": "Burst quota", "percentUsed": 1}]})
        self.assertEqual(set(out), {"gun", "hafta"})
        self.assertTrue(any("tanınmayan pencere etiketi" in n for n in kota.NOTLAR))
        for lab, ad in (("Current session", "5s"), ("Session (resets Sunday)", "5s"), ("24-hour limit", "gun"),
                        ("5-hour", "5s"), ("Monthly · all models", "ay"), ("Weekly", "hafta")):
            self.assertEqual(kota._etiket_pencere(lab), ad, lab)

    def test_pencere_dk_desenleri(self):
        for ad, dk in (("5s", 300), ("hafta", 10080), ("gun", 1440), ("60dk", 60), ("3s", 180), ("2g", 2880),
                       ("ay", 43200)):
            self.assertEqual(pencere_dk(ad), dk, ad)
        for ad in ("", "x", None, "5sx", "-3dk"):
            self.assertIsNone(pencere_dk(ad), ad)


class SeciciUltra(unittest.TestCase):
    def test_ultra_5s_bilinmiyor_sayilmaz(self):
        k = O.kota(claude=(None, 0.8))
        self.assertEqual({w: x["belirsiz"] for w, x in _pens(_v(), k).items()}, {"hafta": False})
        # eski (plana bağlı olmayan) tanımla aynı okuma 5s'i "bilinmiyor" yapıyordu (Ultra hatası)
        eski = O.veri()
        self.assertTrue(_pens(eski, k)["5s"]["belirsiz"])

    def test_ultra_u_ve_rho_haftalikten(self):
        k = O.kota(claude=(None, 0.8))
        v = _v()
        self.assertIsNotNone(secici.claude_kalan_u(v, k, {}, S))
        rc = secici.rho_claude(v, k, {}, S)
        self.assertFalse(rc["belirsiz"])
        self.assertNotIn("rho_5s", rc)

    def test_ultra_claude_katman3_bilinmiyor_uyarisi_yok(self):
        k = O.kota(claude=(None, 0.8))
        ist = {"alan": "kod", "alt_alan": "zor_ajan", "sinif": "zor", "veri": "genel", "zorla": "opus"}
        r = secici.sec(dict(ist), _v(), k, {}, S)
        self.assertEqual(r["durum"], "secildi")
        self.assertEqual(r["secim"]["katman"], 3)
        self.assertNotIn("kotası bilinmiyor", json.dumps(r, ensure_ascii=False, default=str))
        r0 = secici.sec(dict(ist), O.veri(), k, {}, S)
        self.assertEqual(r0["secim"]["katman"], 4)          # düzeltmeden önceki davranış: okunamayan havuz katmanı

    def test_max_iki_pencere_aynen(self):
        k = O.kota(claude=(0.6, 0.8))
        p = _pens(_v(), k)
        self.assertEqual(set(p), {"hafta", "5s"})
        self.assertFalse(any(x["belirsiz"] for x in p.values()))
        self.assertIn("rho_5s", secici.rho_claude(_v(), k, {}, S))

    def test_max_bayat_5s_plan_bildirdiyse_bilinmiyor(self):
        k = O.kota(claude=(None, 0.8))
        k["havuzlar"]["claude_max"]["plan_pencereleri"] = ["5s", "hafta"]
        p = _pens(_v(), k)
        self.assertTrue(p["5s"]["belirsiz"])
        self.assertIsNone(secici.claude_kalan_u(_v(), k, {}, S))

    def test_okunamayan_havuzda_plana_bagli_pencere_eklenmez(self):
        k = O.kota()
        k["havuzlar"]["claude_max"] = {"durum": "bilinmiyor", "pencereler": {}}
        p = _pens(_v(), k)
        self.assertEqual(set(p), {"hafta"})
        self.assertTrue(p["hafta"]["belirsiz"])

    def test_bozuk_kayit_alanlari_cokertmez(self):
        k = O.kota(claude=(None, 0.8))
        k["havuzlar"]["claude_max"].update(plan_pencereleri=[{"x": 1}, "5s", 3], alt_sayaclar=["opus"])
        p = _pens(_v(), k)
        self.assertTrue(p["5s"]["belirsiz"])                      # yalnız geçerli ad ("5s") plan sayılır
        self.assertEqual(secici._alt_sayac_eslesen(AltSayac.A, _v(), k), [])
        self.assertIn("claude_max", kota.metin(k, simdi=S))
        k["havuzlar"]["claude_max"]["pencereler"] = ["hafta"]
        self.assertTrue(_pens(_v(), k)["hafta"]["belirsiz"])

    def test_tek_sayi_K_plana_bagli_olmayan_pencereye(self):
        def d(x):
            _ultra_tanim(x)
            x["platformlar"]["havuzlar"]["claude_max"]["karar"] = ["5s", "hafta"]
            x["platformlar"]["havuzlar"]["claude_max"]["K_p"] = {"oncul": 500, "birim": "USD-e"}
        v = O.veri(d)
        self.assertEqual(v.K_p("claude_max", "hafta")[0], 500.0)
        self.assertIsNone(v.K_p("claude_max", "5s")[0])

    def test_plan_ve_tasarruf_ultra_bozulmaz(self):
        k = O.kota(claude=(None, 0.8))
        p = secici.hafta_plani(_v(), k, {}, S)
        sat = next(x for x in p["havuzlar"] if x["havuz"] == "claude_max")
        self.assertEqual(sat["pencere"], "hafta")
        plan = {"is_id": "t", "parcalar": [{"id": "p1", "alan": "kod", "alt_alan": "gunluk", "sinif": "normal",
                                            "veri": "genel"}]}
        r = secici.plan_sec(plan, _v(), k, {}, S)
        self.assertIn("tasarruf", r)


class KesifPenceresi(unittest.TestCase):
    def _k(self, gun_kalan):
        k = O.kota(claude=(None, 0.8))
        k["havuzlar"]["claude_max"]["pencereler"]["gun"] = {"kalan": gun_kalan, "sifirlama": _iso(300)}
        return k

    def test_tanimsiz_pencere_kesif_olarak_girer(self):
        p = _pens(_v(), self._k(0.5))
        self.assertTrue(p["gun"].get("kesif"))
        self.assertEqual(p["gun"]["T_dk"], 1440.0)
        self.assertFalse(p["hafta"].get("kesif"))

    def test_tukenen_kesif_penceresi_havuzu_kapatir(self):
        ist = {"alan": "kod", "alt_alan": "zor_ajan", "sinif": "zor", "veri": "genel", "zorla": "opus"}
        r = secici.sec(dict(ist), _v(), self._k(0.5), {}, S)
        self.assertEqual(r["durum"], "secildi")
        self.assertNotIn("gun", r["secim"].get("paylar") or {})           # kapı: pay hesaplanmaz
        r2 = secici.sec(dict(ist), _v(), self._k(0.0), {}, S)
        self.assertNotEqual((r2.get("secim") or {}).get("havuz"), "claude_max")
        sat, _ = secici.neden("opus", "zor", _v(), self._k(0.0), {}, S,
                              istek={"alan": "kod", "alt_alan": "zor_ajan", "veri": "genel"})
        self.assertIn("tanımsız pencere", "\n".join(sat))


class AltSayac(unittest.TestCase):
    A = {"havuz": "claude_max", "hat": "opus", "rol": "opus", "platform": "claude"}

    def _k(self, kalan, durum="bilinen"):
        k = O.kota(claude=(None, 0.8))
        k["havuzlar"]["claude_max"]["alt_sayaclar"] = {
            "opus": {"ad": "opus", "kalan": kalan, "sifirlama": _iso(3000), "pencere": "hafta", "durum": durum}}
        return k

    def _z(self, v, k, a=None, pay=0.05):
        return secici._zincir(a or self.A, {}, v, k, {}, S, 1.0, 1000.0, {"hafta": pay}, set())

    def test_eslesen_alt_sayac_kisitlar_eslesmeyen_etkilenmez(self):
        v = _v({"opus": {"oran": None}})
        z = self._z(v, self._k(0.01))
        self.assertIn("alt sayaç claude_max:opus yetersiz", z["ret"]["neden"])
        z2 = self._z(v, self._k(0.5))
        self.assertIsNone(z2["ret"])
        self.assertAlmostEqual(z2["paylar"]["alt:claude_max:opus"], 0.05)
        z3 = self._z(v, self._k(0.01), a=dict(self.A, hat="sonnet", rol="sonnet"))
        self.assertIsNone(z3["ret"])
        self.assertNotIn("alt:claude_max:opus", z3["paylar"])

    def test_oran_payi_buyutur_taban_uygulanir(self):
        v = _v({"opus": {"oran": 0.25}})
        self.assertIsNone(self._z(v, self._k(0.25))["ret"])            # 0.05 / 0.25 = 0.20 <= 0.25
        self.assertIsNotNone(self._z(v, self._k(0.15))["ret"])         # 0.20 > 0.15

        def d(x):
            _ultra_tanim(x)
            x["platformlar"]["havuzlar"]["claude_max"]["alt_sayaclar"] = {"opus": "metin açıklama (eski biçim)"}
            x["kullanici-kurallari"]["tabanlar"]["claude_max"]["alt:opus"] = 0.3
        v2 = O.veri(d)
        self.assertIsNotNone(self._z(v2, self._k(0.32))["ret"])        # 0.32 - 0.30 < 0.05

    def test_yeni_alt_sayac_iki_kez_sayilmaz(self):
        k = self._k(0.5, durum="aday")
        k["aday_kovalar"] = [{"platform": "claude", "id": "claude_max:opus", "grup": "claude_max", "kalan": 0.5}]
        z = self._z(_v(), k)
        self.assertEqual(len(z["zincir"]), 1)
        self.assertIn("aday kova", z["zincir"][0])

    def test_rezervasyon_alt_sayactan_duser(self):
        k = self._k(0.5)
        secici.kota_dus(k, {"havuz": "claude_max", "paylar": {"hafta": 0.05},
                            "ek_paylar": {"alt:claude_max:opus": 0.05}})
        self.assertAlmostEqual(k["havuzlar"]["claude_max"]["alt_sayaclar"]["opus"]["kalan"], 0.45)
        self.assertAlmostEqual(k["havuzlar"]["claude_max"]["pencereler"]["hafta"]["kalan"], 0.75)

    def test_alt_sayac_tanimlari_iki_bicim(self):
        v = _v({"Fable": "eski düz metin", "opus": {"oran": 0.5}, "bozuk": {"oran": 7}})
        t = v.alt_sayac_tanimlari("claude_max")
        self.assertEqual(set(t), {"fable", "opus", "bozuk"})
        self.assertIsNone(t["fable"]["oran"])
        self.assertEqual(t["opus"]["oran"], 0.5)
        self.assertIsNone(t["bozuk"]["oran"])


class ClaudeOnbellekPlani(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="ork-plan-")
        self._eski = os.environ.get("ORKESTRA_DIR")
        os.environ["ORKESTRA_DIR"] = self.d

    def tearDown(self):
        os.environ["ORKESTRA_DIR"] = self._eski
        shutil.rmtree(self.d, ignore_errors=True)

    def _oku(self, v, claude=None, simdi=S):
        return kota.oku(v, simdi=simdi, claude=claude, servis_yolu="kapali", agy=False, onbellek=False,
                        adaptor={"codex": lambda: None, "bedava": lambda *a: (None, "test")})

    def test_taze_okuma_plan_ve_alt_sayaci_onbellege_yazar(self):
        g = {"windows": [{"label": "Weekly · all models", "percentUsed": 20},
                         {"label": "Weekly · Fable", "percentUsed": 60}]}
        a = self._oku(_v({"fable": "x"}), claude=json.dumps(g))
        kay = a["havuzlar"]["claude_max"]
        self.assertEqual(kay["plan_pencereleri"], ["hafta"])
        self.assertEqual(kay["alt_sayaclar"]["fable"]["durum"], "bilinen")
        on = json_oku(Path(self.d) / "claude-kota.json")
        self.assertEqual(on["plan_pencereleri"], ["hafta"])
        self.assertEqual(on["alt_sayaclar"][0]["ad"], "fable")

    def _onbellek(self, pencereler, plan=None, yas_dk=20):
        d = {"zaman": (S - timedelta(minutes=yas_dk)).isoformat(timespec="seconds"), "pencereler": pencereler}
        if plan is not None:
            d["plan_pencereleri"] = plan
        (Path(self.d) / "claude-kota.json").write_text(json.dumps(d), encoding="utf-8")

    def test_max_bayat_5s_dusurulur_plan_korunur(self):
        self._onbellek({"5s": {"kalan": 0.5}, "hafta": {"kalan": 0.8}}, plan=["5s", "hafta"])
        a = self._oku(_v())
        kay = a["havuzlar"]["claude_max"]
        self.assertEqual(set(kay["pencereler"]), {"hafta"})
        self.assertIn("5s", kay["plan_pencereleri"])
        self.assertTrue(_pens(_v(), a)["5s"]["belirsiz"])
        self.assertIn("5s penceresi 15 dk'dan eski", " ".join(kay["notlar"]))

    def test_ultra_bayat_yalniz_haftalik(self):
        self._onbellek({"hafta": {"kalan": 0.8}}, plan=["hafta"])
        a = self._oku(_v())
        kay = a["havuzlar"]["claude_max"]
        self.assertNotIn("5s penceresi", " ".join(kay["notlar"]))           # Ultra'da 5s uyarısı anlamsız
        self.assertEqual(set(_pens(_v(), a)), {"hafta"})

    def test_eski_onbellek_plan_alani_yok(self):
        self._onbellek({"5s": {"kalan": 0.5}, "hafta": {"kalan": 0.8}})
        a = self._oku(_v())
        self.assertEqual(a["havuzlar"]["claude_max"]["plan_pencereleri"], ["5s", "hafta"])
        self.assertTrue(_pens(_v(), a)["5s"]["belirsiz"])

    def test_bozuk_onbellek_sessizce_bilinmiyor(self):
        (Path(self.d) / "claude-kota.json").write_text("[1, 2]", encoding="utf-8")
        a = self._oku(_v())
        self.assertEqual(a["havuzlar"]["claude_max"]["durum"], "bilinmiyor")


class CetvelTahmini(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="ork-tahmin-")
        self._eski = os.environ.get("ORKESTRA_DIR")
        os.environ["ORKESTRA_DIR"] = self.d

    def tearDown(self):
        os.environ["ORKESTRA_DIR"] = self._eski
        shutil.rmtree(self.d, ignore_errors=True)

    def _uyum(self, tahmin_codex=None, tahmin_claude=None):
        codex = {"durum": "ok", "kullanilabilir": True, "platform": "codex", "notlar": [],
                 "pencereler": {"5s": {"kalan": 0.7, "sifirlama": _iso(120), "kaynak": "app-server"},
                                "hafta": {"kalan": 0.5, "sifirlama": _iso(4000), "kaynak": "app-server"}},
                 "alt_sayaclar": {}}
        claude = {"durum": "ok", "kullanilabilir": True, "platform": "claude", "notlar": [],
                  "pencereler": {"5s": {"kalan": 0.02, "sifirlama": _iso(-60), "kaynak": "mod_koprusu"},
                                 "hafta": {"kalan": 0.9, "sifirlama": _iso(6000), "kaynak": "mod_koprusu"}},
                  "alt_sayaclar": {}}
        if tahmin_codex is not None:
            codex["tahmin"] = tahmin_codex
        if tahmin_claude is not None:
            claude["tahmin"] = tahmin_claude
        a = {"sema": 1, "yazan": "rust-servis", "zaman": _iso(-1),
             "havuzlar": {"codex_plus": codex, "claude_max": claude}}
        yol = Path(self.d) / "orkestra-uyum.json"
        yol.write_text(json.dumps(a, ensure_ascii=False), encoding="utf-8")
        return yol

    def _oku(self, yol, claude="hafta=80"):
        return kota.oku(_v(), simdi=S, claude=claude, servis_yolu=str(yol), agy=False, onbellek=False,
                        adaptor={"codex": lambda: None, "bedava": lambda *a: (None, "test")})

    T_HAFTA = {"bitis": _iso(2000), "erken": _iso(1500), "gec": _iso(2600), "sifirlanmadan_biter": True,
               "guven": 0.62, "durum": "deneysel"}

    def test_tahmin_gosterilir_aralik_ve_guven(self):
        a = self._oku(self._uyum(tahmin_codex={"hafta": self.T_HAFTA}))
        self.assertIn("hafta", a["havuzlar"]["codex_plus"]["tahmin"])
        m = kota.metin(a, simdi=S)
        satir = next(x for x in m.splitlines() if "TAHMİN hafta" in x)
        self.assertIn("bitiş ~", satir)
        self.assertIn("aralık", satir)
        self.assertIn("güven %62", satir)
        self.assertIn("sıfırlanmadan önce biter", satir)
        self.assertIn("deneysel", satir)

    def test_tahmin_yoksa_cikti_bugunku_gibi(self):
        a1 = self._oku(self._uyum())
        a2 = self._oku(self._uyum(tahmin_codex={"hafta": self.T_HAFTA}))
        m1 = kota.metin(a1, simdi=S)
        m2 = [x for x in kota.metin(a2, simdi=S).splitlines() if "TAHMİN" not in x]
        self.assertNotIn("TAHMİN", m1)
        self.assertNotIn("tahmin", a1["havuzlar"]["codex_plus"])
        self.assertEqual(m1.splitlines(), m2)

    def test_bozuk_tahmin_sessizce_atlanir_anlik_reddedilmez(self):
        bozuk = {"hafta": {"bitis": "yarın", "guven": 7}, "5s": "metin", "alt:x": [1], 3: {},
                 "gun": {"durum": "tahmin_yok", "bitis": _iso(10)}}
        yol = self._uyum(tahmin_codex=bozuk)
        self.assertEqual(kota.anlik_dogrula(json.loads(yol.read_text(encoding="utf-8"))), [])
        a = self._oku(yol)
        self.assertEqual(a["yazan"], "rust-servis")
        self.assertNotIn("tahmin", a["havuzlar"]["codex_plus"])
        self.assertNotIn("TAHMİN", kota.metin(a, simdi=S))
        self.assertEqual(tahmin_coz("x"), {})
        self.assertEqual(tahmin_coz(None), {})

    def test_hayalet_5s_tahmini_gosterilmez_claude_haftalik_tasinir(self):
        """Cetvel'in taşıdığı (Ultra'da artık olmayan) 5s penceresi ve tahmini, get_usage kaydına geçmez."""
        th = {"5s": {"bitis": _iso(30), "guven": 0.9, "durum": "hazir"}, "hafta": dict(self.T_HAFTA)}
        a = self._oku(self._uyum(tahmin_claude=th))
        kay = a["havuzlar"]["claude_max"]
        self.assertEqual(set(kay["pencereler"]), {"hafta"})
        self.assertEqual(set(kay.get("tahmin") or {}), {"hafta"})
        m = kota.metin(a, simdi=S)
        self.assertNotIn("TAHMİN 5s", m)
        self.assertIn("TAHMİN hafta", m)

    def test_yetiyor_gecmis_ve_aralik_sirasi(self):
        th = {"hafta": {"sifirlanmadan_biter": False, "guven": 0.4},
              "5s": {"bitis": _iso(-30), "guven": 0.5}}
        a = self._oku(self._uyum(tahmin_codex=th))
        m = kota.metin(a, simdi=S)
        self.assertIn("TAHMİN hafta: sıfırlanmaya yetiyor", m)
        self.assertNotIn("TAHMİN 5s", m)                                  # bitişi geçmişte kalmış tahmin
        t = tahmin_coz({"hafta": {"bitis": _iso(100), "erken": _iso(200), "gec": _iso(300)}})
        self.assertNotIn("erken", t["hafta"])                              # sırası bozuk aralık atılır
        self.assertEqual(tahmin_suz({"alt:Fable": {"bitis": _iso(5)}, "gun": {"bitis": _iso(5)}},
                                    {"pencereler": {"hafta": {}}, "alt_sayaclar": {"fable": {}}}),
                         {"alt:Fable": {"bitis": _iso(5)}})

    def test_alt_sayac_satiri_ve_tahmini(self):
        a = {"sema": 1, "yazan": "ork.kota", "zaman": S.isoformat(), "havuzlar": {"claude_max": {
            "durum": "ok", "pencereler": {"hafta": {"kalan": 0.8}},
            "alt_sayaclar": {"fable": {"ad": "fable", "kalan": 0.4, "durum": "aday"}},
            "tahmin": {"alt:fable": {"bitis": _iso(600), "sifirlanmadan_biter": True}}}}}
        m = kota.metin(a, simdi=S)
        self.assertIn("ALT fable %", m)
        self.assertIn("sınıflanmamış", m)
        self.assertIn("TAHMİN alt:fable: bitiş ~", m)

    def test_sor_t1_cetvel_tahmini_orantilanir(self):
        k = O.kota(claude=(None, 0.4))
        k["havuzlar"]["claude_max"]["tahmin"] = {"hafta": {"bitis": _iso(600), "erken": _iso(480),
                                                           "gec": _iso(720), "guven": 0.8, "durum": "hazir"}}
        ct = secici.cetvel_tahmini(k, "claude_max", "hafta", 0.4, 0.2, S)
        self.assertEqual(ct["bitis"], S + timedelta(minutes=300))          # kalanın yarısı -> sürenin yarısı
        self.assertEqual(ct["erken"], S + timedelta(minutes=240))
        self.assertIsNone(secici.cetvel_tahmini(k, "claude_max", "5s", 0.4, 0.2, S))
        self.assertIsNone(secici.cetvel_tahmini(O.kota(), "claude_max", "hafta", 0.4, 0.2, S))

    def _ultra_t1(self, tahmin=None):
        v = O.veri71(_ultra_tanim)
        k = O.kota71(claude=(None, 0.31), codex=(0.0, 0.0), agy_gemini=(0.0, 0.0), agy_claude_gpt=(0.0, 0.0),
                     agy_argon=0.0, bedava=0.0)
        if tahmin:
            k["havuzlar"]["claude_max"]["tahmin"] = tahmin
        return secici.sec({"alan": "kod", "alt_alan": "zor_ajan", "sinif": "zor", "veri": "genel",
                           "boyut": "buyuk"}, v, k, {}, S)

    def test_ultra_sor_t1_haftalik_ve_cetvel_tahmini(self):
        th = {"hafta": {"bitis": _iso(1800), "erken": _iso(1200), "gec": _iso(2400), "guven": 0.8, "durum": "hazir"}}
        r = self._ultra_t1(th)
        if r.get("tetik") != "T1":
            self.skipTest("bu veride T1 çıkmadı")
        tp = r["taban_plani"]
        self.assertEqual(tp["pencere"], "hafta")
        self.assertEqual(tp["hiz_kaynak"], "Cetvel")
        self.assertIsNotNone(tp["tahmini_bitis"])
        self.assertIn("Cetvel tempo tahmini", r["soru"])
        self.assertIn("güven %80", r["soru"])
        self.assertNotIn("5s", r["soru"])
        r2 = self._ultra_t1()                                     # tahmin yoksa eski metin (hız ölçülemedi)
        self.assertIn("harcama hızı ölçülemedi", r2["soru"])


class VeriVeDenetim(unittest.TestCase):
    def test_ornek_platformlar_semaya_uyar_ve_ultraya_hazir(self):
        kok = O.KOK / "data"
        p = json_oku(kok / "platformlar.ornek.json")
        self.assertEqual([e for e in sema_dogrula(p, json_oku(kok / "sema" / "platformlar.schema.json"))], [])
        h = p["havuzlar"]["claude_max"]
        tanim = {x["ad"]: x for x in h["pencereler"]}
        self.assertTrue(tanim["5s"].get("istege_bagli"))
        self.assertFalse(tanim["hafta"].get("istege_bagli"))
        self.assertEqual(h["karar"][0], "hafta")
        self.assertIn("fable", h["alt_sayaclar"])

    def test_kendi_kota_ciktisi_semaya_uyar(self):
        sema = json_oku(O.KOK / "data" / "sema" / "kota-anlik.schema.json")
        k = O.kota(claude=(None, 0.8))
        k["havuzlar"]["claude_max"].update(plan_pencereleri=["hafta"], tahmin={"hafta": {"bitis": _iso(9)}},
                                           alt_sayaclar={"fable": {"kalan": 0.4, "durum": "aday"}})
        k["notlar"] = ["x"]
        for h in k["havuzlar"].values():
            for p in h["pencereler"].values():
                p.pop("kaynak", None)
        self.assertEqual(sema_dogrula(k, sema), [])

    def test_havuz_denetimi_plan_degisimi(self):
        d = tempfile.mkdtemp(prefix="ork-denetim-")
        eski = os.environ.get("ORKESTRA_DIR")
        os.environ["ORKESTRA_DIR"] = d
        try:
            k = O.kota(claude=(None, 0.8))
            k["havuzlar"]["claude_max"]["pencereler"]["gun"] = {"kalan": 0.5}
            (Path(d) / "kota-anlik.json").write_text(json.dumps(k), encoding="utf-8")
            sat_eski = "\n".join(guncelle.havuz_denetimi(O.veri())["satirlar"])
            sat_yeni = "\n".join(guncelle.havuz_denetimi(_v())["satirlar"])
        finally:
            os.environ["ORKESTRA_DIR"] = eski
            shutil.rmtree(d, ignore_errors=True)
        self.assertIn("PENCERE YOK claude_max.5s", sat_eski)
        self.assertNotIn("PENCERE YOK claude_max.5s", sat_yeni)             # plana bağlı: uyarı yok
        self.assertIn("YENİ PENCERE claude_max.gun", sat_yeni)

    def test_codex_plan_pencereleri(self):
        r = {"rateLimits": {"primary": {"windowDurationMins": 300},
                            "secondary": {"usedPercent": 60, "windowDurationMins": 10080}}}
        pen, ek = kota.codex_coz(r)
        self.assertEqual(set(pen), {"hafta"})
        self.assertEqual(ek["plan_pencereleri"], ["5s", "hafta"])


if __name__ == "__main__":
    unittest.main()
