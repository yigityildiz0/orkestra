"""Kişisel kural gizlilik.saglik_serbest_platformlar: serbest bırakılan özel platforma sağlık verisi gider, sert sır gitmez."""
import os
import unittest

import _ortak as O
from ork import secici
from test_kredili_havuz import ENV, kredili
from test_r17_yeniden import SahteTasiyici, _kos, _temizle_durum, _veri_r17

HASTA = "Hasta: Ayşe Demir, protokol no 123456, Tanı: M54.5"
HEDEF = {"yol": "agy-oto", "platform": "agy", "havuz": "agy_gemini",
         "model": "gemini-4-hydrogen", "kimlik": "gemini-4-hydrogen", "efor": "low"}


def _is(i, brief, veri):
    return {"id": i, "brief": brief, "veri": veri, "sinif": "basit", "alan": "genel", "hedef": dict(HEDEF)}


class SaglikSerbestTestleri(unittest.TestCase):
    def setUp(self):
        os.environ["ORNEK_TEST_API_KEY"] = "sentetik-anahtar-r17"
        _temizle_durum()

    def _calistir(self, serbest):
        v = _veri_r17()
        if serbest:
            v.kurallar.setdefault("gizlilik", {})["saglik_serbest_platformlar"] = ["agy"]
        k = O.kota71(agy_gemini=(0.9, 0.9), codex=(0.9, 0.9), bedava=0.9)
        isler = [
            _is("sag", HASTA, "saglik"),
            _is("sag_sir", HASTA + " TOK" + "EN=abcdefghijklmnopqrstu", "saglik"),
            _is("kis_hasta", HASTA, "kisisel"),
        ]
        oz = _kos(isler, SahteTasiyici(), veri=v, kota_anlik=k, olc_yaz=False).calistir()
        return {x["id"]: x["durum"] for x in oz["isler"]}

    def test_kural_yokken_hasta_kaydi_engellenir(self):
        self.assertEqual(self._calistir(False)["sag"], "engel")

    def test_listedeki_platforma_saglik_gider_sir_ve_diger_veri_siniflari_engellenir(self):
        dur = self._calistir(True)
        self.assertEqual(dur["sag"], "ok")
        self.assertEqual(dur["sag_sir"], "engel")      # sert sır serbest bırakılmadı
        self.assertEqual(dur["kis_hasta"], "engel")    # yalnız veri=saglik beyanı serbest


class SeciciSaglikSerbestTestleri(unittest.TestCase):
    """Seçici de aynı listeyi okur: listedeki platform gizlilik kapısından geçer, başka platformlar elenmeye devam eder."""

    @staticmethod
    def _elenen(liste):
        def d(x):
            kredili()(x)
            p = x["platformlar"]["platformlar"]["bedava"]
            p["gizlilik"] = x["platformlar"]["havuzlar"]["bedava"]["gizlilik"] = "ozel"
            x["kullanici-kurallari"]["bedava_istisna"] = [{"platform": "bedava", "havuz": "bedava", "bitis": None,
                                                           "anahtar_env": ENV, "veri": "kisisel", "gizlilik": "ozel"}]
            if liste:
                x["kullanici-kurallari"].setdefault("gizlilik", {})["saglik_serbest_platformlar"] = liste
        v = O.veri71(d)
        _, elenen = secici.adaylari_uret(secici.istek_hazirla({"sinif": "basit", "veri": "saglik"}, v), v, {}, O.SIMDI)
        return elenen

    def test_kural_yokken_ozel_platform_dis_onay_ister(self):
        self.assertIn("--dis-onay", self._elenen([]).get("deepseek_flash|bedava", ""))

    def test_listedeki_platform_kapidan_gecer_baska_platform_elenir(self):
        self.assertNotIn("deepseek_flash|bedava", self._elenen(["bedava"]))
        self.assertIn("--dis-onay", self._elenen(["baska"]).get("deepseek_flash|bedava", ""))


if __name__ == "__main__":
    unittest.main()
