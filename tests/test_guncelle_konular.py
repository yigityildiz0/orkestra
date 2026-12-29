"""F6 (plan 2026-12-13 §5): `orkestra güncelle` yeni konuları, kendi işçi zinciri, benchmark üçlüsü, halefte hücre
sıfırlama ve kapanış zinciri. Sentetik veri; ağ ve model yok."""
import tempfile
import unittest

import _ortak as O
from ork import guncelle as G
from test_guncelle_r15 import _kaynak, _veri_dizini

S = O.SIMDI
YENI = ("kucuk_model_hata", "brif_kalibrasyon", "altin_set", "kural_sapmasi", "temizlik")


class Konular(unittest.TestCase):
    def test_yeni_konular_planda(self):
        ar = G.arastirma_plani(O.veri71(), S, kuru=True)
        for x in ar["platformlar"]:
            for k in YENI:
                self.assertIn(k, x["konular"])
        metin = dict(G.ARASTIRMA_KONULARI)
        self.assertIn("ork olc ozet --brif", metin["brif_kalibrasyon"])
        self.assertIn("tek soru", metin["kural_sapmasi"])
        self.assertIn("önerilir", metin["temizlik"])
        self.assertIn("ork olc kalibre", metin["abonelik_tuketimi"])

    def test_kendi_isci_zinciri_ve_parca_alanlari(self):
        ar = G.arastirma_plani(O.veri71(), S, kuru=True)
        zincir = " -> ".join(ar["isciler"])
        for parca in ("B3", "ork kapi --tur arastirma", "Sonnet medium", "Sol medium", "Opus"):
            self.assertIn(parca, zincir)
        for p in ar["plan"]["parcalar"]:
            self.assertEqual((p["is_turu"], p["brif_duzeyi"]), ("arastirma_toplama", "B3"))

    def test_kisisel_yerel_adim_planda_ve_raporda(self):
        v = O.veri71()
        pid = next(k for k, p in v.platformlar_ham["platformlar"].items() if p.get("durum") == "aktif")
        v.platformlar_ham["platformlar"][pid]["guncelleme_adimlari"] = [{"komut": "olc.py fark", "ne": "katalog"}, {"ne": "boş"}]
        ar = G.arastirma_plani(v, S, kuru=True)
        self.assertEqual({x["id"]: len(x["yerel_adimlar"]) for x in ar["platformlar"] if x["yerel_adimlar"]}, {pid: 1})
        with tempfile.TemporaryDirectory() as d:
            _veri_dizini(d)
            r = G.calistir("hizli", vdir=d, kaynaklar=_kaynak(), simdi=S, test_fn=lambda: True, kuru=True)
        r["arastirma"] = ar
        self.assertIn(f"YEREL     {pid}: olc.py fark  (katalog)", G.rapor_metni(r))

    def test_brief_benchmark_uclusu_ve_dersler(self):
        x = G.arastirma_plani(O.veri71(), S, kuru=True)["platformlar"][0]
        b = G._arastirma_brief(x, G.ARASTIRMA_KONULARI)
        self.assertIn("sayı + açılan sayfa + efor", b)
        self.assertIn("iki arama yolu", b)
        self.assertIn("birincil", b)


class HalefHucre(unittest.TestCase):
    def test_halefte_hucreler_sifirdan(self):
        v = O.veri71()
        mod = {"roller": {"sonnet": {"aktif": "claude-sonnet-5-5"}},
               "modeller": {"claude-sonnet-5-5": dict(v.model("claude-sonnet-5-5") or {"saglayici": "anthropic",
                                                                                      "hat": "sonnet"})}}
        satir = " ".join(G.halef_uygula(mod, {"platformlar": {}}, "sonnet", "claude-sonnet-5-6", S))
        self.assertIn("HÜCRE claude-sonnet-5-6", satir)
        self.assertIn("sıfırdan", satir)
        self.assertIn("altın set", satir)


class Kapanis(unittest.TestCase):
    def test_kapanis_zinciri_raporda(self):
        with tempfile.TemporaryDirectory() as d:
            _veri_dizini(d)
            r = G.calistir("hizli", vdir=d, kaynaklar=_kaynak(), simdi=S, test_fn=lambda: True, kuru=True)
            m = G.rapor_metni(r)
        satir = next(s for s in m.splitlines() if s.startswith("KAPANIŞ"))
        # kapanış adımı kişiye özgüdür: genel pakette yalnız kişisel kancaya gönderme durur
        for parca in ("uygula --web", "--kuru", "ork kontrol", "kapanis_kancasi"):
            self.assertIn(parca, satir)


if __name__ == "__main__":
    unittest.main()
