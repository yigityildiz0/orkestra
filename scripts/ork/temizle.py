"""Kaynak koruma: `ork temizle` ve günlük otomatik rotasyon. Orkestra'nın KENDİ ürettiği dosyaları `data/temizlik.json`
politikasına göre döndürür (yaş, sayı, boyut tavanı); politika dışı her dosya "tanınmayan" sayılır ve dokunulmaz.

Güvence katmanları (hepsi kodda; politika dosyası bunları açamaz):
  1. ASLA listesi: kişisel kurallar, platformlar, *.yerel.json, durum.json, defter, adında "yedek" geçen her şey,
     elle-* klasörleri, araştırma ve devir klasörleri. Bir kural bunlardan birini hedeflese bile atlanır.
  2. Sınır: silinen her yol durum dizininin (ya da yedek dosyaları için izinli ajan klasörlerinin) içinde olmalıdır;
     bağlantı (symlink/junction) izlenmez, silinmez.
  3. Yeniden doğrulama: plan ile silme arasında değişen (mtime) dosyaya dokunulmaz; çalışan sürecin kilidi ve işi silinmez.
  4. Varsayılan kuru: `ork temizle` hiçbir şey silmez; `--uygula` ister. Yedek ve araştırma çıktıları (kural `onay`)
     ayrıca `--yedekleri-de` ister; günlük otomatik rotasyon onları asla içermez.

Günlük otomatik rotasyon (`otomatik`): işaret dosyası `.temizlik-isareti.json` günde bir kez; yaz-oku-doğrula ile çok
süreçte tek kopya (çift koşu zararsızdır: silmeler idempotent); süre bütçesi aşılırsa yarım bırakır, bir sonraki
koşuda kaldığı kuraldan sürer. Yalnız `otomatik: true` kurallar, günlük (jsonl) kırpma ve bayat SOR kararı budaması.
"""
import argparse
import contextlib
import fnmatch
import json
import os
import re
import shutil
import stat
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import devam, disk, surec
from .veri import durum_dizini, simdi_utc

ISARET = ".temizlik-isareti.json"
KILIT_DIZIN = "kilit"

# ---- KODDA SABİT (politika dosyası açamaz) -------------------------------------------------------------------
ASLA_DOSYA = ("kullanici-kurallari*.json", "platformlar*.json", "*.yerel.json", "*.ornek.json", "durum.json",
              "*defter*", "*yedek*", "*backup*", "elle-*", "alanlar.md", "olcum_baslangic.json",
              "katalog-onceki.json", "aday-kovalar.json", "claude_api_defter.json*", ISARET)
ASLA_DIZIN = ("arastirma", "devir", "is", "suru", "guncelle", KILIT_DIZIN, "elle-*", "*yedek*", "*backup*")
DIS_DIZIN_IZIN = (".claude/agents", ".claude/commands", ".codex/agents")      # yalnız yedek_dosyalari kuralı
TUR_BILINEN = {"dosyalar", "klasorler", "yedek_dosyalari", "kilitler"}
REPARSE = 0x400
DOSYA_TAVAN_BAYT = 8 * 1024 * 1024
BASLIK_BAYT = 8192
ZAMAN_DESEN = re.compile(r"^\d{8}T\d{6}Z$")


def boyut_metni(b):
    n = max(0, int(b))
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.1f} KB".replace(".", ",")
    return f"{n / 1024 / 1024:.1f} MB".replace(".", ",")


# ------------------------------------------------------------------ yol güvenliği
def _kucuk(ad):
    return str(ad).lower()


def asla_dosya_mi(ad):
    a = _kucuk(ad)
    return any(fnmatch.fnmatchcase(a, _kucuk(d)) for d in ASLA_DOSYA)


def asla_dizin_mi(ad):
    a = _kucuk(ad)
    return any(fnmatch.fnmatchcase(a, _kucuk(d)) for d in ASLA_DIZIN)


def _baglanti_mi(st):
    if stat.S_ISLNK(st.st_mode):
        return True
    return bool(getattr(st, "st_file_attributes", 0) & REPARSE)


def _lstat(yol):
    try:
        return os.lstat(yol)
    except OSError:
        return None


def _icinde(yol, kok):
    """`yol` (çözümlenmiş) `kok`un altında mı; kökün kendisi sayılmaz."""
    try:
        r = Path(yol).resolve()
        k = Path(kok).resolve()
        return k in r.parents
    except (OSError, RuntimeError):
        return False


def _ev():
    return Path(os.environ.get("USERPROFILE") or os.environ.get("HOME") or Path.home())


def izinli_koklar(kok, ev=None):
    ev = Path(ev) if ev else _ev()
    return [Path(kok)] + [ev / d for d in DIS_DIZIN_IZIN]


