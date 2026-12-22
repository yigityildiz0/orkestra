"""Claude API kredisi havuzu (claude_api): ayar varsayılanları, kredi defteri ve dönem, hata sınıflaması, anahtar süzme,
seçici sırası, düşüş akışı, koşucu entegrasyonu, `ork kontrol` uyarıları.

Gerçek API çağrısı YOK: `claude` ikilisi ve çıktıları sahte taşıyıcıyla taklit edilir (anahtar yok, ağ yok); defter
geçici durum dizinindedir. Test anahtarı çalışma anında birleştirilir (kaynakta anahtar deseni bulunmaz)."""
import io
import json
import os
import shutil
import tempfile
import threading
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import _ortak as O
from ork import claude_api as C
from ork import araclar, kota, secici, suru, temizle
from ork.veri import Veri, durum_dizini, sema_dogrula

S = O.SIMDI
GERCEK_IKILI_BUL = C.ikili_bul          # Temel.setUp ikili_bul'u yamalar; gerçek işlev burada saklı
SAHTE_ANAHTAR = "sk-" + "ant-" + "api03-" + "SENTETIK0123456789abcdefXYZ"      # çalışma anında; kaynakta desen yok
IKILI = os.path.join(tempfile.gettempdir(), "sahte-claude.exe")
HELP = ("Usage: claude [options]\n  -p, --print  Print\n  --bare  Minimal\n  --model <m>  Model\n  --effort <l>  Effort\n"
        "  --output-format <f>  fmt\n  --max-budget-usd <n>  Budget\n  --no-session-persistence  x\n"
        "  --tools <tools...>  Tools\n  --permission-prompts <t>  perm\n  --fallback-model <m>  fb\n")


def veri_ca(acik=True, degistir=None, **ek):
    """v7.1 fikstürü + kullanıcı kuralı claude_api."""
    def d(x):
        k = {"acik": acik, "aylik_kredi_usd": 200, "dongu_baslangic_gunu": 1}
        k.update(ek)
        x["kullanici-kurallari"]["claude_api"] = k
        if degistir:
            degistir(x)
    return O.veri71(d)


def kota_ca(kalan=0.9, durum="ok", **kw):
    k = O.kota71(**kw)
    k["havuzlar"]["claude_api"] = {"durum": durum, "pencereler": {} if durum != "ok" else {
        "ay": {"kalan": kalan, "sifirlama": (S + timedelta(days=10)).isoformat(), "kaynak": "claude_api_defter"}}}
    return k


def sonuc_json(metin="Merhaba dünya", usd=0.0123, **ek):
    d = {"type": "result", "subtype": "success", "is_error": False, "result": metin, "total_cost_usd": usd,
         "usage": {"input_tokens": 120, "output_tokens": 30, "cache_creation_input_tokens": 0,
                   "cache_read_input_tokens": 0}, "num_turns": 1, "session_id": "s"}
    d.update(ek)
    return json.dumps(d, ensure_ascii=False)


def hata_json(metin, api_durum=None, alt="success", usd=0.0, **ek):
    d = {"type": "result", "subtype": alt, "is_error": True, "result": metin, "total_cost_usd": usd,
         "api_error_status": api_durum, "usage": {}}
    d.update(ek)
    return json.dumps(d, ensure_ascii=False)


class SahteSaat:
    def __init__(self):
        self.t, self.uykular = 0.0, []

    def simdi(self):
        return self.t

    def uyu(self, sn):
        self.uykular.append(sn)
        self.t += max(sn, 0)


class SahteClaude:
    """claude ikilisi yerine: --help'e bayrak metni, çağrılara sıralı sahte yanıt. Gerçek süreç/ağ yok."""
    def __init__(self, yanitlar=None, yardim=HELP):
        self.yanitlar = list(yanitlar if yanitlar is not None else [(0, sonuc_json(), "")])
        self.yardim = yardim
        self.cagrilar = []
        self.k = threading.Lock()

    def surec(self, argv, stdin, zaman_asimi, cwd=None, env=None):
        if "--help" in argv:
            return 0, self.yardim, ""
        with self.k:
            self.cagrilar.append({"argv": list(argv), "stdin": stdin, "env": dict(env or {}), "cwd": cwd})
            x = self.yanitlar.pop(0) if len(self.yanitlar) > 1 else self.yanitlar[0]
        return x() if callable(x) else x


