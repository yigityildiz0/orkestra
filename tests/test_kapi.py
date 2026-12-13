"""Deterministik kabul kapısı (Orkestra yeniden tasarım planı 2026-12-13, F3; §7 test_kapi).

Kapı bilinen kusurlu örneği yakalamalı (brief-rehberi §4: yeni denetçiyi bilinen kusurla sına). Fikstürler gerçek
rapor kesitleri (R16, R17, R18, R12c; kişisel veri yok): kusurlu hâl kalır, düzeltilmiş hâl geçer. Ağ yok: --ag yolu
sahte getiriciyle sınanır; 403/429 doğrulanamadı sayılır (yükseltme sebebi değil)."""
import io
import json
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from contextlib import redirect_stdout
from pathlib import Path

import _ortak as O
from ork import kapi

F = O.FIKSTUR / "kapi"
# yalnız bu makinede varsa (kişisel çalışma klasörü; depoya yol yazılmaz)
R16_GERCEK = Path.home() / "Documents" / "Claude" / "Sistem Yenileme" / "Araştırma" / \
    "R16 Küçük Modellere Ayrıntılı Brif ile İş Verme.md"
R12C_BASLIKLAR = ("Sonuç", "Kararlar", "Yöntem ve sınırlar", "Belirsizlikler", "Kaynaklar")


def _oku(ad):
    return (F / ad).read_text(encoding="utf-8")


def _kurallar(r, sonuc="curutuldu"):
    return {b["kural"] for b in r["bulgular"] if b["sonuc"] == sonuc}


