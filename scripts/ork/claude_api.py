"""Claude API kredisi havuzu (`claude_api`): Claude modeli seçildiğinde iş ÖNCE Anthropic API kredisiyle (ayrı süreç:
`claude -p --bare`, yalnız API anahtarı), kredi bitince ya da anahtar yoksa Claude aboneliğiyle (Agent aracı) yürür.

Neden ayrı süreç: kredi yalnız API anahtarıyla yürütülen `claude -p` (ve Agent SDK, Messages API) çağrılarına geçer;
interaktif Claude Code, IDE/masaüstü ve Agent aracı (abonelik oturumu) kredi harcamaz. Anahtar KÜRESEL
`ANTHROPIC_API_KEY` olamaz (interaktif Claude Code'u API faturasına çevirir): kullanıcı ortam değişkeni
`ORKESTRA_CLAUDE_API_KEY` adıyla tutulur ve yalnız bu havuzun çocuk sürecine `ANTHROPIC_API_KEY` olarak verilir;
`--bare` kipi OAuth/keychain okumaz, yani çağrı abonelikten asla düşemez. Diğer bütün çocuk süreçlerden `ANTHROPIC_*`
kimlik değişkenleri temizlenir (suru.temiz_ortam).

Kredi defteri (`~/.orkestra/claude_api_defter.json`, korunan dosya): dönem başlangıcı, dönem harcaması (USD), son hata,
tükenme/kilit. Kalan = aylık kredi - dönem harcaması: TAHMİNDİR (Konsol bakiyesi API'den okunamaz); `ork claude-api
defter --kalan USD` ile Konsol'dan eşitlenir. Kesin tükenme sinyali "credit balance is too low" (ya da eşdeğer 400/402
sınıfı): havuz dönem sonuna ya da 24 saate (hangisi önceyse) kilitlenir. 429/529/ağ hatası kilitlemez.

Sır: anahtar yalnız ortamdan okunur; log, hata, defter, rapor, `ork kota` çıktısı ve makbuzda `sk-ant-` deseni ya da
anahtar değeri bulunmaz (`suz`). Model çağrısı yalnız `is_yurut`ta (taşıyıcı üzerinden); kota/seçim yolunda ağ yok.
"""
import argparse
import copy
import glob
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import surec
from .veri import VeriHatasi, durum_dizini, json_oku, simdi_utc, zaman_coz

ANAHTAR_ENV = "ORKESTRA_CLAUDE_API_KEY"          # yalnız bu havuzun anahtarı (kullanıcı ortam değişkeni)
CIPLAK_ANAHTAR_ENV = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")      # küresel olarak KULLANILMAZ (uyarı)
HAVUZ = PLATFORM = "claude_api"
YOL = "claude-api"
OKUYUCU = "claude_api_defter"
PENCERE = "ay"
DEFTER_AD = "claude_api_defter.json"
DEFTER_SEMA = 1
GIZLI = "[GİZLİ]"
SIR_DESEN = re.compile(r"sk-ant-[A-Za-z0-9_-]+")
ANAHTAR_BICIM = re.compile(r"^[A-Za-z0-9_-]{16,}$")        # CLI: yalnız harf, rakam, tire, alt çizgi
CIKIS_ABONELIK = 6                                          # `ork claude-api calistir`: abonelik yolu gerek
EFORLAR = ("low", "medium", "high", "xhigh", "max")
IZINLI_ARACLAR = ("Read", "Grep", "Glob")                    # yalnız salt okuma; Bash/Edit/Write/Web yok
DONEM_DK = 31 * 1440                                         # havuz penceresi uzunluğu (en uzun dönem)
ZORUNLU_BAYRAKLAR = ("--print", "--bare", "--model", "--output-format", "--max-budget-usd",
                     "--no-session-persistence", "--tools", "--permission-prompts")
# `claude --help`te görünmeyen ama ikilide tanımlı (2.1.332'de doğrulandı) isteğe bağlı bayrak: yalnız kullanıcı isterse
GIZLI_BAYRAKLAR = ("--max-turns",)
# çocuk süreçte bu adlarla başlayanlar atılır: yalnız bu havuzun anahtarı `ANTHROPIC_API_KEY` olarak yeniden eklenir
COCUK_ATILAN_ONEKLER = ("ANTHROPIC_", "CLAUDE_CODE_USE_", "CLAUDE_CODE_OAUTH")

VARSAYILAN = {
    "acik": False, "aylik_kredi_usd": 200.0, "dongu_baslangic_gunu": 1, "anahtar_bitis_tarihi": None,
    "anahtar_uyari_gun": 7, "dusuk_kalan_usd": 3.0, "paralel": 2, "butce_carpani": 3.0, "butce_taban_usd": 0.5,
    "zaman_asimi_sn": 900, "max_tur": None, "kilit_saat": 24, "ikili_yolu": None, "defter_is_tavan": 300,
    "yeniden_dene": {"429": {"en_cok": 2, "bekle_sn": 30, "bekle_tavan_sn": 120},
                      "529": {"en_cok": 2, "bekle_sn": 15, "bekle_tavan_sn": 60},
                      "ag": {"en_cok": 1, "bekle_sn": 10, "bekle_tavan_sn": 30}},
}
_KILIT = threading.RLock()
_REZERV = {"usd": 0.0}
_REZERV_KILIT = threading.Lock()
_BAYRAK_ONBELLEK = {}


# ================================================================== ayar (kullanıcı kuralı claude_api)
def _derin_birlestir(d, k):
    for ad, v in (k or {}).items():
        if str(ad).startswith("_"):
            continue
        if isinstance(v, dict) and isinstance(d.get(ad), dict):
            _derin_birlestir(d[ad], v)
        else:
            d[ad] = v
    return d


def _sayi(x, varsayilan, alt=None, ust=None, hata=None, ad=""):
    try:
        if isinstance(x, bool):
            raise ValueError
        v = float(x)
        if not math.isfinite(v) or (alt is not None and v < alt) or (ust is not None and v > ust):
            raise ValueError
        return v
    except (TypeError, ValueError):
        if hata is not None and x is not None:
            hata.append(f"claude_api.{ad}: geçersiz değer {x!r} (varsayılan {varsayilan} kullanıldı)")
        return float(varsayilan)


def tarih_coz(x):
    """'2026-12-31' (düz tarih) -> date ya da None."""
    if isinstance(x, date) and not isinstance(x, datetime):
        return x
    try:
        return date.fromisoformat(str(x).strip()[:10]) if x else None
    except ValueError:
        return None