# ------------------------------------------------------------------ yaş, sayı, boyut seçimi
def sec(girdiler, kural, simdi_ts):
    """Kuralın tavanlarına göre silinecekler [(girdi, neden)]. girdi: {"ad","bayt","mt"} (mt: epoch sn). Anlam
    `kaynak.ts planSweep` ile aynı: en yeniden eskiye gezilir; yaş, sayı ya da toplam boyut aşılınca gider."""
    azami = None
    if kural.get("azami_gun"):
        azami = float(kural["azami_gun"]) * 86400.0
    elif kural.get("azami_dk"):
        azami = float(kural["azami_dk"]) * 60.0
    en_cok = kural.get("en_cok")
    azami_bayt = kural.get("azami_bayt")
    sirali = sorted(girdiler, key=lambda g: (-g["mt"], g["ad"]))
    tutulan = bayt = 0
    gidecek = []
    for g in sirali:
        neden = None
        yas = simdi_ts - g["mt"]
        if azami is not None and yas > azami:
            neden = f"yaş {yas / 86400:.1f} gün" if kural.get("azami_gun") else f"yaş {yas / 60:.0f} dk"
        elif en_cok is not None and tutulan >= int(en_cok):
            neden = f"en yeni {int(en_cok)} dışı"
        elif azami_bayt is not None and bayt + g["bayt"] > int(azami_bayt):
            neden = f"toplam {boyut_metni(azami_bayt)} tavanı"
        if neden:
            gidecek.append((g, neden))
            continue
        tutulan += 1
        bayt += g["bayt"]
    return gidecek


def _bayt_ve_say(yol):
    """Klasörün (bağlantısız) dosya sayısı ve bayt toplamı; bağlantı varsa (None, None)."""
    say = bayt = 0
    for d, altlar, dosyalar in os.walk(yol, followlinks=False):
        for ad in list(altlar) + list(dosyalar):
            st = _lstat(os.path.join(d, ad))
            if st is None:
                continue
            if _baglanti_mi(st):
                return None, None
            if stat.S_ISREG(st.st_mode):
                say += 1
                bayt += st.st_size
    return say, bayt


# ------------------------------------------------------------------ kural taramaları
def _dizin_coz(kok, bagil):
    b = str(bagil or ".")
    if os.path.isabs(b) or ".." in Path(b).parts:
        return None
    return Path(kok) / b if b != "." else Path(kok)


def _girdiler(dizin, uygun):
    """Klasördeki düzgün dosyalar (bağlantı değil): [(ad, yol, st)]; klasör yoksa boş."""
    out = []
    try:
        with os.scandir(dizin) as it:
            for e in it:
                st = _lstat(e.path)
                if st is None or _baglanti_mi(st) or not stat.S_ISREG(st.st_mode):
                    continue
                if uygun(e.name):
                    out.append((e.name, e.path, st))
    except OSError:
        pass
    return out


def _baslik(yol):
    try:
        with open(yol, "rb") as f:
            return f.read(BASLIK_BAYT)
    except OSError:
        return None


def _kayit_ozeti(yol, kural):
    """İş kaydı başlığından (ilk 8 KB; `atomik_yaz` üst düzey anahtarları iki boşlukla yazar) imza ve durum; imza
    uymuyorsa None (dosya bizim değil). `canli_koru` için yalnız `suruyor` kayıtlar tam ayrıştırılır."""
    b = _baslik(yol)
    if b is None:
        return None
    imza = kural.get("imza") or []
    if imza and not all(re.search(rb'(?m)^ {2}"' + re.escape(k.encode()) + rb'"\s*:', b) for k in imza):
        # yapı başlıkta değilse (ör. alt satırsız biçim) tam ayrıştırmaya düş (en çok 8 MB)
        try:
            if os.stat(yol).st_size > DOSYA_TAVAN_BAYT:
                return None
            with open(yol, "rb") as f:
                k = json.loads(f.read().decode("utf-8-sig"))
        except (OSError, ValueError):
            return None
        if not isinstance(k, dict) or not all(x in k for x in imza):
            return None
        return {"durum": k.get("durum"), "k": k}
    m = re.search(rb'(?m)^ {2}"durum"\s*:\s*"([^"]*)"', b)
    return {"durum": m.group(1).decode("utf-8", "replace") if m else None, "k": None}


def _canli_is(yol):
    try:
        with open(yol, "rb") as f:
            k = json.loads(f.read(DOSYA_TAVAN_BAYT).decode("utf-8-sig"))
        return bool(isinstance(k, dict) and devam._canli_mi(k))
    except (OSError, ValueError):
        return False


def _tara_dosyalar(kural, kok, simdi_ts):
    dizinler = []
    ana = _dizin_coz(kok, kural.get("dizin"))
    if ana is None:
        return [], "dizin geçersiz"
    dizinler.append(ana)
    if str(kural.get("dizin") or ".") == ".":
        for alt in kural.get("alt_dizinler") or []:
            d = _dizin_coz(kok, alt)
            if d is not None:
                dizinler.append(d)
    adlar = {_kucuk(a) for a in kural.get("adlar") or []}
    desen = kural.get("desen")

    def uygun(ad):
        if adlar:
            return _kucuk(ad) in adlar
        return bool(desen) and fnmatch.fnmatchcase(_kucuk(ad), _kucuk(desen))
    girdi = []
    kor = 0
    for d in dizinler:
        for ad, yol, st in _girdiler(d, uygun):
            if asla_dosya_mi(ad):
                kor += 1
                continue
            if kural.get("imza") or kural.get("durumlar") or kural.get("durum_disi"):
                oz = _kayit_ozeti(yol, kural)
                if oz is None:
                    continue                                   # imzası uymayan: tanınmayan, dokunulmaz
                durum = oz["durum"]
                if kural.get("durumlar") and durum not in kural["durumlar"]:
                    continue
                if kural.get("durum_disi") and durum in kural["durum_disi"]:
                    continue
                if kural.get("canli_koru") and durum == "suruyor" and _canli_is(yol):
                    continue
            girdi.append({"ad": ad, "yol": yol, "bayt": st.st_size, "mt": st.st_mtime, "mtns": st.st_mtime_ns,
                          "klasor": False, "dosya": 1})
    return girdi, None


