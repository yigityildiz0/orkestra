"""Kaynak koruma, düşük katman: günlük (jsonl) dosyalarına tavanlı ekleme ve budama, tavanlı okuma, JSON boyut
koruması ve politika yükleme. Yalnız standart kitaplık; `veri` dahil başka Orkestra modülünü içe aktarmaz (veri, kota,
araclar, suru, guncelle bunu içe aktarır).

İlke: hiçbir okuma dosyanın tamamını belleğe almaz (en çok `okuma.jsonl_pencere_bayt` kuyruğu), hiçbir günlük
`azami_bayt`'ı bir satırdan fazla aşmaz (aşınca bir kerede son `hedef_oran` kadarına, atomik olarak kırpılır), ekleme
başına maliyet bir `stat`tır. Sayılar `data/temizlik.json`'dadır; dosya yoksa ya da bozuksa aşağıdaki SON ÇARE tablosu
geçerlidir (tek yerde, güvenli sınırlar).
"""
import json
import os
import re
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

# data/temizlik.json yoksa ya da bozuksa geçerli tek tablo (bayt, gün)
SON_CARE_TAVAN = {
    "olc.jsonl": {"azami_bayt": 2 * 1024 * 1024, "azami_gun": 180, "hedef_oran": 0.5},
    "kota-gecmis.jsonl": {"azami_bayt": 1024 * 1024, "azami_gun": 14, "hedef_oran": 0.5},
    "agy-cagri.jsonl": {"azami_bayt": 1024 * 1024, "azami_gun": 30, "hedef_oran": 0.5},
    "degisiklik-gunlugu.jsonl": {"azami_bayt": 512 * 1024, "azami_gun": 365, "hedef_oran": 0.5},
}
SON_CARE_OKUMA = {"jsonl_pencere_bayt": 4 * 1024 * 1024, "json_azami_bayt": 8 * 1024 * 1024}

_KILIT = threading.Lock()
_ONBELLEK = {"yol": None, "mtime": None, "veri": None}


def veri_dizini_yolu():
    return Path(os.environ.get("ORKESTRA_VERI") or (Path(__file__).resolve().parents[2] / "data"))


def politika(yeniden=False):
    """data/temizlik.json (süreç başına bir kez okunur; dosya değişirse yenilenir). Yok/bozuksa {} döner: çağıranlar
    SON_CARE tablosunu kullanır."""
    yol = veri_dizini_yolu() / "temizlik.json"
    with _KILIT:
        try:
            mt = yol.stat().st_mtime_ns
        except OSError:
            _ONBELLEK.update(yol=str(yol), mtime=None, veri={})
            return {}
        if not yeniden and _ONBELLEK["yol"] == str(yol) and _ONBELLEK["mtime"] == mt and _ONBELLEK["veri"] is not None:
            return _ONBELLEK["veri"]
        try:
            with open(yol, "rb") as f:
                ham = f.read(1024 * 1024 + 1)
            veri = json.loads(ham.decode("utf-8-sig")) if len(ham) <= 1024 * 1024 else {}
            veri = veri if isinstance(veri, dict) else {}
        except (OSError, ValueError):
            veri = {}
        _ONBELLEK.update(yol=str(yol), mtime=mt, veri=veri)
        return veri


def okuma_ayari(ad):
    v = (politika().get("okuma") or {}).get(ad)
    return int(v) if isinstance(v, (int, float)) and v > 0 else SON_CARE_OKUMA[ad]


def tavan(dosya_adi):
    """Dosya adına (yalnız son bileşen) göre günlük tavanı: {"azami_bayt", "azami_gun", "hedef_oran"} ya da None."""
    ad = os.path.basename(str(dosya_adi))
    for k in (politika().get("jsonl") or {}).values():
        if isinstance(k, dict) and os.path.basename(str(k.get("dosya") or "")) == ad and k.get("azami_bayt"):
            return {"azami_bayt": int(k["azami_bayt"]), "azami_gun": k.get("azami_gun"),
                    "hedef_oran": float(k.get("hedef_oran") or 0.5)}
    return dict(SON_CARE_TAVAN[ad]) if ad in SON_CARE_TAVAN else None


