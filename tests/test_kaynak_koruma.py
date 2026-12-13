"""Kaynak koruma (disk.py, surec.py, temizle.py, data/temizlik.json): her günlük ve dosya türü için tavan, `ork temizle`
(varsayılan kuru; yalnız Orkestra'nın kendi ürettikleri; yedek, kişisel kural, defter, platformlar ASLA), günde bir kez
ucuz otomatik rotasyon, bellek tavanı, alt süreç ağacının sonlanması ve tek kopya. Geçici dizinlerde; gerçek ~/.orkestra,
ağ ve model yok. Büyük sahte günlükler: 10 binlerce kayıt, birkaç MB."""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import _ortak as O  # noqa: F401  (yol ve ORKESTRA_DIR yalıtımı)
from ork import disk, kota, surec, temizle
from ork.veri import VeriHatasi, atomik_yaz, json_oku

GUN = 86400.0
# gerçek şimdi (komut satırı girişleri gerçek saati kullanır): dosya yaşları buna göre kurulur
SIMDI = datetime.now(timezone.utc).replace(microsecond=0)
SIMDI_TS = SIMDI.timestamp()


def _eskit(yol, gun):
    """Dosya ya da klasörün son yazım zamanını `gun` gün öncesine alır."""
    t = SIMDI_TS - gun * GUN
    os.utime(yol, (t, t))


def _yaz(yol, metin="x"):
    yol = Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(metin, encoding="utf-8")
    return yol


def _is_kaydi(kok, ad, durum, gun, pid=0, acilis=None):
    """`devam.IsKaydi`'nın yazdığı biçimde (atomik_yaz: iki boşluklu üst düzey anahtarlar) iş kaydı."""
    yol = Path(kok) / "is" / f"{ad}.json"
    atomik_yaz(yol, {"sema": 1, "is_id": ad, "durum": durum, "plan": {}, "pid": pid, "acilis": acilis,
                     "kalp": datetime.now(timezone.utc).isoformat(), "ogeler": {}, "notlar": []})
    _eskit(yol, gun)
    return yol


def _agac(kok):
    """Kök altındaki her dosyanın (göreli yol -> (bayt, mtime_ns)); kuru kipte hiçbir şeyin değişmediğini göstermek için."""
    out = {}
    for d, _, dosyalar in os.walk(kok):
        for ad in dosyalar:
            p = Path(d) / ad
            st = p.stat()
            out[p.relative_to(kok).as_posix()] = (st.st_size, st.st_mtime_ns)
    return out


def _sessiz(f, *a, **k):
    tampon = io.StringIO()
    with contextlib.redirect_stdout(tampon):
        kod = f(*a, **k)
    return kod, tampon.getvalue()


