"""Seçim tutarlılığı (Orkestra yeniden tasarım planı 2026-12-13, F1; canlı bulgular H1-H4).

H1 seçilen aday elenen dökümünde de görünüyordu; H2 sığan çıpa q* - 2δ bandını deliyordu; H3 tırmanma penceresi
dışındaki adaylar (Sol/Astra medium/high) iz bırakmadan düşüyordu; H4 ucuz üreticiyi ucuz model doğruluyordu.
Kök neden: "Claude kotası kıymetli" kuralı Opus'u kümeden atınca Q bandına bakmadan Sonnet'e düşüyordu.

Sentetik birim testleri her yerde koşar; canlı vaka fikstürleri (plan §1 tablosundaki komutların aynısı:
--claude hafta=60, Codex dolu) gerçek genel + kişisel veriyle koşar, kişisel veri yoksa atlanır. Ağ ve model yok."""
import re
import unittest
from unittest import mock

import _ortak as O
from ork import secici

S = O.SIMDI

# plan §1 canlı doğrulama komutları (--kuru, --claude hafta=60)
VAKA = {
    "H1": {"sinif": "arastirma", "alan": "arastirma", "veri": "genel"},
    "H2": {"sinif": "normal", "alan": "arastirma", "alt_alan": "web", "veri": "genel"},
    "H4": {"sinif": "basit", "alan": "arastirma", "alt_alan": "web", "veri": "genel"},
    "KLINIK": {"sinif": "normal", "alan": "arastirma", "alt_alan": "klinik", "veri": "saglik"},
}
UCUZ_HAT = {"haiku", "luna", "terra"}


def canli_kota():
    """--claude hafta=60 (5s penceresi Ultra'da yok), Codex 5s ve haftalık dolu (tempo ÖNDE)."""
    return O.kota71(claude=(None, 0.6), codex=(1.0, 1.0))


def _aday(id_, aile, q, z=None, c=1.0, g=None):
    rol, _, ef = id_.split("|")[0].partition("@")
    return {"id": id_, "rol": rol, "efor": ef, "aile": aile, "q": float(q), "z_etkin": float(z if z is not None else q),
            "z": float(z if z is not None else q), "c": c, "g": g if g is not None else c, "kimlik": rol,
            "platform": id_.split("|")[1], "havuz": id_.split("|")[1], "yol": "x"}


def _elenen_bolumu(gerekce):
    m = re.search(r"ELENEN (.*?)(?: · doğrulayıcı:|$)", gerekce or "")
    return m.group(1) if m else ""


class DogrulayiciKademeBirim(unittest.TestCase):
    def test_dogrulayici_kademe_sentetik(self):
        """Ucuz üreticide (Haiku/Luna/Terra) doğrulayıcı ucuz hat olamaz ve en az bir kademe üsttedir; yoksa
        'kapı gerekli' notu çıkar."""
        v = O.veri71()
        for sinif in ("mekanik", "basit", "arastirma", "normal"):
            i = secici.istek_hazirla({"sinif": sinif, "veri": "genel"}, v)
            A, _ = secici.adaylari_uret(i, v, {}, S)
            for uretici in [a for a in A if a.get("hat") in UCUZ_HAT and not a.get("elle")]:
                d = secici.dogrulayici_sec(uretici, i, v, O.kota71(), {}, S)
                self._denetle(uretici, d, v, (sinif, uretici["id"]))

    def _denetle(self, uretici, d, v, mesaj):
        m = d.get("model")
        if m:
            self.assertNotIn(m.get("hat"), UCUZ_HAT, mesaj)
            ku = secici.kademe(uretici["z_etkin"], v.siniflar)
            kd = secici.kademe(m["z_etkin"], v.siniflar)
            self.assertGreater(kd, ku, mesaj)
        else:
            self.assertIn("kapı gerekli", d.get("ozet", ""), mesaj)
            self.assertTrue(d.get("kapi_gerekli"), mesaj)