def _tara_klasorler(kural, kok, simdi_ts):
    ana = _dizin_coz(kok, kural.get("dizin"))
    if ana is None:
        return [], "dizin geçersiz"
    try:
        rx = re.compile(kural.get("desen_regex") or r"(?!x)x")
    except re.error:
        return [], "desen_regex geçersiz"
    icerik = kural.get("icerik") or "*"
    girdi = []
    try:
        it = list(os.scandir(ana))
    except OSError:
        return [], None
    for e in it:
        st = _lstat(e.path)
        if st is None or _baglanti_mi(st) or not stat.S_ISDIR(st.st_mode):
            continue
        if asla_dizin_mi(e.name) or not rx.fullmatch(e.name):
            continue
        # içindekiler yalnız beklenen türde olmalı (kullanıcı kendi dosyasını koymuşsa klasör bizim sayılmaz)
        try:
            ic = list(os.scandir(e.path))
        except OSError:
            continue
        if any(x.is_dir(follow_symlinks=False) for x in ic) and icerik != "*":
            continue
        if icerik != "*" and any(not fnmatch.fnmatchcase(_kucuk(x.name), _kucuk(icerik)) for x in ic):
            continue
        say, bayt = _bayt_ve_say(e.path)
        if say is None:
            continue
        mt = st.st_mtime
        if ZAMAN_DESEN.match(e.name):
            with contextlib.suppress(ValueError):
                mt = datetime.strptime(e.name, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).timestamp()
        girdi.append({"ad": e.name, "yol": e.path, "bayt": bayt, "mt": mt, "mtns": st.st_mtime_ns, "klasor": True,
                      "dosya": say})
    return girdi, None


def _tara_yedek_dosyalari(kural, kok, simdi_ts, ev=None):
    try:
        rx = re.compile(kural.get("desen_regex") or r"(?!x)x")
    except re.error:
        return [], "desen_regex geçersiz"
    if "ad" not in rx.groupindex:
        return [], "desen_regex `ad` grubu içermiyor"
    ev = Path(ev) if ev else _ev()
    kokler = []
    for d in kural.get("dizinler") or ["."]:
        s = str(d)
        if s.startswith("~/"):
            bagil = s[2:].replace("\\", "/")
            if bagil in DIS_DIZIN_IZIN:
                kokler.append(ev / bagil)
            continue
        c = _dizin_coz(kok, s)
        if c is not None:
            kokler.append(c)
    gruplar = {}
    for d in kokler:
        for ad, yol, st in _girdiler(d, lambda a: True):
            m = rx.fullmatch(ad)
            if not m:
                continue
            gruplar.setdefault((str(d), m.group("ad")), []).append(
                {"ad": ad, "yol": yol, "bayt": st.st_size, "mt": st.st_mtime, "mtns": st.st_mtime_ns,
                 "klasor": False, "dosya": 1})
    gidecek_hepsi, kalan_hepsi = [], []
    en_cok = int(kural.get("en_cok") or 10)
    for liste in gruplar.values():
        liste.sort(key=lambda g: g["ad"], reverse=True)               # ad sonundaki 14 haneli zaman: yeni önde
        kalan_hepsi += liste[:en_cok]
        gidecek_hepsi += [(g, f"en yeni {en_cok} dışı") for g in liste[en_cok:]]
    return ("yedek", gidecek_hepsi, kalan_hepsi), None


def _kilit_bos_mu(yol):
    """İşletim sistemi kilidi (`suru.dosya_kilidi`: 0 baytlık dosyada 1 baytlık kilit) şu an kimsede değil mi."""
    try:
        with open(yol, "a+b") as f:
            f.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        return True
    except (OSError, ImportError):
        return False


def _kilit_yetim_mi(yol, st, kural, simdi_ts):
    yas = simdi_ts - st.st_mtime
    if yas < float(kural.get("azami_dk") or 60) * 60.0:
        return False
    if st.st_size == 0:
        return _kilit_bos_mu(yol)                                      # işletim sistemi kilidi
    try:
        with open(yol, "rb") as f:
            pid = int((f.read(32) or b"0").decode("ascii", "ignore").strip() or 0)
    except (OSError, ValueError):
        return True                                                    # okunamayan bayat kilit
    return devam.pid_canli(pid) is False or pid == 0


def _tara_kilitler(kural, kok, simdi_ts):
    dizinler = []
    ana = _dizin_coz(kok, kural.get("dizin"))
    if ana is None:
        return [], "dizin geçersiz"
    dizinler.append(ana)
    if str(kural.get("dizin") or ".") == ".":
        dizinler += [d for d in (_dizin_coz(kok, a) for a in kural.get("alt_dizinler") or []) if d is not None]
    desen = kural.get("desen") or "*.lock"
    girdi = []
    for d in dizinler:
        for ad, yol, st in _girdiler(d, lambda a: fnmatch.fnmatchcase(_kucuk(a), _kucuk(desen))):
            if _kilit_yetim_mi(yol, st, kural, simdi_ts):
                girdi.append({"ad": ad, "yol": yol, "bayt": st.st_size, "mt": st.st_mtime, "mtns": st.st_mtime_ns,
                              "klasor": False, "dosya": 1})
    return girdi, None