class ArastirmaKapisi(unittest.TestCase):
    def test_kapi_r16_willison_kaynaksiz_sayi_kalir(self):
        r = kapi.arastirma(_oku("r16-willison-kusurlu.md"))
        self.assertEqual(r["sonuc"], "curutuldu")
        self.assertIn("kaynaksiz_sayi", _kurallar(r))
        self.assertEqual(r["kapi"], "kaldi")
        self.assertEqual(r["yukseltme_nedeni"], "alinti_yok")

    def test_kapi_r16_willison_ilgisiz_url_ag_ile_kalir(self):
        """Biçim tamam ama alıntı açılan sayfada yok: ilgisiz URL (yalnız --ag ile görülür)."""
        metin = _oku("r16-willison-ag.md")
        self.assertEqual(kapi.arastirma(metin)["sonuc"], "dogrulandi")        # ağsız biçim denetimi geçer
        r = kapi.arastirma(metin, ag=True, veri="genel",
                           getir=lambda url: (200, "smevals: small model evals, no cost figure"))
        self.assertEqual(r["sonuc"], "curutuldu")
        self.assertIn("url_icerik", _kurallar(r))

    def test_kapi_r16_willison_duzeltilmis_gecer(self):
        r = kapi.arastirma(_oku("r16-willison-duzeltilmis.md"))
        self.assertEqual(r["sonuc"], "dogrulandi", r["bulgular"])
        self.assertEqual(r["kapi"], "gecti")
        r2 = kapi.arastirma(_oku("r16-willison-duzeltilmis.md"), ag=True, veri="genel",
                            getir=lambda url: (200, "<p>The whole   run cost 0,000011 $ in total.</p>"))
        self.assertEqual(r2["sonuc"], "dogrulandi", r2["bulgular"])

    def test_kapi_403_429_dogrulanamadi(self):
        for kod in (403, 429):
            r = kapi.arastirma(_oku("r16-willison-duzeltilmis.md"), ag=True, veri="genel",
                               getir=lambda url, k=kod: (k, ""))
            self.assertEqual(r["sonuc"], "dogrulanamadi", kod)
            self.assertEqual(r["kapi"], "dogrulanamadi")
            self.assertIsNone(r["yukseltme_nedeni"])                      # yükseltme sebebi değil
        r = kapi.arastirma(_oku("r16-willison-duzeltilmis.md"), ag=True, veri="genel", getir=lambda url: (404, ""))
        self.assertEqual(r["sonuc"], "curutuldu")

    def test_kapi_15_kat_taban_tutarsizligi(self):
        r = kapi.arastirma(_oku("r16-15-kat-kusurlu.md"))
        self.assertEqual(r["sonuc"], "curutuldu")
        self.assertIn("taban_tutarliligi", _kurallar(r))
        self.assertEqual(r["yukseltme_nedeni"], "celiski")
        r2 = kapi.arastirma(_oku("r16-15-kat-duzeltilmis.md"))
        self.assertEqual(r2["sonuc"], "dogrulandi", r2["bulgular"])

    def test_kapi_r18_aa_43_atfi(self):
        r = kapi.arastirma(_oku("r18-aa-43-kusurlu.md"))
        self.assertEqual(r["sonuc"], "curutuldu")
        self.assertIn("url_bicimi", _kurallar(r))                         # şemasız ikincil kaynak yolu
        self.assertTrue(_kurallar(r) & {"kaynaksiz_sayi", "alinti_yok"})
        r2 = kapi.arastirma(_oku("r18-aa-43-duzeltilmis.md"))
        self.assertEqual(r2["sonuc"], "dogrulandi", r2["bulgular"])

    def test_kapi_r18_eforsuz_yuzde(self):
        r = kapi.arastirma(_oku("r18-efor-kusurlu.md"))
        self.assertEqual(r["sonuc"], "curutuldu")
        self.assertIn("efor_etiketi", _kurallar(r))
        r2 = kapi.arastirma(_oku("r18-efor-duzeltilmis.md"))
        self.assertEqual(r2["sonuc"], "dogrulandi", r2["bulgular"])

    def test_kapi_sayi_alintida_yok(self):
        metin = ('- Haiku AA endeks 43 (max efor). Kaynak: https://ornek.org/aa "Intelligence Index 37" '
                 '(erişim 2026-12-13) [ÖLÇÜM]')
        r = kapi.arastirma(metin)
        self.assertIn("sayi_alinti", _kurallar(r))

    def test_kapi_r12c_aramasiz_bulunamadi(self):
        r = kapi.arastirma(_oku("r12c-bulunamadi-kusurlu.md"))
        self.assertEqual(r["sonuc"], "curutuldu")
        self.assertIn("bulunamadi_iki_yol", _kurallar(r))
        self.assertEqual(sum(1 for b in r["bulgular"] if b["kural"] == "bulunamadi_iki_yol"), 2)   # başlık sayılmaz
        r2 = kapi.arastirma(_oku("r12c-bulunamadi-duzeltilmis.md"))
        self.assertEqual(r2["sonuc"], "dogrulandi", r2["bulgular"])

    def test_kapi_r12c_eksik_sablon_basligi(self):
        r = kapi.arastirma(_oku("r12c-baslik-kusurlu.md"), basliklar=R12C_BASLIKLAR)
        self.assertEqual(r["sonuc"], "curutuldu")
        self.assertIn("sablon_basligi", _kurallar(r))
        self.assertIn("Kaynaklar", " ".join(b["mesaj"] for b in r["bulgular"]))
        r2 = kapi.arastirma(_oku("r12c-baslik-duzeltilmis.md"), basliklar=R12C_BASLIKLAR)
        self.assertEqual(r2["sonuc"], "dogrulandi", r2["bulgular"])

    def test_kapi_json_sablonu(self):
        """Araştırma modülünün JSON şablonu (brief-rehberi §6) da denetlenir."""
        iyi = {"iddia": "TB 4.0", "sayi": "%39,2", "url": "https://ornek.org/tb4", "alinti": "39.2%",
               "erisim": "2026-12-13", "etiket": "RESMİ", "efor": "max"}
        x = {"bulgular": [iyi], "bulunamayanlar": [{"ne": "OpenMontage", "arama_yollari": ["gh api 404"]}]}
        r = kapi.arastirma(json.dumps(x, ensure_ascii=False))
        self.assertEqual(_kurallar(r), {"bulunamadi_iki_yol"})
        x["bulunamayanlar"][0]["arama_yollari"].append("WebSearch: eşleşme yok")
        self.assertEqual(kapi.arastirma(json.dumps(x, ensure_ascii=False))["sonuc"], "dogrulandi")
        x["bulgular"].append(dict(iyi, alinti="", efor=""))
        self.assertTrue({"alinti_yok", "efor_etiketi"} <= _kurallar(kapi.arastirma(json.dumps(x, ensure_ascii=False))))

    def test_kapi_bos_cikti_kalir(self):
        r = kapi.arastirma("   \n")
        self.assertEqual((r["sonuc"], r["yukseltme_nedeni"]), ("curutuldu", "bos"))

    def test_kapi_saglik_verisinde_url_cekilmez(self):
        cagri = []

        def getir(url):
            cagri.append(url)
            return 200, ""
        r = kapi.arastirma(_oku("r16-willison-duzeltilmis.md"), ag=True, getir=getir, veri="saglik")
        self.assertEqual(cagri, [])
        self.assertTrue(any("ağ kapalı" in n for n in r["notlar"]))
        r2 = kapi.arastirma(_oku("r16-willison-duzeltilmis.md") + "\nHasta adı: Ayşe Yılmaz\n", ag=True,
                            getir=getir, veri="genel")             # genel beyanı da kişi desenini aşamaz
        self.assertEqual(cagri, [])

    @unittest.skipUnless(R16_GERCEK.exists(), "R16 raporu yok")
    def test_kapi_gercek_r16_kalir(self):
        r = kapi.arastirma(R16_GERCEK.read_text(encoding="utf-8"))
        self.assertEqual(r["sonuc"], "curutuldu")
        self.assertTrue({"taban_tutarliligi", "kaynaksiz_sayi"} <= _kurallar(r))


