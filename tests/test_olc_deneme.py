"""olc kaydında deneme ve kapı alanları (Orkestra yeniden tasarım planı 2026-12-13, F2; bulgu H5).

H5: olc.jsonl'da 526 kayıt vardı, 301'i hataydı; kapı ya da doğrulama alanı yoktu, boş yanıt "ok" yazılabiliyordu ve
geri bildirim döngüsü (durum.basari) bu yüzden çalışmıyordu. Bu testler yeni alanların (is_turu, brif_duzeyi, deneme,
ilk_deneme_kabul, kapi, dogrulama, yukseltme_nedeni) şemada, `ork olc kaydet`te ve sürü çalıştırıcısının otomatik
kaydında yer aldığını; boş yanıtın "ok" olamadığını; durum.basari'nın bu alanlardan hesaplandığını ve bozuk kalibrasyon
verisinde boş sözlük döndüğünü (fail-closed) denetler. Eski kayıtlar geriye uyumludur (gerçek olc.jsonl yalnız okunur).
Ağ ve model yok."""
import json
import os
import unittest

import _ortak as O
from ork import araclar, secici, suru
from ork import veri as V
from ork.veri import durum_dizini, sema_dogrula

YENI_ALANLAR = ("is_turu", "brif_duzeyi", "deneme", "ilk_deneme_kabul", "kapi", "dogrulama", "yukseltme_nedeni")
SAHTE_ANAHTAR = "sentetik-anahtar-0000"


def _sema():
    return json.loads((O.KOK / "data" / "sema" / "olc-kayit.schema.json").read_text(encoding="utf-8"))


def _temel(**ek):
    return dict({"zaman": "2026-12-13T10:00:00+00:00", "is_id": "t", "sinif": "basit", "alan": "arastirma",
                 "model": "claude-haiku-5-5", "efor": "high", "havuz": "claude_max", "aile": "anthropic",
                 "durum": "ok"}, **ek)


def _olc_satirlari():
    yol = araclar.olc_yolu()
    if not yol.is_file():
        return []
    return [json.loads(x) for x in yol.read_text(encoding="utf-8").splitlines() if x.strip()]


class OlcTemizle(unittest.TestCase):
    def setUp(self):
        try:
            araclar.olc_yolu().unlink()
        except OSError:
            pass


class Sema(unittest.TestCase):
    def test_olc_deneme_yeni_alanlar_semada(self):
        s = _sema()
        for ad in YENI_ALANLAR:
            self.assertIn(ad, s["properties"], ad)
        iyi = _temel(is_turu="arastirma_toplama", brif_duzeyi="B3", deneme=1, ilk_deneme_kabul=True, kapi="gecti",
                     dogrulama={"tur": "kapi", "sonuc": "dogrulandi"}, yukseltme_nedeni=None)
        self.assertEqual(sema_dogrula({k: v for k, v in iyi.items() if v is not None}, s), [])
        for kotu in ({"kapi": "belki"}, {"brif_duzeyi": "B4"}, {"deneme": 0}, {"ilk_deneme_kabul": "evet"},
                     {"yukseltme_nedeni": "canim_istedi"}, {"dogrulama": {"sonuc": "olabilir"}},
                     {"is_turu": "Araştırma Toplama"}):
            self.assertTrue(sema_dogrula(_temel(**kotu), s), kotu)

    def test_olc_deneme_merdiven_nedenleri_plandaki_enum(self):
        enum = set(_sema()["properties"]["yukseltme_nedeni"]["enum"])
        for n in ("sema", "url_dogrulanamadi", "alinti_yok", "bitti_eksik", "celiski", "test_kirmizi", "bos", "butce"):
            self.assertIn(n, enum)