def kural_tara(kural, kok, simdi_ts, ev=None):
    """Tek kural: {"ad","tur","aday":[{yol,bayt,dosya,neden,...}],"taranan","kalan","kalan_bayt","hata"}."""
    tur = kural.get("tur")
    ad = kural.get("ad") or tur
    r = {"ad": ad, "tur": tur, "otomatik": bool(kural.get("otomatik")), "onay": kural.get("onay"),
         "aciklama": kural.get("aciklama"), "aday": [], "taranan": 0, "kalan": 0, "kalan_bayt": 0, "hata": None}
    if tur not in TUR_BILINEN:
        r["hata"] = f"bilinmeyen tür: {tur}"
        return r
    if tur == "dosyalar":
        girdi, hata = _tara_dosyalar(kural, kok, simdi_ts)
        gidecek = sec(girdi, kural, simdi_ts)
    elif tur == "klasorler":
        girdi, hata = _tara_klasorler(kural, kok, simdi_ts)
        gidecek = sec(girdi, kural, simdi_ts)
    elif tur == "kilitler":
        girdi, hata = _tara_kilitler(kural, kok, simdi_ts)
        gidecek = [(g, "yetim kilit") for g in girdi]
    else:
        sonuc, hata = _tara_yedek_dosyalari(kural, kok, simdi_ts, ev)
        if hata:
            r["hata"] = hata
            return r
        _, gidecek, kalan_g = sonuc
        girdi = [g for g, _ in gidecek] + kalan_g
    if hata:
        r["hata"] = hata
        return r
    gidenler = {id(g) for g, _ in gidecek}
    r["taranan"] = len(girdi)
    r["kalan"] = sum(1 for g in girdi if id(g) not in gidenler)
    r["kalan_bayt"] = sum(g["bayt"] for g in girdi if id(g) not in gidenler)
    for g, neden in gidecek:
        r["aday"].append({"yol": g["yol"], "ad": g["ad"], "bayt": g["bayt"], "dosya": g.get("dosya", 1),
                          "klasor": g.get("klasor", False), "mtns": g.get("mtns"), "neden": neden})
    return r


# ------------------------------------------------------------------ silme
def _sil(aday, izinli, ev=None):
    """Tek adayı siler. (silinen_dosya, bayt, atlama_nedeni). Her güvence silmeden hemen önce yeniden denetlenir."""
    yol = aday["yol"]
    st = _lstat(yol)
    if st is None:
        return 0, 0, "yok"
    if _baglanti_mi(st):
        return 0, 0, "bağlantı"
    ad = os.path.basename(yol)
    if aday.get("klasor"):
        if asla_dizin_mi(ad):
            return 0, 0, "korunan klasör"
    elif asla_dosya_mi(ad):
        return 0, 0, "korunan dosya"
    if not any(_icinde(yol, k) for k in izinli):
        return 0, 0, "kök dışı"
    if aday.get("mtns") is not None and st.st_mtime_ns != aday["mtns"]:
        return 0, 0, "değişti"
    if aday.get("klasor"):
        say, bayt = _bayt_ve_say(yol)
        if say is None:
            return 0, 0, "bağlantı içeriyor"
        shutil.rmtree(yol, ignore_errors=False, onerror=_yaz_izni_ver_sil)
        return (say, bayt, None) if not os.path.exists(yol) else (0, 0, "silinemedi")
    try:
        os.unlink(yol)
    except PermissionError:
        try:
            os.chmod(yol, stat.S_IWRITE)
            os.unlink(yol)
        except OSError:
            return 0, 0, "kullanımda"
    except OSError:
        return 0, 0, "silinemedi"
    return 1, st.st_size, None


def _yaz_izni_ver_sil(fn, yol, exc):
    with contextlib.suppress(OSError):
        os.chmod(yol, stat.S_IWRITE)
        fn(yol)


# ------------------------------------------------------------------ plan ve uygulama
def _politika():
    return disk.politika()


def _kurallar(pol):
    return [k for k in (pol.get("kurallar") or []) if isinstance(k, dict)]


def durum_budama_say(simdi_ts, gun):
    """`durum.json` içinde süresi `gun` günden fazla önce dolmuş SOR kararı sayısı (salt okur)."""
    from . import kota
    n = 0
    for x in (kota.durum_oku().get("sor_kararlari") or []):
        b = _bitis_ts(x)
        if b is not None and simdi_ts - b > gun * 86400.0:
            n += 1
    return n


def _bitis_ts(x):
    from .veri import zaman_coz
    z = zaman_coz((x or {}).get("bitis")) if isinstance(x, dict) else None
    return z.timestamp() if z else None


def durum_budama_uygula(gun):
    """Süresi dolalı `gun` günden fazla olan SOR kararlarını `kota.durum_guncelle` ile (kilitli, atomik) atar."""
    from . import kota
    simdi_ts = time.time()
    sayac = {"n": 0}

    def f(d):
        L = d.get("sor_kararlari")
        if not isinstance(L, list):
            return
        tut = [x for x in L if not (isinstance(x, dict) and _bitis_ts(x) is not None
                                    and simdi_ts - _bitis_ts(x) > gun * 86400.0)]
        sayac["n"] = len(L) - len(tut)
        if sayac["n"]:
            d["sor_kararlari"] = tut
    if durum_budama_say(simdi_ts, gun):
        kota.durum_guncelle(f)
    return sayac["n"]


