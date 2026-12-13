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


class OpusKuraliBirim(unittest.TestCase):
    """claude_opus_tasarrufu: Opus kümeden çıkınca önce bant içindeki (q >= q* - 2δ) Claude dışı aday, sonra bant
    içindeki Sonnet/Haiku; bantta aday yoksa Opus kalır (Claude tasarrufu Q'yu delmez)."""

    def setUp(self):
        self.i = {"Q": 38, "kip": "normal", "sinif": "arastirma", "kritik": False}
        self.opus = _aday("opus@medium|claude", "anthropic", 48, c=2.45)
        self.sonnet_disi = _aday("sonnet@high|claude", "anthropic", 42, c=1.64)      # 48 - 2*2 = 44 altında
        self.sonnet_ici = _aday("sonnet@high|claude", "anthropic", 45, c=1.64)
        self.sol = _aday("sol@medium|codex", "openai", 53, c=0.41)

    def test_opus_kurali_sonrasi_bant_icindeki_claude_disi_once(self):
        el = {"sonnet@high|claude": "kalite kümesi dışı (q 42.0 < 46.0)"}
        E = secici.claude_opus_tasarrufu([self.opus], [self.opus, self.sonnet_disi], self.i, None, el,
                                         q_y=48.0, delta=2.0, ek=[self.sol])
        self.assertEqual([a["id"] for a in E], ["sol@medium|codex"])
        self.assertNotIn("sol@medium|codex", el)
        self.assertIn("Claude kotası kıymetli", el["opus@medium|claude"])

    def test_opus_kurali_bant_disi_sonnete_dusmez(self):
        """Alan ölçümünde (olcut z değil) bant dışı Sonnet seçilmez: ölçülmüş kalite delinmez, Opus kalır."""
        el = {"sonnet@high|claude": "kalite kümesi dışı (q 42.0 < 46.0)"}
        E = secici.claude_opus_tasarrufu([self.opus], [self.opus, self.sonnet_disi], self.i, None, el,
                                         q_y=48.0, delta=2.0, ek=[], olcut="vals:web_search")
        self.assertEqual([a["id"] for a in E], ["opus@medium|claude"])          # kalite önce: Opus kalır
        self.assertNotIn("opus@medium|claude", el)

    def test_opus_kurali_z_olcutunde_kullanici_kurali(self):
        """Yalnız Z ölçütünde (alan ölçümü yok) Claude dışı bant adayı yoksa Q'yu karşılayan Sonnet seçilir
        (kullanıcı kuralı: normal işte Sonnet; test_en_yeni_surum.ClaudeIciOpusTasarrufu ile aynı)."""
        el = {"sonnet@high|claude": "kalite kümesi dışı (q 42.0 < 46.0)"}
        E = secici.claude_opus_tasarrufu([self.opus], [self.opus, self.sonnet_disi], self.i, None, el,
                                         q_y=48.0, delta=2.0, ek=[], olcut="z")
        self.assertEqual([a["id"] for a in E], ["sonnet@high|claude"])
        self.assertNotIn("sonnet@high|claude", el)

    def test_opus_kurali_bant_icindeki_sonnet(self):
        el = {"sonnet@high|claude": "kalite kümesi dışı (q 45.0 < 46.0)"}
        E = secici.claude_opus_tasarrufu([self.opus], [self.opus, self.sonnet_ici], self.i, None, el,
                                         q_y=48.0, delta=2.0, ek=[], olcut="vals:web_search")
        self.assertEqual([a["id"] for a in E], ["sonnet@high|claude"])
        self.assertNotIn("sonnet@high|claude", el)                               # seçilebilir aday elenende kalmaz

    def test_opus_kurali_zor_kritik_ve_kapida_dokunmaz(self):
        for i in (dict(self.i, sinif="zor"), dict(self.i, kritik=True), dict(self.i, kip="ultra")):
            E = secici.claude_opus_tasarrufu([self.opus], [self.opus], i, None, {}, q_y=48.0, delta=2.0, ek=[self.sol])
            self.assertEqual([a["id"] for a in E], ["opus@medium|claude"])


class SiganCipaBirim(unittest.TestCase):
    def test_sigan_cipa_bandi_delmez(self):
        """q* sığmayınca kümeye alınan her aday q >= q* - 2δ (D2 ile aynı tolerans)."""
        terra = dict(_aday("terra@high|codex", "openai", 30.0, c=0.26), katman=1)
        A_Kq = [_aday("opus@high|claude", "anthropic", 48.4), _aday("sol@high|codex", "openai", 41.1),
                _aday("sol@medium|codex", "openai", 35.7), terra]
        E = [A_Kq[0]]
        uy, el = [], {}
        with mock.patch.object(secici, "_kapasiteli", lambda L, *a, **k: [dict(x, katman=1) for x in L]):
            out = secici._cipa_fizibil([terra], A_Kq, E, None, {"Q": 41}, None, {}, {}, S, None, {}, el, [], 6.0,
                                       48.4, uy)
        eklenen = [a for a in out if a["id"] != terra["id"]]
        self.assertTrue(all(a["q"] >= 48.4 - 2 * 6.0 for a in eklenen), [(a["id"], a["q"]) for a in eklenen])
        self.assertNotIn("sol@medium|codex", {a["id"] for a in E})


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

    def test_sigan_cipa(self):
        r = self.r["H2"]
        s = r["secim"]
        self.assertIsNotNone(s, r["gerekce"])
        self.assertGreaterEqual(s["q"], r["q_tepe"] - 2 * r["delta"] - 1e-9, r["gerekce"])
        for u in r["uyarilar"]:
            m = re.search(r"SIĞAN ÇIPA: q\* ([\d.\-]+) .*sığan en iyi q ([\d.\-]+)", u)
            if m:
                self.assertGreaterEqual(float(m.group(2)), float(m.group(1)) - 2 * r["delta"] - 1e-9, u)

    def test_aday_izi(self):
        for ad in ("H1", "H2"):
            r = self.r[ad]
            i = secici.istek_hazirla(dict(VAKA[ad]), self.v)
            A, _ = secici.adaylari_uret(i, self.v, {}, S)
            iz = set(r.get("E") or []) | set(r["elenen"]) | {(r.get("secim") or {}).get("id")}
            yok = [a["id"] for a in A if a["id"] not in iz]
            self.assertFalse(yok, (ad, "iz bırakmadan düşen", yok))
        r = self.r["H1"]
        iz = set(r.get("E") or []) | set(r["elenen"])
        for ad_ in ("sol@medium|codex", "sol@high|codex", "astra@medium|codex", "astra@high|codex"):
            self.assertIn(ad_, iz, ad_)

    def test_opus_kurali_sonrasi(self):
        for ad in ("H1", "H2"):
            r = self.r[ad]
            s = r["secim"]
            self.assertIsNotNone(s, (ad, r["gerekce"]))
            self.assertNotEqual(s["id"], "sonnet@high|claude", (ad, r["gerekce"]))    # Codex ÖNDE: Sonnet high değil
            self.assertNotEqual(s["aile"], "anthropic", (ad, r["gerekce"]))           # bant içindeki Sol önce
            self.assertGreaterEqual(s["q"], r["q_tepe"] - 2 * r["delta"] - 1e-9, (ad, r["gerekce"]))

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