def _zaman(x):
    if not isinstance(x, str) or not x:
        return None
    try:
        d = datetime.fromisoformat(x.replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def simdi_utc():
    return datetime.now(timezone.utc)


# ------------------------------------------------------------------ tavanlı okuma
def kuyruk_oku(yol, azami_bayt=None):
    """Dosyanın SON `azami_bayt` baytı (kesik ilk satır atılır) satır listesi olarak; dosya yoksa []. Bellek tavanı
    dosya boyutundan bağımsızdır (1 GB'lık günlük de en çok pencere kadar okunur)."""
    azami = int(azami_bayt or okuma_ayari("jsonl_pencere_bayt"))
    try:
        boyut = os.stat(yol).st_size
        bas = max(0, boyut - azami)
        with open(yol, "rb") as f:
            f.seek(bas)
            ham = f.read(boyut - bas)
    except OSError:
        return []
    if bas > 0:
        i = ham.find(b"\n")
        ham = ham[i + 1:] if i >= 0 else b""
    return [s for s in ham.decode("utf-8", errors="replace").split("\n") if s.strip()]


def jsonl_oku(yol, son=None, azami_bayt=None):
    """Günlüğün sözlük satırları (bozuk satır atlanır); yalnız kuyruk penceresi okunur, `son` verilirse en yeni son N."""
    out = []
    for s in kuyruk_oku(yol, azami_bayt):
        try:
            k = json.loads(s)
        except ValueError:
            continue
        if isinstance(k, dict):
            out.append(k)
    if son is not None and len(out) > son:
        out = out[-int(son):]
    return out


def json_boyut_kontrol(yol):
    """Büyük JSON'u belleğe almadan önce: (tamam, boyut). Eşik okuma.json_azami_bayt."""
    try:
        b = os.stat(yol).st_size
    except OSError:
        return True, 0
    return b <= okuma_ayari("json_azami_bayt"), b


# ------------------------------------------------------------------ atomik yazma + budama
def _degistir(gecici, hedef):
    for i in range(8):
        try:
            os.replace(gecici, hedef)
            return True
        except PermissionError:
            if i == 7:
                break
            time.sleep(0.02 * (i + 1))
        except OSError:
            break
    try:
        os.unlink(gecici)
    except OSError:
        pass
    return False


def satirlari_yaz(yol, satirlar):
    """Satırları (str, sonu \\n'siz) atomik yazar: geçici dosya + os.replace."""
    yol = str(yol)
    os.makedirs(os.path.dirname(yol) or ".", exist_ok=True)
    gecici = f"{yol}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(gecici, "wb") as f:
        for s in satirlar:
            f.write(s.encode("utf-8") + b"\n")
    return _degistir(gecici, yol)


def jsonl_buda(yol, azami_bayt, azami_gun=None, hedef_oran=0.5, simdi=None, kuru=False, zaman_alani="zaman"):
    """Günlüğü tavana indirir. Dosya `azami_bayt`'ı aşmışsa en yeni satırlar `azami_bayt * hedef_oran` baytına kadar
    kalır; `azami_gun` varsa o günden eski (zaman alanı okunabilen) satırlar ve bozuk satırlar atılır. Yalnız SON
    `azami_bayt` bayt incelenir (bundan eski satırlar tavanı zaten aşar). Atomik; bu arada eklenen satırlar kaybolmaz.
    kuru=True: hiçbir şey yazmaz. Dönüş: {"oncesi","sonrasi","atilan_satir","degisti"} ya da None (dosya yok)."""
    yol = str(yol)
    try:
        boyut = os.stat(yol).st_size
    except OSError:
        return None
    simdi = simdi or simdi_utc()
    pencere = min(boyut, int(azami_bayt))
    bas = boyut - pencere
    try:
        with open(yol, "rb") as f:
            f.seek(bas)
            ham = f.read(pencere)
    except OSError:
        return None
    if bas > 0:
        i = ham.find(b"\n")
        ham = ham[i + 1:] if i >= 0 else b""
    satirlar = [s.rstrip(b"\r") for s in ham.split(b"\n") if s.strip()]
    kesilen_bas = bas > 0                                  # pencere öncesi satırlar ZATEN atılmış sayılır
    onceki_say = len(satirlar)
    if azami_gun:
        sinir = simdi - timedelta(days=float(azami_gun))
        desen = re.compile(b'"' + re.escape(str(zaman_alani).encode()) + b'"\\s*:\\s*"([^"]{10,40})"')
        tut = []
        for s in satirlar:
            if s[:1] != b"{" or s[-1:] != b"}" or b"\x00" in s:
                continue                                    # bozuk satır (NUL dolu, yarım) günlükten atılır
            m = desen.search(s)                             # json.loads yerine desen: büyük günlükte ~20 kat hızlı
            z = _zaman(m.group(1).decode("ascii", "ignore")) if m else None
            if z is not None and z < sinir:
                continue
            tut.append(s)
        satirlar = tut
    hedef = int(azami_bayt * hedef_oran) if boyut > azami_bayt else int(azami_bayt)
    toplam = sum(len(s) + 1 for s in satirlar)
    bas_i = 0
    while toplam > hedef and bas_i < len(satirlar):
        toplam -= len(satirlar[bas_i]) + 1
        bas_i += 1
    satirlar = satirlar[bas_i:]
    sonrasi = sum(len(s) + 1 for s in satirlar)
    degisti = kesilen_bas or len(satirlar) != onceki_say
    r = {"oncesi": boyut, "sonrasi": sonrasi, "atilan_satir": onceki_say - len(satirlar), "degisti": bool(degisti)}
    if kuru or not degisti:
        return r
    gecici = f"{yol}.{os.getpid()}.{threading.get_ident()}.tmp"
    try:
        with open(gecici, "wb") as f:
            for s in satirlar:
                f.write(s + b"\n")
            for _ in range(3):                              # okuma ile değiştirme arasında eklenenleri taşı
                yeni = os.stat(yol).st_size
                if yeni <= boyut:
                    break
                with open(yol, "rb") as g:
                    g.seek(boyut)
                    f.write(g.read(yeni - boyut))
                boyut = yeni
    except OSError:
        try:
            os.unlink(gecici)
        except OSError:
            pass
        return r
    r["yazildi"] = _degistir(gecici, yol)
    return r


def jsonl_ekle(yol, kayit, ad=None):
    """Günlüğe bir kayıt ekler; dosya adının tavanı varsa aşınca budar (ekleme başına maliyet: bir stat)."""
    return jsonl_ekle_cok(yol, [kayit], ad)


def jsonl_ekle_cok(yol, kayitlar, ad=None):
    yol = Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    veri = "".join(json.dumps(k, ensure_ascii=False) + "\n" for k in kayitlar)
    with open(yol, "a", encoding="utf-8", newline="\n") as f:
        f.write(veri)
    t = tavan(ad or yol.name)
    if t:
        try:
            if yol.stat().st_size > t["azami_bayt"]:
                jsonl_buda(yol, t["azami_bayt"], t.get("azami_gun"), t["hedef_oran"])
        except OSError:
            pass
    return yol


class SinirliListe(list):
    """En çok `sinir` öğe tutan liste (en eskisi düşer): uzun ömürlü süreçte notlar sınırsız büyümesin."""

    def __init__(self, sinir=200, *a):
        super().__init__(*a)
        self.sinir = sinir

    def append(self, x):
        super().append(x)
        if len(self) > self.sinir:
            del self[:len(self) - self.sinir]