def jsonl_plani(kok, pol, simdi, kuru=True):
    """Politikadaki günlüklerin kırpma sonucu (kuru: yazmaz). [{ad, yol, oncesi, sonrasi, atilan_satir, degisti}]"""
    out = []
    for ad, k in (pol.get("jsonl") or {}).items():
        if not isinstance(k, dict) or not k.get("dosya") or not k.get("azami_bayt"):
            continue
        yol = _dizin_coz(kok, os.path.dirname(str(k["dosya"])) or ".")
        if yol is None:
            continue
        yol = yol / os.path.basename(str(k["dosya"]))
        r = disk.jsonl_buda(yol, int(k["azami_bayt"]), k.get("azami_gun"), float(k.get("hedef_oran") or 0.5),
                            simdi=simdi, kuru=kuru)
        if r is None:
            continue
        out.append(dict(r, ad=ad, yol=str(yol)))
    return out


def plan_olustur(kok=None, simdi=None, pol=None, ev=None, yalniz=None):
    """Tüm kuralların taraması (salt okur). `yalniz`: kural adları (None: hepsi)."""
    kok = Path(kok or durum_dizini())
    simdi = simdi or simdi_utc()
    pol = pol if pol is not None else _politika()
    simdi_ts = simdi.timestamp()
    kurallar = []
    for k in _kurallar(pol):
        if yalniz and k.get("ad") not in yalniz:
            continue
        kurallar.append(kural_tara(k, kok, simdi_ts, ev))
    return {"kok": str(kok), "zaman": simdi.isoformat(timespec="seconds"), "kurallar": kurallar,
            "jsonl": jsonl_plani(kok, pol, simdi, kuru=True)}


def secili_mi(kural, kapsam):
    """kapsam: "otomatik" (yalnız otomatik, onaysız), "normal" (onaysız hepsi), "yedekler" (hepsi)."""
    if kapsam == "yedekler":
        return True
    if kural.get("onay"):
        return False
    if kapsam == "otomatik":
        return bool(kural.get("otomatik"))
    return True


def uygula(plan, kapsam="normal", kok=None, ev=None, bitis=None, pol=None):
    """Plandaki seçili adayları siler, günlükleri kırpar, bayat SOR kararını atar. `bitis` (perf_counter): bütçe
    aşılırsa durur. Dönüş {silinen, bayt, atlanan:{neden:n}, kirpilan:[...], kismi: bool, sonraki: indeks|None}."""
    kok = Path(kok or plan["kok"])
    izinli = izinli_koklar(kok, ev)
    pol = pol if pol is not None else _politika()
    simdi = datetime.fromisoformat(plan["zaman"])
    r = {"silinen": 0, "dosya": 0, "bayt": 0, "atlanan": {}, "kirpilan": [], "kismi": False, "sonraki": None,
         "durum_budama": 0, "kurallar": {}}
    for i, kr in enumerate(plan["kurallar"]):
        if bitis is not None and time.perf_counter() > bitis:
            r["kismi"], r["sonraki"] = True, i
            break
        if not secili_mi(kr, kapsam) or kr.get("hata"):
            continue
        ks = {"silinen": 0, "bayt": 0}
        for a in kr["aday"]:
            d, b, neden = _sil(a, izinli, ev)
            if neden:
                r["atlanan"][neden] = r["atlanan"].get(neden, 0) + 1
                continue
            r["silinen"] += 1
            r["dosya"] += d
            r["bayt"] += b
            ks["silinen"] += 1
            ks["bayt"] += b
        r["kurallar"][kr["ad"]] = ks
    if not r["kismi"]:
        for j in jsonl_plani(kok, pol, simdi, kuru=False):
            if j.get("degisti"):
                r["kirpilan"].append({"ad": j["ad"], "oncesi": j["oncesi"], "sonrasi": j["sonrasi"],
                                      "atilan_satir": j["atilan_satir"]})
                r["bayt"] += max(0, j["oncesi"] - j["sonrasi"])
        gun = (pol.get("durum_budama") or {}).get("sor_kararlari_bayat_gun")
        if gun:
            with contextlib.suppress(Exception):
                r["durum_budama"] = durum_budama_uygula(float(gun))
    return r


# ------------------------------------------------------------------ günlük otomatik rotasyon
def _isaret_yolu(kok):
    return Path(kok) / ISARET


def isaret_oku(kok=None):
    try:
        with open(_isaret_yolu(kok or durum_dizini()), "rb") as f:
            v = json.loads(f.read(4096).decode("utf-8-sig"))
        return v if isinstance(v, dict) and isinstance(v.get("at"), (int, float)) else None
    except (OSError, ValueError):
        return None


def _isaret_yaz(kok, v):
    yol = _isaret_yolu(kok)
    try:
        os.makedirs(os.path.dirname(yol), exist_ok=True)
        gecici = f"{yol}.{os.getpid()}.{uuid.uuid4().hex[:6]}.tmp"
        with open(gecici, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(v, ensure_ascii=False))
        for i in range(6):
            try:
                os.replace(gecici, yol)
                return True
            except PermissionError:
                time.sleep(0.01 * (i + 1))
        with contextlib.suppress(OSError):
            os.unlink(gecici)
    except OSError:
        pass
    return False