class OlcKaydet(OlcTemizle):
    def test_olc_deneme_yeni_alanlar_yazilir(self):
        k, h = araclar.olc_kaydet(_temel(is_turu="sayim_envanter", brif_duzeyi="B3", deneme=2, ilk_deneme_kabul=False,
                                         kapi="kaldi", yukseltme_nedeni="sema",
                                         dogrulama={"tur": "kapi", "sonuc": "curutuldu"}), O.veri())
        self.assertEqual(h, [])
        son = _olc_satirlari()[-1]
        for ad in YENI_ALANLAR:
            self.assertIn(ad, son, ad)
        self.assertEqual((son["deneme"], son["kapi"], son["yukseltme_nedeni"]), (2, "kaldi", "sema"))

    def test_olc_deneme_bos_yanit_ok_olamaz(self):
        for bos in ({"yukseltme_nedeni": "bos"}, {"yukseltme_nedeni": "bos", "cikis_tok": 0}):
            k, h = araclar.olc_kaydet(_temel(deneme=1, **bos), O.veri())
            self.assertEqual(h, [], bos)
            self.assertEqual(k["durum"], "hata", bos)
            self.assertEqual(k["yukseltme_nedeni"], "bos", bos)
            self.assertIs(k["ilk_deneme_kabul"], False, bos)
        self.assertTrue(all(x["durum"] == "hata" for x in _olc_satirlari()))

    def test_olc_deneme_agent_cikis_tok_sifir_bos_sayilmaz(self):
        """Agent aracı (claude-agent) yalnız toplam token bildirir; lider çıkışı 0 yazar. Bu boşluk kanıtı değildir
        (gerçek olc.jsonl'daki 12 Sonnet kaydı böyle): kayıt 'ok' kalır, başarı sayımına kanıtsız girmez."""
        k, h = araclar.olc_kaydet(_temel(yol="claude-agent", giris_tok=250000, cikis_tok=0, deneme=1), O.veri())
        self.assertEqual((h, k["durum"]), ([], "ok"))
        self.assertNotIn("yukseltme_nedeni", k)

    def test_olc_deneme_ilk_deneme_kabul_tutarli(self):
        """İkinci denemedeki kayıt 'ilk denemede kabul' olamaz; kapıdan kalan kayıt kabul olamaz."""
        for celiski in ({"deneme": 2, "ilk_deneme_kabul": True}, {"deneme": 1, "kapi": "kaldi", "ilk_deneme_kabul": True}):
            k, h = araclar.olc_kaydet(_temel(**celiski), O.veri())
            self.assertIs(k["ilk_deneme_kabul"], False, celiski)
        k, _ = araclar.olc_kaydet(_temel(deneme=1, kapi="gecti"), O.veri())
        self.assertIs(k["ilk_deneme_kabul"], True)               # kapıdan ilk denemede geçen: türetilir