def ayar(veri):
    """Birleşik ayar: kod varsayılanı < siniflar.json `claude_api` (genel) < kullanıcı kuralı `claude_api`. Geçersiz
    değer varsayılana döner ve `_hatalar` listesine yazılır (denetim). `acik` yalnız kesin `true` ile açılır."""
    d = copy.deepcopy(VARSAYILAN)
    _derin_birlestir(d, (getattr(veri, "siniflar", None) or {}).get("claude_api"))
    _derin_birlestir(d, (getattr(veri, "kurallar", None) or {}).get("claude_api"))
    h = []
    d["acik"] = d.get("acik") is True
    d["aylik_kredi_usd"] = _sayi(d.get("aylik_kredi_usd"), VARSAYILAN["aylik_kredi_usd"], 0.01, None, h, "aylik_kredi_usd")
    g = _sayi(d.get("dongu_baslangic_gunu"), 1, 1, 28, h, "dongu_baslangic_gunu")
    d["dongu_baslangic_gunu"] = int(g)
    d["anahtar_uyari_gun"] = int(_sayi(d.get("anahtar_uyari_gun"), 7, 0, 365, h, "anahtar_uyari_gun"))
    d["dusuk_kalan_usd"] = _sayi(d.get("dusuk_kalan_usd"), 3.0, 0, None, h, "dusuk_kalan_usd")
    d["paralel"] = int(_sayi(d.get("paralel"), 2, 1, 8, h, "paralel"))
    d["butce_carpani"] = _sayi(d.get("butce_carpani"), 3.0, 1, 20, h, "butce_carpani")
    d["butce_taban_usd"] = _sayi(d.get("butce_taban_usd"), 0.5, 0.01, None, h, "butce_taban_usd")
    d["zaman_asimi_sn"] = int(_sayi(d.get("zaman_asimi_sn"), 900, 10, 7200, h, "zaman_asimi_sn"))
    d["kilit_saat"] = _sayi(d.get("kilit_saat"), 24, 0.1, 24 * 31, h, "kilit_saat")
    d["defter_is_tavan"] = int(_sayi(d.get("defter_is_tavan"), 300, 10, 5000, h, "defter_is_tavan"))
    if d.get("max_tur") is not None:
        d["max_tur"] = int(_sayi(d.get("max_tur"), 0, 1, 500, h, "max_tur")) or None
    bt = d.get("anahtar_bitis_tarihi")
    d["anahtar_bitis"] = tarih_coz(bt)
    if bt and d["anahtar_bitis"] is None:
        h.append(f"claude_api.anahtar_bitis_tarihi: düz tarih bekleniyor (YYYY-MM-DD), verilen {bt!r}")
    d["_hatalar"] = h
    return d


def ayar_var_mi(veri):
    return isinstance((getattr(veri, "kurallar", None) or {}).get("claude_api"), dict)


def acik_mi(veri):
    return ayar_var_mi(veri) and veri.kurallar["claude_api"].get("acik") is True


# ================================================================== sır süzgeci ve anahtar
def suz(metin, anahtar=None):
    """Hata metinlerinden anahtar desenini ve bilinen değeri atar (log, defter, rapor, makbuz hiçbir yerde anahtar yok)."""
    s = str(metin if metin is not None else "")
    s = SIR_DESEN.sub(GIZLI, s)
    for g in {anahtar, os.environ.get(ANAHTAR_ENV), os.environ.get("ANTHROPIC_API_KEY")}:
        if g and len(str(g)) >= 8:
            s = s.replace(str(g), GIZLI)
    return re.sub(r"(?i)\b(x-api-key|authorization)\b(\s*[:=]\s*)(?:bearer\s+)?[^\s,;\"']+", r"\1\2" + GIZLI, s)


def anahtar_oku():
    """Anahtar değeri (bellekte) ya da None. Ortam değişkeni, yoksa (Windows) kullanıcı ortamı. ASLA yazdırılmaz."""
    from . import kota
    try:
        v = kota.anahtar_oku(ANAHTAR_ENV)
    except Exception:
        v = None
    return v.strip() if isinstance(v, str) and v.strip() else None


def anahtar_durumu(anahtar=None):
    """'var' | 'yok' | 'bicim_gecersiz' (değer yazılmaz)."""
    k = anahtar if anahtar is not None else anahtar_oku()
    if not k:
        return "yok"
    return "var" if ANAHTAR_BICIM.match(k) else "bicim_gecersiz"


def kuresel_anahtar_adlari(ortam=None):
    """Küresel (interaktif Claude Code'u API faturasına çeviren) kimlik değişkeni ADLARI: yalnız ad döner."""
    o = os.environ if ortam is None else ortam
    out = [a for a in CIPLAK_ANAHTAR_ENV if o.get(a)]
    if ortam is None and os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                for a in CIPLAK_ANAHTAR_ENV:
                    try:
                        if winreg.QueryValueEx(k, a)[0] and a not in out:
                            out.append(a)
                    except OSError:
                        pass
        except OSError:
            pass
    return out


# ================================================================== dönem ve kredi defteri
def donem_sinirlari(simdi, gun):
    """(başlangıç, bitiş): kullanıcının döngü günü (1-28) tabanlı, UTC gün sınırı. Kredi dönemi bu iki an arasıdır."""
    g = max(1, min(28, int(gun)))
    t = (simdi or simdi_utc()).astimezone(timezone.utc)
    if t.day >= g:
        bas = date(t.year, t.month, g)
    else:
        y, m = (t.year - 1, 12) if t.month == 1 else (t.year, t.month - 1)
        bas = date(y, m, g)
    y2, m2 = (bas.year + 1, 1) if bas.month == 12 else (bas.year, bas.month + 1)
    bit = date(y2, m2, g)
    return (datetime(bas.year, bas.month, bas.day, tzinfo=timezone.utc),
            datetime(bit.year, bit.month, bit.day, tzinfo=timezone.utc))


def defter_yolu():
    return durum_dizini() / DEFTER_AD


def _iso(t):
    return t.astimezone(timezone.utc).isoformat(timespec="seconds") if t else None


def _bos_defter(bas):
    return {"sema": DEFTER_SEMA, "donem_baslangic": bas.date().isoformat(), "harcama_usd": 0.0, "cagri_sayisi": 0,
            "son_hata": None, "tukendi_tarihi": None, "kilit_bitis": None, "kilit_neden": None, "isler": {},
            "gecmis": [], "son_guncelleme": None}


def _defter_yukle():
    """(sözlük | None, bozuk). Dosya yok/boş -> (None, False); okunamayan JSON ya da sözlük değil -> (None, True)."""
    yol = defter_yolu()
    if not yol.exists():
        return None, False
    for i in range(4):
        try:
            metin = yol.read_text(encoding="utf-8-sig")
        except OSError:
            time.sleep(0.02 * (i + 1))
            continue
        if not metin.strip():
            return None, False
        try:
            d = json.loads(metin)
        except ValueError:
            return None, True
        return (d, False) if isinstance(d, dict) else (None, True)
    return None, True


def _normalle(d, simdi, a):
    """Eksik alanları tamamlar; yeni dönem başlamışsa harcama sıfırlanır (eski dönem `gecmis`e özetlenir)."""
    bas, bit = donem_sinirlari(simdi, a["dongu_baslangic_gunu"])
    d = dict(_bos_defter(bas), **(d if isinstance(d, dict) else {}))
    sd = tarih_coz(d.get("donem_baslangic"))
    if sd is None or sd < bas.date():
        if sd is not None:
            d["gecmis"] = (list(d.get("gecmis") or [])
                           + [{"donem": sd.isoformat(), "harcama_usd": round(float(d.get("harcama_usd") or 0), 4)}])[-6:]
        d.update(donem_baslangic=bas.date().isoformat(), harcama_usd=0.0, cagri_sayisi=0, tukendi_tarihi=None,
                 kilit_bitis=None, kilit_neden=None, isler={})
    try:
        d["harcama_usd"] = max(0.0, float(d.get("harcama_usd") or 0.0))
    except (TypeError, ValueError):
        d["harcama_usd"] = 0.0
    if not isinstance(d.get("isler"), dict):
        d["isler"] = {}
    return d, bas, bit