def otomatik(simdi=None, kok=None, pol=None, ev=None, butce_ms=None):
    """Günde bir kez ucuz rotasyon. Taze işaret varsa tek `open` + `json` (≈0,1 ms) ve None döner. Dönüş: None
    (bugün yapıldı / başkası yapıyor) ya da `uygula` sonucu. Hiçbir hata dışarı sızmaz."""
    try:
        return _otomatik(simdi, kok, pol, ev, butce_ms)
    except Exception:
        return None


def _otomatik(simdi, kok, pol, ev, butce_ms):
    kok = Path(kok or durum_dizini())
    simdi = simdi or simdi_utc()
    now = simdi.timestamp()
    pol = pol if pol is not None else _politika()
    oto = pol.get("otomatik") or {}
    aralik = float(oto.get("aralik_saat") or 24) * 3600.0
    yarim = float(oto.get("yarim_kalirsa_dk") or 10) * 60.0
    butce = float(butce_ms if butce_ms is not None else (oto.get("sure_butcesi_ms") or 50)) / 1000.0
    m = isaret_oku(kok)
    if m:
        gecen = now - float(m["at"])
        if m.get("durum") == "bitti" and 0 <= gecen < aralik:
            return None                                             # bugün yapıldı (ucuz yol)
        if m.get("durum") in ("suruyor", "kismi") and 0 <= gecen < yarim:
            return None                                             # başkası yapıyor / yarım: kısa süre bekle
    if not kok.is_dir():
        return None
    bas = time.perf_counter()
    jeton = uuid.uuid4().hex
    ilk = int(m.get("sonraki") or 0) if m and m.get("durum") == "kismi" else 0
    if not _isaret_yaz(kok, {"sema": 1, "at": now, "durum": "suruyor", "sahip": jeton, "pid": os.getpid(),
                             "sonraki": ilk}):
        return None
    ok = isaret_oku(kok)
    if not ok or ok.get("sahip") != jeton:
        return None                                                 # yaz-oku-doğrula: başka süreç kazandı
    bitis = bas + butce
    kurallar = _kurallar(pol)
    oto_kurallar = [k for k in kurallar if secili_mi(k, "otomatik")]
    # tarama da bütçeli: sırayla tara + uygula; yarım kalırsa kaldığı kuraldan sürer
    sonuc = {"silinen": 0, "dosya": 0, "bayt": 0, "atlanan": {}, "kirpilan": [], "kismi": False, "sonraki": None,
             "durum_budama": 0, "kurallar": {}}
    izinli = izinli_koklar(kok, ev)
    for i in range(ilk, len(oto_kurallar)):
        if time.perf_counter() > bitis:
            sonuc["kismi"], sonuc["sonraki"] = True, i
            break
        kr = kural_tara(oto_kurallar[i], kok, now, ev)
        if kr.get("hata"):
            continue
        ks = {"silinen": 0, "bayt": 0}
        for a in kr["aday"]:
            d, b, neden = _sil(a, izinli, ev)
            if neden:
                sonuc["atlanan"][neden] = sonuc["atlanan"].get(neden, 0) + 1
                continue
            sonuc["silinen"] += 1
            sonuc["dosya"] += d
            sonuc["bayt"] += b
            ks["silinen"] += 1
            ks["bayt"] += b
        sonuc["kurallar"][kr["ad"]] = ks
    if not sonuc["kismi"]:
        for j in jsonl_plani(kok, pol, simdi, kuru=False):
            if j.get("degisti"):
                sonuc["kirpilan"].append({"ad": j["ad"], "oncesi": j["oncesi"], "sonrasi": j["sonrasi"],
                                          "atilan_satir": j["atilan_satir"]})
                sonuc["bayt"] += max(0, j["oncesi"] - j["sonrasi"])
        gun = (pol.get("durum_budama") or {}).get("sor_kararlari_bayat_gun")
        if gun and time.perf_counter() <= bitis:
            with contextlib.suppress(Exception):
                sonuc["durum_budama"] = durum_budama_uygula(float(gun))
    sure_ms = round((time.perf_counter() - bas) * 1000.0, 1)
    _isaret_yaz(kok, {"sema": 1, "at": now, "durum": "kismi" if sonuc["kismi"] else "bitti", "sahip": jeton,
                      "pid": os.getpid(), "sonraki": sonuc["sonraki"] or 0, "silinen": sonuc["dosya"],
                      "bayt": sonuc["bayt"], "sure_ms": sure_ms})
    sonuc["sure_ms"] = sure_ms
    return sonuc


# ------------------------------------------------------------------ sağlık özeti ve politika denetimi
def saglik(kok=None, simdi=None):
    """Durum dizininin dosya sayısı, boyutu ve son otomatik temizlik (salt okur): ofis/bant 'Kaynak kullanımı' ile aynı alanlar."""
    kok = Path(kok or durum_dizini())
    say = bayt = 0
    for d, _, dosyalar in os.walk(kok, followlinks=False):
        for ad in dosyalar:
            st = _lstat(os.path.join(d, ad))
            if st is not None and stat.S_ISREG(st.st_mode):
                say += 1
                bayt += st.st_size
    m = isaret_oku(kok)
    return {"dosya": say, "bayt": bayt, "son": m.get("at") if m else None, "silinen": (m or {}).get("silinen", 0),
            "kazanc": (m or {}).get("bayt", 0)}