def _durum_dizini_kur(kok):
    """Gerçek bir durum dizininin her türünden dosya: silinecekler, korunacaklar, tanınmayanlar."""
    kok = Path(kok)
    # korunanlar: kişisel katman, defter, platformlar, durum, yerel model, alan notu
    for ad in ("kullanici-kurallari.json", "platformlar.json", "durum.json", "modeller.yerel.json", "olcum_baslangic.json",
               "Kullanıcı Gereksinim Defteri.md", "alanlar.md"):
        _eskit(_yaz(kok / ad, "{}"), 400)
    # tanınmayan (politikada yok): kullanıcının kendi dosyası
    _eskit(_yaz(kok / "benim-notlarim.txt", "dokunma"), 400)
    _eskit(_yaz(kok / "is" / "kullanici-notu.json", json.dumps({"baska": "yapi"})), 400)
    # iş kayıtları: 5 eski bitmiş (silinir), 2 yeni bitmiş (kalır), eski yarım (60 günü aşmadı: kalır)
    for i in range(5):
        _is_kaydi(kok, f"eski-bitmis-{i}", "bitti", 30 + i)
    for i in range(2):
        _is_kaydi(kok, f"yeni-bitmis-{i}", "bitti", 1 + i)
    _is_kaydi(kok, "yarim-taze", "suruyor", 20)
    _is_kaydi(kok, "yarim-cok-eski-olu", "suruyor", 90, pid=0)
    # canlı süreçli eski yarım iş: bu testin kendi süreci (pid + açılış zamanı doğru)
    from ork import devam
    _is_kaydi(kok, "yarim-eski-canli", "suruyor", 90, pid=os.getpid(), acilis=devam.acilis_zamani())
    # sürü özetleri: 3 eski (silinir), 1 yeni
    for i in range(3):
        _eskit(_yaz(kok / "suru" / f"e{i}-ozet.json", "{}"), 40)
    _eskit(_yaz(kok / "suru" / "yeni-ozet.json", "{}"), 1)
    # geçici ve bozuk kopya, önbellek
    _eskit(_yaz(kok / "is" / "x.json.1.2.tmp"), 3)
    _eskit(_yaz(kok / "taze.json.9.9.tmp"), 0)
    _eskit(_yaz(kok / "durum.json.bozuk"), 30)
    _eskit(_yaz(kok / "kota-anlik.json"), 30)
    _eskit(_yaz(kok / "kesif-anlik.json"), 1)
    # kilitler: sahibi ölü (silinir), sahibi canlı ve eski (kalır), taze (kalır)
    ol = subprocess.Popen([sys.executable, "-c", "pass"])
    ol.wait()
    _eskit(_yaz(kok / "kilit" / "olu.lock", str(ol.pid)), 2)
    _eskit(_yaz(kok / "kilit" / "canli.lock", str(os.getpid())), 2)
    _eskit(_yaz(kok / "kilit" / "taze.lock", str(ol.pid)), 0)
    # güncelleme yedekleri: 14 UTC zamanlı klasör (son 10 kalır), elle yedek ve adında 'yedek' geçenler asla
    for i in range(14):
        d = kok / "guncelle" / f"202611{10 + i:02d}T100000Z"
        _yaz(d / "kullanici-kurallari.json", "{}")
        _eskit(d, 25 - i)
    _yaz(kok / "guncelle" / "elle-yedek-1" / "kullanici-kurallari.json", "{}")
    _yaz(kok / "guncelle" / "20200101T000000Z-yedek" / "a.json", "{}")
    # araclar._yedekle ürünü yedek dosyaları: aynı asıl dosyadan 13 (son 10 kalır)
    for i in range(13):
        _eskit(_yaz(kok / f"kullanici-kurallari.json.bak-orkestra-20261101{120000 + i:06d}"), 10)
    # günlükler: olc tavanı 2 MB, burada 3 MB
    satir = json.dumps({"zaman": SIMDI.isoformat(), "x": "y" * 280}, ensure_ascii=False) + "\n"
    (kok / "olc.jsonl").write_text(satir * 10_000, encoding="utf-8")
    return kok