def defter_oku(simdi=None, a=None, veri=None):
    """(defter, bozuk, dönem_bitişi): salt okuma (dosyaya yazılmaz; yeni dönem bellekte uygulanır)."""
    a = a or ayar(veri)
    simdi = simdi or simdi_utc()
    ham, bozuk = _defter_yukle()
    d, _, bit = _normalle(ham, simdi, a)
    return d, bozuk, bit


def _kilit_al(sure=3.0):
    yol = str(defter_yolu()) + ".lock"
    son = time.monotonic() + sure
    while time.monotonic() < son:
        try:
            fd = os.open(yol, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return yol
        except (FileExistsError, PermissionError):
            try:
                if time.time() - os.path.getmtime(yol) > 30:
                    os.unlink(yol)
                    continue
            except OSError:
                pass
            time.sleep(0.005)
    return None


def defter_guncelle(fn, a, simdi=None):
    """Atomik oku-değiştir-yaz (iş parçacığı + süreç kilidi). Kuru kipte (`kota.yazmadan`) yalnız bellekte uygulanır.
    Bozuk dosya `.bozuk` adıyla kenara alınır. Yazılamazsa None."""
    from . import kota
    simdi = simdi or simdi_utc()
    with _KILIT:
        if kota.yazim_kapali():
            d, _, _ = defter_oku(simdi, a)
            fn(d)
            return d
        durum_dizini().mkdir(parents=True, exist_ok=True)
        kilit = _kilit_al()
        if not kilit:
            return None
        try:
            ham, bozuk = _defter_yukle()
            if bozuk:
                try:
                    os.replace(defter_yolu(), str(defter_yolu()) + ".bozuk")
                except OSError:
                    return None
                ham = None
            d, _, _ = _normalle(ham, simdi, a)
            fn(d)
            d["son_guncelleme"] = _iso(simdi)
            if len(d["isler"]) > int(a["defter_is_tavan"]):
                sirali = sorted(d["isler"].items(), key=lambda kv: str((kv[1] or {}).get("zaman") or ""))
                d["isler"] = dict(sirali[-int(a["defter_is_tavan"]):])
            tmp = Path(f"{defter_yolu()}.{os.getpid()}.{threading.get_ident()}.tmp")
            tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
            for i in range(8):
                try:
                    os.replace(tmp, defter_yolu())
                    break
                except PermissionError:
                    if i == 7:
                        try:
                            os.unlink(tmp)
                        except OSError:
                            pass
                        return None
                    time.sleep(0.02 * (i + 1))
            return d
        finally:
            try:
                os.unlink(kilit)
            except OSError:
                pass


def is_anahtari(is_id, oge_id):
    return f"{is_id or 'suru'}:{oge_id}"


def is_durumu(anahtar, simdi=None, a=None, veri=None):
    """Defterdeki iş kaydı ({durum: ok|abonelik, usd, zaman, model}) ya da None."""
    d, _, _ = defter_oku(simdi, a, veri)
    x = d["isler"].get(str(anahtar))
    return dict(x) if isinstance(x, dict) else None


def harcama_ekle(a, usd, anahtar=None, durum=None, model=None, simdi=None):
    """Dönem harcamasına ekler (gerçek ücretli çağrı, deneme başına bir kez); iş kaydı birikir, durum işaretlenir."""
    simdi = simdi or simdi_utc()
    usd = max(0.0, float(usd or 0.0))

    def f(d):
        d["harcama_usd"] = round(float(d["harcama_usd"]) + usd, 6)
        d["cagri_sayisi"] = int(d.get("cagri_sayisi") or 0) + (1 if usd > 0 else 0)
        if anahtar is not None:
            x = d["isler"].setdefault(str(anahtar), {"usd": 0.0})
            x["usd"] = round(float(x.get("usd") or 0.0) + usd, 6)
            x["zaman"] = _iso(simdi)
            if durum:
                x["durum"] = durum
            if model:
                x["model"] = str(model)[:80]
    return defter_guncelle(f, a, simdi)


def is_isaretle(a, anahtar, durum, model=None, simdi=None):
    """Harcama eklemeden iş durumunu ('ok' | 'abonelik') yazar: abonelik kaydı aynı işin API'de yeniden ücretlenmesini önler."""
    return harcama_ekle(a, 0.0, anahtar, durum, model, simdi)


def hata_yaz(a, sinif, metin, simdi=None):
    simdi = simdi or simdi_utc()
    kayit = {"zaman": _iso(simdi), "sinif": str(sinif)[:40], "metin": suz(metin)[:200]}
    return defter_guncelle(lambda d: d.__setitem__("son_hata", kayit), a, simdi)


def kilitle(a, neden, simdi=None, saat=None):
    """Havuzu dönem sonuna ya da `saat` (varsayılan kilit_saat = 24) saate, hangisi önceyse, kilitler."""
    simdi = simdi or simdi_utc()

    def f(d):
        bas, bit = donem_sinirlari(simdi, a["dongu_baslangic_gunu"])
        son = min(simdi + timedelta(hours=float(saat or a["kilit_saat"])), bit)
        d["kilit_bitis"] = _iso(son)
        d["kilit_neden"] = str(neden)[:40]
        if neden == "kredi_bitti":
            d["tukendi_tarihi"] = _iso(simdi)
    return defter_guncelle(f, a, simdi)


def kilit_ac(a, simdi=None):
    return defter_guncelle(lambda d: d.update(kilit_bitis=None, kilit_neden=None, tukendi_tarihi=None), a, simdi)


def defter_esitle(a, kalan=None, harcama=None, simdi=None):
    """Konsol'daki gerçek bakiyeye eşitler (kullanıcı çalıştırır): --kalan USD ya da --harcama USD."""
    if kalan is not None:
        harcama = max(0.0, float(a["aylik_kredi_usd"]) - float(kalan))
    h = max(0.0, float(harcama))
    return defter_guncelle(lambda d: d.update(harcama_usd=round(h, 6)), a, simdi)


# ================================================================== ikili ve bayraklar
def _calistirilabilir(y):
    if not y or not os.path.isfile(y):
        return False
    if os.name == "nt":
        return y.lower().endswith(".exe")            # .cmd/.ps1 kabukları boş argümanı ("--tools ''") bozar
    return os.access(y, os.X_OK)


def ikili_bul(a=None, which=shutil.which, ortam=None):
    """claude ikilisi: kullanıcı kuralı `ikili_yolu`, PATH, sonra npm önbelleği (npx). Bulunamazsa None (havuz
    "kapalı: ikili yok")."""
    o = os.environ if ortam is None else ortam
    adaylar = []
    ky = (a or {}).get("ikili_yolu")
    if ky:
        adaylar.append(os.path.expanduser(os.path.expandvars(str(ky))))
    for ad in ("claude", "claude.exe"):
        w = which(ad)
        if w:
            adaylar.append(w)
    ev = o.get("USERPROFILE") or str(Path.home())
    npx_kokleri = [os.path.join(k, "npm-cache", "_npx") for k in (o.get("LOCALAPPDATA"), os.path.join(ev, "AppData", "Local"))
                   if k] + [os.path.join(ev, ".npm", "_npx")]
    for kok in dict.fromkeys(npx_kokleri):
        for ad in ("claude.exe", "claude"):
            bulunan = [x for x in glob.glob(os.path.join(kok, "*", "node_modules", "@anthropic-ai", "claude-code-*", ad))
                       if os.path.isfile(x)]
            adaylar += sorted(bulunan, key=lambda x: os.path.getmtime(x), reverse=True)
    for y in dict.fromkeys(adaylar):
        if _calistirilabilir(y):
            return y
    return None


def yardim_bayraklari(exe, tasiyici, yeniden=False):
    """`claude --help` çıktısındaki bayrak adları (küme) ya da None (okunamadı). İkili yolu ve boyutuyla önbelleklenir."""
    try:
        anahtar = (str(exe), os.path.getsize(exe), int(os.path.getmtime(exe)))
    except OSError:
        anahtar = (str(exe), None, None)
    if not yeniden and anahtar in _BAYRAK_ONBELLEK:
        return _BAYRAK_ONBELLEK[anahtar]
    try:
        kod, out, err = tasiyici.surec([exe, "--help"], None, 30)
    except Exception:
        return None
    metin = (out or "") + "\n" + (err or "")
    kume = set(re.findall(r"(?<![\w-])(--[a-zA-Z][\w-]*)", metin))
    if kod != 0 or "--print" not in kume:
        return None
    _BAYRAK_ONBELLEK[anahtar] = kume
    return kume


def eksik_bayraklar(kume, a):
    """Zorunlu bayraklardan `--help`te görünmeyenler (boşsa komut güvenle kurulur); sürüm taşıyan `--effort` isteğe bağlı."""
    return [b for b in ZORUNLU_BAYRAKLAR if b not in (kume or set())]


def komut_uret(exe, kimlik, efor, butce_usd, a, araclar=None, kume=None):
    """Yalnız doğrulanmış bayraklar: -p --bare --model <kesin kimlik> --output-format json --max-budget-usd ...
    Prompt stdin'den gider. `--bare`: yalnız ANTHROPIC_API_KEY (OAuth/keychain okunmaz): abonelikten düşemez. Araç yok
    (`--tools ""`) ya da yalnız salt okuma araçları; `--fallback-model` asla (sessiz kalite düşüşü yok)."""
    k = kume or set()
    argv = [exe, "-p", "--bare", "--model", str(kimlik), "--output-format", "json",
            "--max-budget-usd", f"{max(float(butce_usd), 0.01):.2f}", "--no-session-persistence",
            "--permission-prompts", "none"]
    if efor in EFORLAR and (not k or "--effort" in k):
        argv += ["--effort", efor]
    izinli = [x for x in (araclar or []) if x in IZINLI_ARACLAR]
    argv += ["--tools", ",".join(izinli)]
    if a.get("max_tur"):
        argv += ["--max-turns", str(int(a["max_tur"]))]
    return argv


# ================================================================== çıktı ve hata sınıfı
def _sayi_ya_da_none(x):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and x >= 0 else None


def cikti_coz(out):
    """`claude -p --output-format json` çıktısı. Dönüş: {bulundu, hata, alt_tur, metin, maliyet, usage, api_durum,
    sonlanma, hatalar}. Nesne, nesne dizisi (son `result`) ya da JSON satırı kabul edilir; çözülemezse bulundu=False."""
    ham = (out or "").strip()
    obj = None
    if ham:
        try:
            obj = json.loads(ham)
        except ValueError:
            for satir in reversed(ham.splitlines()):
                satir = satir.strip()
                if satir.startswith("{") or satir.startswith("["):
                    try:
                        obj = json.loads(satir)
                        break
                    except ValueError:
                        continue
    if isinstance(obj, list):
        obj = next((x for x in reversed(obj) if isinstance(x, dict) and x.get("type") == "result"), None)
    if not isinstance(obj, dict) or (obj.get("type") not in (None, "result") and "result" not in obj):
        return {"bulundu": False, "hata": False, "metin": "", "hatalar": []}
    usage = obj.get("usage") if isinstance(obj.get("usage"), dict) else {}
    hatalar = [str(x) for x in (obj.get("errors") or []) if x] if isinstance(obj.get("errors"), list) else []
    metin = obj.get("result")
    alt = str(obj.get("subtype") or "")
    return {"bulundu": True, "hata": bool(obj.get("is_error")) or alt.startswith("error"), "alt_tur": alt,
            "metin": metin if isinstance(metin, str) else "", "maliyet": _sayi_ya_da_none(
                obj.get("total_cost_usd", obj.get("cost_usd"))), "usage": usage,
            "api_durum": obj.get("api_error_status") if isinstance(obj.get("api_error_status"), int) else None,
            "sonlanma": str(obj.get("terminal_reason") or obj.get("stop_reason") or ""), "hatalar": hatalar}


def tok_cikar(usage):
    u = usage or {}
    g = sum(float(u.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return {"giris": int(g), "cikis": int(float(u.get("output_tokens") or 0))}


def maliyet_hesapla(sonuc, fiyat, tahmin):
    """(usd, kaynak): `total_cost_usd` ölçümü > usage × liste fiyatı > iş tahmini (temkinli; kaynak 'tahmin'). Hatalı
    yanıtta ölçüm/usage yoksa ücret yok sayılır (429/529/kimlik hatası faturalanmaz; kaynak 'yok')."""
    c = sonuc.get("maliyet")
    if c is not None:
        return c, "olculen"
    u = sonuc.get("usage") or {}
    f = fiyat or {}
    if u and f.get("girdi") is not None and f.get("cikti") is not None:
        g = float(f["girdi"])
        onb = float(f["onbellek"]) if f.get("onbellek") is not None else g * 0.1
        usd = (float(u.get("input_tokens") or 0) * g + float(u.get("cache_creation_input_tokens") or 0) * g * 1.25
               + float(u.get("cache_read_input_tokens") or 0) * onb
               + float(u.get("output_tokens") or 0) * float(f["cikti"])) / 1e6
        return usd, "hesaplanan"
    if sonuc.get("hata"):
        return 0.0, "yok"
    return float(tahmin or 0.0), "tahmin"


KREDI_DESEN = re.compile(r"(?i)credit balance is too low|credit[_ ]balance|insufficient[_ ](?:credit|funds|balance)|"
                         r"billing[_ ]error|purchase credits|plans\s*&\s*billing|payment required")
ANAHTAR_DESEN = re.compile(r"(?i)invalid x-api-key|invalid api key|authentication_error|authentication required|"
                           r"not logged in|disabled organization|permission_error|oauth token|invalid auth token")
HIZ_DESEN = re.compile(r"(?i)rate[_ ]limit|too many requests|\b429\b")
YUK_DESEN = re.compile(r"(?i)overloaded|\b529\b|\b503\b|\b502\b|\b504\b|service unavailable|internal server error|"
                       r"api_error|\b500\b")
MODEL_DESEN = re.compile(r"(?i)not_found_error|model[^.\n]{0,40}(?:not found|not supported|does not exist|is not available)|"
                         r"invalid model|unknown model")
BAYRAK_DESEN = re.compile(r"(?i)unknown option|unrecognized (?:option|argument)|too many arguments|"
                          r"required option|invalid value for")
AG_DESEN = re.compile(r"(?i)econnreset|etimedout|enotfound|econnrefused|eai_again|network|socket hang|fetch failed|"
                      r"connection (?:error|reset|refused|timed)|timed? ?out")
RETRY_AFTER = re.compile(r"(?i)retry[- ]after\D{0,6}(\d+(?:\.\d+)?)")
TEKRAR_SURE = re.compile(r"(?i)try again in\s+(\d+(?:\.\d+)?)\s*(ms|s|sec|seconds?|m|min|minutes?)")
OLC_SINIFI = {"kredi_bitti": "kota", "butce": "kota", "hiz": "gecici", "yuk": "kapasite", "ag": "gecici",
              "anahtar": "kalici", "model": "kalici", "bayrak": "kalici", "bos_cikti": "bilinmiyor",
              "bilinmiyor": "bilinmiyor"}


def bekle_suresi(metin, varsayilan, tavan):
    """Metindeki Retry-After / 'try again in N s' (sn); yoksa varsayılan; tavanla sınırlı."""
    m = RETRY_AFTER.search(metin or "")
    if m:
        return min(max(float(m.group(1)), 1.0), float(tavan))
    m = TEKRAR_SURE.search(metin or "")
    if m:
        n, b = float(m.group(1)), m.group(2).lower()
        sn = n / 1000.0 if b == "ms" else (n * 60.0 if b.startswith("m") else n)
        return min(max(sn, 1.0), float(tavan))
    return min(float(varsayilan), float(tavan))


def hata_sinifla(metin, api_durum=None, alt_tur=None, cikis_kodu=None):
    """{sinif, kilit, tekrar}: kredi_bitti (kesin tükenme: kilit) | butce | anahtar (kilit) | hiz | yuk | model | bayrak |
    ag | bilinmiyor. Yalnız 429/529/ağ yeniden denenir; hiçbiri kilitlemez (tükenme ve anahtar hariç)."""
    m = str(metin or "")
    if alt_tur == "error_max_budget_usd":
        s = "butce"
    elif api_durum == 402 or KREDI_DESEN.search(m):
        s = "kredi_bitti"
    elif api_durum in (401, 403) or ANAHTAR_DESEN.search(m):
        s = "anahtar"
    elif api_durum == 429 or HIZ_DESEN.search(m):
        s = "hiz"
    elif api_durum in (500, 502, 503, 504, 529) or YUK_DESEN.search(m):
        s = "yuk"
    elif api_durum == 404 or MODEL_DESEN.search(m):
        s = "model"
    elif BAYRAK_DESEN.search(m):
        s = "bayrak"
    elif cikis_kodu == 124 or AG_DESEN.search(m):
        s = "ag"
    else:
        s = "bilinmiyor"
    return {"sinif": s, "kilit": s in ("kredi_bitti", "anahtar"), "tekrar": s in ("hiz", "yuk", "ag")}


# ================================================================== kullanılabilirlik ve kota kaydı
def _anahtar_uyari(a, simdi):
    """(kalan_gun | None, metin | None): anahtar bitiş tarihi (düz tarih) yaklaşıyorsa/geçtiyse."""
    b = a.get("anahtar_bitis")
    if not b:
        return None, None
    kalan = (b - simdi.astimezone(timezone.utc).date()).days
    if kalan < 0:
        return kalan, f"anahtar süresi {b.isoformat()} tarihinde doldu: yeni anahtar üret, bitiş tarihini güncelle"
    if kalan <= int(a.get("anahtar_uyari_gun", 7)):
        return kalan, f"anahtar bitişine {kalan} gün ({b.isoformat()}): yeni anahtar üret, ORKESTRA_CLAUDE_API_KEY'i yenile"
    return kalan, None


def durum(veri, simdi=None, a=None, ikili=None, anahtar=None):
    """Havuzun tam görünümü (model çağırmaz, yazmaz). `kullanilabilir` yalnız açık + geçerli anahtar + ikili + sağlam defter
    + kilitsiz iken True; kredi tahmini sıfırsa kullanilabilir yine True olabilir (kota 0: sığmıyor)."""
    simdi = simdi or simdi_utc()
    a = a or ayar(veri)
    d, bozuk, bit = defter_oku(simdi, a)
    ak = anahtar_durumu(anahtar)
    exe = ikili if ikili is not None else ikili_bul(a)
    kalan_gun, uyari = _anahtar_uyari(a, simdi)
    harcama = float(d["harcama_usd"])
    kalan = max(0.0, float(a["aylik_kredi_usd"]) - harcama)
    kilit = None
    kb = zaman_coz(d.get("kilit_bitis"))
    if kb and kb > simdi:
        kilit = {"bitis": kb, "neden": d.get("kilit_neden") or "kilit"}
    neden = None
    if not a["acik"]:
        neden = "kapalı (kullanıcı kuralı claude_api.acik=false)"
    elif ak == "yok":
        neden = f"anahtar yok ({ANAHTAR_ENV} ortamda tanımlı değil)"
    elif ak == "bicim_gecersiz":
        neden = f"anahtar biçimi geçersiz ({ANAHTAR_ENV}: yalnız harf, rakam, tire, alt çizgi; ≥16 karakter)"
    elif kalan_gun is not None and kalan_gun < 0:
        neden = uyari
    elif not exe:
        neden = "kapalı: ikili yok (claude PATH'te ya da npm önbelleğinde bulunamadı)"
    elif bozuk:
        neden = "defter bozuk (claude_api_defter.json okunamadı: `ork claude-api defter --kalan USD` ile yenile)"
    elif kilit:
        neden = f"kilitli ({kilit['neden']}) {kilit['bitis']:%Y-%m-%d %H:%M}Z'ye kadar"
    return {"acik": a["acik"], "anahtar": ak, "anahtar_kalan_gun": kalan_gun, "anahtar_uyari": uyari, "ikili": exe,
            "defter_bozuk": bozuk, "kilit": kilit, "aylik": float(a["aylik_kredi_usd"]), "harcama": harcama,
            "kalan": kalan, "kalan_oran": kalan / float(a["aylik_kredi_usd"]), "donem_bitis": bit,
            "son_hata": d.get("son_hata"), "kullanilabilir": neden is None, "neden": neden}


def kota_kaydi(veri, simdi=None, **k):
    """kota.oku için havuz kaydı: kapalıysa durum 'kapali' (seçici aday saymaz), değilse tek 'ay' penceresi."""
    simdi = simdi or simdi_utc()
    d = durum(veri, simdi, **k)
    notlar = [f"kalan ≈${d['kalan']:.2f} / ${d['aylik']:.0f} (tahmin; Konsol bakiyesi API'den okunamaz: "
              f"ork claude-api defter --kalan USD ile eşitle)"]
    if d["anahtar_uyari"]:
        notlar.append(d["anahtar_uyari"])
    if not d["kullanilabilir"]:
        return {"durum": "kapali", "pencereler": {}, "notlar": [d["neden"]] + notlar[1:]}
    return {"durum": "ok", "pencereler": {PENCERE: {"kalan": round(d["kalan_oran"], 6),
                                                    "sifirlama": _iso(d["donem_bitis"]), "kaynak": OKUYUCU}},
            "notlar": notlar}


def durum_satiri(veri, simdi=None, **k):
    """`ork kota` / `ork plan` tek satırı."""
    simdi = simdi or simdi_utc()
    d = durum(veri, simdi, **k)
    s = (f"Claude API kredisi: ≈${d['kalan']:.2f} kalan / ${d['aylik']:.0f} (tahmin), dönem sonu "
         f"{d['donem_bitis']:%Y-%m-%d}, anahtar: {'var' if d['anahtar'] == 'var' else 'yok' if d['anahtar'] == 'yok' else 'geçersiz'}")
    if not d["kullanilabilir"]:
        s += f" · {d['neden']}"
    elif d["anahtar_uyari"]:
        s += f" · UYARI {d['anahtar_uyari']}"
    return s


def anahtar_uyarilari(veri, simdi=None):
    """Anahtar bitişine ≤ `anahtar_uyari_gun` kala (ya da geçmişse) `ork sec` / `ork kota` uyarı satırı."""
    if not acik_mi(veri):
        return []
    a = ayar(veri)
    _, u = _anahtar_uyari(a, simdi or simdi_utc())
    return [f"UYARI claude_api: {u}"] if u else []


def denetle(veri, simdi=None, ortam=None):
    """`ork kontrol` politika uyarıları (çıkış kodunu bozmaz): küresel anahtar adı, açık havuzda eksik anahtar/ikili,
    bozuk defter, anahtar bitişi, geçersiz ayar. Değer yazılmaz."""
    simdi = simdi or simdi_utc()
    a = ayar(veri)
    out = []
    kuresel = kuresel_anahtar_adlari(ortam)
    if kuresel:
        out.append(f"claude_api: küresel {', '.join(kuresel)} ayarlı: interaktif Claude Code API faturasına geçer; "
                   f"kaldır, API anahtarını {ANAHTAR_ENV} adıyla tut")
    out += [f"claude_api: {h}" for h in a["_hatalar"]]
    d_ham, bozuk = _defter_yukle()
    if bozuk:
        out.append("claude_api: defter bozuk (claude_api_defter.json okunamadı)")
    if a["acik"]:
        d = durum(veri, simdi, a=a)
        if d["anahtar"] == "yok":
            out.append(f"claude_api: havuz açık ama anahtar yok ({ANAHTAR_ENV} tanımlı değil): abonelik yoluna düşer")
        elif d["anahtar"] == "bicim_gecersiz":
            out.append(f"claude_api: {ANAHTAR_ENV} biçimi geçersiz")
        if not d["ikili"]:
            out.append("claude_api: havuz açık ama claude ikilisi bulunamadı (kapalı: ikili yok)")
        if d["anahtar_uyari"]:
            out.append(f"claude_api: {d['anahtar_uyari']}")
        if d["kilit"]:
            out.append(f"claude_api: kilitli ({d['kilit']['neden']}) {d['kilit']['bitis']:%Y-%m-%d %H:%M}Z'ye kadar")
    return out


# ================================================================== platform ve havuz türetme (veri katmanı)
def turet(platformlar_ham, a, yasak=None):
    """(platform kaydı, havuz kaydı): kullanıcı kuralı açıksa Claude abonelik platformunun erişim listesi AYNEN
    yansıtılır (aynı katalog, kesin kimlik); yalnız yol, havuz ve yetenekler değişir. Kaynak platform bulunamazsa None.
    Ham platformlar.json'a hiçbir şey yazılmaz (yalnız bellekteki görünüm)."""
    if not a.get("acik"):
        return None
    pl = (platformlar_ham or {}).get("platformlar") or {}
    kaynak_id, kaynak = None, None
    for pid in sorted(pl):
        p = pl[pid]
        if isinstance(p, dict) and p.get("isci_yolu") in ("agent-araci", "claude-agent") and pid != PLATFORM:
            if p.get("host") or kaynak is None:
                kaynak_id, kaynak = pid, p
                if p.get("host"):
                    break
    if kaynak is None:
        return None
    e = kaynak.get("erisim")
    liste = list(e.items()) if isinstance(e, dict) else [(x.get("kimlik"), x) for x in (e or []) if isinstance(x, dict)]
    erisim = {}
    for kimlik, x in liste:
        if not kimlik or not isinstance(x, dict) or x.get("durum") == "kapsam_disi":
            continue
        if "fable" in str(kimlik).lower() or str(x.get("takma") or "").lower() == "fable":
            continue                                    # tek mutlak yasak: hiçbir yolda yansıtılmaz
        if yasak and yasak(kimlik):
            continue
        erisim[kimlik] = {"slug": x.get("slug") or kimlik, "eforlar": x.get("eforlar"), "havuz": HAVUZ,
                          "esdeger": x.get("esdeger", "tam"), "takma": x.get("takma"), "yol": YOL,
                          **{k: x[k] for k in ("kapanis", "z_duzeltme", "tekil_secim", "yalniz_siniflar",
                                               "turkce_son_metin") if x.get(k) is not None}}
    platform = {"ad": "Claude API kredisi (claude -p, API anahtarı)", "tur": "cli", "imza": "claude",
                "ucret": "abonelik", "durum": "aktif", "giris": "var", "host": False, "host_esdeger": kaynak_id,
                "isci_yolu": YOL, "yetenekler": {"web_arama": False}, "gizlilik": "ozel", "havuzlar": [HAVUZ],
                "varsayilan_efor": kaynak.get("varsayilan_efor"), "erisim": erisim,
                "cagri": {"tur": "komut", "sablon": "{ork} claude-api calistir --kimlik {kimlik} --efor {efor} "
                                                    "--brief {brief_dosyasi} --cikti {cikti} --veri {veri}",
                          "not": "araçsız metin işi; kredi bitince ya da anahtar yoksa çıkış 6: abonelik (Agent) yolu"},
                "durum_not": "türetilmiş: kullanıcı kuralı claude_api.acik=true (platformlar.json'a yazılmaz)"}
    havuz = {"platform": PLATFORM, "pencereler": [{"ad": PENCERE, "tur": "sabit", "uzunluk_dk": DONEM_DK,
                                                    "aciklama": "kredi dönemi (kullanıcı kuralı dongu_baslangic_gunu)"}],
             "karar": [PENCERE],
             "K_p": {"oncul": {PENCERE: float(a["aylik_kredi_usd"])}, "kalibre": None, "guven": "orta",
                     "kaynak": "kullanıcı kuralı claude_api.aylik_kredi_usd", "birim": "USD-e"},
             "s_p": {"varsayilan": 1.0}, "bedava": False, "harcanabilir": True, "gizlilik": "ozel",
             "okuyucu": OKUYUCU, "paylasan": [], "bitis": None}
    return platform, havuz


# ================================================================== iş yürütme (taşıyıcı üzerinden; testte sahte)
def tahmin_usd(veri, kimlik, efor, metin, boyut=None):
    """Brief boyutundan iş maliyeti tahmini (USD, liste fiyatı): giriş + çıkış token × fiyat × efor çarpanı."""
    from . import secici
    m = veri.model(kimlik) or {}
    f = m.get("fiyat") or {}
    g, c = secici.brief_tok_tahmini(metin or "", boyut, veri)
    if f.get("girdi") is not None and f.get("cikti") is not None:
        return (g * float(f["girdi"]) + c * secici._efor_oran(m, efor) * float(f["cikti"])) / 1e6
    return float(secici._gorev_usd(m, efor)) * 0.3 or 0.0


def _rezerv_ekle(usd):
    with _REZERV_KILIT:
        _REZERV["usd"] += usd


def rezerv_toplam():
    with _REZERV_KILIT:
        return _REZERV["usd"]


def cocuk_ortam(taban, anahtar):
    """Çocuk süreç ortamı: `taban` (suru.temiz_ortam: sır görünümlü değişkenler düşmüş) üstüne ANTHROPIC_* / sağlayıcı
    seçici değişkenleri atılır, yalnız bu havuzun anahtarı `ANTHROPIC_API_KEY` olarak eklenir."""
    env = {k: v for k, v in (taban if taban is not None else os.environ).items()
           if not any(k.upper().startswith(p) for p in COCUK_ATILAN_ONEKLER) and k != ANAHTAR_ENV}
    env["ANTHROPIC_API_KEY"] = anahtar
    return env


def is_yurut(veri, tasiyici, saat, istek, env=None, simdi=None):
    """Tek işi API yolunda yürütür. istek: {metin, kimlik, efor, anahtar (defter iş anahtarı), tahmin_usd, zaman_asimi_sn?,
    araclar?, cikti?}. Dönüş sözlüğü `durum`: 'ok' (_metin, tok, maliyet_usd) ya da 'abonelik_gerek' (neden, hata
    sınıfı): lider aynı işi Agent ile sürdürür. Aynı iş iki kez ücretlenmez: defterde 'abonelik' kaydı varsa API'ye
    gidilmez; ücretli denemenin kısmi çıktısı atılır (yalnız başarılı tam çıktı döner)."""
    a = ayar(veri)
    simdi = simdi or simdi_utc()
    kimlik, efor = istek["kimlik"], istek.get("efor")
    anahtar_id = str(istek["anahtar"])
    tahmin = max(float(istek.get("tahmin_usd") or 0.0), 0.0)
    etiket = f"{kimlik}@{efor}"
    fiyat = (veri.model(kimlik) or {}).get("fiyat")
    toplam = {"usd": 0.0, "deneme": 0}

    def abonelik(neden, sinif=None):
        n = suz(neden)[:300]
        return {"durum": "abonelik_gerek", "ozet": f"abonelik yoluna: {n}"[:200], "neden": n, "hata": OLC_SINIFI.get(sinif),
                "hata_sinifi_ham": sinif, "maliyet_usd": round(toplam["usd"], 4), "deneme": toplam["deneme"],
                "model": etiket, "havuz": HAVUZ}

    kayit = is_durumu(anahtar_id, simdi, a)
    if kayit and kayit.get("durum") == "abonelik":
        return abonelik("bu iş önceki denemede abonelik yoluna aktarılmıştı (aynı iş API'de ikinci kez ücretlenmez)")
    if kayit and kayit.get("durum") == "ok" and istek.get("cikti") and os.path.isfile(str(istek["cikti"])) \
            and os.path.getsize(str(istek["cikti"])) > 0:
        return {"durum": "ok", "_metin": None, "cikti": str(istek["cikti"]), "model": etiket, "havuz": HAVUZ,
                "ozet": "önceki koşuda API'de tamamlanmıştı (defter): yeniden ücretlenmedi", "maliyet_usd": 0.0,
                "deneme": 0}
    d = durum(veri, simdi, a)
    if not d["kullanilabilir"]:
        return abonelik(d["neden"])
    key = anahtar_oku()
    exe = d["ikili"]
    kume = yardim_bayraklari(exe, tasiyici)
    if kume is None:
        return abonelik("claude --help okunamadı: bayraklar doğrulanamadı (uydurma bayrak yok)", "bayrak")
    eksik = eksik_bayraklar(kume, a)
    if eksik:
        return abonelik(f"ikili sürümü uyumsuz: {', '.join(eksik)} bayrağı yok (--bare yoksa abonelikten düşebilir)",
                        "bayrak")
    zs = float(istek.get("zaman_asimi_sn") or a["zaman_asimi_sn"])
    metin = istek.get("metin") or ""
    ky = a["yeniden_dene"]
    sayac = {"hiz": 0, "yuk": 0, "ag": 0}
    tmp = tempfile.mkdtemp(prefix="ork-capi-")
    rezerv = 0.0
    try:
        while True:
            dd = durum(veri, simdi, a, ikili=exe)
            kalan = dd["kalan"] - (rezerv_toplam() - rezerv)
            if tahmin > kalan:
                return abonelik(f"kredi yetersiz: iş tahmini ${tahmin:.2f} > kalan ≈${max(kalan, 0):.2f} (yarım işte çift "
                                f"ödeme olmasın diye doğrudan abonelik)", "kredi_bitti" if kalan <= 0 else None)
            if kalan < float(a["dusuk_kalan_usd"]) and tahmin * 2 > kalan:
                return abonelik(f"kalan kredi düşük (≈${max(kalan, 0):.2f} < ${float(a['dusuk_kalan_usd']):.2f}) ve iş "
                                f"tahmini ${tahmin:.2f} güvenli payı aşıyor: doğrudan abonelik")
            butce = min(kalan, max(tahmin * float(a["butce_carpani"]), float(a["butce_taban_usd"])))
            _rezerv_ekle(butce - rezerv)
            rezerv = butce
            argv = komut_uret(exe, kimlik, efor, butce, a, istek.get("araclar"), kume)
            toplam["deneme"] += 1
            bas = saat.simdi()
            kod, out, err = tasiyici.surec(argv, metin, zs, cwd=tmp, env=cocuk_ortam(env, key))
            sure = round(saat.simdi() - bas, 1)
            r = cikti_coz(out)
            birlesik = suz(" ".join(x for x in (" ".join(r.get("hatalar") or []), r.get("metin") if r.get("hata") else "",
                                                 (err or "")[-800:], "" if r["bulundu"] else (out or "")[-300:]) if x), key)
            if r["bulundu"]:
                usd, kaynak = maliyet_hesapla(r, fiyat, tahmin)
            else:
                usd = tahmin if kod == 124 else 0.0         # zaman aşımında ücret belirsiz: temkinli tahmin
            toplam["usd"] += usd
            if usd > 0:
                harcama_ekle(a, usd, anahtar_id, None, etiket, simdi)
            ok = r["bulundu"] and not r["hata"] and kod == 0 and r["metin"].strip()
            if ok:
                is_isaretle(a, anahtar_id, "ok", etiket, simdi)
                return {"durum": "ok", "_metin": r["metin"], "model": etiket, "havuz": HAVUZ, "tok": tok_cikar(r["usage"]),
                        "sure_sn": sure, "maliyet_usd": round(toplam["usd"], 4), "maliyet_kaynak": kaynak,
                        "deneme": toplam["deneme"], "ozet": ""}
            if r["bulundu"] and not r["hata"] and kod == 0:
                s = {"sinif": "bos_cikti", "tekrar": False, "kilit": False}
                birlesik = "boş çıktı (API yanıtı metin içermiyor)"
            else:
                s = hata_sinifla(birlesik, r.get("api_durum"), r.get("alt_tur"), kod)
            hata_yaz(a, s["sinif"], birlesik, simdi)
            if s["kilit"]:
                kilitle(a, s["sinif"], simdi)
            if s["tekrar"] and s["sinif"] != "bos_cikti":
                anahtar_s = "ag" if s["sinif"] == "ag" else ("429" if s["sinif"] == "hiz" else "529")
                ayar_s = ky.get(anahtar_s) or {}
                if kod != 124 and sayac[s["sinif"]] < int(ayar_s.get("en_cok") or 0):
                    sayac[s["sinif"]] += 1
                    bekle = bekle_suresi(birlesik, ayar_s.get("bekle_sn") or 15, ayar_s.get("bekle_tavan_sn") or 60)
                    saat.uyu(bekle)
                    continue
            is_isaretle(a, anahtar_id, "abonelik", etiket, simdi)
            return abonelik(f"{s['sinif']}: {birlesik[:160]}", s["sinif"])
    finally:
        if rezerv:
            _rezerv_ekle(-rezerv)
        shutil.rmtree(tmp, ignore_errors=True)


# ================================================================== CLI (`ork claude-api`)
def _durum_komutu(a):
    from .veri import Veri
    veri = Veri.yukle()
    d = durum(veri)
    if a.json:
        safe = dict(d, donem_bitis=_iso(d["donem_bitis"]), ikili=bool(d["ikili"]),
                    kilit={"bitis": _iso(d["kilit"]["bitis"]), "neden": d["kilit"]["neden"]} if d["kilit"] else None)
        print(json.dumps(safe, ensure_ascii=False, indent=2, default=str))
    else:
        print(durum_satiri(veri))
        if d["son_hata"]:
            print(f"son hata: {d['son_hata'].get('sinif')} · {suz(d['son_hata'].get('metin'))}")
        print(f"kullanılabilir: {'evet' if d['kullanilabilir'] else 'hayır'}")
    return 0


def main(argv=None):
    from .veri import Veri
    ap = argparse.ArgumentParser(prog="ork claude-api", description="Claude API kredisi havuzu (claude_api): durum, "
                                 "tek iş yürütme, Konsol bakiyesine eşitleme. Anahtar yalnız ORKESTRA_CLAUDE_API_KEY.")
    alt = ap.add_subparsers(dest="eylem", required=True)
    d = alt.add_parser("durum", help="kalan kredi (tahmin), anahtar, ikili, kilit")
    d.add_argument("--json", action="store_true")
    c = alt.add_parser("calistir", help="tek işi API yolunda yürüt (çıkış 6: abonelik/Agent yolu gerek)")
    c.add_argument("--kimlik", required=True, help="kesin model kimliği (rol adı değil)")
    c.add_argument("--efor", default=None)
    c.add_argument("--brief", required=True, help="brief dosyası")
    c.add_argument("--cikti", help="yanıtın yazılacağı dosya")
    c.add_argument("--veri", default="bilinmiyor", choices=["genel", "kisisel", "gizli", "saglik", "bilinmiyor"])
    c.add_argument("--is-id", dest="is_id")
    c.add_argument("--boyut", choices=["mikro", "kucuk", "orta", "buyuk", "cok_buyuk"])
    c.add_argument("--tahmin-usd", dest="tahmin_usd", type=float)
    c.add_argument("--araclar", help="virgüllü salt okuma araçları (Read,Grep,Glob); varsayılan araçsız")
    c.add_argument("--dis-onay", dest="dis_onay", action="store_true")
    c.add_argument("--kuru", action="store_true", help="tarama + kapı denetimi; istek yok")
    f = alt.add_parser("defter", help="Konsol bakiyesine eşitle / kilidi aç (yazar: kullanıcı çalıştırır)")
    f.add_argument("--kalan", type=float, help="Konsol'daki gerçek kalan kredi (USD)")
    f.add_argument("--harcama", type=float, help="dönem harcaması (USD)")
    f.add_argument("--kilit-ac", dest="kilit_ac", action="store_true")
    alt.add_parser("bayrak", help="ikilinin --help'ten doğrulanan bayrakları")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if a.eylem == "durum":
        return _durum_komutu(a)
    veri = Veri.yukle()
    ay = ayar(veri)
    if a.eylem == "defter":
        if a.kalan is None and a.harcama is None and not a.kilit_ac:
            print("HATA --kalan USD, --harcama USD ya da --kilit-ac ver")
            return 2
        if a.kilit_ac:
            kilit_ac(ay)
        if a.kalan is not None or a.harcama is not None:
            defter_esitle(ay, a.kalan, a.harcama)
        print(durum_satiri(veri))
        return 0
    if a.eylem == "bayrak":
        exe = ikili_bul(ay)
        if not exe:
            print("HATA claude ikilisi bulunamadı (kapalı: ikili yok)")
            return 1
        from .suru import Tasiyici
        kume = yardim_bayraklari(exe, Tasiyici(), yeniden=True)
        if kume is None:
            print("HATA claude --help okunamadı")
            return 1
        print(json.dumps({"zorunlu_eksik": eksik_bayraklar(kume, ay), "etkili": sorted(b for b in kume if b in
                          set(ZORUNLU_BAYRAKLAR) | {"--effort", "--fallback-model"}),
                          "gizli_istege_bagli": [b for b in GIZLI_BAYRAKLAR if b not in kume]}, ensure_ascii=False))
        return 0
    # calistir: tek öğelik plan, Kosucu'nun bütün güvenceleriyle (gizlilik taraması, semafor, olc kaydı, defter)
    from .suru import Kosucu
    if not os.path.isfile(a.brief):
        print(f"HATA brief dosyası yok: {a.brief}")
        return 2
    h = {"yol": YOL, "platform": PLATFORM, "havuz": HAVUZ, "model": a.kimlik, "kimlik": a.kimlik, "efor": a.efor}
    if a.tahmin_usd is not None:
        h["pay_tahmin_usd"] = a.tahmin_usd
    oge = {"id": "tek", "brief": a.brief, "cikti": a.cikti, "hedef": h, "veri": a.veri, "boyut": a.boyut,
           "sinif": "normal", "alan": "genel", "dis_onay": a.dis_onay}
    if a.araclar:
        oge["araclar"] = [x.strip() for x in a.araclar.split(",") if x.strip()]
    plan = {"is_id": a.is_id or f"capi-{simdi_utc():%Y%m%d%H%M%S}", "isler": [oge], "dis_onay": a.dis_onay}
    from . import kota
    ozet = Kosucu(plan, veri=veri, kuru=a.kuru, kota_anlik=kota.oku(veri, yaz=not a.kuru)).calistir()
    print(json.dumps(ozet, ensure_ascii=False))
    durumlar = {x.get("durum") for x in ozet.get("isler") or []}
    if "abonelik_gerek" in durumlar:
        return CIKIS_ABONELIK
    return 0 if durumlar <= {"ok"} else 1