def politika_denetle(pol=None):
    """Politika tutarlılığı (`ork kontrol`): bilinmeyen tür, bozuk regex, ters sayı, kök dışına çıkan dizin."""
    pol = pol if pol is not None else disk.politika(yeniden=True)
    hata = []
    if not pol:
        return ["data/temizlik.json okunamadı ya da boş (SON_ÇARE tavanları geçerli)"]
    adlar = set()
    for k in _kurallar(pol):
        ad = k.get("ad")
        if not ad or ad in adlar:
            hata.append(f"kural adı eksik ya da yinelenen: {ad!r}")
        adlar.add(ad)
        if k.get("tur") not in TUR_BILINEN:
            hata.append(f"{ad}: bilinmeyen tür {k.get('tur')!r}")
        for alan in ("azami_gun", "azami_dk", "en_cok", "azami_bayt"):
            v = k.get(alan)
            if v is not None and not (isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0):
                hata.append(f"{ad}: {alan} pozitif sayı olmalı")
        if k.get("desen_regex"):
            try:
                re.compile(k["desen_regex"])
            except re.error as e:
                hata.append(f"{ad}: desen_regex bozuk ({e})")
        for d in [k.get("dizin")] + list(k.get("alt_dizinler") or []):
            if d is not None and (os.path.isabs(str(d)) or ".." in Path(str(d)).parts):
                hata.append(f"{ad}: dizin kök dışına çıkıyor ({d})")
        for d in k.get("dizinler") or []:
            s = str(d)
            if s.startswith("~/") and s[2:] not in DIS_DIZIN_IZIN:
                hata.append(f"{ad}: izinsiz dış dizin ({s})")
            elif not s.startswith("~/") and (os.path.isabs(s) or ".." in Path(s).parts):
                hata.append(f"{ad}: dizin kök dışına çıkıyor ({s})")
        if k.get("onay") and k.get("otomatik"):
            hata.append(f"{ad}: onay isteyen kural otomatik olamaz")
    for ad, j in (pol.get("jsonl") or {}).items():
        if not isinstance(j, dict) or not j.get("dosya") or not (isinstance(j.get("azami_bayt"), int)
                                                                 and j["azami_bayt"] > 0):
            hata.append(f"jsonl {ad}: dosya ve pozitif azami_bayt gerekli")
    return hata


# ------------------------------------------------------------------ komut satırı
def _ozet_metni(plan, kapsam, sonuc=None):
    kok = plan["kok"]
    s = []
    kuru = sonuc is None
    s.append(f"TEMİZLE {'(kuru: hiçbir şey silinmedi) ' if kuru else '(uygulandı) '}· {kok}")
    s.append(f"{'KURAL':20s} {'TÜR':9s} {'SİLİNİR' if kuru else 'SİLİNDİ':>8s} {'KAZANÇ':>9s} {'KALIR':>6s}  NOT")
    top_dosya = top_bayt = 0
    onay_dosya = onay_bayt = 0
    for kr in plan["kurallar"]:
        if kr.get("hata"):
            s.append(f"{kr['ad']:20s} {kr['tur'] or '?':9s} {'-':>8s} {'-':>9s} {'-':>6s}  HATA {kr['hata']}")
            continue
        dosya = sum(a["dosya"] for a in kr["aday"])
        bayt = sum(a["bayt"] for a in kr["aday"])
        secili = secili_mi(kr, kapsam)
        if not kuru:
            ks = (sonuc.get("kurallar") or {}).get(kr["ad"])
            dosya, bayt = (ks["silinen"], ks["bayt"]) if ks else (0, 0)
        not_ = []
        if kr.get("onay"):
            not_.append("onay ister: --uygula --yedekleri-de")
        elif kuru and not kr.get("otomatik"):
            not_.append("yalnız elle")
        elif kuru:
            not_.append("günlük otomatik")
        if kr["aday"] and kuru and not secili and kr.get("onay"):
            onay_dosya += dosya
            onay_bayt += bayt
        elif secili:
            top_dosya += dosya
            top_bayt += bayt
        s.append(f"{kr['ad']:20s} {kr['tur']:9s} {dosya:>5d} dos {boyut_metni(bayt):>9s} {kr['kalan']:>6d}  "
                 + "; ".join(not_))
    jl = plan["jsonl"] if kuru else (sonuc.get("kirpilan") or [])
    if jl:
        s.append("GÜNLÜK KIRPMA (jsonl: dosya silinmez, yalnız eski satırlar)")
    for j in jl:
        atilan_b = max(0, j["oncesi"] - j["sonrasi"])
        if kuru and not j.get("degisti"):
            s.append(f"  {j['ad']:20s} {boyut_metni(j['oncesi']):>9s} tavan içinde, kırpılacak yok")
            continue
        s.append(f"  {j['ad']:20s} {boyut_metni(j['oncesi']):>9s} -> {boyut_metni(j['sonrasi'])}  "
                 f"({j['atilan_satir']} satır, {boyut_metni(atilan_b)})")
        top_bayt += atilan_b
    if kuru:
        n = durum_budama_say(time.time(), 1) if (_politika().get("durum_budama") or {}).get(
            "sor_kararlari_bayat_gun") else 0
        if n:
            s.append(f"DURUM  durum.json: süresi dolmuş {n} SOR kararı atılacak")
    elif sonuc.get("durum_budama"):
        s.append(f"DURUM  durum.json: süresi dolmuş {sonuc['durum_budama']} SOR kararı atıldı")
    s.append(f"TOPLAM {'silinecek' if kuru else 'silindi'}: {top_dosya} dosya · kazanç {boyut_metni(top_bayt)}"
             + (f" · onay isteyen yedek/araştırma: ek {onay_dosya} dosya, {boyut_metni(onay_bayt)}" if onay_dosya
                else ""))
    if not kuru and sonuc.get("atlanan"):
        s.append("ATLANAN " + ", ".join(f"{n} {k}" for k, n in sorted(sonuc["atlanan"].items())))
    return s