class JsonlTavan(unittest.TestCase):
    """Her günlük `azami_bayt`'ı (bir satırdan fazla) aşmaz; en yeni kayıtlar kalır; okuma belleği pencereyle sınırlı."""

    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d = Path(self.t.name)

    def tearDown(self):
        self.t.cleanup()

    def test_on_bin_kayit_tavanda_kalir(self):
        yol = self.d / "olc.jsonl"
        tavan = disk.tavan("olc.jsonl")["azami_bayt"]
        satir_bayt = 0
        for i in range(10_000):
            k = {"zaman": SIMDI.isoformat(), "sira": i, "pad": "z" * 380}
            disk.jsonl_ekle(yol, k)
            satir_bayt = max(satir_bayt, len(json.dumps(k)) + 1)
            self.assertLessEqual(yol.stat().st_size, tavan + satir_bayt)
        self.assertLess(yol.stat().st_size, tavan + satir_bayt)           # 4 MB yazıldı, 2 MB tavanda
        son = disk.jsonl_oku(yol)
        self.assertEqual(son[-1]["sira"], 9_999)                         # en yeni kalır
        self.assertGreater(son[0]["sira"], 0)                            # en eskiler gitti
        self.assertEqual([k["sira"] for k in son], sorted(k["sira"] for k in son))
        self.assertTrue(all(isinstance(k, dict) for k in son))           # her satır bütün JSON (yarım satır yok)
        self.assertFalse(list(self.d.glob("*.tmp")))                     # geçici dosya kalmadı

    def test_dort_gunlugun_tavani_politikadan_gelir(self):
        for ad in ("olc.jsonl", "kota-gecmis.jsonl", "agy-cagri.jsonl", "degisiklik-gunlugu.jsonl"):
            t = disk.tavan(ad)
            self.assertIsNotNone(t, ad)
            self.assertGreater(t["azami_bayt"], 0)
        self.assertIsNone(disk.tavan("baska.jsonl"))                     # tavansız günlüğe dokunulmaz

    def test_yas_ve_bozuk_satir(self):
        yol = self.d / "kota-gecmis.jsonl"
        eski = (SIMDI - timedelta(days=40)).isoformat()
        yeni = (SIMDI - timedelta(days=1)).isoformat()
        yol.write_bytes(b"\x00\x00bozuk\n" + (json.dumps({"zaman": eski, "k": 1}) + "\n").encode()
                        + (json.dumps({"zaman": yeni, "k": 2}) + "\n").encode() + b"{yarim")
        r = disk.jsonl_buda(yol, 1_000_000, azami_gun=14, simdi=SIMDI)
        self.assertTrue(r["degisti"])
        self.assertEqual([k["k"] for k in disk.jsonl_oku(yol)], [2])
        kuru = disk.jsonl_buda(yol, 10, azami_gun=14, simdi=SIMDI, kuru=True)    # kuru: yazmaz
        self.assertTrue(kuru["degisti"])
        self.assertEqual([k["k"] for k in disk.jsonl_oku(yol)], [2])

    def test_kuyruk_okuma_dosya_boyutundan_bagimsiz(self):
        yol = self.d / "buyuk.jsonl"
        satir = (json.dumps({"i": 0, "pad": "q" * 190}) + "\n").encode()
        with open(yol, "wb") as f:
            for i in range(60_000):                                       # ~12 MB
                f.write(satir.replace(b'"i": 0', f'"i": {i}'.encode()))
        self.assertGreater(yol.stat().st_size, 11 * 1024 * 1024)
        pencere = disk.okuma_ayari("jsonl_pencere_bayt")
        ham = disk.kuyruk_oku(yol)
        self.assertLessEqual(sum(len(s) + 1 for s in ham), pencere)      # en çok pencere kadar belleğe
        self.assertTrue(ham[-1].startswith('{"i": 59999'))
        self.assertTrue(all(s.startswith("{") and s.endswith("}") for s in ham))     # kesik ilk satır atıldı
        self.assertEqual(len(disk.jsonl_oku(yol, son=5)), 5)
        kucuk = disk.kuyruk_oku(yol, azami_bayt=1000)
        self.assertLessEqual(sum(len(s) + 1 for s in kucuk), 1000)
        self.assertEqual(disk.kuyruk_oku(self.d / "yok.jsonl"), [])

    def test_buyuk_json_belleğe_alinmaz(self):
        yol = self.d / "dev.json"
        with open(yol, "wb") as f:
            f.truncate(disk.okuma_ayari("json_azami_bayt") + 1)
        tamam, boyut = disk.json_boyut_kontrol(yol)
        self.assertFalse(tamam)
        self.assertGreater(boyut, 0)
        with self.assertRaises(VeriHatasi):
            json_oku(yol)
        kucuk = _yaz(self.d / "kucuk.json", '{"a": 1}')
        self.assertEqual(json_oku(kucuk), {"a": 1})

    def test_yazma_yarisi_satir_kaybetmez(self):
        yol = self.d / "agy-cagri.jsonl"
        bas = {"zaman": SIMDI.isoformat(), "n": 0, "pad": "p" * 100}
        disk.jsonl_ekle(yol, bas)
        for i in range(1, 300):
            disk.jsonl_ekle(yol, {"zaman": SIMDI.isoformat(), "n": i, "pad": "p" * 100})
        self.assertEqual([k["n"] for k in disk.jsonl_oku(yol)], list(range(300)))      # tavan altında hiçbiri atılmaz


class PolitikaSonCare(unittest.TestCase):
    """data/temizlik.json yok, bozuk ya da çok büyükse SON ÇARE tavanları geçerli; hiçbir sınır açık kalmaz."""

    def setUp(self):
        self.eski = os.environ.get("ORKESTRA_VERI")
        self.t = tempfile.TemporaryDirectory()

    def tearDown(self):
        if self.eski is None:
            os.environ.pop("ORKESTRA_VERI", None)
        else:
            os.environ["ORKESTRA_VERI"] = self.eski
        disk.politika(yeniden=True)
        self.t.cleanup()

    def _dene(self, icerik):
        os.environ["ORKESTRA_VERI"] = self.t.name
        p = Path(self.t.name) / "temizlik.json"
        if icerik is not None:
            p.write_bytes(icerik)
        elif p.exists():
            p.unlink()
        self.assertEqual(disk.politika(yeniden=True), {})
        self.assertEqual(disk.tavan("olc.jsonl"), dict(disk.SON_CARE_TAVAN["olc.jsonl"]))
        self.assertEqual(disk.okuma_ayari("jsonl_pencere_bayt"), disk.SON_CARE_OKUMA["jsonl_pencere_bayt"])

    def test_yok(self):
        self._dene(None)

    def test_bozuk(self):
        self._dene(b"{bozuk json")

    def test_dizi_ya_da_bos(self):
        self._dene(b"[1, 2]")

    def test_asiri_buyuk(self):
        self._dene(b" " * (1024 * 1024 + 10))

    def test_gercek_politika_gecerli(self):
        os.environ.pop("ORKESTRA_VERI", None)
        self.assertEqual(temizle.politika_denetle(), [])