class Temel(unittest.TestCase):
    def setUp(self):
        for f in Path(O.GECICI).glob("claude_api_defter*"):
            f.unlink()
        C._BAYRAK_ONBELLEK.clear()
        C._REZERV["usd"] = 0.0
        ortam_yama = mock.patch.dict(os.environ)              # ortam değişkenleri testten sonra eski haline döner
        ortam_yama.start()
        self.addCleanup(ortam_yama.stop)
        for ad in (C.ANAHTAR_ENV, "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
            os.environ.pop(ad, None)
        for yama in (mock.patch.object(C, "anahtar_oku", lambda: SAHTE_ANAHTAR),
                     mock.patch.object(C, "ikili_bul", lambda a=None, **k: IKILI)):
            yama.start()
            self.addCleanup(yama.stop)

    def istek(self, **ek):
        d = {"metin": "Genel bir soru: iki artı iki kaç?", "kimlik": "claude-sonnet-5-5", "efor": "high",
             "anahtar": "is1:p1", "tahmin_usd": 0.5}
        d.update(ek)
        return d

    def yurut(self, tas, veri=None, **ek):
        return C.is_yurut(veri or veri_ca(), tas, SahteSaat(), self.istek(**ek), simdi=ek.pop("simdi", S))


class Ayar(Temel):
    def test_varsayilan_kapali_ve_degerler(self):
        a = C.ayar(O.veri71())
        self.assertFalse(a["acik"])
        self.assertEqual((a["aylik_kredi_usd"], a["dongu_baslangic_gunu"], a["paralel"], a["dusuk_kalan_usd"]),
                         (200.0, 1, 2, 3.0))
        self.assertIsNone(a["anahtar_bitis"])

    def test_acik_yalniz_kesin_true(self):
        for deger in ("true", 1, "evet", None, "True"):
            with self.subTest(deger=deger):
                self.assertFalse(C.ayar(veri_ca(acik=deger))["acik"])
        self.assertTrue(C.ayar(veri_ca(acik=True))["acik"])

    def test_gecersiz_degerler_varsayilana_doner_ve_denetimde_gorunur(self):
        a = C.ayar(veri_ca(aylik_kredi_usd=-5, dongu_baslangic_gunu=31, paralel=99, anahtar_bitis_tarihi="yarin"))
        self.assertEqual((a["aylik_kredi_usd"], a["dongu_baslangic_gunu"], a["paralel"]), (200.0, 1, 2))
        self.assertEqual(len(a["_hatalar"]), 4)
        self.assertTrue(any("YYYY-MM-DD" in h for h in a["_hatalar"]))

    def test_kullanici_kurali_genel_varsayilani_gecer(self):
        v = veri_ca(dusuk_kalan_usd=10, yeniden_dene={"429": {"en_cok": 5}})
        a = C.ayar(v)
        self.assertEqual(a["dusuk_kalan_usd"], 10.0)
        self.assertEqual(a["yeniden_dene"]["429"], {"en_cok": 5, "bekle_sn": 30, "bekle_tavan_sn": 120})

    def test_ornek_dosya_claude_api_bolumu_kapali_ve_semaya_uygun(self):
        ornek = json.loads((O.KOK / "data" / "kullanici-kurallari.ornek.json").read_text(encoding="utf-8"))
        ca = ornek["claude_api"]
        self.assertIs(ca["acik"], False)
        self.assertEqual((ca["aylik_kredi_usd"], ca["dongu_baslangic_gunu"], ca["anahtar_bitis_tarihi"]), (200, 1, None))
        sema = json.loads((O.KOK / "data" / "sema" / "kullanici-kurallari.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(sema_dogrula(ornek, sema), [])
        kotu = json.loads(json.dumps(ornek))
        kotu["claude_api"]["dongu_baslangic_gunu"] = 40
        self.assertTrue(sema_dogrula(kotu, sema))

    def test_genel_varsayilan_siniflar_json_ile_ayni(self):
        s = json.loads((O.KOK / "data" / "siniflar.json").read_text(encoding="utf-8"))["claude_api"]
        v = C.VARSAYILAN
        for k in ("dusuk_kalan_usd", "butce_carpani", "butce_taban_usd", "paralel", "zaman_asimi_sn", "kilit_saat"):
            self.assertEqual(s[k], v[k], k)
        self.assertNotIn("acik", s)                      # kullanıcıya özgü değerler genel veride değil
        self.assertNotIn("aylik_kredi_usd", s)


class Donem(Temel):
    def test_donem_sinirlari_ay_ve_yil_gecisi(self):
        t = lambda *x: datetime(*x, tzinfo=timezone.utc)
        self.assertEqual(C.donem_sinirlari(t(2026, 12, 7, 5), 1), (t(2026, 12, 1), t(2027, 1, 1)))
        self.assertEqual(C.donem_sinirlari(t(2026, 12, 7, 5), 15), (t(2026, 11, 15), t(2026, 12, 15)))
        self.assertEqual(C.donem_sinirlari(t(2027, 1, 3), 10), (t(2026, 12, 10), t(2027, 1, 10)))
        self.assertEqual(C.donem_sinirlari(t(2026, 12, 15, 0), 15), (t(2026, 12, 15), t(2027, 1, 15)))
        self.assertEqual(C.donem_sinirlari(t(2026, 12, 14, 23, 59), 15)[0], t(2026, 11, 15))

    def test_donem_degisince_harcama_sifirlanir_gecmis_kalir(self):
        a = C.ayar(veri_ca())
        C.harcama_ekle(a, 12.5, "x:1", "ok", "m", datetime(2026, 11, 20, tzinfo=timezone.utc))
        d, _, _ = C.defter_oku(datetime(2026, 11, 25, tzinfo=timezone.utc), a)
        self.assertAlmostEqual(d["harcama_usd"], 12.5)
        d2, _, bit = C.defter_oku(datetime(2026, 12, 2, tzinfo=timezone.utc), a)
        self.assertEqual(d2["harcama_usd"], 0.0)
        self.assertEqual(d2["isler"], {})
        self.assertEqual(d2["gecmis"][-1], {"donem": "2026-11-01", "harcama_usd": 12.5})
        self.assertEqual(bit, datetime(2027, 1, 1, tzinfo=timezone.utc))

    def test_kilit_ve_tukendi_yeni_donemde_kalkar(self):
        a = C.ayar(veri_ca())
        t0 = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)
        C.kilitle(a, "kredi_bitti", t0)
        d, _, _ = C.defter_oku(t0 + timedelta(hours=1), a)
        self.assertIsNotNone(d["tukendi_tarihi"])
        d2, _, _ = C.defter_oku(datetime(2026, 12, 1, 1, tzinfo=timezone.utc), a)
        self.assertIsNone(d2["tukendi_tarihi"])
        self.assertIsNone(d2["kilit_bitis"])

    def test_kilit_donem_sonuna_ya_da_24_saate_hangisi_onceyse(self):
        a = C.ayar(veri_ca())
        C.kilitle(a, "kredi_bitti", datetime(2026, 12, 7, 10, tzinfo=timezone.utc))
        d, _, _ = C.defter_oku(datetime(2026, 12, 7, 11, tzinfo=timezone.utc), a)
        self.assertEqual(d["kilit_bitis"], "2026-12-08T10:00:00+00:00")
        C.kilit_ac(a)
        C.kilitle(a, "kredi_bitti", datetime(2026, 12, 31, 20, tzinfo=timezone.utc))
        d, _, _ = C.defter_oku(datetime(2026, 12, 31, 21, tzinfo=timezone.utc), a)
        self.assertEqual(d["kilit_bitis"], "2027-01-01T00:00:00+00:00")        # dönem sonu 24 saatten önce

    def test_dongu_gunu_degisince_yeni_donem_sonradan_baslarsa_sifirlanir_erkene_alinirsa_korunur(self):
        a1 = C.ayar(veri_ca(dongu_baslangic_gunu=1))
        C.harcama_ekle(a1, 40, "x:1", "ok", "m", datetime(2026, 12, 3, tzinfo=timezone.utc))
        a2 = C.ayar(veri_ca(dongu_baslangic_gunu=1))
        self.assertAlmostEqual(C.defter_oku(datetime(2026, 12, 10, tzinfo=timezone.utc), a2)[0]["harcama_usd"], 40)


class Defter(Temel):
    def test_harcama_birikir_kalan_tahmin_ve_idempotent_is_kaydi(self):
        v = veri_ca()
        a = C.ayar(v)
        C.harcama_ekle(a, 1.5, "i:a", "ok", "claude-sonnet-5-5@high", S)
        C.harcama_ekle(a, 0.5, "i:a", "ok", "claude-sonnet-5-5@high", S)          # aynı iş: iş kaydı birikir
        C.harcama_ekle(a, 2.0, "i:b", "abonelik", "claude-sonnet-5-5@high", S)
        d = C.durum(v, S, a)
        self.assertAlmostEqual(d["harcama"], 4.0)
        self.assertAlmostEqual(d["kalan"], 196.0)
        self.assertAlmostEqual(C.is_durumu("i:a", S, a)["usd"], 2.0)
        self.assertEqual(C.is_durumu("i:b", S, a)["durum"], "abonelik")
        self.assertIsNone(C.is_durumu("yok", S, a))

    def test_defter_yazilmaz_kuru_kipte(self):
        a = C.ayar(veri_ca())
        with kota.yazmadan():
            C.harcama_ekle(a, 9, "k:1", "ok", "m", S)
        self.assertFalse(C.defter_yolu().exists())

    def test_bozuk_defter_fail_closed_ve_yazarken_kenara_alinir(self):
        v = veri_ca()
        C.defter_yolu().write_text("{bozuk json", encoding="utf-8")
        d = C.durum(v, S)
        self.assertTrue(d["defter_bozuk"])
        self.assertFalse(d["kullanilabilir"])
        self.assertIn("defter bozuk", d["neden"])
        self.assertEqual(kota.oku(v, S, onbellek=False, yaz=False, claude="hafta=80", adaptor={
            "codex": lambda: None, "agy": lambda: None, "bedava": lambda *x: (None, None)})["havuzlar"]["claude_api"]["durum"],
            "kapali")
        C.defter_esitle(C.ayar(v), kalan=150, simdi=S)
        self.assertTrue(Path(str(C.defter_yolu()) + ".bozuk").exists())
        self.assertAlmostEqual(C.durum(v, S)["kalan"], 150.0)

    def test_defter_esitle_kalan_ve_harcama(self):
        v = veri_ca()
        a = C.ayar(v)
        C.defter_esitle(a, kalan=143.2, simdi=S)
        self.assertAlmostEqual(C.durum(v, S, a)["kalan"], 143.2)
        C.defter_esitle(a, harcama=10, simdi=S)
        self.assertAlmostEqual(C.durum(v, S, a)["kalan"], 190.0)

    def test_defter_isler_tavani(self):
        a = dict(C.ayar(veri_ca()), defter_is_tavan=10)
        for n in range(15):
            C.harcama_ekle(a, 0.01, f"i:{n}", "ok", "m", S + timedelta(seconds=n))
        d, _, _ = C.defter_oku(S + timedelta(minutes=1), a)
        self.assertEqual(len(d["isler"]), 10)
        self.assertIn("i:14", d["isler"])
        self.assertNotIn("i:0", d["isler"])

    def test_korunan_dosya(self):
        for ad in ("claude_api_defter.json", "claude_api_defter.json.lock", "claude_api_defter.json.bozuk"):
            self.assertTrue(temizle.asla_dosya_mi(ad), ad)

    def test_esanli_yazimlar_kaybolmaz(self):
        a = C.ayar(veri_ca())

        def is_():
            for n in range(10):
                C.harcama_ekle(a, 0.1, None, None, None, S)
        izler = [threading.Thread(target=is_) for _ in range(4)]
        [t.start() for t in izler]
        [t.join() for t in izler]
        self.assertAlmostEqual(C.defter_oku(S, a)[0]["harcama_usd"], 4.0, places=3)


class Siniflama(Temel):
    def test_kredi_bitti_ve_429_ayrimi(self):
        k = C.hata_sinifla("Your credit balance is too low to access the Anthropic API. Please go to Plans & Billing", 400)
        self.assertEqual((k["sinif"], k["kilit"], k["tekrar"]), ("kredi_bitti", True, False))
        h = C.hata_sinifla("API Error: 429 rate_limit_error: Number of requests has exceeded your limit", 429)
        self.assertEqual((h["sinif"], h["kilit"], h["tekrar"]), ("hiz", False, True))
        self.assertEqual(C.hata_sinifla("", 402)["sinif"], "kredi_bitti")
        self.assertEqual(C.hata_sinifla("credit_balance_too_low"), {"sinif": "kredi_bitti", "kilit": True, "tekrar": False})

    def test_diger_siniflar(self):
        for metin, kod, beklenen, kilit, tekrar in (
                ("overloaded_error", 529, "yuk", False, True),
                ("Internal server error", 500, "yuk", False, True),
                ("invalid x-api-key", 401, "anahtar", True, False),
                ("Your ANTHROPIC_API_KEY belongs to a disabled organization", None, "anahtar", True, False),
                ("Not logged in · Please run /login", None, "anahtar", True, False),
                ("model: claude-x-9 not found", 404, "model", False, False),
                ("error: unknown option '--bare'", None, "bayrak", False, False),
                ("getaddrinfo ENOTFOUND api.example", None, "ag", False, True),
                ("garip bir şey oldu", None, "bilinmiyor", False, False)):
            with self.subTest(metin=metin):
                s = C.hata_sinifla(metin, kod)
                self.assertEqual((s["sinif"], s["kilit"], s["tekrar"]), (beklenen, kilit, tekrar))
        self.assertEqual(C.hata_sinifla("x", None, "error_max_budget_usd")["sinif"], "butce")
        self.assertEqual(C.hata_sinifla("", None, None, 124)["sinif"], "ag")

    def test_kredi_metni_429_sayisindan_once_gelir(self):
        self.assertEqual(C.hata_sinifla("429 credit balance is too low", 429)["sinif"], "kredi_bitti")

    def test_retry_after_ve_try_again(self):
        self.assertEqual(C.bekle_suresi("retry-after: 17", 30, 120), 17)
        self.assertEqual(C.bekle_suresi("Retry-After 999", 30, 120), 120)
        self.assertEqual(C.bekle_suresi("Please try again in 2.5 seconds", 30, 120), 2.5)
        self.assertEqual(C.bekle_suresi("try again in 2 minutes", 30, 300), 120)
        self.assertEqual(C.bekle_suresi("belirsiz", 30, 120), 30)

    def test_olc_siniflari_semada_gecerli(self):
        sema = json.loads((O.KOK / "data" / "sema" / "olc-kayit.schema.json").read_text(encoding="utf-8"))
        gecerli = set(sema["properties"]["hata_sinifi"]["enum"])
        for k, v in C.OLC_SINIFI.items():
            self.assertIn(v, gecerli, k)


class Anahtar(Temel):
    def test_suz_desen_deger_ve_basliklar(self):
        bearer = "Authorization: " + "Bearer " + "abcdef-" + "0123456789"          # kaynakta desen oluşmasın
        ham = (f"hata {SAHTE_ANAHTAR} ve x-api-key: {SAHTE_ANAHTAR} {bearer} " + "sk-" + "ant-" + "admin01-ZZZZ_yyyy-1234")
        s = C.suz(ham)
        self.assertNotIn("sk-" + "ant-", s)
        self.assertNotIn(SAHTE_ANAHTAR, s)
        self.assertNotIn("abcdef-0123456789", s)
        self.assertIn(C.GIZLI, s)

    def test_suz_desensiz_ortam_anahtari_degeri(self):
        ozel = "ozelanahtar_0123456789ABCDEF"
        with mock.patch.dict(os.environ, {C.ANAHTAR_ENV: ozel}):
            self.assertNotIn(ozel, C.suz(f"sunucu {ozel} dedi"))

    def test_bicim_ve_durum_degeri_sizdirmaz(self):
        self.assertEqual(C.anahtar_durumu(SAHTE_ANAHTAR), "var")
        self.assertEqual(C.anahtar_durumu("kisa"), "bicim_gecersiz")
        self.assertEqual(C.anahtar_durumu("bosluklu anahtar degeri burada"), "bicim_gecersiz")
        with mock.patch.object(C, "anahtar_oku", lambda: None):
            self.assertEqual(C.anahtar_durumu(), "yok")

    def test_cocuk_ortam_yalniz_havuz_anahtari_ve_sagliyici_degiskenleri_atilir(self):
        taban = {"PATH": "x", "SYSTEMROOT": "c", "ANTHROPIC_BASE_URL": "https://baska.invalid", "ANTHROPIC_AUTH_TOKEN": "t",
                 "ANTHROPIC_API_KEY": "kuresel-anahtar-degeri", "CLAUDE_CODE_USE_BEDROCK": "1",
                 "CLAUDE_CODE_OAUTH_TOKEN": "o", C.ANAHTAR_ENV: "havuz-anahtari", "CLAUDE_CODE_GIT_BASH_PATH": "b"}
        e = C.cocuk_ortam(taban, SAHTE_ANAHTAR)
        self.assertEqual(e["ANTHROPIC_API_KEY"], SAHTE_ANAHTAR)
        for yok in ("ANTHROPIC_BASE_URL", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_OAUTH_TOKEN",
                    C.ANAHTAR_ENV):
            self.assertNotIn(yok, e)
        self.assertEqual(e["PATH"], "x")
        self.assertEqual(e["CLAUDE_CODE_GIT_BASH_PATH"], "b")            # başlangıç için gerekli olabilir: korunur
        self.assertNotIn("kuresel-anahtar-degeri", json.dumps(e))

    def test_diger_alt_surecler_ortam_anahtarini_almaz(self):
        with mock.patch.dict(os.environ, {C.ANAHTAR_ENV: SAHTE_ANAHTAR, "ANTHROPIC_API_KEY": "kuresel-12345678",
                                          "ANTHROPIC_AUTH_TOKEN": "kuresel-token-1234"}):
            e = suru.temiz_ortam(veri_ca())
        for ad in (C.ANAHTAR_ENV, "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
            self.assertNotIn(ad, e)
        self.assertNotIn(SAHTE_ANAHTAR, json.dumps(e))

    def test_anahtar_degerleri_taramaya_girer(self):
        with mock.patch.dict(os.environ, {C.ANAHTAR_ENV: SAHTE_ANAHTAR}):
            self.assertIn(SAHTE_ANAHTAR, araclar.anahtar_degerleri(veri_ca()))
            bul = araclar.tara(f"notlar {SAHTE_ANAHTAR} sonu", degerler=araclar.anahtar_degerleri(veri_ca()))
            self.assertTrue(bul)

    def test_anahtar_bitis_uyarisi_yedi_gun_kala(self):
        bugun = S.date()
        for gun, beklenen in ((30, False), (8, False), (7, True), (1, True), (0, True), (-1, True)):
            with self.subTest(gun=gun):
                v = veri_ca(anahtar_bitis_tarihi=(bugun + timedelta(days=gun)).isoformat())
                u = C.anahtar_uyarilari(v, S)
                self.assertEqual(bool(u), beklenen)
                if beklenen:
                    self.assertIn("UYARI claude_api", u[0])
                    self.assertNotIn(SAHTE_ANAHTAR, u[0])
        self.assertEqual(C.anahtar_uyarilari(veri_ca(acik=False, anahtar_bitis_tarihi=bugun.isoformat()), S), [])

    def test_suresi_dolan_anahtar_havuzu_kapatir(self):
        v = veri_ca(anahtar_bitis_tarihi=(S.date() - timedelta(days=1)).isoformat())
        d = C.durum(v, S)
        self.assertFalse(d["kullanilabilir"])
        self.assertIn("doldu", d["neden"])


class Ikili(Temel):
    def setUp(self):
        super().setUp()
        self.kok = Path(tempfile.mkdtemp(prefix="ork-ikili-"))
        self.addCleanup(shutil.rmtree, self.kok, ignore_errors=True)

    def _yap(self, yol):
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_bytes(b"x")
        return str(yol)

    def test_path_once_sonra_npm_onbellegi_sonra_yok(self):
        gercek = GERCEK_IKILI_BUL
        npm = self._yap(self.kok / "npm-cache" / "_npx" / "abc" / "node_modules" / "@anthropic-ai" / "claude-code-win32-x64"
                        / ("claude.exe" if os.name == "nt" else "claude"))
        if os.name != "nt":
            os.chmod(npm, 0o755)
        ortam = {"LOCALAPPDATA": str(self.kok), "USERPROFILE": str(self.kok / "ev")}
        self.assertEqual(gercek({}, which=lambda ad: None, ortam=ortam), npm)
        pathteki = self._yap(self.kok / "bin" / ("claude.exe" if os.name == "nt" else "claude"))
        if os.name != "nt":
            os.chmod(pathteki, 0o755)
        self.assertEqual(gercek({}, which=lambda ad: pathteki if ad == "claude" else None, ortam=ortam), pathteki)
        self.assertIsNone(gercek({}, which=lambda ad: None, ortam={"LOCALAPPDATA": str(self.kok / "yok"),
                                                                    "USERPROFILE": str(self.kok / "yok")}))

    @unittest.skipUnless(os.name == "nt", "Windows kabuk betiği kuralı")
    def test_cmd_kabuk_betigi_kabul_edilmez(self):
        gercek = GERCEK_IKILI_BUL
        cmd = self._yap(self.kok / "bin" / "claude.cmd")
        self.assertIsNone(gercek({}, which=lambda ad: cmd, ortam={"LOCALAPPDATA": str(self.kok / "yok"),
                                                                     "USERPROFILE": str(self.kok / "yok")}))

    def test_kullanici_kurali_yolu_once_gelir(self):
        gercek = GERCEK_IKILI_BUL
        exe = self._yap(self.kok / "ozel" / ("claude.exe" if os.name == "nt" else "claude"))
        if os.name != "nt":
            os.chmod(exe, 0o755)
        self.assertEqual(gercek({"ikili_yolu": exe}, which=lambda ad: None, ortam={}), exe)

    def test_ikili_yoksa_havuz_kapali(self):
        with mock.patch.object(C, "ikili_bul", lambda a=None, **k: None):
            d = C.durum(veri_ca(), S)
        self.assertFalse(d["kullanilabilir"])
        self.assertIn("ikili yok", d["neden"])
        with mock.patch.object(C, "ikili_bul", lambda a=None, **k: None):
            kay = C.kota_kaydi(veri_ca(), S)
        self.assertEqual(kay["durum"], "kapali")


class Komut(Temel):
    KUME = set(__import__("re").findall(r"(?<![\w-])(--[a-zA-Z][\w-]*)", HELP))

    def test_bayraklar_help_te_dogrulanir_uydurma_yok(self):
        a = C.ayar(veri_ca())
        argv = C.komut_uret(IKILI, "claude-sonnet-5-5", "high", 1.5, a, None, self.KUME)
        bayraklar = {x for x in argv if x.startswith("-") and x != "-p"}
        self.assertLessEqual(bayraklar - {"-p"}, self.KUME)
        self.assertIn("-p", argv)
        for b in ("--bare", "--model", "--output-format", "--max-budget-usd", "--no-session-persistence", "--tools",
                  "--permission-prompts", "--effort"):
            self.assertIn(b, argv)
        self.assertNotIn("--fallback-model", argv)                       # sessiz kalite düşüşü yok
        self.assertNotIn("--max-turns", argv)                            # help'te yok: yalnız kullanıcı isterse
        self.assertEqual(argv[argv.index("--model") + 1], "claude-sonnet-5-5")        # kesin kimlik
        self.assertEqual(argv[argv.index("--output-format") + 1], "json")
        self.assertEqual(argv[argv.index("--max-budget-usd") + 1], "1.50")
        self.assertEqual(argv[argv.index("--tools") + 1], "")            # araç yok
        self.assertEqual(argv[argv.index("--effort") + 1], "high")

    def test_max_tur_yalniz_kullanici_isterse(self):
        a = C.ayar(veri_ca(max_tur=7))
        argv = C.komut_uret(IKILI, "claude-opus-5-5", "low", 2, a, None, self.KUME)
        self.assertEqual(argv[argv.index("--max-turns") + 1], "7")

    def test_efor_gecersizse_bayrak_yok_butce_alt_sinir(self):
        a = C.ayar(veri_ca())
        argv = C.komut_uret(IKILI, "claude-haiku-5-5", "varsayilan", 0, a, None, self.KUME)
        self.assertNotIn("--effort", argv)
        self.assertEqual(argv[argv.index("--max-budget-usd") + 1], "0.01")

    def test_araclar_yalniz_salt_okuma(self):
        a = C.ayar(veri_ca())
        argv = C.komut_uret(IKILI, "claude-opus-5-5", "high", 1, a, ["Read", "Bash", "Edit", "Grep", "WebFetch"], self.KUME)
        self.assertEqual(argv[argv.index("--tools") + 1], "Read,Grep")

    def test_komutta_anahtar_yok(self):
        a = C.ayar(veri_ca())
        self.assertNotIn(SAHTE_ANAHTAR, " ".join(C.komut_uret(IKILI, "claude-opus-5-5", "high", 1, a, None, self.KUME)))

    def test_eksik_bayrak_tespiti(self):
        self.assertEqual(C.eksik_bayraklar(self.KUME, {}), [])
        kume = set(self.KUME) - {"--bare"}
        self.assertEqual(C.eksik_bayraklar(kume, {}), ["--bare"])


class Cikti(Temel):
    def test_basarili_cikti(self):
        r = C.cikti_coz(sonuc_json("Selam", 0.5))
        self.assertTrue(r["bulundu"] and not r["hata"])
        self.assertEqual((r["metin"], r["maliyet"]), ("Selam", 0.5))
        self.assertEqual(C.tok_cikar(r["usage"]), {"giris": 120, "cikis": 30})

    def test_hata_cikti_ve_dizi_ve_satir(self):
        r = C.cikti_coz(hata_json("Your credit balance is too low", 400))
        self.assertTrue(r["hata"])
        self.assertEqual(r["api_durum"], 400)
        dizi = json.dumps([{"type": "system"}, json.loads(sonuc_json("Dizi"))])
        self.assertEqual(C.cikti_coz(dizi)["metin"], "Dizi")
        self.assertEqual(C.cikti_coz("uyarı satırı\n" + sonuc_json("Satır"))["metin"], "Satır")
        self.assertFalse(C.cikti_coz("düz metin")["bulundu"])
        self.assertFalse(C.cikti_coz("")["bulundu"])

    def test_maliyet_oncelik_olculen_hesaplanan_tahmin(self):
        fiyat = {"girdi": 2, "onbellek": 0.1, "cikti": 10}
        olculen = {"maliyet": 0.9, "usage": {"input_tokens": 1}}
        self.assertEqual(C.maliyet_hesapla(olculen, fiyat, 5), (0.9, "olculen"))
        hesap = {"maliyet": None, "usage": {"input_tokens": 1_000_000, "output_tokens": 100_000, "cache_read_input_tokens": 1_000_000}}
        usd, kaynak = C.maliyet_hesapla(hesap, fiyat, 5)
        self.assertEqual(kaynak, "hesaplanan")
        self.assertAlmostEqual(usd, 2 + 1 + 0.1)
        self.assertEqual(C.maliyet_hesapla({"maliyet": None, "usage": {}, "hata": False}, fiyat, 5), (5.0, "tahmin"))
        self.assertEqual(C.maliyet_hesapla({"maliyet": None, "usage": {}, "hata": True}, fiyat, 5), (0.0, "yok"))


class Turetme(Temel):
    def test_kapaliyken_platform_ve_havuz_yok(self):
        v = veri_ca(acik=False)
        self.assertNotIn("claude_api", v.platformlar)
        self.assertNotIn("claude_api", v.havuzlar)
        v2 = O.veri71()
        self.assertNotIn("claude_api", v2.platformlar)

    def test_acikken_claude_katalogu_aynen_yansir(self):
        v = veri_ca()
        p = v.platformlar["claude_api"]
        k = v.platformlar["claude"]
        self.assertEqual(p["yol"], "claude-api")
        self.assertEqual({e["kimlik"] for e in p["erisim"]}, {e["kimlik"] for e in k["erisim"]})
        for e in p["erisim"]:
            kaynak = next(x for x in k["erisim"] if x["kimlik"] == e["kimlik"])
            self.assertEqual((e["eforlar"], e["takma"]), (kaynak["eforlar"], kaynak["takma"]))
            self.assertEqual((e["havuz"], e["yol"]), ("claude_api", "claude-api"))
        h = v.havuzlar["claude_api"]
        self.assertEqual(h["okuyucu"], "claude_api_defter")
        self.assertEqual(v.K_p("claude_api", "ay")[0], 200.0)
        self.assertEqual(v.platform_host(p, "claude_api"), "claude-code")        # aynı sağlayıcı: host sayılır

    def test_fable_hicbir_yolda_yansimaz(self):
        def d(x):
            x["platformlar"]["platformlar"]["claude"]["erisim"]["claude-fable-5-2"] = {
                "slug": "claude-fable-5-2", "eforlar": ["high"], "havuz": "claude_max", "takma": "fable"}
            x["kullanici-kurallari"]["yasak"] = {"saglayici_hat": [], "takma_ad": []}      # yasak listesi boş olsa da
        v = veri_ca(degistir=d)
        self.assertNotIn("claude-fable-5-2", {e["kimlik"] for e in v.platformlar["claude_api"]["erisim"]})

    def test_yasak_hat_yansimaz(self):
        def d(x):
            x["kullanici-kurallari"]["yasak"] = {"saglayici_hat": ["anthropic/haiku"], "takma_ad": []}
        v = veri_ca(degistir=d)
        self.assertNotIn("claude-haiku-5-5", {e["kimlik"] for e in v.platformlar["claude_api"]["erisim"]})

    def test_ham_veri_degismez_ve_diske_yazilmaz(self):
        v = veri_ca()
        once = json.dumps(v.platformlar_ham, sort_keys=True)
        v.platformlar
        v.havuzlar
        self.assertEqual(json.dumps(v.platformlar_ham, sort_keys=True), once)
        self.assertNotIn("claude_api", v.platformlar_ham["platformlar"])

    def test_kullanicinin_kendi_kaydi_turetilenin_onune_gecer(self):
        def d(x):
            x["platformlar"]["platformlar"]["claude_api"] = {"ad": "elle", "tur": "cli", "ucret": "abonelik",
                                                             "durum": "kapali", "isci_yolu": "claude-api", "erisim": {}}
        v = veri_ca(degistir=d)
        self.assertEqual(v.platformlar["claude_api"]["durum"], "kapali")

    def test_kaynak_platform_yoksa_turetilmez(self):
        def d(x):
            x["platformlar"]["platformlar"].pop("claude")
        v = veri_ca(degistir=d)
        self.assertNotIn("claude_api", v.platformlar)


class KotaOkuma(Temel):
    AD = {"codex": lambda: None, "agy": lambda: None, "bedava": lambda *x: (None, None)}

    def oku(self, v, simdi=S):
        return kota.oku(v, simdi, onbellek=False, yaz=False, claude="hafta=80,5s=80", adaptor=dict(self.AD))

    def test_ok_pencere_kalan_ve_sifirlama(self):
        v = veri_ca()
        C.harcama_ekle(C.ayar(v), 50, "i:1", "ok", "m", S)
        h = self.oku(v)["havuzlar"]["claude_api"]
        self.assertEqual(h["durum"], "ok")
        self.assertAlmostEqual(h["pencereler"]["ay"]["kalan"], 0.75)
        self.assertEqual(h["pencereler"]["ay"]["sifirlama"], "2026-12-01T00:00:00+00:00")
        self.assertTrue(any("tahmin" in n for n in h["notlar"]))
        self.assertNotIn(SAHTE_ANAHTAR, json.dumps(h))

    def test_anahtar_yoksa_ya_da_kapaliysa_havuz_kapali(self):
        v = veri_ca()
        with mock.patch.object(C, "anahtar_oku", lambda: None):
            h = self.oku(v)["havuzlar"]["claude_api"]
        self.assertEqual(h["durum"], "kapali")
        self.assertIn("anahtar yok", h["notlar"][0])
        self.assertNotIn("claude_api", self.oku(veri_ca(acik=False))["havuzlar"])

    def test_kilit_havuzu_kapatir_sonra_acar(self):
        v = veri_ca()
        a = C.ayar(v)
        C.kilitle(a, "kredi_bitti", S)
        self.assertEqual(self.oku(v, S + timedelta(hours=1))["havuzlar"]["claude_api"]["durum"], "kapali")
        self.assertEqual(self.oku(v, S + timedelta(hours=25))["havuzlar"]["claude_api"]["durum"], "ok")

    def test_kota_satiri_ork_kota_ve_plan(self):
        v = veri_ca(anahtar_bitis_tarihi=(S.date() + timedelta(days=3)).isoformat())
        C.harcama_ekle(C.ayar(v), 56.8, "i:1", "ok", "m", S)
        satir = C.durum_satiri(v, S)
        self.assertIn("Claude API kredisi: ≈$143.20 kalan / $200 (tahmin)", satir)
        self.assertIn("dönem sonu 2026-12-01", satir)           # S = 2026-11-15, döngü günü 1
        self.assertIn("anahtar: var", satir)
        self.assertIn("UYARI", satir)
        with mock.patch.object(C, "anahtar_oku", lambda: None):
            self.assertIn("anahtar: yok", C.durum_satiri(v, S))

    def test_servis_anligi_varken_claude_api_kendi_okuyucusuyla_okunur(self):
        v = veri_ca()
        gecici = Path(tempfile.mkdtemp(prefix="ork-servis-"))
        self.addCleanup(shutil.rmtree, gecici, ignore_errors=True)
        servis = {"sema": 1, "yazan": "rust-servis", "zaman": S.isoformat(), "havuzlar": {
            "codex_plus": O.kota71()["havuzlar"]["codex_plus"], "agy_gemini": O.kota71()["havuzlar"]["agy_gemini"],
            "agy_claude_gpt": O.kota71()["havuzlar"]["agy_claude_gpt"], "agy_argon": O.kota71()["havuzlar"]["agy_argon"],
            "bedava": O.kota71()["havuzlar"]["bedava"]}}
        yol = gecici / "orkestra-uyum.json"
        yol.write_text(json.dumps(servis), encoding="utf-8")
        a = kota.oku(v, S, servis_yolu=str(yol), onbellek=False, yaz=False, claude="hafta=80,5s=80",
                     adaptor=dict(self.AD))
        self.assertEqual(a["yazan"], "rust-servis")
        self.assertEqual(a["havuzlar"]["claude_api"]["durum"], "ok")
        self.assertAlmostEqual(a["havuzlar"]["claude_api"]["pencereler"]["ay"]["kalan"], 1.0)

    def test_onbellekli_anlikta_claude_api_kaydi_defterden_tazelenir(self):
        v = veri_ca()
        a = C.ayar(v)
        eski = kota.oku(v, S, onbellek=False, yaz=False, claude="hafta=80,5s=80", adaptor=dict(self.AD))
        self.assertEqual(eski["havuzlar"]["claude_api"]["durum"], "ok")
        yol = kota.anlik_yolu()
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(json.dumps(eski), encoding="utf-8")                 # önbellekteki anlık: havuz "ok"
        self.addCleanup(lambda: yol.exists() and yol.unlink())
        C.kilitle(a, "kredi_bitti", S)                                      # anlıktan SONRA kilit
        taze = kota.oku(v, S + timedelta(minutes=1), onbellek=True, yaz=False, claude="hafta=80,5s=80",
                        adaptor=dict(self.AD))
        self.assertTrue(taze.get("onbellek"))
        self.assertEqual(taze["havuzlar"]["claude_api"]["durum"], "kapali")

    def test_kota_komutu_satiri_yalniz_kural_varsa_basar(self):
        for tamam, beklenen in ((veri_ca(), True), (veri_ca(acik=False), True), (O.veri71(), False)):
            with self.subTest(beklenen=beklenen, kural=C.ayar_var_mi(tamam)):
                with mock.patch("ork.kota.Veri.yukle", return_value=tamam),                         mock.patch("ork.kota.oku", return_value={"havuzlar": {}, "notlar": [], "zaman": S.isoformat()}):
                    cikti = io.StringIO()
                    with redirect_stdout(cikti):
                        kota.main([])
                self.assertEqual("Claude API kredisi:" in cikti.getvalue(), beklenen)


class SecimSirasi(Temel):
    ISTEK_YAZIM = {"sinif": "normal", "alan": "yazim", "alt_alan": "rapor", "veri": "genel", "boyut": "orta",
                   "yalniz_havuz": ["claude_max", "claude_api"]}
    ISTEK_KOD = {"sinif": "kod", "alan": "kod", "alt_alan": "gunluk", "veri": "genel", "boyut": "orta"}

    def sec(self, v, istek, k=None, durum=None, **ek):
        return secici.sec(dict(istek, **ek), v, k or kota_ca(), durum or {}, S)

    def test_claude_secilince_api_once_gelir_model_ayni_kalir(self):
        acik = self.sec(veri_ca(), self.ISTEK_YAZIM)
        kapali = self.sec(veri_ca(acik=False), self.ISTEK_YAZIM, O.kota71())
        self.assertEqual((acik["secim"]["yol"], acik["secim"]["havuz"]), ("claude-api", "claude_api"))
        self.assertEqual((kapali["secim"]["yol"], kapali["secim"]["havuz"]), ("claude-agent", "claude_max"))
        for k in ("rol", "efor", "kimlik"):                              # Q ve model kararı değişmez; yalnız yol
            self.assertEqual(acik["secim"][k], kapali["secim"][k], k)
        self.assertLess(acik["secim"]["katman"], 3)

    def test_claude_olmayan_secim_degismez(self):
        acik = self.sec(veri_ca(), self.ISTEK_KOD)
        kapali = self.sec(veri_ca(acik=False), self.ISTEK_KOD, O.kota71())
        self.assertNotIn(acik["secim"]["yol"], ("claude-api", "claude-agent"))
        self.assertEqual(acik["secim"]["id"], kapali["secim"]["id"])

    def test_anahtar_yoksa_abonelik(self):
        k = kota_ca(durum="kapali")
        r = self.sec(veri_ca(), self.ISTEK_YAZIM, k)
        self.assertEqual(r["secim"]["yol"], "claude-agent")
        self.assertIn("claude_api", " ".join(r["elenen"]))

    def test_kredi_tukendi_abonelik(self):
        for kalan in (0.0, 0.005):
            with self.subTest(kalan=kalan):
                r = self.sec(veri_ca(), self.ISTEK_YAZIM, kota_ca(kalan=kalan))
                self.assertEqual(r["secim"]["yol"], "claude-agent")
                self.assertTrue(any("sığmıyor" in v for k, v in r["elenen"].items() if "claude_api" in k))

    def test_taban_kurali_api_havuzuna_da_uygulanir(self):
        def d(x):
            x["kullanici-kurallari"]["tabanlar"]["claude_api"] = {"ay": 0.5}
        r = self.sec(veri_ca(degistir=d), self.ISTEK_YAZIM, kota_ca(kalan=0.45))
        self.assertEqual(r["secim"]["yol"], "claude-agent")
        r2 = self.sec(veri_ca(degistir=d), self.ISTEK_YAZIM, kota_ca(kalan=0.8))
        self.assertEqual(r2["secim"]["yol"], "claude-api")

    def test_fable_asla_api_adayi_degil(self):
        v = veri_ca()
        r = self.sec(v, self.ISTEK_YAZIM, zorla="fable")
        self.assertNotEqual((r.get("secim") or {}).get("yol"), "claude-api")
        self.assertIn(r["durum"], ("hata",))
        adaylar, _ = secici.adaylari_uret(secici.istek_hazirla(dict(self.ISTEK_YAZIM, host="claude-code"), v), v, {}, S)
        self.assertFalse([a for a in adaylar if "fable" in a["kimlik"]])

    def test_duzenleme_ve_metin_disi_girdi_abonelikte_kalir(self):
        r = self.sec(veri_ca(), self.ISTEK_YAZIM, duzenleme=True)
        self.assertEqual(r["secim"]["yol"], "claude-agent")
        self.assertTrue(any("düzenleme" in v for v in r["elenen"].values()))
        r2 = self.sec(veri_ca(), self.ISTEK_YAZIM, kipler=["metin", "pdf"])
        self.assertNotEqual(r2["secim"]["yol"], "claude-api")

    def test_codex_host_api_yolunu_kullanmaz(self):
        r = self.sec(veri_ca(), self.ISTEK_YAZIM, host="codex")
        self.assertNotEqual((r.get("secim") or {}).get("yol"), "claude-api")

    def test_saglik_verisi_host_saglayici_sayilir_baska_saglayici_degil(self):
        r = self.sec(veri_ca(), dict(self.ISTEK_KOD, veri="saglik"))
        self.assertEqual(r["secim"]["yol"], "claude-api")                # aynı Anthropic sağlayıcısı: host sayılır
        self.assertNotIn("gizlilik", " ".join(v for k, v in r["elenen"].items() if "claude_api" in k))
        self.assertTrue(any("host dışı sağlayıcıya" in v for v in r["elenen"].values()))      # Codex/Gemini yine elenir

    def test_cagri_komutu_ve_abonelik_yedegi_ayni_model(self):
        r = self.sec(veri_ca(), self.ISTEK_YAZIM)
        c = r["cagri"]
        self.assertEqual(c["yol"], "claude-api")
        self.assertIn("claude-api calistir", c["komut"])
        self.assertIn(f"--kimlik {c['model']}", c["komut"])
        self.assertIn("--veri genel", c["komut"])
        y = c["abonelik_yedek"]
        self.assertEqual((y["yol"], y["takma"], y["efor"]), ("claude-agent", r["secim"]["rol"], r["secim"]["efor"]))
        self.assertIn(f"model={r['secim']['rol']}", y["komut"])
        self.assertIn(f"effort={r['secim']['efor']}", y["komut"])
        self.assertIn("çıkış 6", c["yurut"])
        self.assertNotIn(SAHTE_ANAHTAR, json.dumps(r, default=str))

    def test_hafif_kalan_dusukken_ucuz_modele_gecmez_abonelige_gider(self):
        # kalan çok düşük: aynı kalite kümesindeki iş API'ye sığmaz; seçim model değiştirmez (yalnız yol): abonelik
        k = kota_ca(kalan=0.004)          # ≈ $0.8
        r = self.sec(veri_ca(), self.ISTEK_YAZIM, k)
        self.assertEqual(r["secim"]["yol"], "claude-agent")
        self.assertEqual(r["secim"]["rol"], "sonnet")

    def test_kullan_ya_da_kaybet_claude_tempo_yuksekken_api_yine_onde(self):
        # Claude'un fazlası yanmak üzere (ρ_C yüksek): dış GERİDE havuzlar Claude'un arkasına kayar ama claude_api kaymaz
        k = kota_ca(claude=(0.9, 0.9), oran={"claude_max": 0.02})
        r = self.sec(veri_ca(), self.ISTEK_YAZIM, k)
        self.assertEqual(r["secim"]["yol"], "claude-api")

    def test_zorla_claude_api_once_abonelik_sonra(self):
        istek = {"sinif": "normal", "alan": "yazim", "alt_alan": "rapor", "veri": "genel"}
        agy_yok = kota_ca()
        agy_yok["havuzlar"]["agy_claude_gpt"] = {"durum": "kapali", "pencereler": {}, "notlar": []}   # agy'nin Sonnet'i yok
        r = self.sec(veri_ca(), istek, agy_yok, zorla="sonnet:high")
        self.assertEqual((r["secim"]["yol"], r["secim"]["rol"]), ("claude-api", "sonnet"))
        kapali = kota_ca(durum="kapali")
        kapali["havuzlar"]["agy_claude_gpt"] = {"durum": "kapali", "pencereler": {}, "notlar": []}
        r2 = self.sec(veri_ca(), istek, kapali, zorla="sonnet:high")
        self.assertEqual((r2["secim"]["yol"], r2["secim"]["rol"]), ("claude-agent", "sonnet"))

    def test_plan_parcalari_api_yoluna_gider_ve_kredi_rezerve_edilir(self):
        plan = {"is_id": "p", "parcalar": [dict(id=f"p{n}", brief="Rapor yaz", cikti=f"o{n}.md", **self.ISTEK_YAZIM)
                                            for n in range(3)]}
        r = secici.plan_sec(plan, veri_ca(), kota_ca(), {}, S)
        isler = r["suru_plani"]["isler"]
        self.assertEqual(len(isler), 3)
        for o in isler:
            h = o["hedef"]
            self.assertEqual((h["yol"], h["havuz"]), ("claude-api", "claude_api"))
            self.assertGreater(h["pay_tahmin_usd"], 0)
            self.assertEqual(h["takma"], "sonnet")
        self.assertFalse(r["claude_isleri"])
        # kredi parçalar arasında rezerve edilir: kalan yalnız ilk parçaya yetiyorsa diğerleri aboneliğe
        tek = isler[0]["hedef"]["pay_tahmin_usd"]
        dar = kota_ca(kalan=tek * 1.5 / 200)          # aylık 200 USD: kalan ≈ 1,5 parça
        r2 = secici.plan_sec(plan, veri_ca(), dar, {}, S)
        self.assertEqual(len(r2["suru_plani"]["isler"]), 1)
        self.assertEqual(len(r2["claude_isleri"]), 2)

    def test_hafta_plani_havuzu_gosterir(self):
        p = secici.hafta_plani(veri_ca(), kota_ca(), {}, S)
        self.assertIn("claude_api", {x["havuz"] for x in p["havuzlar"]})
        x = next(x for x in p["havuzlar"] if x["havuz"] == "claude_api")
        self.assertIn(x["durum"], ("ÖNDE", "GERİDE"))
        self.assertIn("claude_api", p["sira"])
        self.assertLess(p["sira"].index("claude_api"), p["sira"].index("claude_max"))


class Yurutme(Temel):
    def test_basarili_cagri_defteri_gunceller_anahtar_cocuk_ortaminda(self):
        tas = SahteClaude([(0, sonuc_json("Cevap metni", 0.04), "")])
        r = self.yurut(tas)
        self.assertEqual(r["durum"], "ok")
        self.assertEqual(r["_metin"], "Cevap metni")
        self.assertAlmostEqual(r["maliyet_usd"], 0.04)
        self.assertEqual(r["tok"], {"giris": 120, "cikis": 30})
        c = tas.cagrilar[0]
        self.assertEqual(c["stdin"], "Genel bir soru: iki artı iki kaç?")
        self.assertEqual(c["env"]["ANTHROPIC_API_KEY"], SAHTE_ANAHTAR)
        self.assertNotIn(SAHTE_ANAHTAR, " ".join(c["argv"]))
        self.assertIn("--bare", c["argv"])
        self.assertNotIn("ANTHROPIC_API_KEY", os.environ)                # üst süreç ortamı değişmez
        a = C.ayar(veri_ca())
        self.assertAlmostEqual(C.durum(veri_ca(), S)["harcama"], 0.04)
        self.assertEqual(C.is_durumu("is1:p1", S, a)["durum"], "ok")
        self.assertFalse(Path(c["cwd"]).exists())                       # geçici çalışma dizini silindi

    def test_kredi_bitti_kilitler_abonelige_duser_tekrar_denemez(self):
        tas = SahteClaude([(1, hata_json("Your credit balance is too low to access the Anthropic API. Please go to Plans & "
                                         "Billing to upgrade or purchase credits.", 400), "")])
        r = self.yurut(tas)
        self.assertEqual(r["durum"], "abonelik_gerek")
        self.assertEqual(r["hata_sinifi_ham"], "kredi_bitti")
        self.assertEqual(len(tas.cagrilar), 1)
        d = C.durum(veri_ca(), S)
        self.assertIsNotNone(d["kilit"])
        self.assertFalse(d["kullanilabilir"])
        self.assertEqual(C.is_durumu("is1:p1", S)["durum"], "abonelik")
        # havuz kapalı: sonraki iş API'ye hiç gitmez
        tas2 = SahteClaude()
        r2 = self.yurut(tas2, anahtar="is1:p2")
        self.assertEqual(r2["durum"], "abonelik_gerek")
        self.assertEqual(tas2.cagrilar, [])

    def test_429_retry_after_uyar_sonra_basarir_kilit_yok(self):
        tas = SahteClaude([(1, hata_json("API Error: 429 rate_limit_error. retry-after: 7", 429), ""),
                           (0, sonuc_json("Sonunda", 0.01), "")])
        saat = SahteSaat()
        r = C.is_yurut(veri_ca(), tas, saat, self.istek(), simdi=S)
        self.assertEqual(r["durum"], "ok")
        self.assertEqual(saat.uykular, [7.0])
        self.assertEqual(r["deneme"], 2)
        self.assertIsNone(C.durum(veri_ca(), S)["kilit"])

    def test_429_tukenirse_yalniz_o_is_abonelige_kilit_yok(self):
        tas = SahteClaude([(1, hata_json("429 rate_limit_error", 429), "")])
        saat = SahteSaat()
        r = C.is_yurut(veri_ca(), tas, saat, self.istek(), simdi=S)
        self.assertEqual(r["durum"], "abonelik_gerek")
        self.assertEqual(len(tas.cagrilar), 3)                           # ilk + 2 yeniden deneme
        self.assertEqual(len(saat.uykular), 2)
        d = C.durum(veri_ca(), S)
        self.assertIsNone(d["kilit"])                                    # sonraki iş yine API'yi dener
        self.assertTrue(d["kullanilabilir"])
        tas2 = SahteClaude([(0, sonuc_json("ok"), "")])
        self.assertEqual(self.yurut(tas2, anahtar="is1:p9")["durum"], "ok")

    def test_529_ve_ag_hatasi_yeniden_dener_kilitlemez(self):
        for cikti in ((1, hata_json("overloaded_error", 529), ""), (1, "", "getaddrinfo ENOTFOUND api.anthropic.com")):
            with self.subTest(cikti=cikti[2] or cikti[1][:20]):
                tas = SahteClaude([cikti, (0, sonuc_json("kurtarıldı"), "")])
                r = C.is_yurut(veri_ca(), tas, SahteSaat(), self.istek(anahtar=f"k:{id(cikti)}"), simdi=S)
                self.assertEqual(r["durum"], "ok")
                self.assertIsNone(C.durum(veri_ca(), S)["kilit"])

    def test_anahtar_gecersiz_kilitler(self):
        tas = SahteClaude([(1, hata_json("invalid x-api-key authentication_error", 401), "")])
        r = self.yurut(tas)
        self.assertEqual(r["durum"], "abonelik_gerek")
        self.assertEqual(C.durum(veri_ca(), S)["kilit"]["neden"], "anahtar")

    def test_zaman_asimi_tahmini_harcar_yeniden_denemez(self):
        tas = SahteClaude([(124, "", "timeout")])
        r = self.yurut(tas, tahmin_usd=0.7)
        self.assertEqual(r["durum"], "abonelik_gerek")
        self.assertEqual(len(tas.cagrilar), 1)
        self.assertAlmostEqual(C.durum(veri_ca(), S)["harcama"], 0.7)

    def test_butce_asildi_ucret_yazilir_kismi_cikti_atilir(self):
        tas = SahteClaude([(1, hata_json("yarım metin", None, alt="error_max_budget_usd", usd=1.5), "")])
        r = self.yurut(tas)
        self.assertEqual(r["durum"], "abonelik_gerek")
        self.assertNotIn("_metin", r)                                    # kısmi çıktı atıldı
        self.assertAlmostEqual(C.durum(veri_ca(), S)["harcama"], 1.5)
        self.assertIsNone(C.durum(veri_ca(), S)["kilit"])

    def test_hata_yanitindaki_kismi_metin_doner_mu_hayir(self):
        tas = SahteClaude([(1, hata_json("API Error: 500 Internal server error", 500, usd=0.02), "")])
        r = C.is_yurut(veri_ca(), tas, SahteSaat(), self.istek(), simdi=S)
        self.assertEqual(r["durum"], "abonelik_gerek")
        self.assertNotIn("_metin", r)

    def test_ayni_is_iki_kez_ucretlenmez(self):
        tas = SahteClaude([(0, sonuc_json("a", 0.1), "")])
        gecici = Path(tempfile.mkdtemp(prefix="ork-cikti-"))
        self.addCleanup(shutil.rmtree, gecici, ignore_errors=True)
        cikti = gecici / "c.md"
        self.assertEqual(self.yurut(tas, cikti=str(cikti))["durum"], "ok")
        cikti.write_text("önceki çıktı", encoding="utf-8")
        r2 = self.yurut(tas, cikti=str(cikti))
        self.assertEqual(r2["durum"], "ok")
        self.assertEqual(len(tas.cagrilar), 1)                           # ikinci çağrı yok
        self.assertAlmostEqual(C.durum(veri_ca(), S)["harcama"], 0.1)
        # çıktı yoksa (geçersiz/silinmiş) yeniden çalışabilir
        cikti.unlink()
        self.assertEqual(self.yurut(tas, cikti=str(cikti))["durum"], "ok")
        self.assertEqual(len(tas.cagrilar), 2)

    def test_abonelik_isaretli_is_api_ye_geri_donmez(self):
        a = C.ayar(veri_ca())
        C.is_isaretle(a, "is1:p1", "abonelik", "m", S)
        tas = SahteClaude()
        r = self.yurut(tas)
        self.assertEqual(r["durum"], "abonelik_gerek")
        self.assertIn("ikinci kez ücretlenmez", r["neden"])
        self.assertEqual(tas.cagrilar, [])

    def test_kredi_yetersizse_cagri_yok(self):
        v = veri_ca()
        C.defter_esitle(C.ayar(v), kalan=1.0, simdi=S)
        tas = SahteClaude()
        r = C.is_yurut(v, tas, SahteSaat(), self.istek(tahmin_usd=2.0), simdi=S)
        self.assertEqual(r["durum"], "abonelik_gerek")
        self.assertIn("kredi yetersiz", r["neden"])
        self.assertEqual(tas.cagrilar, [])

    def test_dusuk_kalan_guvenlik_payi(self):
        v = veri_ca()
        C.defter_esitle(C.ayar(v), kalan=2.0, simdi=S)                   # < $3 eşik
        tas = SahteClaude()
        r = C.is_yurut(v, tas, SahteSaat(), self.istek(tahmin_usd=1.5), simdi=S)       # sığar ama güvenli pay yok
        self.assertEqual(r["durum"], "abonelik_gerek")
        self.assertIn("düşük", r["neden"])
        self.assertEqual(tas.cagrilar, [])
        r2 = C.is_yurut(v, SahteClaude(), SahteSaat(), self.istek(tahmin_usd=0.5, anahtar="x:2"), simdi=S)
        self.assertEqual(r2["durum"], "ok")

    def test_butce_kalani_ve_tahmin_carpanini_asmaz(self):
        v = veri_ca()
        C.defter_esitle(C.ayar(v), kalan=4.0, simdi=S)
        tas = SahteClaude([(0, sonuc_json("x", 0.0), "")])
        C.is_yurut(v, tas, SahteSaat(), self.istek(tahmin_usd=1.0), simdi=S)
        argv = tas.cagrilar[0]["argv"]
        self.assertEqual(argv[argv.index("--max-budget-usd") + 1], "3.00")     # 1.0 × 3, kalan 4 altında
        tas2 = SahteClaude([(0, sonuc_json("x", 0.0), "")])
        C.is_yurut(v, tas2, SahteSaat(), self.istek(tahmin_usd=3.0, anahtar="x:3"), simdi=S)
        argv = tas2.cagrilar[0]["argv"]
        self.assertEqual(argv[argv.index("--max-budget-usd") + 1], "4.00")     # 9 → kalan 4 ile sınırlı

    def test_bare_bayragi_yoksa_abonelik_cagri_yok(self):
        tas = SahteClaude(yardim=HELP.replace("--bare", "--bar"))
        r = self.yurut(tas)
        self.assertEqual(r["durum"], "abonelik_gerek")
        self.assertIn("--bare", r["neden"])
        self.assertEqual(tas.cagrilar, [])

    def test_help_okunamazsa_cagri_yok(self):
        class Bozuk(SahteClaude):
            def surec(self, argv, stdin, zaman_asimi, cwd=None, env=None):
                return (1, "", "boom") if "--help" in argv else super().surec(argv, stdin, zaman_asimi, cwd, env)
        tas = Bozuk()
        self.assertEqual(self.yurut(tas)["durum"], "abonelik_gerek")
        self.assertEqual(tas.cagrilar, [])

    def test_bos_cikti_abonelige_duser_ucret_yazilir(self):
        tas = SahteClaude([(0, sonuc_json("   ", 0.03), "")])
        r = self.yurut(tas)
        self.assertEqual(r["durum"], "abonelik_gerek")
        self.assertAlmostEqual(C.durum(veri_ca(), S)["harcama"], 0.03)

    def test_anahtar_hicbir_yere_sizmaz(self):
        sizdirir = SahteClaude([(1, hata_json(f"401 invalid x-api-key {SAHTE_ANAHTAR}", 401),
                                 f"stderr: Authorization: Bearer {SAHTE_ANAHTAR} sk-" + "ant-" + "baska-ABCDEFGH12345")])
        r = self.yurut(sizdirir)
        self.assertEqual(r["durum"], "abonelik_gerek")
        tum = json.dumps(r, ensure_ascii=False, default=str)
        for ad in ("claude_api_defter*", "olc.jsonl", "durum.json", "kota-*"):
            for dosya in Path(O.GECICI).glob(ad):
                if dosya.is_file() and dosya.stat().st_size < 5_000_000:
                    tum += dosya.read_text(encoding="utf-8", errors="replace")
        self.assertNotIn(SAHTE_ANAHTAR, tum)
        self.assertNotIn("sk-" + "ant-", tum)

    def test_esanli_isler_kredi_rezervi_asilmaz(self):
        v = veri_ca()
        C.defter_esitle(C.ayar(v), kalan=7.0, simdi=S)
        bekle = threading.Event()
        giren = []

        def yavas():
            giren.append(1)
            bekle.wait(2)
            return 0, sonuc_json("a", 0.5), ""
        tas = SahteClaude([yavas])
        sonuc = {}

        def is_(ad):
            sonuc[ad] = C.is_yurut(v, tas, SahteSaat(), self.istek(tahmin_usd=2.0, anahtar=f"e:{ad}"), simdi=S)
        t1 = threading.Thread(target=is_, args=("a",))
        t1.start()
        for _ in range(200):
            if giren:
                break
            threading.Event().wait(0.01)
        # ilk işin bütçesi (6.00) rezerve: kalan 7 - 6 = 1 < 2 -> ikinci iş abonelik
        t2 = threading.Thread(target=is_, args=("b",))
        t2.start()
        t2.join(3)
        self.assertEqual(sonuc["b"]["durum"], "abonelik_gerek")
        bekle.set()
        t1.join(3)
        self.assertEqual(sonuc["a"]["durum"], "ok")
        self.assertAlmostEqual(C.rezerv_toplam(), 0.0)


class KosucuEntegrasyon(Temel):
    def _kos(self, isler, tas, veri=None, **k):
        ks = suru.Kosucu({"is_id": "ent", "isler": isler}, veri or veri_ca(), tasiyici=tas, saat=SahteSaat(),
                         olc_yaz=k.pop("olc_yaz", False), durum_yaz=False, **k)
        return ks

    def _oge(self, id_, brief="Genel bir soru: iki artı iki kaç?", model="claude-sonnet-5-5", **ek):
        return dict({"id": id_, "brief": brief, "veri": "genel", "sinif": "normal", "alan": "genel", "boyut": "kucuk",
                     "hedef": {"yol": "claude-api", "platform": "claude_api", "havuz": "claude_api", "model": model,
                               "kimlik": model, "efor": "high", "takma": "sonnet"}}, **ek)

    def test_basarili_parca_cikti_yazar_sayac_ok(self):
        d = Path(tempfile.mkdtemp(prefix="ork-ent-"))
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        tas = SahteClaude([(0, sonuc_json("ÖZET: tamam\nAyrıntı", 0.02), "")])
        oz = self._kos([self._oge("a", cikti=str(d / "a.md"))], tas).calistir()
        self.assertEqual(oz["isler"][0]["durum"], "ok")
        self.assertEqual((d / "a.md").read_text(encoding="utf-8"), "ÖZET: tamam\nAyrıntı")
        self.assertEqual(oz["sayac"]["ok"], 1)
        self.assertNotIn("abonelik_gerek", oz["sayac"])
        self.assertEqual(oz["claude_isleri"], [])
        self.assertEqual(tas.cagrilar[0]["env"]["ANTHROPIC_API_KEY"], SAHTE_ANAHTAR)

    def test_abonelik_gerek_agent_satiriyla_doner(self):
        tas = SahteClaude([(1, hata_json("Your credit balance is too low to access the Anthropic API", 400), "")])
        d = Path(tempfile.mkdtemp(prefix="ork-ent-"))
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        oz = self._kos([self._oge("a", cikti=str(d / "a.md")), self._oge("b", cikti=str(d / "b.md"))], tas,
                       paralel=1).calistir()
        durumlar = {x["id"]: x["durum"] for x in oz["isler"]}
        self.assertEqual(durumlar, {"a": "abonelik_gerek", "b": "abonelik_gerek"})
        self.assertEqual(oz["sayac"]["abonelik_gerek"], 2)
        self.assertEqual(len(oz["claude_isleri"]), 2)
        cl = oz["claude_isleri"][0]
        self.assertIn("model=sonnet", cl["cagri"])
        self.assertIn("effort=high", cl["cagri"])
        self.assertEqual(cl["kaynak"], "claude-api")
        self.assertEqual(len(tas.cagrilar), 1)                           # ikinci iş kilit yüzünden API'ye gitmedi
        self.assertEqual(list(d.iterdir()), [])                          # kısmi/boş çıktı yazılmadı
        sema = json.loads((O.KOK / "data" / "sema" / "suru-ozet.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(sema_dogrula(oz, sema), [])
        self.assertLessEqual(len(json.dumps(oz, ensure_ascii=False).encode()), suru.OZET_TAVAN)

    def test_oy_ve_aday_yargic_desenlerinde_kredi_yoksa_abonelik_gerek_doner(self):
        d = Path(tempfile.mkdtemp(prefix="ork-ent-"))
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        for desen, ek in (("oy", {"cevap_deseni": r"CEVAP:\s*(\S+)"}),
                          ("aday_yargic", {"dogrulama": {"tur": "test", "komut": ["python", "-c", "x", "{cikti}"]}})):
            with self.subTest(desen=desen), mock.patch.object(C, "anahtar_oku", lambda: None):
                oz = self._kos([self._oge("a", desen=desen, cikti=str(d / f"{desen}.md"), **ek)],
                               SahteClaude()).calistir()
                self.assertEqual(oz["isler"][0]["durum"], "abonelik_gerek")
                self.assertEqual(oz["sayac"]["abonelik_gerek"], 1)
                self.assertEqual(len(oz["claude_isleri"]), 1)
                self.assertIn("model=sonnet", oz["claude_isleri"][0]["cagri"])
        self.assertEqual(list(d.iterdir()), [])

    def test_havuz_kapaliyken_engel_degil_abonelik(self):
        with mock.patch.object(C, "anahtar_oku", lambda: None):
            oz = self._kos([self._oge("a")], SahteClaude()).calistir()
        self.assertEqual(oz["isler"][0]["durum"], "abonelik_gerek")
        self.assertIn("anahtar yok", oz["isler"][0]["ozet"])

    def test_kural_kapaliyken_de_abonelik_engel_degil(self):
        oz = self._kos([self._oge("a")], SahteClaude(), veri=veri_ca(acik=False)).calistir()
        self.assertEqual(oz["isler"][0]["durum"], "abonelik_gerek")

    def test_fable_hedefi_engellenir_abonelik_sayilmaz(self):
        oge = self._oge("f", model="claude-fable-5-2")
        oge["hedef"]["takma"] = "fable"
        tas = SahteClaude()
        oz = self._kos([oge], tas).calistir()
        self.assertEqual(oz["isler"][0]["durum"], "engel")
        self.assertEqual(tas.cagrilar, [])

    def test_gizlilik_taramasi_anahtari_gonderimden_once_durdurur(self):
        tas = SahteClaude()
        with mock.patch.dict(os.environ, {C.ANAHTAR_ENV: SAHTE_ANAHTAR}):
            oz = self._kos([self._oge("g", brief=f"Şu anahtarı kullan: {SAHTE_ANAHTAR}")], tas).calistir()
        self.assertEqual(oz["isler"][0]["durum"], "engel")
        self.assertEqual(tas.cagrilar, [])
        self.assertNotIn(SAHTE_ANAHTAR, json.dumps(oz, ensure_ascii=False))

    def test_saglik_verisi_onaysiz_gider_host_saglayici(self):
        tas = SahteClaude()
        oge = self._oge("s")
        oge["veri"] = "saglik"
        oz = self._kos([oge], tas).calistir()
        self.assertEqual(oz["isler"][0]["durum"], "ok")                  # aynı Anthropic sağlayıcısı: dış onay gerekmez
        self.assertEqual(len(tas.cagrilar), 1)

    def test_kuru_kipte_istek_yok(self):
        tas = SahteClaude()
        oz = self._kos([self._oge("k")], tas, kuru=True).calistir()
        self.assertEqual(oz["isler"][0]["durum"], "ok")
        self.assertEqual(tas.cagrilar, [])
        self.assertFalse(C.defter_yolu().exists())

    def test_olc_kaydi_gercek_maliyeti_yazar(self):
        olc = araclar.olc_yolu()
        once = olc.read_text(encoding="utf-8") if olc.exists() else ""
        tas = SahteClaude([(0, sonuc_json("tamam", 0.0375), "")])
        self._kos([self._oge("o")], tas, olc_yaz=True).calistir()
        yeni = olc.read_text(encoding="utf-8")[len(once):].strip().splitlines()
        k = json.loads(yeni[-1])
        self.assertEqual((k["havuz"], k["model"], k["durum"]), ("claude_api", "claude-sonnet-5-5", "ok"))
        self.assertAlmostEqual(k["maliyet_usd_e"], 0.0375)
        self.assertEqual(k["aile"], "anthropic")

    def test_paralel_tavan_esanli_api_isi_sinirlar(self):
        anlik, en_cok = [0], [0]
        kilit = threading.Lock()

        def yanit():
            with kilit:
                anlik[0] += 1
                en_cok[0] = max(en_cok[0], anlik[0])
            threading.Event().wait(0.05)
            with kilit:
                anlik[0] -= 1
            return 0, sonuc_json("ok", 0.01), ""
        tas = SahteClaude([yanit])
        v = veri_ca(paralel=2)
        isler = [self._oge(f"j{n}") for n in range(8)]
        oz = self._kos(isler, tas, veri=v, paralel=8).calistir()
        self.assertEqual(oz["sayac"]["ok"], 8)
        self.assertLessEqual(en_cok[0], 2)

    def test_abonelik_gerek_devamda_api_ye_donmez(self):
        tas = SahteClaude([(1, hata_json("Your credit balance is too low to access the Anthropic API", 400), "")])
        self._kos([self._oge("a")], tas, paralel=1).calistir()
        a = C.ayar(veri_ca())
        C.kilit_ac(a)                                                    # kilit açılsa bile iş aboneliğe işaretli
        tas2 = SahteClaude()
        oz = self._kos([self._oge("a")], tas2).calistir()
        self.assertEqual(oz["isler"][0]["durum"], "abonelik_gerek")
        self.assertEqual(tas2.cagrilar, [])

    def test_dalga_ve_secim_planlari_claude_api_yolunu_taniyor(self):
        self.assertIn("claude-api", suru.DIS_YOLLAR)
        self.assertIn("claude-api", secici.DIS_YOLLAR)


class Denetim(Temel):
    def test_temiz_kurulumda_uyari_yok(self):
        self.assertEqual(C.denetle(veri_ca(), S, ortam={}), [])
        self.assertEqual(C.denetle(O.veri71(), S, ortam={}), [])

    def test_kuresel_anahtar_adi_uyarisi(self):
        u = C.denetle(O.veri71(), S, ortam={"ANTHROPIC_API_KEY": "kuresel-degerx"})
        self.assertEqual(len(u), 1)
        self.assertIn("interaktif Claude Code API faturasına geçer", u[0])
        self.assertIn(C.ANAHTAR_ENV, u[0])
        self.assertNotIn("kuresel-degerx", u[0])
        u2 = C.denetle(O.veri71(), S, ortam={"ANTHROPIC_AUTH_TOKEN": "t-123456789"})
        self.assertIn("ANTHROPIC_AUTH_TOKEN", u2[0])

    def test_acik_ama_anahtar_yok(self):
        with mock.patch.object(C, "anahtar_oku", lambda: None):
            u = C.denetle(veri_ca(), S, ortam={})
        self.assertTrue(any("açık ama anahtar yok" in x for x in u), u)

    def test_acik_ama_ikili_yok_ve_anahtar_bitisi_ve_defter_bozuk_ve_ayar(self):
        v = veri_ca(anahtar_bitis_tarihi=(S.date() + timedelta(days=2)).isoformat(), dongu_baslangic_gunu=99)
        C.defter_yolu().write_text("[1,2", encoding="utf-8")
        with mock.patch.object(C, "ikili_bul", lambda a=None, **k: None):
            u = " | ".join(C.denetle(v, S, ortam={}))
        for parca in ("claude ikilisi bulunamadı", "anahtar bitişine 2 gün", "defter bozuk", "dongu_baslangic_gunu"):
            self.assertIn(parca, u)

    def test_kilitliyse_uyari(self):
        v = veri_ca()
        C.kilitle(C.ayar(v), "kredi_bitti", S)
        self.assertTrue(any("kilitli" in x for x in C.denetle(v, S + timedelta(hours=1), ortam={})))

    def test_denetim_uyarilari_anahtar_icermez(self):
        with mock.patch.dict(os.environ, {C.ANAHTAR_ENV: SAHTE_ANAHTAR}):
            u = " ".join(C.denetle(veri_ca(anahtar_bitis_tarihi=S.date().isoformat()), S, ortam={}))
        self.assertNotIn(SAHTE_ANAHTAR, u)


class Komutlar(Temel):
    def _ork(self, *argv):
        import ork as _ork_paket  # noqa: F401
        import importlib.util
        spec = importlib.util.spec_from_file_location("ork_giris", O.KOK / "scripts" / "ork.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        cikti = io.StringIO()
        with redirect_stdout(cikti):
            kod = mod.main(list(argv))
        return kod, cikti.getvalue()

    def test_durum_komutu_json_anahtar_degeri_yok(self):
        with mock.patch("ork.veri.Veri.yukle", return_value=veri_ca()):
            kod, cikti = self._ork("claude-api", "durum", "--json")
        self.assertEqual(kod, 0)
        d = json.loads(cikti)
        self.assertEqual(d["anahtar"], "var")
        self.assertTrue(d["kullanilabilir"])
        self.assertNotIn(SAHTE_ANAHTAR, cikti)

    def test_defter_komutu_konsol_bakiyesine_esitler(self):
        with mock.patch("ork.veri.Veri.yukle", return_value=veri_ca()):
            kod, cikti = self._ork("claude-api", "defter", "--kalan", "150.5")
        self.assertEqual(kod, 0)
        self.assertAlmostEqual(C.durum(veri_ca(), datetime.now(timezone.utc))["kalan"], 150.5)
        with mock.patch("ork.veri.Veri.yukle", return_value=veri_ca()):
            self.assertEqual(self._ork("claude-api", "defter")[0], 2)

    def test_calistir_abonelik_gerekirse_cikis_6(self):
        gecici = Path(tempfile.mkdtemp(prefix="ork-cmd-"))
        self.addCleanup(shutil.rmtree, gecici, ignore_errors=True)
        brief = gecici / "b.md"
        brief.write_text("Genel soru", encoding="utf-8")
        tas = SahteClaude([(1, hata_json("Your credit balance is too low to access the Anthropic API", 400), "")])
        with mock.patch("ork.veri.Veri.yukle", return_value=veri_ca()), mock.patch.object(suru, "Tasiyici", lambda: tas), \
                mock.patch("ork.kota.oku", return_value=kota_ca()):
            kod, cikti = self._ork("claude-api", "calistir", "--kimlik", "claude-sonnet-5-5", "--efor", "high",
                                   "--brief", str(brief), "--veri", "genel", "--is-id", "tek1")
        self.assertEqual(kod, C.CIKIS_ABONELIK)
        oz = json.loads(cikti.strip().splitlines()[-1])
        self.assertEqual(oz["isler"][0]["durum"], "abonelik_gerek")
        self.assertIn("Agent(", oz["claude_isleri"][0]["cagri"])

    def test_calistir_basarili_cikis_0(self):
        gecici = Path(tempfile.mkdtemp(prefix="ork-cmd-"))
        self.addCleanup(shutil.rmtree, gecici, ignore_errors=True)
        brief = gecici / "b.md"
        brief.write_text("Genel soru", encoding="utf-8")
        tas = SahteClaude([(0, sonuc_json("Yanıt", 0.01), "")])
        with mock.patch("ork.veri.Veri.yukle", return_value=veri_ca()), mock.patch.object(suru, "Tasiyici", lambda: tas), \
                mock.patch("ork.kota.oku", return_value=kota_ca()):
            kod, cikti = self._ork("claude-api", "calistir", "--kimlik", "claude-sonnet-5-5", "--brief", str(brief),
                                   "--cikti", str(gecici / "o.md"), "--veri", "genel", "--is-id", "tek2")
        self.assertEqual(kod, 0)
        self.assertEqual((gecici / "o.md").read_text(encoding="utf-8"), "Yanıt")

    def test_ork_sec_kota_ve_plan_satiri(self):
        v = veri_ca()
        with mock.patch("ork.veri.Veri.yukle", return_value=v), mock.patch("ork.kota.oku", return_value=kota_ca()):
            kod, cikti = self._ork("plan", "--kuru")
        self.assertIn("Claude API kredisi:", cikti)

    def test_kontrol_uyarilari_cikis_kodunu_bozmaz(self):
        self.assertEqual(C.denetle(O.veri71(), S, ortam={"ANTHROPIC_API_KEY": "kuresel-degerx"})[0][:10], "claude_api")


class Belgeler(unittest.TestCase):
    def test_platform_notlari_bolumu_ve_adimlar(self):
        t = (O.KOK / "references" / "platform-notlari.md").read_text(encoding="utf-8")
        self.assertIn("Claude API kredisi (claude_api)", t)
        for parca in ("Faturalama", "API kredisi", "ORKESTRA_CLAUDE_API_KEY", "credit balance is too low", "acik",
                      "--max-turns", "Konsol"):
            self.assertIn(parca, t, parca)

    def test_skill_md_tek_satir_ve_sinir(self):
        t = (O.KOK / "SKILL.md").read_bytes().replace(b"\r\n", b"\n")
        self.assertLessEqual(len(t), 12000)
        self.assertIn(b"claude_api", t)

    def test_belge_ve_kodda_anahtar_degeri_yok(self):
        for yol in ("references/platform-notlari.md", "references/algoritma.md", "SKILL.md", "scripts/ork/claude_api.py",
                    "data/kullanici-kurallari.ornek.json"):
            t = (O.KOK / yol).read_text(encoding="utf-8")
            self.assertFalse(__import__("re").search(r"sk-ant-[A-Za-z0-9_-]{8,}", t), yol)
            self.assertFalse(araclar.tara(t), yol)


if __name__ == "__main__":
    unittest.main()