def _korunanlar(kok):
    """Kökteki ASLA korunan ve politikanın hiç dokunmadığı (tanınmayan) girdiler (yalnız adlar, salt okur)."""
    kor, tan = [], []
    try:
        adlar = sorted(os.listdir(kok), key=str.lower)
    except OSError:
        return kor, tan
    pol = _politika()
    kapsam_dizin = {str(k.get("dizin") or ".").split("/")[0] for k in _kurallar(pol)}
    kapsam_ad = {_kucuk(a) for k in _kurallar(pol) for a in (k.get("adlar") or [])}
    kapsam_jsonl = {_kucuk(os.path.basename(str(j.get("dosya")))) for j in (pol.get("jsonl") or {}).values()
                    if isinstance(j, dict)}
    for ad in adlar:
        yol = os.path.join(kok, ad)
        st = _lstat(yol)
        if st is None:
            continue
        dizin = stat.S_ISDIR(st.st_mode)
        if (dizin and asla_dizin_mi(ad) and ad not in kapsam_dizin) or (not dizin and asla_dosya_mi(ad)):
            kor.append(ad + ("/" if dizin else ""))
        elif dizin and ad in kapsam_dizin:
            continue
        elif not dizin and (_kucuk(ad) in kapsam_ad or _kucuk(ad) in kapsam_jsonl or ad.endswith((".tmp", ".bozuk",
                                                                                                  ".lock"))):
            continue
        else:
            tan.append(ad + ("/" if dizin else ""))
    return kor, tan


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ork temizle", description="Orkestra'nın kendi ürettiği dosyaları politikaya "
                                 "(data/temizlik.json) göre döndürür. Varsayılan KURU: ne silineceğini ve kazancı "
                                 "gösterir, hiçbir şey silmez.")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--kuru", action="store_true", help="yalnız göster (varsayılan)")
    g.add_argument("--uygula", action="store_true", help="onay istemeyen kuralları uygula")
    ap.add_argument("--yedekleri-de", dest="yedekler", action="store_true",
                    help="--uygula ile: otomatik yedek klasörlerinin ve araştırma çıktılarının son N dışındakini de sil")
    ap.add_argument("--kural", action="append", help="yalnız bu kural(lar)")
    ap.add_argument("--dizin", help="durum dizini (varsayılan: ORKESTRA_DIR ya da ~/.orkestra)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.yedekler and not a.uygula:
        ap.error("--yedekleri-de yalnız --uygula ile")
    kok = Path(a.dizin) if a.dizin else durum_dizini()
    if not kok.is_dir():
        print(f"HATA durum dizini yok: {kok}")
        return 3
    plan = plan_olustur(kok, yalniz=set(a.kural) if a.kural else None)
    kapsam = "yedekler" if a.yedekler else "normal"
    if not disk.politika(yeniden=True):
        print("UYARI politika dosyası yok ya da okunamadı (data/temizlik.json): yaş ve sayı kuralları uygulanamaz; "
              "beceriyi yeniden kur (UPDATE.md)", file=sys.stderr)
    sonuc = None
    if a.uygula:
        try:
            with surec.tek_kopya(kok / KILIT_DIZIN / "temizle.lock", "ork temizle", bayat_sn=1800.0):
                sonuc = uygula(plan, kapsam, kok)
        except surec.BaskaKopya as e:
            print(f"HATA {e}")
            return 5
    if a.json:
        print(json.dumps({"kuru": sonuc is None, "plan": {k: v for k, v in plan.items()}, "sonuc": sonuc},
                         ensure_ascii=False, indent=2, default=str))
        return 0
    for satir in _ozet_metni(plan, kapsam, sonuc):
        print(satir)
    kor, tan = _korunanlar(kok)
    if kor:
        print("KORUNAN (asla silinmez): " + ", ".join(kor))
    if tan:
        print("TANINMAYAN (politikada yok, dokunulmaz): " + ", ".join(tan))
    h = saglik(kok)
    print(f"DURUM {h['dosya']} dosya · {boyut_metni(h['bayt'])}"
          + (f" · son otomatik temizlik {datetime.fromtimestamp(h['son']).strftime('%Y-%m-%d %H:%M')}"
             if h["son"] else " · otomatik temizlik henüz çalışmadı"))
    if sonuc is None:
        print("Uygulamak için: ork temizle --uygula" + "  (yedekler de: --uygula --yedekleri-de)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