class Basari(unittest.TestCase):
    def test_olc_deneme_basari_yeni_alanlardan(self):
        kay = [_temel(model="m1", kapi="gecti", deneme=1, ilk_deneme_kabul=True),
               _temel(model="m1", kapi="kaldi", deneme=1, ilk_deneme_kabul=False, yukseltme_nedeni="sema"),
               _temel(model="m1", durum="hata", yukseltme_nedeni="bos", deneme=1),
               _temel(model="m1", dogrulama={"tur": "model", "sonuc": "dogrulandi"}, deneme=1),
               _temel(model="m1", durum="hata", hata_sinifi="kapasite", yukseltme_nedeni="kapasite"),   # kalite değil
               _temel(model="m1"),                                                                    # kanıtsız: sayılmaz
               _temel(model="m2", dogrulayici={"sonuc": "dogrulandi"}),                              # eski biçim
               _temel(model="m2", dogrulayici={"sonuc": "curutuldu"}),
               _temel(model="m3", yol="claude-agent", cikis_tok=0)]          # Agent toplam token: kanıtsız 'ok'
        b = araclar.basari_hesapla(kay)
        self.assertEqual(b["m1"]["basit"], {"n": 4, "ok": 2})
        self.assertEqual(b["m2"]["basit"], {"n": 2, "ok": 1})
        self.assertNotIn("m3", b)

    def test_olc_deneme_bozuk_kalibrasyonda_bos_sozluk(self):
        iyi = [_temel(model="m1", kapi="gecti", deneme=1)]
        self.assertTrue(araclar.basari_hesapla(iyi))
        for bozuk in (iyi + [_temel(model="m1", deneme="iki", kapi="gecti")],
                      iyi + [_temel(model="m1", kapi="belki")],
                      iyi + ["bozuk satır"]):
            self.assertEqual(araclar.basari_hesapla(bozuk), {}, bozuk[-1])
        self.assertEqual(V.kalibrasyon_temiz({"m": {"basit": {"n": 3, "ok": 5}}}), {})
        self.assertEqual(V.kalibrasyon_temiz({"m": {"basit": {"n": "yirmi", "ok": 1}}}), {})
        self.assertEqual(V.kalibrasyon_temiz([1, 2]), {})
        temiz = {"m": {"basit": {"n": 3, "ok": 2}}}
        self.assertEqual(V.kalibrasyon_temiz(temiz), temiz)

    def test_olc_deneme_geri_bildirim_bozuk_basarida_eleme_yok(self):
        v = O.veri()
        iyi = {"basari": {"a": {"basit": {"n": 40, "ok": 39}}, "b": {"basit": {"n": 40, "ok": 10}}}}
        self.assertIn("b", secici.geri_bildirim_elenen(v, iyi, "basit"))
        bozuk = {"basari": {"a": {"basit": {"n": 40, "ok": 39}}, "b": {"basit": {"n": 40, "ok": 10}},
                            "c": {"basit": {"n": 5, "ok": 9}}}}
        self.assertEqual(secici.geri_bildirim_elenen(v, bozuk, "basit"), {})


class SuruOtomatikOlc(OlcTemizle):
    def setUp(self):
        super().setUp()
        os.environ["ORNEK_TEST_API_KEY"] = SAHTE_ANAHTAR
        try:
            (durum_dizini() / "durum.json").unlink()
        except OSError:
            pass

    def tearDown(self):
        os.environ.pop("ORNEK_TEST_API_KEY", None)

    def _kos(self, icerik, **oge_ek):
        import test_suru as TS
        tas = TS.SahteTasiyici(http={"deepseek-v4.1-flash": [(200, icerik)]})
        oge = TS._oge("p1", is_turu="arastirma_toplama", brif_duzeyi="B3", **oge_ek)
        ks = suru.Kosucu({"is_id": "olc-test", "isler": [oge]}, TS._veri(), tasiyici=tas, saat=TS.SahteSaat(),
                         olc_yaz=True, durum_yaz=False, dusus="yok")
        ks._ikili = lambda pid: "araci.exe"
        return ks.calistir()["isler"][0]

    def test_olc_deneme_suru_otomatik_yazar(self):
        s = self._kos("dört")
        self.assertEqual(s["durum"], "ok")
        kay = [x for x in _olc_satirlari() if x.get("is_id") == "olc-test"]
        self.assertEqual(len(kay), 1, kay)
        k = kay[0]
        self.assertEqual((k["durum"], k["deneme"], k["is_turu"], k["brif_duzeyi"], k["kapi"]),
                         ("ok", 1, "arastirma_toplama", "B3", "yok"))
        self.assertIsNone(k.get("ilk_deneme_kabul"))               # kapı yoksa kabul ölçülmedi (uydurulmaz)

    def test_olc_deneme_suru_bos_yanit_ok_degil(self):
        s = self._kos("   ")
        self.assertNotEqual(s["durum"], "ok")
        k = [x for x in _olc_satirlari() if x.get("is_id") == "olc-test"][-1]
        self.assertEqual((k["durum"], k["yukseltme_nedeni"], k["ilk_deneme_kabul"]), ("hata", "bos", False))

    def test_olc_deneme_suru_kapi_gecti_kaldi(self):
        import tempfile
        d = tempfile.mkdtemp(dir=durum_dizini())
        s = self._kos("dört", cikti=os.path.join(d, "a.txt"), gecerli={"min_bayt": 1})
        self.assertEqual(s["durum"], "ok")
        k = [x for x in _olc_satirlari() if x.get("is_id") == "olc-test"][-1]
        self.assertEqual((k["kapi"], k["ilk_deneme_kabul"]), ("gecti", True))
        s = self._kos("x", cikti=os.path.join(d, "b.txt"), gecerli={"min_bayt": 50})
        self.assertNotEqual(s["durum"], "ok")
        k = [x for x in _olc_satirlari() if x.get("is_id") == "olc-test"][-1]
        self.assertEqual((k["durum"], k["kapi"], k["ilk_deneme_kabul"], k["yukseltme_nedeni"]),
                         ("hata", "kaldi", False, "sema"))

    def test_m6_suru_kapi_sonucu_dogrulama_alanina_yazilmaz(self):
        """Codex M6: kapının kendi sonucu yalnız 'kapi' alanında; 'dogrulama' bağımsız doğrulamaya ayrılır."""
        import tempfile
        d = tempfile.mkdtemp(dir=durum_dizini())
        for ad, bayt, kapi in (("a.txt", 1, "gecti"), ("b.txt", 50, "kaldi")):
            self._kos("dört", cikti=os.path.join(d, ad), gecerli={"min_bayt": bayt})
            k = [x for x in _olc_satirlari() if x.get("is_id") == "olc-test"][-1]
            self.assertEqual(k["kapi"], kapi)
            self.assertIsNone(k.get("dogrulama"), k)