class SayimSemaKapsam(unittest.TestCase):
    def test_kapi_r17_23_depo_yanlis_sayim(self):
        r = kapi.sayim(json.loads(_oku("r17-sayim-kusurlu.json")))
        self.assertEqual(r["sonuc"], "curutuldu")
        self.assertIn("25", r["bulgular"][0]["mesaj"])
        self.assertEqual(kapi.sayim(json.loads(_oku("r17-sayim-duzeltilmis.json")))["sonuc"], "dogrulandi")

    def test_kapi_sayim_komutla_yeniden_uretir(self):
        komut = [sys.executable, "-I", "-c", "print(len(list(range(30))) - 5)"]
        self.assertEqual(kapi.sayim([{"ad": "depo", "iddia": 23, "komut": komut}])["sonuc"], "curutuldu")
        self.assertEqual(kapi.sayim([{"ad": "depo", "iddia": 25, "komut": komut}])["sonuc"], "dogrulandi")
        bozuk = [sys.executable, "-I", "-c", "import sys; sys.exit(3)"]
        self.assertEqual(kapi.sayim([{"ad": "depo", "iddia": 25, "komut": bozuk}])["sonuc"], "dogrulanamadi")
        self.assertEqual(kapi.sayim([{"ad": "x", "iddia": 1, "ifade": "__import__('os')"}])["sonuc"],
                         "dogrulanamadi")                                      # yalnız aritmetik

    def test_kapi_sema(self):
        sema = json.loads((O.KOK / "data" / "sema" / "brief-donus.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(kapi.sema_kapisi(_oku("sema-cikti.json"), sema)["sonuc"], "dogrulandi")
        r = kapi.sema_kapisi(_oku("sema-cikti-bozuk.json"), sema)
        self.assertEqual((r["sonuc"], r["yukseltme_nedeni"]), ("curutuldu", "sema"))
        self.assertEqual(kapi.sema_kapisi("{bozuk", sema)["sonuc"], "curutuldu")

    def test_kapi_kapsam_dosya_listesi(self):
        self.assertEqual(kapi.kapsam(["src/*", "tests/test_a.py"], dosyalar=["src/a.py", "tests/test_a.py"])["sonuc"],
                         "dogrulandi")
        r = kapi.kapsam(["src/*"], dosyalar=["src/a.py", "README.md"])
        self.assertEqual(r["sonuc"], "curutuldu")
        self.assertIn("README.md", r["bulgular"][0]["mesaj"])

    def test_kapi_kapsam_git_diff(self):
        with tempfile.TemporaryDirectory() as d:
            def g(*a):
                subprocess.run(["git", "-C", d, *a], check=True, capture_output=True)
            try:
                g("init", "-q")
            except (OSError, subprocess.CalledProcessError):
                self.skipTest("git yok")
            g("config", "user.email", "kapi-testi")
            g("config", "user.name", "t")
            (Path(d) / "src").mkdir()
            (Path(d) / "src" / "a.py").write_text("1\n", encoding="utf-8")
            g("add", ".")
            g("commit", "-qm", "ilk")
            (Path(d) / "src" / "a.py").write_text("2\n", encoding="utf-8")
            self.assertEqual(kapi.kapsam(["src/*"], dizin=d)["sonuc"], "dogrulandi")
            (Path(d) / "disari.txt").write_text("x\n", encoding="utf-8")          # izlenmeyen yeni dosya da sayılır
            self.assertEqual(kapi.kapsam(["src/*"], dizin=d)["sonuc"], "curutuldu")
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(kapi.kapsam(["src/*"], dizin=d)["sonuc"], "dogrulanamadi")    # git deposu değil


class KapiCli(unittest.TestCase):
    def _kos(self, *argv):
        sys.path.insert(0, str(O.KOK / "scripts"))
        import ork as _paket  # noqa: F401
        from importlib import util
        spec = util.spec_from_file_location("ork_cli", O.KOK / "scripts" / "ork.py")
        m = util.module_from_spec(spec)
        spec.loader.exec_module(m)
        tampon = io.StringIO()
        with redirect_stdout(tampon):
            kod = m.main(list(argv))
        return kod, tampon.getvalue()

    def test_kapi_cli_cikis_kodlari(self):
        kod, cikti = self._kos("kapi", "--tur", "arastirma", "--dosya", str(F / "r18-efor-kusurlu.md"))
        self.assertEqual(kod, 1)
        self.assertIn("KAPI çürütüldü", cikti)
        kod, _ = self._kos("kapi", "--tur", "arastirma", "--dosya", str(F / "r18-efor-duzeltilmis.md"))
        self.assertEqual(kod, 0)
        kod, cikti = self._kos("kapi", "--tur", "sayim", "--spec", str(F / "r17-sayim-kusurlu.json"), "--json")
        self.assertEqual(kod, 1)
        self.assertEqual(json.loads(cikti)["kapi"], "kaldi")

    def test_kapi_kanitli_kaskad_dis_kanit_turleri(self):
        kk = json.loads((O.KOK / "data" / "siniflar.json").read_text(encoding="utf-8"))["kanitli_kaskad"]
        self.assertTrue({"kaynak_kapisi", "sayim_kapisi"} <= set(kk["dis_kanit"]))


class CodexBulgulari(unittest.TestCase):
    """Codex incelemesi (2026-12-13) K1, K2, K3, K12: tekrar üretimler kırmızıdan yeşile."""
    IYI = {"iddia": "TB 4.0", "sayi": "%39,2", "url": "https://ornek.org/tb4", "alinti": "39.2%",
           "erisim": "2026-12-13", "etiket": "RESMİ", "efor": "max"}

    @staticmethod
    def _kaydedici():
        cagri = []

        def getir(url):
            cagri.append(url)
            return 200, "39.2% the whole run cost 0,000011 $"
        return cagri, getir

    # K1: gizlilik taraması ham girdide; veri varsayılanı 'bilinmiyor'
    def test_k1_veri_verilmezse_url_cekilmez(self):
        cagri, getir = self._kaydedici()
        r = kapi.arastirma(_oku("r16-willison-duzeltilmis.md"), ag=True, getir=getir)
        self.assertEqual(cagri, [])
        self.assertTrue(any("bilinmiyor" in n for n in r["notlar"]), r["notlar"])

    def test_k1_json_acik_sorudaki_kayit_url_cekmeyi_durdurur(self):
        x = {"bulgular": [dict(self.IYI, url="https://ornek.org/tb4?hasta_no=12345")],
             "bulunamayanlar": [], "celiskiler": [], "acik_sorular": ["Hasta no: 12345 kimde?"]}
        cagri, getir = self._kaydedici()
        r = kapi.arastirma(json.dumps(x, ensure_ascii=True), ag=True, getir=getir, veri="genel")
        self.assertEqual(cagri, [])
        self.assertTrue(any("ağ kapalı" in n for n in r["notlar"]))

    def test_k1_url_sorgusundaki_kayit_no_url_cekmeyi_durdurur(self):
        x = {"bulgular": [dict(self.IYI, url="https://ornek.org/tb4?hasta_no=12345")]}
        cagri, getir = self._kaydedici()
        kapi.arastirma(json.dumps(x), ag=True, getir=getir, veri="genel")
        self.assertEqual(cagri, [])

    def test_k1_genel_ve_temiz_metinde_url_cekilir(self):
        cagri, getir = self._kaydedici()
        r = kapi.arastirma(json.dumps({"bulgular": [self.IYI]}), ag=True, getir=getir, veri="genel")
        self.assertEqual(cagri, ["https://ornek.org/tb4"])
        self.assertEqual(r["sonuc"], "dogrulandi", r["bulgular"])

    def test_k1_cli_veri_varsayilani_bilinmiyor(self):
        cagri, getir = self._kaydedici()
        with mock.patch.object(kapi, "getir_url", getir), redirect_stdout(io.StringIO()) as t:
            kod = kapi.main(["--tur", "arastirma", "--ag", "--dosya", str(F / "r16-willison-duzeltilmis.md")])
        self.assertEqual(cagri, [])
        self.assertIn("veri=bilinmiyor", t.getvalue())
        self.assertEqual(kod, 0)
        with mock.patch.object(kapi, "getir_url", getir), redirect_stdout(io.StringIO()):
            kapi.main(["--tur", "arastirma", "--ag", "--veri", "genel", "--dosya",
                       str(F / "r16-willison-duzeltilmis.md")])
        self.assertEqual(len(cagri), 1)

    # K2: denetlenecek öğe yoksa ya da yapı eksikse doğrulanamadı
    def test_k2_bos_ya_da_eksik_arastirma_dogrulanamadi(self):
        for girdi, beklenen in (('{"bulgular": []}', "denetlenecek öğe yok"), ('{"bulgular": [{}]}', "eksik alan"),
                                ("[]", "denetlenecek öğe yok"), ("# Rapor\n\nBu raporda olgu yok.\n",
                                                                 "denetlenecek öğe yok")):
            r = kapi.arastirma(girdi)
            self.assertEqual(r["sonuc"], "dogrulanamadi", girdi)
            self.assertNotEqual(r["kapi"], "gecti", girdi)
            self.assertIn(beklenen, " ".join(b["mesaj"] for b in r["bulgular"]), girdi)
        r = kapi.arastirma(json.dumps({"bulgular": [{k: v for k, v in self.IYI.items() if k != "url"}]}))
        self.assertEqual(r["sonuc"], "dogrulanamadi")
        self.assertIn("url", " ".join(b["mesaj"] for b in r["bulgular"]))

    def test_k2_bos_ya_da_eksik_sayim_dogrulanamadi(self):
        for girdi, beklenen in (([], "denetlenecek öğe yok"), ({"sayimlar": []}, "denetlenecek öğe yok"),
                                ([{"ad": "x", "ifade": "1+1"}], "iddia"), ([{"ad": "x", "iddia": 2}], "komut"),
                                ([{}], "eksik alan")):
            r = kapi.sayim(girdi)
            self.assertEqual(r["sonuc"], "dogrulanamadi", girdi)
            self.assertNotEqual(r["kapi"], "gecti", girdi)
            self.assertIn(beklenen, " ".join(b["mesaj"] for b in r["bulgular"]), girdi)

    def test_k2_cli_bos_sayim_cikis_5(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "spec.json"
            p.write_text("[]", encoding="utf-8")
            with redirect_stdout(io.StringIO()) as t:
                kod = kapi.main(["--tur", "sayim", "--spec", str(p)])
        self.assertEqual(kod, 5)
        self.assertIn("doğrulanamadı", t.getvalue())

    # K3: sayıyı içeren alıntı o iddianın URL'sindeki sayfada bulunmalı
    def test_k3_ilgisiz_ikinci_alinti_sayiyi_kurtarmaz(self):
        satir = ('- Ornek modelin maliyeti %40 düştü. Kaynak: https://ornek.org/a "maliyet %40 düştü" '
                 '"genel bakış sayfası" (erişim 2026-12-13) [ÖLÇÜM]')
        r = kapi.arastirma(satir, ag=True, veri="genel", getir=lambda url: (200, "<h1>Genel bakış sayfası</h1>"))
        self.assertEqual(r["sonuc"], "curutuldu", r["bulgular"])
        self.assertIn("url_icerik", _kurallar(r))
        r2 = kapi.arastirma(satir, ag=True, veri="genel",
                            getir=lambda url: (200, "Genel bakış sayfası. Maliyet %40 düştü."))
        self.assertEqual(r2["sonuc"], "dogrulandi", r2["bulgular"])

    def test_k3_json_bulgusunda_da_sayi_alintisi_aranir(self):
        x = {"bulgular": [dict(self.IYI, alinti="39.2%"), dict(self.IYI, iddia="TB 3.0", sayi="%55",
                                                                 alinti="Terminal-Bench 55%")]}
        r = kapi.arastirma(json.dumps(x, ensure_ascii=False), ag=True, veri="genel",
                           getir=lambda url: (200, "Terminal-Bench 4.0: 39.2%"))
        self.assertEqual(r["sonuc"], "curutuldu", r["bulgular"])

    # K12: sayım spec'i düz liste ya da {"sayimlar": [...]}; bozuk tipte istisna yok
    def test_k12_sayim_nesne_bicimi_kabul(self):
        x = {"sayimlar": [{"ad": "depo", "iddia": 25, "ifade": "30 - 5"}], "ogeler": [], "acik_sorular": []}
        self.assertEqual(kapi.sayim(x)["sonuc"], "dogrulandi")
        x["sayimlar"][0]["iddia"] = 23
        self.assertEqual(kapi.sayim(x)["sonuc"], "curutuldu")

    def test_k12_brif_sayim_sablonu_kapidan_gecer(self):
        from ork import araclar
        sablon = json.loads(araclar.IS_TURU_MODULLERI["sayim_envanter"]["sablon"])
        self.assertIn(kapi.sayim(sablon)["sonuc"], ("dogrulanamadi", "curutuldu"))   # yer tutucu: istisna yok
        oge = {"ad": "depo", "iddia": 3, "komut": [sys.executable, "-I", "-c", "print(3)"]}
        if isinstance(sablon, dict):
            anahtar = next(k for k, v in sablon.items() if isinstance(v, list) and v and isinstance(v[0], dict))
            sablon[anahtar] = [oge]
        else:
            sablon = [oge]
        self.assertEqual(kapi.sayim(sablon)["sonuc"], "dogrulandi")

    def test_k12_bozuk_tipler_istisnasiz_dogrulanamadi(self):
        for girdi in ("x", 5, None, {"foo": 1}, {"sayimlar": "x"}, [1, "a"],
                      [{"ad": "x", "iddia": "abc", "ifade": "1"}], [{"ad": "x", "iddia": True, "ifade": "1"}],
                      [{"ad": "x", "iddia": 1, "komut": "echo 1"}], [{"ad": "x", "iddia": 1, "ifade": "1",
                                                                    "tolerans": "çok"}]):
            self.assertEqual(kapi.sayim(girdi)["sonuc"], "dogrulanamadi", girdi)
        for girdi in ('{"bulgular": "x"}', '{"foo": 1}', '[1, 2]',
                      json.dumps({"bulgular": [self.IYI], "bulunamayanlar": "x"}),
                      json.dumps({"bulgular": [self.IYI], "bulunamayanlar": [{"ne": "a", "arama_yollari": "gh, web"}]}),
                      json.dumps({"bulgular": [self.IYI], "bulunamayanlar": ["a"]})):
            self.assertEqual(kapi.arastirma(girdi)["sonuc"], "dogrulanamadi", girdi)

    def test_k12_arastirma_duz_liste_kabul(self):
        self.assertEqual(kapi.arastirma(json.dumps([self.IYI]))["sonuc"], "dogrulandi")

    def test_k12_cli_nesne_ve_bozuk_spec(self):
        with tempfile.TemporaryDirectory() as d:
            iyi, bozuk = Path(d) / "iyi.json", Path(d) / "bozuk.json"
            iyi.write_text(json.dumps({"sayimlar": [{"ad": "d", "iddia": 25, "ifade": "30-5"}]}), encoding="utf-8")
            bozuk.write_text("5", encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(kapi.main(["--tur", "sayim", "--spec", str(iyi)]), 0)
                self.assertEqual(kapi.main(["--tur", "sayim", "--spec", str(bozuk)]), 5)


if __name__ == "__main__":
    unittest.main()