class SentetikDegismezler(unittest.TestCase):
    """Örnek veride her sınıf ve kotada: seçilen aday elenende yok, her aday E'de ya da elenende gerekçeli."""

    def test_secilen_elenende_yok_ve_aday_izi_sentetik(self):
        for v, kotalar in ((O.veri(), (O.kota(), O.kota(claude=(0.9, 0.4)))),
                           (O.veri71(), (O.kota71(), O.kota71(codex=(1.0, 1.0)), O.kota71(claude=(None, 0.6))))):
            for k in kotalar:
                for sinif in ("mekanik", "basit", "arastirma", "normal", "kod", "zor"):
                    ist = {"sinif": sinif, "veri": "genel"}
                    r = secici.sec(dict(ist), v, k, {}, S)
                    s = r.get("secim")
                    if s:
                        self.assertNotIn(s["id"], r.get("elenen") or {}, (sinif, s["id"]))
                    if r.get("durum") != "secildi":
                        continue
                    i = secici.istek_hazirla(dict(ist), v)
                    A, _ = secici.adaylari_uret(i, v, {}, S)
                    iz = set(r.get("E") or []) | set(r.get("elenen") or {}) | ({s["id"]} if s else set())
                    yok = [a["id"] for a in A if a["id"] not in iz]
                    self.assertFalse(yok, (sinif, "iz bırakmadan düşen", yok))


@unittest.skipUnless(O.GERCEK_VAR, O.GERCEK_NEDEN)
class CanliVakalar(unittest.TestCase):
    """Plan §1 canlı doğrulama komutlarının fikstürü (gerçek veri, sentetik kota: Claude hafta=60, Codex dolu)."""

    @classmethod
    def setUpClass(cls):
        cls.v = O.gercek_veri()
        cls.r = {ad: secici.sec(dict(ist), cls.v, canli_kota(), {}, S) for ad, ist in VAKA.items()}

    def test_secilen_elenende_yok(self):
        for ad, r in self.r.items():
            s = r.get("secim")
            if not s:
                continue
            self.assertNotIn(s["id"], r["elenen"], ad)
            bolum = _elenen_bolumu(r["gerekce"])
            self.assertNotIn(f"{secici.aday_adi(s)}|{s['yol']} ", bolum, (ad, r["gerekce"]))
            # elenen etiketi erişim yolunu da taşır (sonnet@high|claude-agent): seçimle karışmaz
            for parca in re.findall(r"(\S+@\S+?) \(", bolum):
                self.assertIn("|", parca, (ad, parca))
                self.assertNotIn("/", parca.split("@")[1], (ad, parca))

    def test_aday_izi(self):
        for ad in ("H1", "H2"):
            r = self.r[ad]
            i = secici.istek_hazirla(dict(VAKA[ad]), self.v)
            A, _ = secici.adaylari_uret(i, self.v, {}, S)
            iz = set(r.get("E") or []) | set(r["elenen"]) | {(r.get("secim") or {}).get("id")}
            yok = [a["id"] for a in A if a["id"] not in iz]
            self.assertFalse(yok, (ad, "iz bırakmadan düşen", yok))
        r = self.r["H1"]
        iz = set(r.get("E") or []) | set(r["elenen"]) | {r["secim"]["id"]}
        for ad_ in ("sol@medium|codex", "sol@high|codex", "astra@medium|codex", "astra@high|codex"):
            self.assertIn(ad_, iz, ad_)

    def test_opus_kurali_sonrasi(self):
        for ad in ("H1", "H2"):
            r = self.r[ad]
            s = r["secim"]
            self.assertIsNotNone(s, (ad, r["gerekce"]))
            self.assertNotEqual(s["id"], "sonnet@high|claude", (ad, r["gerekce"]))    # Codex ÖNDE: Sonnet high değil
            self.assertNotEqual(s["aile"], "anthropic", (ad, r["gerekce"]))           # bant içindeki Sol önce
            self.assertGreaterEqual(s["z_etkin"], r["istek"]["Q"], (ad, r["gerekce"]))

    def test_dogrulayici_kademe(self):
        r = self.r["H4"]
        s = r["secim"]
        self.assertIsNotNone(s, r["gerekce"])
        d = r["dogrulayici"]
        if s.get("hat") in UCUZ_HAT:
            DogrulayiciKademeBirim._denetle(self, s, d, self.v, r["gerekce"])
        self.assertNotIn("doğrulayıcı: haiku", r["gerekce"])

    def test_klinik_saglik_yalniz_claude_ve_bandi_delmez(self):
        r = self.r["KLINIK"]
        s = r.get("secim")
        if s:
            self.assertEqual(s["aile"], "anthropic", r["gerekce"])
            self.assertNotIn(s.get("hat"), UCUZ_HAT, r["gerekce"])
            self.assertGreaterEqual(s["q"], r["q_tepe"] - 2 * r["delta"] - 1e-9, r["gerekce"])


if __name__ == "__main__":
    unittest.main()