class CodexIncelemeBulgulari(OlcTemizle):
    """Codex incelemesi (2026-12-13) M6, M8, M11: kapı sonucu örneklem sayılmaz; kanıtsız kabul null; Codex dosyasındaki
    JSON null boş yanıttır."""

    def test_m6_kapi_sonucu_bagimsiz_orneklem_sayilmaz(self):
        from test_brif_gucu import HAIKU, SONNET, _kayit, _seri, _v
        kap = []
        for k in range(20):                                     # 20 biçim kontrolü: kapı kendi sonucunu dogrulama'ya yazar
            x = _kayit(HAIKU, "high", True, dakika=k)
            x["dogrulama"] = {"tur": ("sema", "kapi", "test")[k % 3], "sonuc": "dogrulandi"}
            kap.append(x)
        h = araclar.hucre_istatistik(kap)[f"{HAIKU}@high|arastirma_toplama|B3"]
        self.assertEqual((h["n"], h["ok"], h["orneklem"], h["kacak"]), (20, 20, 0, 0))
        r = araclar.brif_raporu(_v(acik=True), kap + _seri(SONNET, "medium", 18, 20, brif="B2", bas=100))
        self.assertEqual(r["terfi"], [])
        self.assertIn("örneklem doğrulaması yok", {x["hucre"]: x["neden"] for x in r["eksik"]}[
            f"{HAIKU}@high|arastirma_toplama|B3"])
        bag = [dict(x, dogrulama={"tur": tur, "sonuc": "dogrulandi"}) for x, tur in zip(kap, ("model", "ornek", "lider"))]
        h = araclar.hucre_istatistik(bag + kap[3:])[f"{HAIKU}@high|arastirma_toplama|B3"]
        self.assertEqual((h["orneklem"], h["kacak"]), (3, 0))          # bağımsız model/örnek/lider doğrulaması sayılır

    def test_m8_kanitsiz_ilk_deneme_kabul_null(self):
        k, h = araclar.olc_kaydet(_temel(deneme=1, ilk_deneme_kabul=True), O.veri())
        self.assertEqual(h, [])
        self.assertIn("ilk_deneme_kabul", k)
        self.assertIsNone(k["ilk_deneme_kabul"])
        k, _ = araclar.olc_kaydet(_temel(deneme=1, kapi="yok", ilk_deneme_kabul=True), O.veri())
        self.assertIsNone(k["ilk_deneme_kabul"])
        for kanit in ({"kapi": "gecti"}, {"dogrulama": {"tur": "model", "sonuc": "dogrulandi"}}):
            k, _ = araclar.olc_kaydet(_temel(deneme=1, ilk_deneme_kabul=True, **kanit), O.veri())
            self.assertIs(k["ilk_deneme_kabul"], True, kanit)
        self.assertEqual(araclar.hucre_istatistik([_temel(is_turu="arastirma_toplama", brif_duzeyi="B3", deneme=1,
                                                          ilk_deneme_kabul=None)]), {})

    def test_m8_cli_kanitsiz_kabul_ciktida_null(self):
        import contextlib
        import io
        b = io.StringIO()
        with contextlib.redirect_stdout(b):
            kod = araclar.olc_main(["kaydet", "--is", "t", "--sinif", "basit", "--alan", "arastirma", "--model",
                                    "claude-haiku-5-5", "--efor", "high", "--havuz", "claude_max", "--durum", "ok",
                                    "--deneme", "1", "--ilk-deneme-kabul", "evet", "--json"])
        self.assertEqual(kod, 0, b.getvalue())
        k = json.loads(b.getvalue())
        self.assertIn("ilk_deneme_kabul", k)
        self.assertIsNone(k["ilk_deneme_kabul"])
        self.assertIsNone(_olc_satirlari()[-1].get("ilk_deneme_kabul"))

    def test_m11_codex_dosyasi_json_null_bos_yanit(self):
        import tempfile
        import test_suru as TS
        d = tempfile.mkdtemp(dir=durum_dizini())
        for i, icerik in enumerate(("null", "  null \n", "", "   ")):
            with self.subTest(icerik=icerik):
                cik = os.path.join(d, f"c{i}.md")

                def surec(argv, stdin, yol=cik, metin=icerik):
                    with open(yol, "w", encoding="utf-8") as f:
                        f.write(metin)
                    return 0, "", ""
                oge = TS._oge(f"cx{i}", model="gpt-6.2-sol", yol="codex-exec", platform="codex", havuz="codex",
                              cikti=cik)
                ks = suru.Kosucu({"is_id": "olc-codex", "isler": [oge]}, V.Veri.yukle(),
                                 tasiyici=TS.SahteTasiyici(surec=surec), saat=TS.SahteSaat(), olc_yaz=True,
                                 durum_yaz=False, dusus="yok")
                ks._ikili = lambda pid: "araci.exe"
                s = ks._tek(oge, oge["brief"])                  # platform açıklığı ayrı: yanıt yolu doğrudan
                self.assertEqual((s["durum"], s.get("hata")), ("hata", "bos"))
                k = [x for x in _olc_satirlari() if x.get("parca_id") == f"cx{i}"][-1]
                self.assertEqual((k["durum"], k["yukseltme_nedeni"]), ("hata", "bos"))


class EskiKayitlar(unittest.TestCase):
    @unittest.skipUnless((O.KISISEL / "olc.jsonl").is_file(), "gerçek olc.jsonl yok")
    def test_olc_deneme_eski_kayitlar_geriye_uyumlu(self):
        """Gerçek olc.jsonl yalnız okunur: her satır yeni şemaya uyar; basari_hesapla çökmez."""
        s = _sema()
        kay, hatali = [], []
        with open(O.KISISEL / "olc.jsonl", encoding="utf-8") as f:
            for n, satir in enumerate(f, 1):
                if not satir.strip():
                    continue
                k = json.loads(satir)
                kay.append(k)
                if sema_dogrula(k, s):
                    hatali.append(n)
        self.assertTrue(kay)
        self.assertEqual(hatali, [])
        self.assertIsInstance(araclar.basari_hesapla(kay), dict)

    def test_olc_ozet_bos_dosyada_cokmez(self):
        try:
            araclar.olc_yolu().unlink()
        except OSError:
            pass
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(araclar.olc_main(["ozet", "--json"]), 0)


if __name__ == "__main__":
    unittest.main()