class SahteEv:
    """USERPROFILE/HOME geçici bir klasöre yönlenir: ajan klasörü kuralları (~/.claude, ~/.codex) gerçek eve bakmasın."""

    def sahte_ev_kur(self, yol):
        self._ev_eski = {a: os.environ.get(a) for a in ("USERPROFILE", "HOME")}
        for a in ("USERPROFILE", "HOME"):
            os.environ[a] = str(yol)

    def sahte_ev_birak(self):
        for a, v in self._ev_eski.items():
            if v is None:
                os.environ.pop(a, None)
            else:
                os.environ[a] = v


class Temizle(SahteEv, unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.kok = _durum_dizini_kur(self.t.name)
        self.ev = Path(self.t.name) / "ev"                                # ajan klasörleri için sahte ev
        self.sahte_ev_kur(self.ev)

    def tearDown(self):
        self.sahte_ev_birak()
        self.t.cleanup()

    def _plan(self, **k):
        return temizle.plan_olustur(self.kok, simdi=SIMDI, ev=self.ev, **k)

    def _var(self, *yollar):
        return {y: (self.kok / y).exists() for y in yollar}

    def test_kuru_varsayilan_hicbir_sey_degistirmez(self):
        once = _agac(self.kok)
        kod, cikti = _sessiz(temizle.main, ["--dizin", str(self.kok)])
        self.assertEqual(kod, 0)
        self.assertEqual(_agac(self.kok), once)                           # tek bayt, tek zaman damgası değişmedi
        self.assertIn("kuru: hiçbir şey silinmedi", cikti)
        self.assertIn("TOPLAM silinecek", cikti)
        kod, cikti = _sessiz(temizle.main, ["--dizin", str(self.kok), "--kuru"])
        self.assertEqual(_agac(self.kok), once)

    def test_plan_neyi_ve_ne_kadar_sildigini_soyler(self):
        plan = self._plan()
        by = {k["ad"]: k for k in plan["kurallar"]}
        self.assertEqual(len(by["is-kaydi-bitmis"]["aday"]), 5)           # 14 günü aşan beş eski bitmiş iş
        self.assertEqual(by["is-kaydi-bitmis"]["kalan"], 2)
        self.assertEqual(len(by["suru-ozet"]["aday"]), 3)
        self.assertEqual({a["ad"] for a in by["gecici-dosya"]["aday"]}, {"x.json.1.2.tmp"})
        self.assertEqual({a["ad"] for a in by["bozuk-durum"]["aday"]}, {"durum.json.bozuk"})
        self.assertEqual({a["ad"] for a in by["onbellek"]["aday"]}, {"kota-anlik.json"})
        self.assertEqual({a["ad"] for a in by["yetim-kilit"]["aday"]}, {"olu.lock"})
        self.assertEqual(len(by["yedek-klasoru"]["aday"]), 4)             # 14 klasör: son 10 kalır
        self.assertTrue(all(a["bayt"] >= 0 and a["dosya"] >= 1 for k in plan["kurallar"] for a in k["aday"]))
        self.assertEqual(sum(1 for j in plan["jsonl"] if j["ad"] == "olc" and j["degisti"]), 1)

    def test_uygula_yalniz_otomatik_ve_onaysiz_kurallari_siler(self):
        kod, cikti = _sessiz(temizle.main, ["--dizin", str(self.kok), "--uygula"])
        self.assertEqual(kod, 0)
        for i in range(5):
            self.assertFalse((self.kok / "is" / f"eski-bitmis-{i}.json").exists())
        for ad in ("yeni-bitmis-0", "yeni-bitmis-1", "yarim-taze", "yarim-eski-canli"):
            self.assertTrue((self.kok / "is" / f"{ad}.json").exists(), ad)
        self.assertFalse((self.kok / "suru" / "e0-ozet.json").exists())
        self.assertTrue((self.kok / "suru" / "yeni-ozet.json").exists())
        self.assertFalse((self.kok / "is" / "x.json.1.2.tmp").exists())
        self.assertTrue((self.kok / "taze.json.9.9.tmp").exists())        # taze geçici (süreç sürüyor olabilir) kalır
        self.assertFalse((self.kok / "durum.json.bozuk").exists())
        self.assertFalse((self.kok / "kota-anlik.json").exists())
        self.assertTrue((self.kok / "kesif-anlik.json").exists())
        self.assertFalse((self.kok / "kilit" / "olu.lock").exists())      # sahibi ölü
        self.assertTrue((self.kok / "kilit" / "canli.lock").exists())     # sahibi yaşıyor
        self.assertTrue((self.kok / "kilit" / "taze.lock").exists())      # bir saatten genç
        # günlük kırpıldı ama dosya silinmedi; en yeni satır kalır
        self.assertLessEqual((self.kok / "olc.jsonl").stat().st_size, disk.tavan("olc.jsonl")["azami_bayt"] + 400)
        self.assertGreater(len(disk.jsonl_oku(self.kok / "olc.jsonl")), 1000)
        # yedek klasörleri onay ister: --yedekleri-de olmadan hepsi yerinde
        self.assertEqual(len(list((self.kok / "guncelle").glob("2026*T100000Z"))), 14)
        self.assertIn("(uygulandı)", cikti)

    def test_asla_listesi_hicbir_kipte_silinmez(self):
        korunan = ("kullanici-kurallari.json", "platformlar.json", "durum.json", "modeller.yerel.json",
                   "olcum_baslangic.json", "Kullanıcı Gereksinim Defteri.md", "alanlar.md", "benim-notlarim.txt",
                   "is/kullanici-notu.json", "guncelle/elle-yedek-1/kullanici-kurallari.json",
                   "guncelle/20200101T000000Z-yedek/a.json")
        for argv in ([], ["--kuru"], ["--uygula"], ["--uygula", "--yedekleri-de"]):
            _sessiz(temizle.main, ["--dizin", str(self.kok), *argv])
            for y in korunan:
                self.assertTrue((self.kok / y).exists(), f"{y} silindi ({argv})")
        # bir kural onları hedeflese de kodda sabit liste atlar
        kural = {"ad": "kotu", "tur": "dosyalar", "dizin": ".", "desen": "*.json", "azami_gun": 1, "otomatik": True}
        r = temizle.kural_tara(kural, self.kok, SIMDI_TS)
        adlar = {a["ad"] for a in r["aday"]}
        self.assertFalse(adlar & {"kullanici-kurallari.json", "platformlar.json", "durum.json", "modeller.yerel.json"})
        for ad in ("kullanici-kurallari.json", "platformlar.json", "durum.json", "Kullanıcı Gereksinim Defteri.md"):
            self.assertTrue(temizle.asla_dosya_mi(ad), ad)
        # silme anında da yeniden denetlenir: plana sızmış korunan yol silinmez
        d, b, neden = temizle._sil({"yol": str(self.kok / "platformlar.json"), "klasor": False}, [self.kok])
        self.assertEqual((d, b, neden), (0, 0, "korunan dosya"))
        self.assertTrue((self.kok / "platformlar.json").exists())
        d, b, neden = temizle._sil({"yol": str(self.kok.parent / "baska.txt"), "klasor": False}, [self.kok])
        self.assertEqual(d, 0)                                            # kök dışı ya da yok

    def test_yedekler_yalniz_yedekleri_de_ile_ve_yalniz_son_n_disi(self):
        _sessiz(temizle.main, ["--dizin", str(self.kok), "--uygula", "--yedekleri-de"])
        kalan = sorted(p.name for p in (self.kok / "guncelle").glob("2026*T100000Z"))
        self.assertEqual(len(kalan), 10)
        self.assertEqual(kalan[0], "20261114T100000Z")                    # en eski dört gitti, en yeni on kaldı
        self.assertTrue((self.kok / "guncelle" / "elle-yedek-1").is_dir())
        self.assertTrue((self.kok / "guncelle" / "20200101T000000Z-yedek").is_dir())
        yedekler = list(self.kok.glob("kullanici-kurallari.json.bak-orkestra-*"))
        self.assertLessEqual(len(yedekler), 10)
        self.assertTrue((self.kok / "kullanici-kurallari.json").exists())  # asıl dosya her zaman

    def test_canli_is_ve_olu_is(self):
        _sessiz(temizle.main, ["--dizin", str(self.kok), "--uygula"])
        self.assertTrue((self.kok / "is" / "yarim-eski-canli.json").exists())    # süreci canlı: 90 günlük olsa da kalır
        # 90 günlük, sahibi ölü yarım iş 60 günü aşar: silinir
        self.assertFalse((self.kok / "is" / "yarim-cok-eski-olu.json").exists())

    def test_baglanti_izlenmez(self):
        hedef = Path(self.t.name) / "dis-klasor"
        _yaz(hedef / "onemli.txt", "dokunma")
        _eskit(hedef, 1)
        baglanti = self.kok / "guncelle" / "20201212T121212Z"
        try:
            os.symlink(hedef, baglanti, target_is_directory=True)
        except (OSError, NotImplementedError, AttributeError):
            # yönetici hakkı olmadan sembolik bağlantı yok: Windows'ta bağlantı noktası (junction) aynı işi görür
            r = subprocess.run(["cmd", "/c", "mklink", "/J", str(baglanti), str(hedef)], capture_output=True) if os.name == "nt" else None
            if r is None or r.returncode != 0 or not baglanti.exists():
                self.skipTest("bu hesapta bağlantı kurulamıyor")
        _sessiz(temizle.main, ["--dizin", str(self.kok), "--uygula", "--yedekleri-de"])
        self.assertTrue((hedef / "onemli.txt").exists())

    def test_kural_secimi(self):
        _sessiz(temizle.main, ["--dizin", str(self.kok), "--uygula", "--kural", "suru-ozet"])
        self.assertFalse((self.kok / "suru" / "e0-ozet.json").exists())
        self.assertTrue((self.kok / "is" / "eski-bitmis-0.json").exists())      # öbür kural çalışmadı

    def test_iki_kopya_ayni_anda_uygulayamaz(self):
        kilit = self.kok / "kilit" / "temizle.lock"
        yan = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        try:
            _yaz(kilit, str(yan.pid))
            kod, cikti = _sessiz(temizle.main, ["--dizin", str(self.kok), "--uygula"])
            self.assertEqual(kod, 5)
            self.assertIn("başka bir süreçte", cikti)
            self.assertTrue((self.kok / "is" / "eski-bitmis-0.json").exists())
        finally:
            yan.kill()
            yan.wait()


class OtomatikRotasyon(SahteEv, unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.kok = _durum_dizini_kur(self.t.name)
        self.sahte_ev_kur(Path(self.t.name) / "ev")

    def tearDown(self):
        self.sahte_ev_birak()
        self.t.cleanup()

    def test_gunde_bir_kez_ve_ucuz(self):
        r = temizle.otomatik(simdi=SIMDI, kok=self.kok, ev=Path(self.t.name) / "ev", butce_ms=5000)
        self.assertIsNotNone(r)
        self.assertGreater(r["dosya"], 0)
        self.assertFalse(r["kismi"])
        self.assertFalse((self.kok / "is" / "eski-bitmis-0.json").exists())
        isaret = temizle.isaret_oku(self.kok)
        self.assertEqual(isaret["durum"], "bitti")
        # aynı gün: dosya sistemine hiç dokunmadan ≈0,1 ms ile döner; 500 çağrı bir saniyenin çok altında
        t0 = time.perf_counter()
        for i in range(500):
            self.assertIsNone(temizle.otomatik(simdi=SIMDI + timedelta(hours=1, seconds=i), kok=self.kok))
        self.assertLess((time.perf_counter() - t0) / 500, 0.005)           # çağrı başına 5 ms'nin çok altında
        # bir gün sonra yeniden çalışır
        _eskit(_yaz(self.kok / "suru" / "yeni2-ozet.json", "{}"), 0)
        self.assertIsNotNone(temizle.otomatik(simdi=SIMDI + timedelta(days=1, minutes=5), kok=self.kok))

    def test_otomatik_yedeklere_ve_onayli_kurallara_dokunmaz(self):
        temizle.otomatik(simdi=SIMDI, kok=self.kok, ev=Path(self.t.name) / "ev", butce_ms=5000)
        self.assertEqual(len(list((self.kok / "guncelle").glob("2026*T100000Z"))), 14)
        self.assertEqual(len(list(self.kok.glob("kullanici-kurallari.json.bak-orkestra-*"))), 13)
        for y in ("kullanici-kurallari.json", "platformlar.json", "benim-notlarim.txt", "durum.json"):
            self.assertTrue((self.kok / y).exists(), y)

    def test_butce_dolunca_yarim_birakir_ve_kaldigi_yerden_surer(self):
        r = temizle.otomatik(simdi=SIMDI, kok=self.kok, ev=Path(self.t.name) / "ev", butce_ms=0.0001)
        self.assertTrue(r["kismi"])
        self.assertEqual(temizle.isaret_oku(self.kok)["durum"], "kismi")
        # yarım kalan 10 dk içinde başkası yeniden denemez; sonra kaldığı kuraldan sürer ve biter
        self.assertIsNone(temizle.otomatik(simdi=SIMDI + timedelta(minutes=2), kok=self.kok, butce_ms=5000))
        son = temizle.otomatik(simdi=SIMDI + timedelta(minutes=11), kok=self.kok, ev=Path(self.t.name) / "ev", butce_ms=5000)
        self.assertIsNotNone(son)
        self.assertEqual(temizle.isaret_oku(self.kok)["durum"], "bitti")

    def test_baska_surec_yapiyorsa_cakismaz(self):
        # işaret taze ve "suruyor": ikinci süreç hiçbir şey yapmaz
        temizle._isaret_yaz(self.kok, {"sema": 1, "at": SIMDI_TS, "durum": "suruyor", "sahip": "baskasi", "pid": 1,
                                       "sonraki": 0})
        self.assertIsNone(temizle.otomatik(simdi=SIMDI + timedelta(minutes=1), kok=self.kok))
        self.assertTrue((self.kok / "is" / "eski-bitmis-0.json").exists())

    def test_hata_komutu_bozmaz(self):
        # durum dizini yok: sessizce None
        self.assertIsNone(temizle.otomatik(simdi=SIMDI, kok=Path(self.t.name) / "yok-dizin"))


class SurecAgaci(unittest.TestCase):
    """Orkestra'nın başlattığı alt süreç zaman aşımında torunlarıyla birlikte sonlanır; aynı iş iki kopya çalışmaz."""

    def _canli(self, pid, bekle=3.0):
        son = time.monotonic() + bekle
        while time.monotonic() < son:
            if surec._canli(pid) is False:
                return False
            time.sleep(0.1)
        return surec._canli(pid)

    def test_zaman_asiminda_torun_da_oldurulur(self):
        kod = ("import subprocess, sys, time\n"
               "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])\n"
               "print(p.pid, flush=True)\n"
               "time.sleep(120)\n")
        t0 = time.monotonic()
        with self.assertRaises(subprocess.TimeoutExpired) as e:
            surec.calistir([sys.executable, "-c", kod], timeout=3, text=True)
        self.assertLess(time.monotonic() - t0, 30)
        cikti = e.exception.output
        cikti = cikti.decode() if isinstance(cikti, bytes) else (cikti or "")
        self.assertTrue(cikti.strip().isdigit(), cikti)
        self.assertFalse(self._canli(int(cikti.strip())), "torun süreç yetim kaldı")

    def test_normal_bitis_sonuc_ve_cikis_kodu(self):
        r = surec.calistir([sys.executable, "-c", "import sys; print('merhaba'); sys.exit(3)"], text=True, timeout=30)
        self.assertEqual((r.returncode, r.stdout.strip()), (3, "merhaba"))

    def test_cocuk_bitti_torun_boruyu_tutuyor(self):
        # çocuk hemen biter, torun stdout'u tutup uyur: calistir torunu bekleyip asılmaz (subprocess.run asılırdı)
        kod = ("import subprocess, sys\n"
               "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])\n"
               "print('bitti')\n")
        t0 = time.monotonic()
        r = surec.calistir([sys.executable, "-c", kod], text=True, timeout=60)
        self.assertLess(time.monotonic() - t0, 30)
        self.assertEqual(r.returncode, 0)
        self.assertIn("bitti", r.stdout)

    def test_tek_kopya(self):
        with tempfile.TemporaryDirectory() as d:
            kilit = Path(d) / "kilit" / "is.lock"
            with surec.tek_kopya(kilit, "deneme"):
                self.assertTrue(kilit.exists())
                with surec.tek_kopya(kilit, "deneme"):                    # aynı süreç yeniden girer
                    pass
                self.assertTrue(kilit.exists())                           # iç çıkış kilidi bırakmadı
            self.assertFalse(kilit.exists())                              # çıkışta bırakıldı
            # başka canlı süreç tutuyor: BaskaKopya (bekle_sn=0 hemen)
            yan = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
            try:
                _yaz(kilit, str(yan.pid))
                with self.assertRaises(surec.BaskaKopya):
                    with surec.tek_kopya(kilit, "deneme"):
                        self.fail("içeri girmemeli")
                self.assertTrue(kilit.exists())                           # başkasının kilidi silinmedi
            finally:
                yan.kill()
                yan.wait()
            # sahibi ölü: devralınır
            _yaz(kilit, str(yan.pid))
            with surec.tek_kopya(kilit, "deneme"):
                self.assertEqual(kilit.read_text().strip(), str(os.getpid()))
            # bayat: sahibi canlı görünse de bayat_sn'den eskiyse devralınır
            _yaz(kilit, str(os.getppid() or 1))
            _eskit(kilit, 2)
            with surec.tek_kopya(kilit, "deneme", bayat_sn=60.0):
                pass


class BellekTavani(unittest.TestCase):
    def test_sinirli_liste(self):
        L = disk.SinirliListe(200)
        for i in range(50_000):
            L.append(i)
        self.assertEqual(len(L), 200)
        self.assertEqual((L[0], L[-1]), (49_800, 49_999))

    def test_kota_notlari_sinirli(self):
        self.assertIsInstance(kota.NOTLAR, disk.SinirliListe)
        kota.NOTLAR.clear()
        for i in range(5_000):
            kota.NOTLAR.append(f"not {i}")
        self.assertLessEqual(len(kota.NOTLAR), 200)
        self.assertEqual(kota.NOTLAR[-1], "not 4999")
        kota.NOTLAR.clear()

    def test_politika_bellek_ayarlari(self):
        b = disk.politika().get("bellek") or {}
        self.assertEqual(b.get("aday_kova_en_cok"), 200)
        self.assertEqual(b.get("not_en_cok"), 200)


class DegerlendirmeSagligi(unittest.TestCase):
    def test_saglik_satiri_dosya_ve_boyut_sayar(self):
        with tempfile.TemporaryDirectory() as d:
            kok = _durum_dizini_kur(d)
            h = temizle.saglik(kok)
            self.assertGreater(h["dosya"], 30)
            self.assertGreater(h["bayt"], 3_000_000)                       # 3 MB'lık olc.jsonl
            self.assertIsNone(h["son"])
            temizle.otomatik(simdi=SIMDI, kok=kok, ev=Path(d) / "ev", butce_ms=5000)
            h2 = temizle.saglik(kok)
            self.assertLess(h2["dosya"], h["dosya"])
            self.assertLess(h2["bayt"], h["bayt"])
            self.assertIsNotNone(h2["son"])

    def test_kontrol_politika_denetimi_bozuk_kurali_yakalar(self):
        iyi = {"kurallar": [{"ad": "a", "tur": "dosyalar", "dizin": ".", "desen": "*.x", "azami_gun": 3}],
               "jsonl": {"olc": {"dosya": "olc.jsonl", "azami_bayt": 100}}}
        self.assertEqual(temizle.politika_denetle(iyi), [])
        kotu = {"kurallar": [{"ad": "a", "tur": "bilinmeyen"}, {"ad": "a", "tur": "dosyalar", "dizin": "../dis",
                                                                   "azami_gun": -1, "desen_regex": "(["},
                              {"ad": "b", "tur": "klasorler", "onay": "yedek", "otomatik": True}],
                "jsonl": {"x": {"dosya": "", "azami_bayt": 0}}}
        h = " | ".join(temizle.politika_denetle(kotu))
        for parca in ("bilinmeyen tür", "yinelenen", "kök dışına", "pozitif sayı", "desen_regex bozuk",
                      "onay isteyen kural otomatik olamaz", "jsonl x"):
            self.assertIn(parca, h)


if __name__ == "__main__":
    unittest.main()
