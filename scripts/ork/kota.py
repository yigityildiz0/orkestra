"""Kota okuyucu: tüm havuzların kalan kotasını MODEL ÇAĞIRMADAN okur ve `kota-anlik` sözleşmesinde birleştirir.

Kaynaklar (v6 `kota_oku` okuma yolları korunarak):
- Codex: `codex app-server` -> `account/rateLimits/read` (5 saat + haftalık).
- agy: `agy -p /usage --output-format json` (yalnız --agy ya da güncelleme sırasında; ToS belirsizliği).
- Bedava OpenAI uyumlu API: `GET {taban}/quota` (+ kalan başlığı), ayrıntılar platformlar.json'dan (kodda ad/URL yok).
- Claude: programatik uç yok; lider `get_usage` okumasını `--claude hafta=..[,5s=..]` (yalnız görünen pencereler; Ultra'da
  yalnız haftalık) ya da JSON dosyasıyla verir; vermezse ≤45 dk'lık durum satırı gözlemi (`claude-gozlem.json`,
  statusLine stdin `rate_limits`; token okunmaz) liderin son kaydından yeniyse kullanılır. Cetvel tahmini (orkestra-uyum `tahmin`, isteğe bağlı) TAHMİN satırıdır.
- Rust kota servisi (Cetvel): ORKESTRA_KOTA_KAYNAGI ya da kuruluysa %LOCALAPPDATA%/Cetvel/orkestra-uyum.json
  (otomatik keşif); taze (≤10 dk) ve şemaya uygunsa önce kullanılır, bayat/bozuksa kendi adaptörler okur.
Sır: API anahtarı yalnız ortam değişkeninden (Windows'ta HKCU\\Environment) belleğe okunur; hiçbir çıktıya,
dosyaya, URL'ye yazılmaz. Hata metninde yalnız istisna türü ve HTTP kodu. Okunamayan kaynak "bilinmiyor" yazılır.
Kullanım: python ork.py kota [--taze] [--json] [--havuz ad] [--claude hafta=91[,5s=32]] [--agy]
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import disk, surec
from .veri import (Veri, VeriHatasi, atomik_yaz, durum_dizini, json_oku, simdi_utc, tahmin_al, tahmin_coz,  # noqa: F401
                   tahmin_suz, zaman_coz)

ANLIK_TAZE_SN = 600          # kota-anlik.json önbelleği (her işçiye tekrar okunmasın)
SERVIS_TAZE_SN = 600         # Rust servis anlığı bundan eskiyse kullanılmaz
DURUM_TAZE = 600             # bedava API durum kaydı bundan yeniyse istek atılmaz
VARSAYILAN_GUN_TAVAN = None  # bedava API tavanı veride yoksa: bilinmiyor (uydurma yok)


# ================================================================== durum dosyası (v6 durum_guncelle, genel)
def durum_yolu():
    return durum_dizini() / "durum.json"


def anlik_yolu():
    return Path(os.environ.get("ORKESTRA_KOTA_ANLIK") or (durum_dizini() / "kota-anlik.json"))


NOTLAR = disk.SinirliListe(200)    # uzun ömürlü süreçte (test koşucusu, gelecekte servis) not listesi sınırsız büyümesin
_YAZIM = {"kapali": 0}          # kuru kip: >0 iken kota/durum dosyalarına hiçbir şey yazılmaz (yazmadan())


class yazmadan:
    """`with kota.yazmadan():` içinde durum.json, kota-anlik.json, kota-gecmis.jsonl ve claude-kota.json yazılmaz
    (`--kuru` "ne olur" denemeleri gerçek karara sızmasın)."""
    def __enter__(self):
        _YAZIM["kapali"] += 1
        return self

    def __exit__(self, *a):
        _YAZIM["kapali"] -= 1
        return False


def yazim_kapali():
    return _YAZIM["kapali"] > 0


def _durum_oku_kati(onar=False):
    """Durum sözlüğü; yok/boş -> {}. BOM'lu okur. Geçici okunamazsa birkaç kez dener, yine olmazsa None (çağıran
    yazmaz). Kalıcı bozuksa onar=True dosyayı .bozuk adıyla kenara alır ve {} döner."""
    yol = durum_yolu()
    bozuk = False
    for i in range(6):
        if not yol.exists():
            return {}
        try:
            metin = yol.read_text(encoding="utf-8-sig")
            d = json.loads(metin) if metin.strip() else {}
            if isinstance(d, dict):
                return d
            bozuk = True
            break
        except ValueError:
            bozuk = True
            time.sleep(0.02 * (i + 1))
        except OSError:
            bozuk = False
            time.sleep(0.02 * (i + 1))
    if bozuk and onar:
        try:
            os.replace(yol, str(yol) + ".bozuk")
            NOTLAR.append(f"durum dosyası bozuktu: {yol.name}.bozuk adıyla kenara alındı")
            return {}
        except OSError:
            return None
    return None


def durum_oku():
    return _durum_oku_kati() or {}


_DURUM_KILIT = threading.Lock()
KILIT_BAYAT_SN = 30


def _surec_kilidi_al(sure=3.0):
    yol = str(durum_yolu()) + ".lock"
    son = time.monotonic() + sure
    while time.monotonic() < son:
        try:
            fd = os.open(yol, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return yol
        except (FileExistsError, PermissionError):
            try:
                if time.time() - os.path.getmtime(yol) > KILIT_BAYAT_SN:
                    os.unlink(yol)
                    continue
            except OSError:
                pass
            time.sleep(0.005)
    return None


def durum_guncelle(fn):
    """Atomik oku-değiştir-yaz (iş parçacığı + süreç kilidi). Yalnız sayı/zaman/durum; içerik ve anahtar asla.
    Okunamıyorsa ya da kilit alınamıyorsa yazmaz (None)."""
    if yazim_kapali():
        d = json.loads(json.dumps(durum_oku()))
        fn(d)
        return d
    with _DURUM_KILIT:
        durum_dizini().mkdir(parents=True, exist_ok=True)
        kilit = _surec_kilidi_al()
        if not kilit:
            return None
        try:
            d = _durum_oku_kati(onar=True)
            if d is None:
                return None
            fn(d)
            tmp = Path(f"{durum_yolu()}.{os.getpid()}.{threading.get_ident()}.tmp")
            tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
            for i in range(8):
                try:
                    os.replace(tmp, durum_yolu())
                    break
                except PermissionError:
                    if i == 7:
                        os.unlink(tmp)
                        return None
                    time.sleep(0.02 * (i + 1))
            return d
        finally:
            try:
                os.unlink(kilit)
            except OSError:
                pass


def durum_yaz(ek):
    return durum_guncelle(lambda d: d.update({k: v for k, v in ek.items() if v is not None}))


def durum_birlestir(dout):
    """Seçicinin `durum_guncel` çıktısını (kota_ema, tercihli, son_secim) durum dosyasına derin birleştirir."""
    def f(d):
        for k, v in (dout or {}).items():
            if isinstance(v, dict) and isinstance(d.get(k), dict):
                for k2, v2 in v.items():
                    if isinstance(v2, dict) and isinstance(d[k].get(k2), dict):
                        d[k][k2].update(v2)
                    else:
                        d[k][k2] = v2
            else:
                d[k] = v
    return durum_guncelle(f)


# ================================================================== soğuma (v6, tüm havuzlar için genel)
# Anahtar: havuz kimliği (hesap düzeyi: günlük kota, eşzamanlılık, 5 dk pencere) ya da "havuz:model" (model düzeyi).
SOGUMA_KISA_SN = 60
SOGUMA_HATIRLA_SN = 3600
SOGUMA_TAVAN_SN = 36 * 3600
SOGUMA_ESZAMAN_SN = 30
SOGUMA_TUR_AD = {"503": "sunucu dolu (503)", "fair_share": "model payı dolu (fair share)",
                 "concurrency": "eşzamanlılık sınırı", "token_rate": "kısa token penceresi dolu",
                 "daily": "günlük kota bitti", "kota": "kota/harcama sınırı", "ag": "ağ hatası",
                 "diger": "sunucu hatası"}


def sonraki_gun_reset(simdi=None):
    simdi = simdi or simdi_utc()
    return (simdi + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)


def soguma_suresi(tur, ardisik=1, simdi=None, bitis=None, profil=None):
    """profil: platformun soğuma profili (ör. {"503": [120, 240, 600]}): verilen türde n. soğuma süresi listeden."""
    simdi = simdi or simdi_utc()
    n = max(int(ardisik or 1), 1)
    pr = (profil or {}).get(tur) if isinstance(profil, dict) else None
    if isinstance(pr, list) and pr:
        return float(pr[min(n - 1, len(pr) - 1)])
    ipucu = (bitis - simdi).total_seconds() if bitis else None
    ipucu = ipucu if ipucu and ipucu > 0 else None
    if tur == "daily":
        return min(max(ipucu or (sonraki_gun_reset(simdi) - simdi).total_seconds(), 60.0), float(SOGUMA_TAVAN_SN))
    if tur == "kota":
        return min(max(ipucu or 3600.0, 60.0), float(SOGUMA_TAVAN_SN))
    if tur == "503":
        return float(min(max(min(300 * 2 ** (n - 1), 1200), ipucu or 0), 3600))
    if tur == "token_rate":
        return float(min(max(ipucu or 300, 30), 900))
    if tur == "fair_share":
        return float(min(max(120 * 2 ** (n - 1), ipucu or 0), 600))
    if tur == "concurrency":
        return float(min(max(30 * n, ipucu or 0), 300))
    return float(min(60 * n, 600))


def _havuz_anahtari(ad):
    return str(ad).split(":", 1)[0]


def soguma_kaydet(ad, tur, bitis=None, simdi=None, profil=None):
    """`ad` için soğuma; ardışık hata 1 saatte birikir; aktif kayıt kısalmaz; 30 sn içindeki aynı olay ardışığı artırmaz."""
    simdi = simdi or simdi_utc()
    out = {}

    def f(d):
        s = d.get("soguma") if isinstance(d.get("soguma"), dict) else {}
        eski = s.get(ad) if isinstance(s.get(ad), dict) else {}
        try:
            son = float(eski.get("zaman") or 0)
            n0 = int(eski.get("ardisik") or 0)
        except (TypeError, ValueError, OverflowError):
            son, n0 = 0.0, 0
        eski_b = zaman_coz(eski.get("busy_until"))
        aktif = bool(eski_b and eski_b > simdi)
        if aktif and 0 <= simdi.timestamp() - son < SOGUMA_ESZAMAN_SN:
            n, zaman_ = max(n0, 1), son
        else:
            n = n0 + 1 if simdi.timestamp() - son < SOGUMA_HATIRLA_SN else 1
            zaman_ = simdi.timestamp()
        tur_h = tur
        if tur in ("ag", "diger") and n > 1 and eski.get("tur") in ("503", "fair_share", "concurrency", "token_rate"):
            tur_h = str(eski["tur"])
        sn = soguma_suresi(tur_h, n, simdi, bitis, profil)
        yeni_b, tur_ = simdi + timedelta(seconds=sn), tur_h
        if aktif and eski_b > yeni_b:
            yeni_b, tur_ = min(eski_b, simdi + timedelta(seconds=SOGUMA_TAVAN_SN)), str(eski.get("tur") or tur)
        k = {"tur": tur_, "ardisik": n, "zaman": zaman_, "busy_until": yeni_b.isoformat(timespec="seconds")}
        s[ad] = k
        d["soguma"] = s
        out.update(k)
    if durum_guncelle(f) is None and not out:
        sn = soguma_suresi(tur, 1, simdi, bitis)
        out.update({"tur": tur, "ardisik": 1, "zaman": simdi.timestamp(),
                    "busy_until": (simdi + timedelta(seconds=sn)).isoformat(timespec="seconds"), "yazilamadi": True})
    return out


def soguma_temizle(ad=None, simdi=None, yalniz=False):
    """Başarılı çağrı: `ad` ve (günlük değilse) havuz düzeyi kaydı silinir. ad=None: hepsi. yalniz: yalnız o anahtar."""
    simdi = simdi or simdi_utc()

    def f(d):
        s = d.get("soguma") if isinstance(d.get("soguma"), dict) else {}
        if ad is None:
            s = {}
        else:
            s.pop(ad, None)
            h = _havuz_anahtari(ad)
            if not yalniz and h != ad:
                g = s.get(h) if isinstance(s.get(h), dict) else {}
                b = zaman_coz(g.get("busy_until"))
                if not (g.get("tur") in ("daily", "kota") and b and b > simdi):
                    s.pop(h, None)
        d["soguma"] = s
    return durum_guncelle(f)


def soguma_oku(simdi=None, ham=None):
    """{ad: {tur, ardisik, busy_until(datetime), kalan_sn, durum: aktif|yoklama}}; bozuk kayıt atlanır; ≤36 sa."""
    simdi = simdi or simdi_utc()
    if ham is None:
        ham = durum_oku().get("soguma")
    out = {}
    for ad, k in (ham.items() if isinstance(ham, dict) else []):
        if not isinstance(k, dict):
            continue
        try:
            b = zaman_coz(k.get("busy_until"))
            if not b:
                continue
            kalan = (b - simdi).total_seconds()
        except (OverflowError, OSError, ValueError, TypeError):
            continue
        if kalan < -SOGUMA_HATIRLA_SN:
            continue
        if kalan > SOGUMA_TAVAN_SN:
            kalan, b = float(SOGUMA_TAVAN_SN), simdi + timedelta(seconds=SOGUMA_TAVAN_SN)
        try:
            n = int(k.get("ardisik") or 1)
        except (TypeError, ValueError, OverflowError):
            n = 1
        out[str(ad)] = {"tur": str(k.get("tur") or "diger"), "ardisik": n, "busy_until": b,
                        "kalan_sn": max(kalan, 0.0), "durum": "aktif" if kalan > 0 else "yoklama"}
    return out


def soguma_metni(sg):
    parca = []
    for ad, k in sorted(sg.items()):
        tur = SOGUMA_TUR_AD.get(k["tur"], k["tur"]) + (f" ×{k['ardisik']}" if k["ardisik"] > 1 else "")
        if k["durum"] == "aktif":
            dk = k["kalan_sn"] / 60
            parca.append(f"{ad} {tur}, " + (f"{dk / 60:.1f} sa kaldı" if dk >= 90 else f"{max(dk, 1):.0f} dk kaldı"))
        else:
            parca.append(f"{ad} soğuma bitti, yoklama bekliyor")
    return "; ".join(parca)


def soguma_secici_icin(simdi=None):
    """Seçiciye verilecek biçim: yalnız aktif kayıtlar, busy_until ISO."""
    return {ad: {"tur": k["tur"], "busy_until": k["busy_until"].isoformat()}
            for ad, k in soguma_oku(simdi).items() if k["durum"] == "aktif"}


# ================================================================== hata sınıflama (yeniden deneme yok)
def hata_sinifla(metin="", kod=None):
    """CLI/API çıkışını sınıflar. Dönüş: {sinif: gecici|kapasite|kota|kalici|bilinmiyor, soguma_tur, eylem}.
    Kota/kapasite hatası sarmalanıp yeniden denenmez (CLI'lar zaten dener): havuz soğumaya, başka aday."""
    t = (metin or "").lower()
    if kod == 402 or any(x in t for x in ("enforced_spend_limit", "insufficient_quota", "insufficient_credit",
                                        "insufficient credit", "insufficient_balance", "usage limit", "quota exceeded",
                                        "limit reached", "spend limit", "out of credits")):
        return {"sinif": "kota", "soguma_tur": "kota", "eylem": "baska_aday", "yeniden_dene": False}
    if "daily" in t and ("limit" in t or "quota" in t):
        return {"sinif": "kota", "soguma_tur": "daily", "eylem": "baska_aday", "yeniden_dene": False}
    if "fair share" in t or "fair_share" in t:
        return {"sinif": "kapasite", "soguma_tur": "fair_share", "eylem": "baska_aday", "yeniden_dene": False}
    if "concurren" in t:
        return {"sinif": "kapasite", "soguma_tur": "concurrency", "eylem": "baska_aday", "yeniden_dene": False}
    if kod in (503, 529) or "overloaded" in t or "service unavailable" in t:
        return {"sinif": "kapasite", "soguma_tur": "503", "eylem": "baska_aday", "yeniden_dene": False}
    if kod == 429 or "rate limit" in t or "rate_limit" in t or "too many requests" in t:
        return {"sinif": "kapasite", "soguma_tur": "token_rate", "eylem": "baska_aday", "yeniden_dene": False}
    if (kod in (400, 404) and ("not supported" in t or "model" in t)) or "model_not_found" in t \
            or "does not exist" in t or "not supported" in t:
        return {"sinif": "kalici", "soguma_tur": None, "eylem": "dur_model_yok", "yeniden_dene": False}
    if kod in (401, 403) or "unauthorized" in t or "forbidden" in t:
        return {"sinif": "kalici", "soguma_tur": None, "eylem": "dur_yetki", "yeniden_dene": False}
    if any(x in t for x in ("timeout", "timed out", "connection", "econnreset", "network")):
        return {"sinif": "gecici", "soguma_tur": "ag", "eylem": "baska_aday", "yeniden_dene": False}
    return {"sinif": "bilinmiyor", "soguma_tur": "diger", "eylem": "baska_aday", "yeniden_dene": False}


def hata_isle(havuz, metin="", kod=None, kimlik=None, bitis=None, simdi=None):
    """Sınıfla + soğuma yaz. Kota hatası havuz düzeyinde, kapasite hatası model düzeyinde soğutur."""
    s = hata_sinifla(metin, kod)
    if s["soguma_tur"]:
        ad = havuz if (s["sinif"] == "kota" or not kimlik) else f"{havuz}:{kimlik}"
        s["soguma"] = soguma_kaydet(ad, s["soguma_tur"], bitis=bitis, simdi=simdi)
        s["soguma_anahtari"] = ad
    return s


# ================================================================== Codex (v6 okuma yolu korunur)
def find_codex(veri=None):
    """En yeni Codex ikilisi: keşifteki tek çözüm (`kesif.ikili_coz`: imza globları + Appx kayıt defteri + --version);
    imza yoksa eski desenler (LOCALAPPDATA bin, WindowsApps, PATH)."""
    try:
        from . import kesif
        v = veri or Veri.yukle()
        imza = next((x for x in kesif.imza_listesi(v.imzalar) if (x.get("id") == "codex"
                                                                 or x.get("okuyucu") == "codex_app_server"
                                                                 or x.get("id") == (v.platformlar.get(
                                                                     next((h.get("platform") for h in
                                                                           v.havuzlar.values() if h.get("okuyucu")
                                                                           == "codex_app_server"), "")) or {}).get(
                                                                     "imza"))), None)
        if imza:
            b = kesif.ikili_coz(imza, surum_al=kesif._surum_komutla)
            if b and b.get("yol"):
                return b["yol"]
    except Exception:
        pass
    if os.name == "nt":
        la = os.environ.get("LOCALAPPDATA", "")
        c = glob.glob(os.path.join(la, "OpenAI", "Codex", "bin", "*", "codex.exe"))
        c.append(os.path.join(la, "OpenAI", "Codex", "bin", "codex.exe"))
        pf = os.environ.get("ProgramFiles", r"C:\Program Files")
        c += glob.glob(os.path.join(pf, "WindowsApps", "OpenAI.Codex_*", "app", "resources", "codex.exe"))
        c = [x for x in c if os.path.isfile(x)]
        if c:
            return max(c, key=os.path.getmtime)
    return shutil.which("codex")


def _codex_pencere_adi(w, varsayilan):
    dk = w.get("windowDurationMins") or w.get("window_minutes")
    if dk:
        return {300: "5s", 10080: "hafta", 1440: "gun"}.get(int(dk), f"{int(dk)}dk")
    return varsayilan


def codex_coz(rl_sonuc):
    """account/rateLimits/read sonucu -> (pencereler, ek). usedPercent 0 olan pencerede sıfırlama yok (kayan değer);
    usedPercent alanı yoksa pencere atlanır (0 sayılıp %100 kalan uydurulmaz), ek.notlar'a "bilinmiyor" düşülür.
    ordinaryUsageAllowed=false ise ek.ordinary False (havuz kota soğumasına alınır); sıfırlama kredisi yalnız bilgi."""
    r = rl_sonuc or {}
    rl = r.get("rateLimits") or {}
    pen = {}
    notlar = []
    plan = []                     # planın bildirdiği pencereler (değeri okunamasa da): plana bağlı pencere ayrımı için
    for key, ad in (("primary", "5s"), ("secondary", "hafta")):
        w = rl.get(key)
        if w:
            pad = _codex_pencere_adi(w, ad)
            plan.append(pad)
            if w.get("usedPercent") is None:
                notlar.append(f"codex {pad} penceresi: usedPercent yok (bilinmiyor)")
                continue
            kul = float(w["usedPercent"])
            sif = datetime.fromtimestamp(w["resetsAt"], timezone.utc).isoformat() \
                if (w.get("resetsAt") and kul > 0) else None
            pen[pad] = {"kalan": round(max(0.0, 100 - kul) / 100.0, 4), "sifirlama": sif, "kaynak": "app-server"}
    rc = r.get("rateLimitResetCredits") or {}
    alt = {}
    aday = []
    for lid, x in (r.get("rateLimitsByLimitId") or {}).items():
        if lid != (rl.get("limitId") or "codex") and isinstance(x, dict):
            alt[lid] = {k: (x.get(k) or {}).get("usedPercent") for k in ("primary", "secondary")}
            for key, ad in (("primary", "5s"), ("secondary", "hafta")):
                w = x.get(key)
                if isinstance(w, dict) and w.get("usedPercent") is not None:
                    aday.append({"platform": "codex", "id": f"{lid}:{_codex_pencere_adi(w, ad)}", "grup": lid,
                                 "pencere": _codex_pencere_adi(w, ad),
                                 "kalan": round(max(0.0, 100 - float(w["usedPercent"])) / 100.0, 4),
                                 "sifirlama": datetime.fromtimestamp(w["resetsAt"], timezone.utc).isoformat()
                                 if w.get("resetsAt") else None})
    son_reset = [w.get("resetsAt") for w in (rl.get("primary"), rl.get("secondary")) if isinstance(w, dict)
                 and w.get("resetsAt") and float(w.get("usedPercent") or 0) >= 100]
    ek = {"ordinary": r.get("ordinaryUsageAllowed", True) is not False,
          "reached": rl.get("rateLimitReachedType"),
          "reset_kredisi": {"adet": int(rc.get("availableCount") or 0), "son": rc.get("expiresAt")},
          "kredi_bakiye": (rl.get("credits") or {}).get("balance"), "plan": rl.get("planType"),
          "alt_pencereler": alt, "aday_kovalar": aday,
          "dolu_bitis": datetime.fromtimestamp(max(son_reset), timezone.utc).isoformat() if son_reset else None,
          "notlar": notlar, "plan_pencereleri": plan}
    return pen, ek


def codex_limits(exe=None, _popen=None, ek=False, zaman_asimi=15.0):
    """{"5s": {"kalan": 0-1, "sifirlama": ISO}, "hafta": {...}} ya da None; ek=True: {"pencereler", "ek"}.
    Model çağırmaz (asla supportsLunaReserve gönderilmez). Toplam süre `zaman_asimi` ile sınırlı: app-server yanıt
    vermezse süreç öldürülür, sonuç "bilinmiyor" (ork sec donmaz); JSON olmayan satırlar atlanır."""
    exe = exe or find_codex()
    if not exe:
        return None
    if yazim_kapali():                                  # kuru kip dosya yazmaz: kilit dosyası da yok
        return _codex_limits_oku(exe, _popen, ek, zaman_asimi)
    try:                                                # tek kopya: iki `ork` aynı anda iki app-server açmasın
        with surec.tek_kopya(durum_dizini() / "kilit" / "codex-okuma.lock", "codex okuması", bayat_sn=120.0,
                             bekle_sn=float(zaman_asimi)):
            return _codex_limits_oku(exe, _popen, ek, zaman_asimi)
    except surec.BaskaKopya:
        NOTLAR.append("codex okuması başka süreçte sürüyor (bu kez okunmadı; bilinmiyor)")
        return None
    except OSError:                                     # kilit klasörü yazılamıyorsa kilitsiz oku
        return _codex_limits_oku(exe, _popen, ek, zaman_asimi)


def _codex_limits_oku(exe, _popen, ek, zaman_asimi):
    import queue
    p = (_popen or surec.baslat)([exe, "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
    kuyruk = queue.Queue()

    def okuyucu():                        # readline engelleyicidir: ayrı iş parçacığında
        try:
            for satir in iter(p.stdout.readline, ""):
                kuyruk.put(satir)
        except Exception:
            pass
        kuyruk.put(None)
    threading.Thread(target=okuyucu, daemon=True).start()
    bitis = time.monotonic() + float(zaman_asimi)
    try:
        def send(o):
            p.stdin.write(json.dumps(o) + "\n")
            p.stdin.flush()
        send({"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "kota", "version": "1"}}})
        send({"method": "initialized"})
        send({"id": 2, "method": "account/rateLimits/read", "params": {"excludeResetCreditDetails": False}})
        while True:
            kalan = bitis - time.monotonic()
            if kalan <= 0:
                NOTLAR.append(f"codex app-server {float(zaman_asimi):g} sn içinde yanıt vermedi (bilinmiyor)")
                return None
            try:
                line = kuyruk.get(timeout=kalan)
            except queue.Empty:
                continue
            if line is None:
                return None
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            if isinstance(msg, dict) and msg.get("id") == 2:
                pen, e = codex_coz(msg.get("result") or {})
                return {"pencereler": pen, "ek": e} if ek else pen
    except (OSError, ValueError):
        return None
    finally:
        surec.agac_oldur(p)                 # app-server ve altındaki bütün süreçler (yetim kalmaz)
        try:                                # stdout'a dokunulmaz: okuyucu iş parçacığı EOF ile kendiliğinden biter
            p.stdin.close()
        except Exception:
            pass


# ================================================================== agy (v6 okuma yolu; yalnız izinle)
def agy_yolu():
    if os.name == "nt":
        p = os.path.join(os.environ.get("LOCALAPPDATA", ""), "agy", "bin", "agy.exe")
        if os.path.exists(p):
            return p
    return shutil.which("agy")


def agy_calistir(*args, timeout=60):
    exe = agy_yolu()
    if not exe:
        raise FileNotFoundError("agy bulunamadı")
    ortam = dict(os.environ, MSYS_NO_PATHCONV="1")       # Git Bash '/usage' yol dönüşümü tuzağı
    return surec.calistir([exe, *args], text=True, encoding="utf-8", timeout=timeout,
                          stdin=subprocess.DEVNULL, env=ortam).stdout


def _agy_pencere(ad):
    a = str(ad).lower()
    if "week" in a or "hafta" in a or "7d" in a:
        return "hafta"
    if "5" in a and ("h" in a or "saat" in a):
        return "5s"
    if "day" in a or "gun" in a or "24h" in a:
        return "gun"
    if "month" in a or "ay" == a or "30d" in a:
        return "ay"
    return a


def _agy_usage_ham(_calistir=None):
    """Kota JSON'u: önce `agy usage --json` (alt komut, model çağırmaz, `-p /usage` ile aynı zarf; agy 1.5.22+);
    çıkış/JSON/biçim hatasında eski `-p /usage` yolu yedektir."""
    c = _calistir or agy_calistir
    try:
        ham = c("usage", "--json")
        data = json.loads(ham) if isinstance(ham, str) else ham
        if data["command"]["data"]["groups"]:
            return ham
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        pass
    return c("-p", "/usage", "--output-format", "json", "--print-timeout", "40s")


def agy_limits(_calistir=None):
    """[(grup, pencere, kalan 0-1, sifirlama ISO)]. 0 token harcar (komut model çağırmaz)."""
    ham = _agy_usage_ham(_calistir)
    data = json.loads(ham) if isinstance(ham, str) else ham
    out = []
    for g in data["command"]["data"]["groups"]:
        for b in g["buckets"]:
            out.append((g["name"], _agy_pencere(b["window"]), round(float(b["remaining_fraction"]), 4),
                        str(b.get("reset_time") or "")))
    return out


def agy_kovalari(_calistir=None, okuma=1, aralik=2.0, _uyu=None):
    """{bucket_id: {"pencere", "kalan" (okumaların en düşüğü), "sifirlama", "grup", "okuma"}}. Okuma oynak (±0.01):
    varsayılan 1 okuma (her başsız çağrı sayılır), --taze ile 3 okuma ve en düşük kalan. 0 token."""
    out = {}
    for n in range(max(int(okuma), 1)):
        if n:
            (_uyu or time.sleep)(aralik)
        ham = _agy_usage_ham(_calistir)
        data = json.loads(ham) if isinstance(ham, str) else ham
        for g in ((data.get("command") or {}).get("data") or {}).get("groups") or []:
            for b in g.get("buckets") or []:
                bid = b.get("id") or f"{g.get('name')}:{b.get('window')}"
                k = round(float(b["remaining_fraction"]), 4)
                x = out.get(bid)
                if x is None or k < x["kalan"]:
                    out[bid] = {"pencere": _agy_pencere(b.get("window")), "kalan": k,
                                "sifirlama": str(b.get("reset_time") or "") or None, "grup": g.get("name"),
                                "aciklama": str(g.get("description") or "")[:300] or None,
                                "okuma": (x or {}).get("okuma", 0) + 1}
                else:
                    x["okuma"] += 1
    return out


# ================================================================== bedava OpenAI uyumlu API (genel eklenti)
def anahtar_oku(env_adi):
    """Ortam değişkeni, yoksa (Windows) HKCU\\Environment. Değer döner ama ASLA yazdırılmaz/loglanmaz."""
    if not env_adi:
        return None
    v = os.environ.get(env_adi)
    if v:
        return v.strip()
    if os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                v = winreg.QueryValueEx(k, env_adi)[0]
                return str(v).strip() or None
        except OSError:
            return None
    return None


class _Yonlendirmesiz(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None                                   # 3xx izlenmez: anahtar başka origin'e taşınmaz


def taban_guvenli(taban):
    from urllib.parse import urlsplit
    u = urlsplit(taban or "")
    return (u.scheme == "https" and bool(u.hostname)) or \
        (u.scheme == "http" and (u.hostname or "") in ("127.0.0.1", "localhost", "::1"))


def api_get(api, yol, anahtar, zaman_asimi=8):
    """GET; (kod, başlıklar(küçük harf), json|None). Anahtar yalnız başlıkta; yönlendirme izlenmez; https değilse istek yok."""
    taban = (os.environ.get(api.get("taban_env") or "") or api.get("taban_url") or "").rstrip("/")
    if not taban_guvenli(taban):
        raise ValueError("taban URL https değil")
    bas_ad = api.get("anahtar_basligi") or "Authorization"
    deger = anahtar if bas_ad.lower() != "authorization" else f"Bearer {anahtar}"
    req = urllib.request.Request(taban + yol, headers={bas_ad: deger, "Accept": "application/json",
                                                        "User-Agent": "orkestra-kota/7"})
    try:
        with urllib.request.build_opener(_Yonlendirmesiz).open(req, timeout=zaman_asimi) as r:
            ham, bas, kod = r.read(), {k.lower(): v for k, v in r.headers.items()}, r.status
    except urllib.error.HTTPError as e:
        bas = {k.lower(): v for k, v in (e.headers or {}).items()}
        try:
            ham = e.read()
        except Exception:
            ham = b""
        kod = e.code
    try:
        govde = json.loads(ham.decode("utf-8")) if ham else None
    except ValueError:
        govde = None
    return kod, bas, govde


def _ilk(d, *yollar):
    for y in yollar:
        x = d
        for p in y.split("."):
            x = x.get(p) if isinstance(x, dict) else None
        if x is not None:
            return x
    return None


def kredi_modu(api):
    """Kredili havuz (platform `ucret: kredi` ya da `kota.birim: kredi`): bakiye kredi (CR) olarak okunur."""
    return (api or {}).get("kota_birimi") == "kredi"


def kredi_orani(kalan_cr, tutulan_cr, api):
    """Kullanılabilir kredi (kalan - tutulan) -> 0..1 oran. `kredi_tam_cr` bakiyenin "tam" sayıldığı değerdir
    (yoksa kapı: taban üstü 1, değilse 0; sayı uydurulmaz); `kredi_taban_cr` ve altı 0 (havuz kapanır: iş ortasında
    bakiye bitmesin). Dönüş (oran, kullanilabilir_cr) ya da (None, None)."""
    try:
        kul = max(float(kalan_cr) - float(tutulan_cr or 0), 0.0)
    except (TypeError, ValueError):
        return None, None
    taban = float(api.get("kredi_taban_cr") or 0)
    if kul <= taban:
        return 0.0, kul
    tam = float(api.get("kredi_tam_cr") or 0)
    return (min(kul / tam, 1.0) if tam > 0 else 1.0), kul


def bedava_kota_coz(govde, basliklar, simdi=None, api=None):
    """/quota gövdesi (+ kalan başlığı) -> durum kaydı ya da None. v6 alan adları + platformlar.json'dan ek adlar.
    Kredi modunda (`kredi_modu`) bakiye (`remaining_cr` - `held_cr`) zorunludur; yoksa None (bilinmiyor: havuz
    seçilmez) ve günlük pencerenin kalanı min(günlük token kalanı, kredi oranı) olur."""
    simdi = simdi or simdi_utc()
    api = api or {}
    g = govde if isinstance(govde, dict) else {}
    tavan = _ilk(g, "daily_limit_tokens", "cap_tokens", "daily_token_quota", "daily.limit_tokens") \
        or api.get("gun_tavan") or VARSAYILAN_GUN_TAVAN
    kalan = _ilk(g, "daily_remaining_tokens", "remaining_tokens", "daily.remaining_tokens", "remaining")
    if kalan is None and g.get("daily_used_tokens") is not None and tavan:
        kalan = tavan - g["daily_used_tokens"]
    bas = (api.get("kalan_basligi") or "").lower()
    if kalan is None and bas and basliklar.get(bas):
        try:
            kalan = float(basliklar[bas])
        except ValueError:
            kalan = None
    if g.get("exempt") is True and tavan:
        kalan = tavan
    kredi = None
    if kredi_modu(api):
        cr = _ilk(g, "remaining_cr", "credits.remaining_cr", "credit.remaining_cr")
        if cr is None:
            return None
        tut = _ilk(g, "held_cr", "credits.held_cr", "credit.held_cr")
        oran, kul = kredi_orani(cr, tut, api)
        if oran is None:
            return None
        kredi = {"kalan_cr": float(cr), "tutulan_cr": float(tut or 0), "kullanilabilir_cr": round(kul, 4),
                 "oran": round(oran, 4)}
        try:
            tk = (float(kalan) / float(tavan)) if (kalan is not None and tavan) else None
        except (TypeError, ValueError):
            tk = None
        oran_gun = oran if tk is None else min(oran, max(tk, 0.0))
        tavan = float(tavan or 1.0)
        kalan = tavan * oran_gun
    if kalan is None or not tavan:
        return None
    try:
        kalan, tavan = float(kalan), float(tavan)
    except (TypeError, ValueError):
        return None
    reset = zaman_coz(_ilk(g, "daily_reset_at", "resets_at", "daily.reset_at")) or sonraki_gun_reset(simdi)
    cap, kul = g.get("cap"), g.get("used_tokens")
    return {"zaman": simdi.timestamp(), "kalan": max(kalan, 0.0), "tavan": tavan, "reset": reset.isoformat(),
            "kredi": kredi, "pencere_tavan": cap, "pencere_kalan": (cap - (kul or 0)) if isinstance(cap, (int, float)) else None,
            "pencere_dk": g.get("window_minutes"), "concurrent": g.get("concurrent_requests"),
            "concurrency_limit": g.get("concurrency_limit"), "model_concurrency_limit": g.get("model_concurrency_limit"),
            "fair_share": g.get("fair_share_active"), "level": g.get("level"),
            "sinirlar": {"concurrent": g.get("concurrent_requests"), "concurrency_limit": g.get("concurrency_limit"),
                         "fair_share": g.get("fair_share_active"), "level": g.get("level"),
                         "istek_5dk_kalan": _sayi(basliklar.get("x-ratelimit-remaining-requests")),
                         "kredi": kredi}}


def _sayi(x):
    try:
        return float(x) if x is not None else None
    except (TypeError, ValueError):
        return None


ANAHTAR_GECERSIZ = "ANAHTAR GEÇERSİZ"
SART_ONAYI_EKSIK = "ŞART ONAYI EKSİK"


def anahtar_hatasi(kod, govde, api):
    """401/403 -> (durum etiketi, kullanıcıya tek satır yönlendirme). Anahtar değeri hiçbir yerde yazılmaz."""
    env = (api or {}).get("anahtar_env") or "API anahtarı ortam değişkeni"
    metin = json.dumps(govde, ensure_ascii=False).lower() if govde else ""
    if kod == 403 and "terms_not_accepted" in metin:
        return SART_ONAYI_EKSIK, (f"{SART_ONAYI_EKSIK} (HTTP 403): sağlayıcı sayfasında kullanım şartlarını onayla, "
                                  f"sonra `ork kota --taze`")
    ek = "" if kod == 401 else " (yetki ya da şart sorunu olabilir)"
    return ANAHTAR_GECERSIZ, (f"{ANAHTAR_GECERSIZ} (HTTP {kod}){ek}: sağlayıcı panelinde yeni anahtar üret, {env} "
                              f"kullanıcı ortam değişkenini güncelle, terminali yeniden aç, sonra `ork kota --taze`")


def kapali_neden_mi(neden):
    """Okunamama nedeni havuzu kapatır mı (çağrı kesin başarısız olur): anahtar yok ya da sağlayıcı anahtarı/şartı reddetti."""
    n = str(neden or "")
    return "anahtar yok" in n or ANAHTAR_GECERSIZ in n or SART_ONAYI_EKSIK in n


def bedava_limits(hid, api, simdi=None, ag=True, _get=None, _anahtar=None):
    """(pencereler | None, neden). Sıra: anahtar yoksa None; tukendi/günlük soğuma -> %0; durum ≤10 dk -> o;
    GET /quota; olmazsa eski durum (son sıfırlamadan sonraysa o, önceyse %100); o da yoksa None.
    Kredi modunda (`kredi_modu`) bakiye okunamazsa pencere yok (None): tahmin ya da eski durumdan %100 varsayılmaz."""
    simdi = simdi or simdi_utc()
    kredi = kredi_modu(api)
    anahtar = _anahtar() if _anahtar else anahtar_oku(api.get("anahtar_env"))
    if not anahtar:
        return None, "OKUNAMADI (anahtar yok)"
    d0 = durum_oku()
    d = ((d0.get("bedava") or {}).get(hid)) or {}
    tk = zaman_coz(d.get("tukendi_until"))
    if tk and tk > simdi + timedelta(seconds=SOGUMA_TAVAN_SN):
        tk = simdi + timedelta(seconds=SOGUMA_TAVAN_SN)
    g = soguma_oku(simdi, d0.get("soguma")).get(hid)
    if g and g["tur"] in ("daily", "kota") and g["durum"] == "aktif" and (not tk or g["busy_until"] > tk):
        tk = g["busy_until"]
    if tk and tk > simdi:
        return {"gun": {"kalan": 0.0, "sifirlama": tk.isoformat(), "kaynak": "soguma"}}, "günlük kota bitti"

    def pen(x):
        out = {"gun": {"kalan": round(x["kalan"] / x["tavan"], 4) if x.get("tavan") else 0.0,
                       "sifirlama": x.get("reset") or sonraki_gun_reset(simdi).isoformat(), "kaynak": "api_quota"}}
        if x.get("pencere_tavan") and x.get("pencere_kalan") is not None:
            sif = simdi + timedelta(minutes=float(x.get("pencere_dk") or 5))
            out["5dk"] = {"kalan": round(max(x["pencere_kalan"], 0) / x["pencere_tavan"], 4),
                          "sifirlama": sif.isoformat(), "kaynak": "api_quota"}
        return out

    def yaz(x):
        durum_guncelle(lambda dd: dd.setdefault("bedava", {}).__setitem__(hid, x))
    taze_durum = d.get("kalan") is not None and d.get("tavan") and (not kredi or d.get("kredi"))
    if taze_durum and simdi.timestamp() - float(d.get("zaman", 0)) < DURUM_TAZE:
        return pen(d), None
    neden = None
    if ag:
        try:
            kod, bas, govde = (_get or api_get)(api, api.get("kota_yolu") or "/quota", anahtar)
            if kod in (401, 403):
                return None, anahtar_hatasi(kod, govde, api)[1]
            if kod == 200:
                x = bedava_kota_coz(govde, bas, simdi, api)
                if x:
                    yaz(x)
                    return pen(x), None
            neden = f"OKUNAMADI (HTTP {kod})" if not (kod == 200 and kredi) else "OKUNAMADI (kredi bakiyesi yok)"
        except Exception as e:
            neden = f"OKUNAMADI ({type(e).__name__})"
    if kredi:
        return None, neden or "OKUNAMADI (kredi bakiyesi)"
    if d.get("kalan") is not None and d.get("tavan"):
        son_reset = sonraki_gun_reset(simdi) - timedelta(days=1)
        if float(d.get("zaman", 0)) >= son_reset.timestamp():
            return pen(d), neden
        return {"gun": {"kalan": 1.0, "sifirlama": sonraki_gun_reset(simdi).isoformat(), "kaynak": "tahmin"}}, neden
    return None, neden


def bedava_modeller(api, _get=None, _anahtar=None):
    """GET /models (tüm görev türleri). Anahtar yoksa None. Token harcamaz."""
    anahtar = _anahtar() if _anahtar else anahtar_oku(api.get("anahtar_env"))
    if not anahtar:
        return None
    kod, _, govde = (_get or api_get)(api, api.get("modeller_yolu") or "/models", anahtar)
    if kod != 200 or not isinstance(govde, dict):
        raise RuntimeError(f"HTTP {kod}")
    return [m for m in govde.get("data", []) if isinstance(m, dict)]


# ================================================================== Claude (get_usage girdisi)
SON_ALT_SAYACLAR = []      # son claude_coz çağrısının modele özgü alt sayaçları (ad, kalan, sifirlama, pencere)
SON_PLAN_PENCERELERI = []  # son claude_coz çağrısında planın bildirdiği genel pencereler (değeri okunamasa da)
_CLAUDE_ANAHTAR = {"five_hour": "5s", "seven_day": "hafta"}


def _etiket_pencere(lab):
    """get_usage pencere etiketi -> pencere adı (sabit etiket listesi yok; anlamdan): haftalık -> hafta, aylık -> ay,
    günlük -> gun, oturum/saatlik -> 5s. Tanınmazsa None (çağıran not düşer)."""
    lab = str(lab or "").lower()
    if "week" in lab or "hafta" in lab or "7" in lab:
        return "hafta"
    if "24" in lab:
        return "gun"
    # oturum/saat günden önce: "resets Sunday" gibi ek metindeki "day" oturum penceresini güne çevirmesin
    if "session" in lab or "hour" in lab or "oturum" in lab or "saat" in lab:
        return "5s"
    if "month" in lab or "aylık" in lab or "aylik" in lab:
        return "ay"
    if "daily" in lab or "day" in lab or "gün" in lab or "gunluk" in lab:
        return "gun"
    if "5" in lab:
        return "5s"
    return None


def _plan_ekle(ad):
    if ad and ad not in SON_PLAN_PENCERELERI:
        SON_PLAN_PENCERELERI.append(ad)


def _alt_sayac_ekle(ad, kalan, sifirlama, pencere):
    ad = str(ad).strip().lower().replace(" ", "_")
    if ad and not any(x["ad"] == ad for x in SON_ALT_SAYACLAR):
        SON_ALT_SAYACLAR.append({"ad": ad, "kalan": round(max(0.0, min(1.0, kalan)), 4), "sifirlama": sifirlama,
                                 "pencere": pencere})


def claude_coz(girdi, simdi=None, alt_sayaclar=()):
    """'5s=32,hafta=91[,5s_sifirlama=ISO,hafta_sifirlama=ISO]' (KALAN yüzde) ya da sözlük/JSON dosyası.
    Sözlük biçimleri: {"5s": 32, "hafta": 91} ya da {"windows": [{"label": "...", "used_percent"|"utilization"|
    "remaining_percent": x, "resets_at": ISO}]}; bu alanların hepsi YÜZDE (0..100; utilization 0.25 -> %0.25).
    Modele özgü alt sayaçlar ("... only", havuzun alt_sayaclar adları) havuzun genel penceresi sayılmaz.
    Planın bildirdiği genel pencereler (değeri okunamasa da) SON_PLAN_PENCERELERI'ne yazılır: Ultra'da 5 saatlik
    pencere hiç bildirilmez (yok), Max'te bildirilir (var); seçici plana bağlı pencereyi buna göre açar.
    Dönüş: pencereler sözlüğü ya da None."""
    ozel = ("only",) + tuple(str(x).lower() for x in alt_sayaclar)
    del SON_ALT_SAYACLAR[:]
    del SON_PLAN_PENCERELERI[:]
    if girdi is None:
        return None
    if isinstance(girdi, str):
        p = Path(girdi)
        if girdi.strip().startswith("{") or (len(girdi) < 260 and p.suffix == ".json" and p.exists()):
            girdi = json.loads(girdi) if girdi.strip().startswith("{") else json_oku(p)
        else:
            d = {}
            for parca in girdi.split(","):
                if "=" in parca:
                    k, v = parca.split("=", 1)
                    d[k.strip()] = v.strip()
            girdi = d
    out = {}
    if isinstance(girdi, dict) and any(str(k).startswith(tuple(_CLAUDE_ANAHTAR)) for k in girdi):
        # OAuth kullanım biçimi: {"five_hour": {"utilization": 81, "resets_at": ..}, "seven_day": {..},
        # "seven_day_<model>": {..}}: temel pencereler ve okunan her alt sayaç (sabit liste yok)
        for k, w in girdi.items():
            if not isinstance(w, dict):
                continue
            if k in _CLAUDE_ANAHTAR:
                _plan_ekle(_CLAUDE_ANAHTAR[k])          # plan bu pencereyi bildiriyor (null değer: pencere yok)
            kul = w.get("utilization", w.get("used_percent", w.get("percent_used")))
            if kul is None:
                continue
            kalan = 1 - float(kul) / 100
            for bas, pen in _CLAUDE_ANAHTAR.items():
                if k == bas:
                    out[pen] = {"kalan": round(max(0.0, min(1.0, kalan)), 4),
                                "sifirlama": w.get("resets_at") or w.get("resetsAt"), "kaynak": "get_usage"}
                elif str(k).startswith(bas + "_"):
                    _alt_sayac_ekle(str(k)[len(bas) + 1:], kalan, w.get("resets_at") or w.get("resetsAt"), pen)
        return out or None
    if isinstance(girdi, dict) and isinstance(girdi.get("plan"), dict):
        plan = girdi["plan"]                      # gerçek get_usage: {"plan": {"status", "windows": [...]}}
        if plan.get("status") not in (None, "ok"):
            NOTLAR.append(f"get_usage status={plan.get('status')}")
            return None
        girdi = plan
    if isinstance(girdi, dict) and isinstance(girdi.get("windows"), list):
        for w in girdi["windows"]:
            lab = str(w.get("label") or w.get("name") or w.get("title") or "").lower()
            alt_ad = None
            if "·" in lab or "•" in lab:                          # "Weekly · Fable": modele özgü alt sayaç
                bas, _, kuy = lab.replace("•", "·").partition("·")
                if "all" not in kuy:
                    alt_ad = kuy.strip()                          # atılmaz: alt sayaç olarak kaydedilir
                lab = bas + " all models" if alt_ad is None else bas
            ad = _etiket_pencere(lab)
            if alt_ad is None and any(x in lab for x in ozel):
                alt_ad = next((x for x in ozel if x != "only" and x in lab), None) or                     lab.replace("only", "").replace("weekly", "").strip() or lab
            if alt_ad is not None:
                if w.get("remaining_percent") is not None:
                    k_ = float(w["remaining_percent"]) / 100
                else:
                    u_ = w.get("used_percent", w.get("utilization", w.get("percent_used", w.get("percentUsed"))))
                    k_ = None if u_ is None else 1 - float(u_) / 100
                if k_ is not None:
                    _alt_sayac_ekle(alt_ad, k_, w.get("resets_at") or w.get("resetsAt"), ad or "hafta")
                continue
            if not ad:
                if lab.strip():
                    n_ = f"get_usage: tanınmayan pencere etiketi yok sayıldı ({lab.strip()[:40]})"
                    if n_ not in NOTLAR:
                        NOTLAR.append(n_)
                continue
            _plan_ekle(ad)
            if w.get("remaining_percent") is not None:
                kalan = float(w["remaining_percent"]) / 100
            else:
                kul = w.get("used_percent", w.get("utilization", w.get("percent_used", w.get("percentUsed"))))
                if kul is None:
                    continue
                # tüm kullanım alanları (utilization dahil) her zaman YÜZDE 0..100; Cetvel kuralıyla aynı
                kalan = 1 - float(kul) / 100
            out[ad] = {"kalan": round(max(0.0, min(1.0, kalan)), 4),
                       "sifirlama": w.get("resets_at") or w.get("resetsAt"), "kaynak": "get_usage"}
        return out or None
    for ad in ("5s", "hafta"):
        # birim her zaman KALAN YÜZDE (5s=1 -> %1, 5s=0.5 -> %0.5); kesir yalnız açık alanla: "5s_kalan_oran"
        if isinstance(girdi, dict) and girdi.get(f"{ad}_kalan_oran") is not None:
            v = float(girdi[f"{ad}_kalan_oran"])
        elif isinstance(girdi, dict) and girdi.get(ad) is not None:
            v = float(girdi[ad]) / 100.0
        else:
            continue
        _plan_ekle(ad)                   # kısa biçimde (lider get_usage'da gördüğünü yazar) verilen = planda olan
        out[ad] = {"kalan": round(max(0.0, min(1.0, v)), 4),
                   "sifirlama": girdi.get(f"{ad}_sifirlama"), "kaynak": "get_usage"}
    return out or None


# ================================================================== Rust servis anlığı (sözleşme: kota-anlik.schema.json)
def anlik_dogrula(a):
    h = []
    if not isinstance(a, dict):
        return ["kök nesne değil"]
    if a.get("sema") != 1:
        h.append("sema != 1")
    if a.get("yazan") not in ("ork.kota", "rust-servis"):
        h.append("yazan geçersiz")
    if not zaman_coz(a.get("zaman")):
        h.append("zaman geçersiz")
    hv = a.get("havuzlar")
    if not isinstance(hv, dict):
        h.append("havuzlar nesne değil")
        return h
    for hid, x in hv.items():
        if not isinstance(x, dict) or x.get("durum") not in ("ok", "bilinmiyor", "kapali", "hata"):
            h.append(f"{hid}: durum geçersiz")
            continue
        for w, p in (x.get("pencereler") or {}).items():
            k = p.get("kalan") if isinstance(p, dict) else None
            if not isinstance(k, (int, float)) or isinstance(k, bool) or not 0 <= k <= 1:
                h.append(f"{hid}.{w}: kalan 0-1 değil")
    return h


def servis_anligi(yol, simdi=None):
    """(anlık | None, not). Bayat ya da şema hatalıysa None + gerekçe (sessizce kullanılmaz)."""
    simdi = simdi or simdi_utc()
    p = Path(yol)
    if not p.exists():
        return None, None
    try:
        a = json_oku(p)
    except VeriHatasi as e:
        return None, f"KOTA KAYNAĞI: yedek (servis anlığı bozuk: {e})"
    if not isinstance(a, dict) or a.get("yazan") != "rust-servis":
        return None, None
    h = anlik_dogrula(a)
    if h:
        return None, f"KOTA KAYNAĞI: yedek (servis şema hatası: {h[0]})"
    yas = (simdi - zaman_coz(a["zaman"])).total_seconds()
    if yas > SERVIS_TAZE_SN:
        return None, f"KOTA KAYNAĞI: yedek (servis bayat {int(yas // 60)} dk)"
    return a, "KOTA KAYNAĞI: rust-servis"


# ================================================================== servis kaynağı keşfi
SERVIS_KAPALI = ("kapali", "kapalı", "yok", "off", "false", "0")     # ORKESTRA_KOTA_KAYNAGI bu değerde: servis kapalı
CETVEL_DOSYALARI = ("orkestra-uyum.json", "anlik.json")             # keşif sırası (Cetvel dizininde)


def cetvel_dizini(env=None):
    """Kota servisinin (Kadran; eski adı Cetvel) keşif dizini. Sıra: KADRAN_DIZINI > CETVEL_DIZINI >
    %LOCALAPPDATA%/Kadran (varsa) > %LOCALAPPDATA%/Cetvel (eski kurulum ya da Kadran'ın bıraktığı bağlantı).
    LOCALAPPDATA da yoksa None."""
    env = os.environ if env is None else env
    for ad in ("KADRAN_DIZINI", "CETVEL_DIZINI"):
        d = (env.get(ad) or "").strip()
        if d:
            return Path(d)
    la = (env.get("LOCALAPPDATA") or "").strip()
    if not la:
        return None
    yeni = Path(la) / "Kadran"
    return yeni if yeni.is_dir() else Path(la) / "Cetvel"


def servis_kaynagi_coz(acik=None, env=None):
    """(yol | None, kaynak) ; kaynak: 'arguman' | 'ortam' | 'kesif' | 'kapali' | None.
    Sıra: --servis > ORKESTRA_KOTA_KAYNAGI (kapalı sözcüğü servisi kapatır) > Cetvel keşfi (dizindeki ilk var olan
    dosya; sözleşme dışı dosya servis_anligi'nda sessizce elenir). Bu işlev yalnız yolu seçer; bayatlık ve şema
    denetimi servis_anligi'ndadır, geçmeyen kaynak kendi okuyucuya düşer."""
    env = os.environ if env is None else env
    if acik:
        return (None, "kapali") if str(acik).strip().lower() in SERVIS_KAPALI else (Path(acik), "arguman")
    ort = (env.get("ORKESTRA_KOTA_KAYNAGI") or "").strip()
    if ort:
        return (None, "kapali") if ort.lower() in SERVIS_KAPALI else (Path(ort), "ortam")
    kok = cetvel_dizini(env)
    if kok:
        for ad in CETVEL_DOSYALARI:
            if (kok / ad).is_file():
                return kok / ad, "kesif"
    return None, None


# ================================================================== birleşik okuma
def _havuz_kaydi(durum="ok", pencereler=None, notlar=None):
    return {"durum": durum, "pencereler": pencereler or {}, "notlar": list(notlar or [])}


def _yerel_havuz(veri, h):
    plat = veri.platformlar.get(h.get("platform"), {})
    return h.get("okuyucu") in (None, "yok") and (h.get("tur") == "yerel" or plat.get("ucret") == "yerel")


def _servisten_yeniden_dene(veri, h, kayit):
    """Servis anlığındaki kayıt güvenilir değilse True: kayıt yok, durum "ok" değil (bilinmiyor/hata/kapali/
    baglanmadi...) ya da yerel olmayan havuzda pencereler boş. Yerel havuzun boş penceresi doğaldır (sınırsız)."""
    if not isinstance(kayit, dict) or kayit.get("durum") != "ok":
        return True
    return not kayit.get("pencereler") and not _yerel_havuz(veri, h)


AGY_SERVIS_TAZE_SN = ANLIK_TAZE_SN    # servisteki agy havuzunun KENDİ okuması bundan eskiyse güvenilmez (Cetvel agy'yi 30 dk'da bir
#                                       okur). 2026-12-20: 300 sn'ydi; kota-anlik önbelleği (10 dk, kota_okuma.onbellek_dk) ve doğrudan
#                                       okuma önbelleği aynı süreyi kullansın: tek eşik, ork sec/plan/kota saatte en çok 6 okuma tetikler
AGY_OKUMA_TAVAN_VARSAYILAN = 20       # güvenceler.saatlik_okuma_tavani yoksa. agy usage model çağırmaz, token harcamaz (≈3 sn):
#                                       tavan kota değil agy sürecinin sıklığını sınırlar; 6 üç --taze'de doluyordu (saatte 20 ≈ 3 dk'da bir)


def _okuma_yasi(kayit, dosya_zamani, simdi):
    """Servis havuz kaydından agy okumasının yaşı (sn) | None. `kaynak.okuma` (okuma zamanı) varsa o; yoksa `kaynak.yas_sn`
    (dosya yazıldığı andaki yaş) + dosyanın yazılışından bu yana geçen süre. Dosya zamanına bakmak yetmez: Cetvel dosyayı
    dakikada bir yeniler ama agy'yi 30 dk'da bir okur (2026-12-20 ölçümü: 3p kovası 30 dk'ya kadar eski sayı)."""
    ks = (kayit or {}).get("kaynak") if isinstance(kayit, dict) else None
    if not isinstance(ks, dict):
        return None
    z = zaman_coz(ks.get("okuma"))
    if z:
        return max((simdi - z).total_seconds(), 0.0)
    y = ks.get("yas_sn")
    if isinstance(y, (int, float)) and not isinstance(y, bool) and y >= 0:
        gecen = (simdi - dosya_zamani).total_seconds() if dosya_zamani else 0.0
        return float(y) + max(gecen, 0.0)
    return None


def _agy_servis_yasi(hid, kayit, a, servis_yolu, simdi):
    """Servisteki agy havuzunun okuma yaşı (sn) | None (bilinmiyor). Sıra: havuz kaydının kendi `kaynak`ı; aynı dizindeki
    zengin `anlik.json` (sema 2) içindeki aynı havuz; `agy-durum.json` son_basarili. Yalnız OKUNUR (Cetvel dosyalarına
    yazılmaz)."""
    yas = _okuma_yasi(kayit, zaman_coz((a or {}).get("zaman")), simdi)
    if yas is not None or not servis_yolu:
        return yas
    kok = Path(servis_yolu).parent
    try:
        if Path(servis_yolu).name != "anlik.json" and (kok / "anlik.json").is_file():
            z = json_oku(kok / "anlik.json")
            yas = _okuma_yasi(((z or {}).get("havuzlar") or {}).get(hid), zaman_coz((z or {}).get("zaman")), simdi)
            if yas is not None:
                return yas
        if (kok / "agy-durum.json").is_file():
            d = json_oku(kok / "agy-durum.json") or {}
            if not d.get("son_kimlikler") or hid in d["son_kimlikler"]:
                z = zaman_coz(d.get("son_basarili"))
                if z:
                    return max((simdi - z).total_seconds(), 0.0)
    except (VeriHatasi, OSError, AttributeError, TypeError):
        pass
    return None


def _bayat_agy_havuzlari(veri, a, servis_yolu, simdi, taze=False):
    """({havuz: yaş sn | None}). Servis anlığındaki agy_usage havuzlarından kendi okuması 10 dk'dan (AGY_SERVIS_TAZE_SN)
    eski, yaşı bilinmeyen ya da `--taze` istenenler: bunlar doğrudan agy usage ile yeniden okunur (yeni mekanizma yok;
    `eksik` yolu). Okunamazsa (izin/tavan/hata) servis kaydı kalır ama notla bayat işaretlenir."""
    out = {}
    yasak = veri.yasak_havuzlar()
    sh = (a or {}).get("havuzlar") or {}
    for hid, h in veri.havuzlar.items():
        if h.get("okuyucu") != "agy_usage" or hid in yasak:
            continue
        kay = sh.get(hid)
        if not isinstance(kay, dict) or kay.get("durum") != "ok" or not kay.get("pencereler"):
            continue                              # zaten eksik yolunda
        yas = _agy_servis_yasi(hid, kay, a, servis_yolu, simdi)
        if taze or yas is None or yas > AGY_SERVIS_TAZE_SN:
            out[hid] = yas
    return out


def _agy_kaydi_yenile(eski, yeni, yas):
    """Bayat servis agy kaydını doğrudan okumayla YERİNDE yeniler. True: kalan düştü (okumalar arasında kullanım oldu).
    Doğrudan okuma başarısızsa (izin/tavan/hata) eski kayıt kalır ve nota BAYAT yazılır. Cetvel tahmini yalnız kalanı
    0,02'den fazla oynamayan pencerede korunur (eski kalana göre hesaplandığı için)."""
    yeni = yeni if isinstance(yeni, dict) else {}
    nots = eski.setdefault("notlar", [])
    gecmis = "yaşı bilinmiyordu" if yas is None else f"{_sure_metni(yas)} eskiydi"
    if yeni.get("durum") != "ok" or not yeni.get("pencereler"):
        sebep = "; ".join(str(x) for x in yeni.get("notlar") or [])
        nots.append(f"BAYAT: agy servis okuması {gecmis}; doğrudan okuma yapılamadı" + (f" ({sebep})" if sebep else ""))
        return False
    pen = eski.setdefault("pencereler", {})
    th = eski.get("tahmin") if isinstance(eski.get("tahmin"), dict) else {}
    dustu, tahmin_dusen = False, []
    for w, p in yeni["pencereler"].items():
        e = pen.get(w)
        ek = e.get("kalan") if isinstance(e, dict) else None
        if isinstance(ek, (int, float)) and not isinstance(ek, bool):
            if p["kalan"] < ek - 0.001:
                dustu = True
            if abs(p["kalan"] - ek) > 0.02 and w in th:
                th.pop(w)
                tahmin_dusen.append(w)
        pen[w] = dict(p)
    if not th:
        eski.pop("tahmin", None)
    if "etkin_kalan" in eski:                       # servisin min(pencere kalanı) tanımı
        w_min = min(pen, key=lambda x: pen[x]["kalan"])
        eski["etkin_kalan"], eski["baglayici_pencere"] = pen[w_min]["kalan"], w_min
    nots.append(f"agy servis okuması {gecmis}: pencereler doğrudan agy usage ile yenilendi")
    if tahmin_dusen:
        nots.append(f"Cetvel tahmini düşürüldü ({','.join(tahmin_dusen)}): kalan servis okumasından beri değişti")
    for x in yeni.get("notlar") or []:
        if x not in nots:
            nots.append(x)
    return dustu


def _agy_onbellek_oku(simdi):
    """(({havuz: {"pencereler"}}, okuma zamanı) | ({}, None)). durum.json `agy_dogrudan`: son doğrudan agy okuması
    AGY_SERVIS_TAZE_SN'den eski değilse. Her ork çağrısı agy'yi (≈3 sn, saatlik okuma tavanı) yeniden okumasın diye."""
    d = durum_oku().get("agy_dogrudan")
    z = zaman_coz((d or {}).get("zaman")) if isinstance(d, dict) else None
    if not z or not 0 <= (simdi - z).total_seconds() <= AGY_SERVIS_TAZE_SN or not isinstance(d.get("havuzlar"), dict):
        return {}, None
    return {hid: x for hid, x in d["havuzlar"].items() if isinstance(x, dict) and isinstance(x.get("pencereler"), dict)
            and x["pencereler"]}, z


def _agy_onbellek_yaz(simdi, havuzlar):
    """Doğrudan okunan agy havuzlarının pencerelerini (yalnız sayı/zaman) durum.json'a yazar; kuru kipte yazmaz."""
    if yazim_kapali():
        return
    ham = {hid: {"pencereler": {w: {"kalan": p["kalan"], "sifirlama": p.get("sifirlama"), "kaynak": "agy_usage"}
                                for w, p in (x.get("pencereler") or {}).items()}} for hid, x in havuzlar.items()}
    durum_guncelle(lambda d: d.__setitem__("agy_dogrudan", {"zaman": simdi.isoformat(timespec="seconds"),
                                                            "havuzlar": ham}))


AGY_HAREKETSIZ_SN = 6 * 3600      # kova bu süreden uzun hareketsizse ortalama hızla "X günde biter" tahmini üretilmez


def _bosta_sn(hid, kayit, a, servis_yolu, simdi):
    """Kovanın hareketsizlik süresi (sn) | None. Kaynak: havuz kaydının `tahmin.<pencere>.bosta_sn` alanı (isteğe
    bağlı); yoksa aynı dizindeki zengin `anlik.json`. Okuma anından bu yana geçen süre eklenir."""
    def tara(k, zaman):
        t = k.get("tahmin") if isinstance(k, dict) else None
        for w in ("hafta", "5s"):
            b = (t or {}).get(w, {}).get("bosta_sn") if isinstance((t or {}).get(w), dict) else None
            if isinstance(b, (int, float)) and not isinstance(b, bool) and b >= 0:
                return float(b) + max((simdi - zaman).total_seconds() if zaman else 0.0, 0.0)
        return None
    b = tara(kayit, zaman_coz((a or {}).get("zaman")))
    if b is not None or not servis_yolu:
        return b
    try:
        dosya = Path(servis_yolu).parent / "anlik.json"
        if Path(servis_yolu).name != "anlik.json" and dosya.is_file():
            z = json_oku(dosya) or {}
            return tara((z.get("havuzlar") or {}).get(hid), zaman_coz(z.get("zaman")))
    except (VeriHatasi, OSError, AttributeError, TypeError):
        pass
    return None


def _agy_hareketsiz_isle(a, veri, servis_yolu, simdi, hareketli=()):
    """Servis anlığındaki agy havuzu uzun süredir hareketsizse (AGY_HAREKETSIZ_SN) ortalama saatlik hızdan türeyen
    bitiş tahmini ("2 günde biter") yanıltır: bu havuzların kullanımı patlamalıdır (bir pencere, sonra günlerce sıfır).
    Tahmin düşürülür; yerine kayda `hareketsiz.<pencere>`: {bosta_sn, kalan, sifirlama, tam_pencere} yazılır
    (tam_pencere = hafta kalanı × havuzun `hafta_5s_orani` değeri; oran sabit değilse None) ve metin "hak ... yanar" der.
    Havuz `tahmin_kipi: "patlamali"` ise (platformlar.json; kullanım pencere başına tek patlama) boşta süre ve
    okumalar arası hareket bakılmaz: gün/saat tahmini HER ZAMAN düşer, metin hep "kalan tam pencere + hak
    sıfırlanmada yanar" der (2026-12-20: aynı kova için dakikalar arayla '≈58 dk' ve '≈2 g 7 sa' görüldü, çünkü patlama
    sürerken anlık hız ortalama hızdan 100 kat sapar). Yalnız agy_usage havuzları; patlamalı olmayan havuzda okumalar
    arasında kullanım görülen (hareketli) havuz hareketsiz sayılmaz."""
    sh = (a or {}).get("havuzlar") or {}
    for hid, h in veri.havuzlar.items():
        kay = sh.get(hid)
        patlamali = h.get("tahmin_kipi") == "patlamali"
        if h.get("okuyucu") != "agy_usage" or not isinstance(kay, dict) or kay.get("durum") != "ok" \
                or (hid in hareketli and not patlamali):
            continue
        w = "hafta"
        p = (kay.get("pencereler") or {}).get(w)
        if not isinstance(p, dict) or not isinstance(p.get("kalan"), (int, float)):
            continue
        bosta = _bosta_sn(hid, kay, a, servis_yolu, simdi)
        if not patlamali and (bosta is None or bosta < AGY_HAREKETSIZ_SN):
            continue
        oran = h.get("hafta_5s_orani")
        tam = round(float(p["kalan"]) * float(oran), 2) if isinstance(oran, (int, float)) and oran > 0 else None
        kay.setdefault("hareketsiz", {})[w] = {"bosta_sn": int(bosta or 0), "kalan": round(float(p["kalan"]), 4),
                                               "sifirlama": p.get("sifirlama"), "tam_pencere": tam,
                                               "patlamali": patlamali}
        th = kay.get("tahmin")
        if isinstance(th, dict):
            for x in (w, "5s"):
                th.pop(x, None)
            if not th:
                kay.pop("tahmin", None)


AGY_TAHMIN_MIN_OLCUM_DK = 30     # düzenli tüketilen agy havuzunda bitiş tahmini bu kadar dakikalık ölçüme dayanmalı


def _agy_olcum_dk(hid, w, p, simdi, gecmis):
    """Havuz penceresinin içinde bulunulan dönemde (aynı sıfırlama ±5 dk) ilk gerçek okumadan bu yana dakika; dönemde
    kayıt yoksa 0. Kayıt: kota-gecmis.jsonl (yalnız değişen gerçek okumalar yazılır)."""
    sf = zaman_coz((p or {}).get("sifirlama"))
    ilk = None
    for g in gecmis or []:
        if not isinstance(g, dict) or g.get("havuz") != hid or g.get("pencere") != w:
            continue
        z, gs = zaman_coz(g.get("zaman")), zaman_coz(g.get("sifirlama"))
        if not z or (sf and (not gs or abs((gs - sf).total_seconds()) > 300)):
            continue
        if ilk is None or z < ilk:
            ilk = z
    return max(0.0, (simdi - ilk).total_seconds() / 60.0) if ilk else 0.0


def _agy_tahmin_notu_isle(a, veri, simdi, gecmis=None):
    """Düzenli tüketilen (patlamalı olmayan) agy havuzunda tahmin KALIR ama kısa ölçümde oynaktır: tahmini olan her
    pencere için dönemdeki ölçüm süresi havuzun `tahmin_min_olcum_dk` (varsayılan 30) değerinden kısaysa kayda
    `tahmin_notu.<pencere>` yazılır ('tahmin güvenilmez'). Karar mantığı değişmez, yalnız not."""
    sh = (a or {}).get("havuzlar") or {}
    for hid, h in veri.havuzlar.items():
        kay = sh.get(hid)
        if h.get("okuyucu") != "agy_usage" or h.get("tahmin_kipi") == "patlamali" or not isinstance(kay, dict) \
                or kay.get("durum") != "ok" or not isinstance(kay.get("tahmin"), dict) or not kay["tahmin"]:
            continue
        try:
            esik = float(h.get("tahmin_min_olcum_dk") or AGY_TAHMIN_MIN_OLCUM_DK)
        except (TypeError, ValueError):
            esik = float(AGY_TAHMIN_MIN_OLCUM_DK)
        if gecmis is None:
            gecmis = gecmis_oku()
        for w in list(kay["tahmin"]):
            p = (kay.get("pencereler") or {}).get(w)
            if not isinstance(p, dict) or w.startswith("alt:"):
                continue
            dk = _agy_olcum_dk(hid, w, p, simdi, gecmis)
            if dk < esik:
                kay.setdefault("tahmin_notu", {})[w] = (f"tahmin güvenilmez: bu dönemde ölçüm penceresi {dk:.0f} dk "
                                                        f"(< {esik:.0f} dk); kısa pencerede hız oynak, bitişe bakma")


AGY_OKUMA_OTURUM_SN = 5 * 3600        # agy kapısı kapalıyken /usage en çok oturum (5 sa) başına bir kez


def agy_kayit_yolu():
    return durum_dizini() / "agy-cagri.jsonl"


def _agy_kayitlari():
    yol = agy_kayit_yolu()
    return disk.jsonl_oku(yol) if yol.is_file() else []        # yalnız kuyruk penceresi belleğe alınır


def agy_okuma_izni(veri, simdi=None, durum=None):
    """(okunsun mu, neden). Kapı açıkken önbellek dışı her okumada; kapı kapalı ama kişisel karar açıkken oturum başına
    bir kez; 403 kapanışında ya da kişisel karar yokken hiç. Başsız /usage okumaları da agy-cagri.jsonl'a yazılır ve
    kendi saatlik tavanına (güvenceler.saatlik_okuma_tavani, varsayılan 20) sayılır; `--taze`nin art arda 3 okuması TEK okuma
    kaydıdır (n=3), çünkü tavan okuma oturumlarını sınırlar, aynı saniyedeki ardışık süreçleri değil."""
    from . import secici                       # geç içe aktarma (secici kota'yı içe aktarmaz)
    simdi = simdi or simdi_utc()
    durum = durum if durum is not None else durum_oku()
    ao = veri.agy_otomatik()
    if not ao.get("acik"):
        return False, "agy okunmadı (otomatik karar yok; --agy ile izinli okuma)"
    if durum.get("agy_otomatik_kapali"):
        return False, "agy okunmadı (403/askı kapanışı)"
    g = ao.get("guvenceler") or {}
    tavan = int(g.get("saatlik_okuma_tavani") or AGY_OKUMA_TAVAN_VARSAYILAN)
    son_saat = [zaman_coz(x.get("zaman")) for x in _agy_kayitlari() if x.get("tur") == "okuma"]
    if sum(1 for z in son_saat if z and simdi - z <= timedelta(hours=1)) >= tavan:
        return False, f"agy okunmadı (saatlik okuma tavanı {tavan})"
    acik, _ = secici.agy_kapisi(veri, durum, simdi)
    if acik:
        return True, None
    son = zaman_coz(durum.get("agy_okuma_son"))
    if son and 0 <= (simdi - son).total_seconds() < AGY_OKUMA_OTURUM_SN:
        return False, "agy okunmadı (kapı kapalı: oturumda bir okuma yapıldı)"
    return True, None


def _agy_okuma_kaydi(simdi, durum_, n):
    """Tek okuma oturumu = tek kayıt (saatlik tavan kayıt sayar). `n` art arda yapılan süreç sayısıdır (--taze: 3,
    ±0.01 oynaklığa karşı en düşük alınır); kayıtta `n` alanı olarak saklanır, tavana 1 sayılır."""
    if yazim_kapali():
        return
    try:
        kayit = {"zaman": simdi.isoformat(timespec="seconds"), "tur": "okuma", "komut": "/usage", "durum": durum_}
        if int(n) > 1:
            kayit["n"] = int(n)
        disk.jsonl_ekle(agy_kayit_yolu(), kayit, ad="agy-cagri.jsonl")
    except OSError:
        pass
    durum_guncelle(lambda d: d.__setitem__("agy_okuma_son", simdi.isoformat(timespec="seconds")))


def _agy_kayit_satiri(komut):
    """Keşif/doğrulama başsız slash çağrısı (0 token) -> agy-cagri.jsonl okuma kaydı."""
    if yazim_kapali():
        return
    try:
        disk.jsonl_ekle(agy_kayit_yolu(), {"zaman": simdi_utc().isoformat(timespec="seconds"), "tur": "okuma",
                                           "komut": str(komut)[:40], "durum": "kesif"}, ad="agy-cagri.jsonl")
    except OSError:
        pass


def oku(veri, simdi=None, taze=False, agy=None, claude=None, servis_yolu=None, adaptor=None, onbellek=True, yaz=True,
        _yalniz=None, _agy_neden=None):
    """Tüm havuzlar için birleşik anlık (kota-anlik sözleşmesi). adaptor: testte {"codex"|"agy"|"bedava": fn}.
    agy=None: agy_okuma_izni kararı (kapı açıksa; kapalıysa oturumda bir kez); agy=True (--agy) açık izin.
    yaz=False (`--kuru`): hiçbir kota/durum dosyası yazılmaz."""
    if not yaz:
        with yazmadan():
            return oku(veri, simdi, taze, agy, claude, servis_yolu, adaptor, onbellek, True, _yalniz, _agy_neden)
    simdi = simdi or simdi_utc()
    adaptor = adaptor or {}
    agy_neden = _agy_neden
    if agy is None:
        agy, agy_neden = agy_okuma_izni(veri, simdi)
    notlar = []
    alt = [a for h in veri.havuzlar.values() if h.get("okuyucu") == "claude_get_usage"
           for a in (h.get("alt_sayaclar") or {})]
    cl = claude_coz(claude, simdi, alt) if claude is not None else None
    if cl is None and claude is None:
        g = gozlem_sec(simdi)                   # lider değer vermediyse: durum satırı gözlemi (token'sız, Avenox)
        cl = claude_coz(g, simdi, alt) if g else None
        if cl:
            for p_ in cl.values():
                p_["kaynak"] = "statusline"
            notlar.append("KOTA: Claude değeri durum satırı gözleminden (statusLine rate_limits, ≤45 dk)")
    servis_yolu, servis_kaynak = servis_kaynagi_coz(servis_yolu) if _yalniz is None else (None, None)
    if servis_yolu:
        a, n = servis_anligi(servis_yolu, simdi)
        if n:
            notlar.append(n)
        elif servis_kaynak == "kesif" and not a:
            notlar.append("KOTA KAYNAĞI: yedek (Cetvel dosyası sözleşmeye uymuyor)")
        if a:
            a = json.loads(json.dumps(a))
            a.setdefault("notlar", []).extend(notlar)
            if servis_kaynak == "kesif":
                a["notlar"].append("KOTA KAYNAĞI: Cetvel (otomatik keşif)")
            # serviste olmayan ya da serviste okunamamış havuzlar (durum ok değil: bilinmiyor/hata/kapali/baglanmadi;
            # ya da yerel olmayan havuzda pencereler boş) bilinmiyor kalmasın: yalnız onlar kendi okuyucuyla denenir
            sh = a.get("havuzlar") or {}
            for hid in veri.yasak_havuzlar():
                sh.pop(hid, None)               # yasak modele ayrılmış havuz (agy_argon) anlığa girmez
            eksik = {hid for hid, h in veri.havuzlar.items()
                     if h.get("okuyucu") != "claude_get_usage" and _servisten_yeniden_dene(veri, h, sh.get(hid))
                     and hid not in veri.yasak_havuzlar()}
            # agy havuzunun KENDİ okuması bayatsa (> 5 dk, yaşı bilinmiyor ya da --taze) servis kaydına güvenilmez:
            # aynı `eksik` yolu doğrudan agy usage ile okur (Cetvel dosyası dakikada bir yenilenir, agy 30 dk'da bir okunur)
            bayat = {hid: yas for hid, yas in _bayat_agy_havuzlari(veri, a, servis_yolu, simdi, taze).items()
                     if hid not in eksik}
            taze_agy = {}                       # bu çağrıda doğrudan okunan agy havuzları (kısa süreli önbelleğe yazılır)
            hareketli = set()                   # okumalar arasında kalanı düşen (kullanım görülen) bayat agy havuzları
            onb, onb_z = ({}, None) if (taze or not bayat) else _agy_onbellek_oku(simdi)
            for hid in [x for x in bayat if x in onb]:
                # son 5 dk içinde bu süreçlerden biri agy'yi zaten doğrudan okudu: servis okumasından yeniyse onu kullan
                onb_yas = (simdi - onb_z).total_seconds()
                if bayat[hid] is None or bayat[hid] > onb_yas:
                    if _agy_kaydi_yenile(sh[hid], {"durum": "ok", "pencereler": onb[hid]["pencereler"],
                                                   "notlar": [f"agy doğrudan okuma önbellekten ({_sure_metni(onb_yas)} önce)"]},
                                         bayat[hid]):
                        hareketli.add(hid)
                    bayat.pop(hid)
            eksik |= set(bayat)
            if eksik:
                # taze dıştakini izler (--taze yoksa agy tek okuma); yaz=True: okuma kaydı ve durum yazılır (saatlik tavan
                # işlesin), --kuru ise dıştaki yazmadan() zaten yazımı kapatmıştır. onbellek=False: anlık dosyası yazılmaz.
                b = oku(veri, simdi, taze, agy, claude, None, adaptor, False, True, _yalniz=eksik, _agy_neden=agy_neden)
                hv = a.setdefault("havuzlar", {})
                for k, yeni in (b.get("havuzlar") or {}).items():
                    if k not in eksik:
                        continue
                    eski = hv.get(k)
                    if k in bayat and isinstance(eski, dict):
                        # bayat agy servis kaydı: doğrudan okuma başarılıysa pencereler yerinde yenilenir (Cetvel tahmini,
                        # alt sayaçlar korunur); başarısızsa (izin/tavan/hata) eski kayıt kalır ama açıkça bayat işaretlenir
                        if _agy_kaydi_yenile(eski, yeni, bayat[k]):
                            hareketli.add(k)
                        if (yeni or {}).get("durum") == "ok" and (yeni or {}).get("pencereler"):
                            taze_agy[k] = yeni
                        continue
                    # kendi okuyucu başarılıysa ya da servis kaydı yoksa/boş pencereli "ok" ise kendi okuma geçer;
                    # aksi hâlde servisin hata/kapali kaydı korunur, kendi okuyucunun notu eklenir
                    if not isinstance(eski, dict) or (yeni or {}).get("durum") == "ok" or eski.get("durum") == "ok":
                        hv[k] = yeni
                        if isinstance(eski, dict):
                            hv[k].setdefault("notlar", []).append(f"servis durumu {eski.get('durum')}"
                                                                  f"{'' if eski.get('pencereler') else ' (pencere yok)'}"
                                                                  ": kendi okuyucuyla okundu")
                    else:
                        eski.setdefault("notlar", []).extend(x for x in (yeni or {}).get("notlar") or []
                                                             if x not in eski["notlar"])
                a["notlar"].extend(x for x in b.get("notlar") or [] if x not in a["notlar"])
                ham_eksik = sorted(set(eksik) - set(bayat))
                if ham_eksik:
                    a["notlar"].append("KOTA KAYNAĞI: serviste olmayan ya da okunamayan havuzlar kendi okuyucuyla: "
                                       + ", ".join(ham_eksik))
                if bayat:
                    a["notlar"].append("KOTA KAYNAĞI: agy havuzunun servis okuması bayat (> "
                                       f"{AGY_SERVIS_TAZE_SN // 60} dk, yaşı bilinmiyor ya da --taze): doğrudan agy usage: "
                                       + ", ".join(sorted(bayat)))
            if taze_agy:
                _agy_onbellek_yaz(simdi, taze_agy)
            _agy_hareketsiz_isle(a, veri, servis_yolu, simdi, hareketli)
            _claude_api_tazele(a, veri, simdi)
            _claude_ekle(a, veri, cl, simdi)
            _bitis_uygula(a, veri, simdi)
            _tahminleri_temizle(a)              # Cetvel tahmini (isteğe bağlı): doğrulanır, yükte olmayan pencere düşer
            _agy_tahmin_notu_isle(a, veri, simdi)   # düzenli havuzda kısa ölçümlü tahmine 'güvenilmez' notu
            if onbellek and _yalniz is None and not yazim_kapali():
                # servis (Cetvel) kaynağında da gerçek okumalar geçmişe yazılır: harcama hızı (SOR T1 tahmini
                # bitiş) ve kalibrasyon kota-gecmis.jsonl'den beslenir (2026-11-16'dan beri yazılmıyordu)
                try:
                    gecmis_ekle(a, simdi)
                except OSError:
                    pass
            return a
    if onbellek and not taze and _yalniz is None:
        try:
            on = json_oku(anlik_yolu())
            if isinstance(on, dict) and on.get("yazan") == "ork.kota" and zaman_coz(on.get("zaman")) \
                    and 0 <= (simdi - zaman_coz(on["zaman"])).total_seconds() < ANLIK_TAZE_SN:
                on["onbellek"] = True
                for hid in veri.yasak_havuzlar():
                    (on.get("havuzlar") or {}).pop(hid, None)
                _claude_api_tazele(on, veri, simdi)
                _claude_ekle(on, veri, cl, simdi)
                _bitis_uygula(on, veri, simdi)
                return on
        except VeriHatasi:
            pass
    anlik = {"sema": 1, "yazan": "ork.kota", "zaman": simdi.isoformat(timespec="seconds"), "havuzlar": {},
             "notlar": notlar, "yeni_modeller": [], "kalkan_modeller": []}
    codex_sonuc = agy_sonuc = None
    codex_okundu = agy_okundu = False
    yasak_h = veri.yasak_havuzlar()
    for hid, h in sorted(veri.havuzlar.items()):
        if (_yalniz is not None and hid not in _yalniz) or hid in yasak_h:
            continue
        ok = h.get("okuyucu")
        try:
            if ok == "codex_app_server":
                if not codex_okundu:
                    codex_okundu = True
                    try:
                        codex_sonuc = (adaptor.get("codex") or (lambda: codex_limits(ek=True)))()
                    except Exception as e:
                        codex_sonuc = None
                        notlar.append(f"codex OKUNAMADI ({type(e).__name__})")
                pen_c, ek_c = (codex_sonuc.get("pencereler"), codex_sonuc.get("ek")) \
                    if isinstance(codex_sonuc, dict) and "pencereler" in codex_sonuc else (codex_sonuc, None)
                if pen_c:
                    kay = _havuz_kaydi("ok", pen_c)
                    if ek_c:
                        kay["ek"] = ek_c
                        if ek_c.get("plan_pencereleri"):
                            kay["plan_pencereleri"] = list(ek_c["plan_pencereleri"])
                        kay["notlar"].extend(ek_c.get("notlar") or [])
                        for x in ek_c.get("aday_kovalar") or []:
                            anlik.setdefault("aday_kovalar", []).append(dict(x, platform=h.get("platform") or "codex"))
                        if not ek_c.get("ordinary", True):
                            kay["notlar"].append("ordinaryUsageAllowed=false: havuz kota soğumasında")
                            soguma_kaydet(hid, "kota", bitis=zaman_coz(ek_c.get("dolu_bitis")), simdi=simdi)
                        if (ek_c.get("reset_kredisi") or {}).get("adet"):
                            kay["notlar"].append(f"ücretsiz sıfırlama kredisi {ek_c['reset_kredisi']['adet']} adet "
                                                 f"(son {ek_c['reset_kredisi'].get('son') or '?'}; asla kendiliğinden "
                                                 f"kullanılmaz)")
                    anlik["havuzlar"][hid] = kay
                else:
                    anlik["havuzlar"][hid] = _havuz_kaydi("bilinmiyor", notlar=(ek_c or {}).get("notlar") or [
                        "codex okunamadı (kurulu değil ya da giriş yok)"])
            elif ok == "agy_usage":
                if not agy:
                    anlik["havuzlar"][hid] = _havuz_kaydi("bilinmiyor", notlar=[
                        agy_neden or "agy okunmadı (--agy ile izinli okuma)"])
                    continue
                if not agy_okundu:
                    agy_okundu = True
                    n_ok = 3 if taze else 1
                    try:
                        if adaptor.get("agy"):
                            agy_sonuc = adaptor["agy"]()
                        else:
                            agy_sonuc = agy_kovalari(okuma=n_ok)
                            _agy_okuma_kaydi(simdi, "ok", n_ok)
                    except Exception as e:
                        agy_sonuc = None
                        notlar.append(f"agy OKUNAMADI ({type(e).__name__})")
                        if not adaptor.get("agy"):
                            _agy_okuma_kaydi(simdi, "hata", 1)
                pen = {}
                kovalar = h.get("agy_kovalar") or {}
                if isinstance(agy_sonuc, dict) and not anlik.get("_agy_aday_bakildi"):
                    anlik["_agy_aday_bakildi"] = True
                    bilinen = set()
                    for h2 in veri.havuzlar.values():
                        bilinen |= set((h2.get("agy_kovalar") or {}).values()) | set(h2.get("bilinen_kovalar") or [])
                    for bid, x in sorted(agy_sonuc.items()):
                        if bid not in bilinen:
                            anlik.setdefault("aday_kovalar", []).append(
                                {"platform": h.get("platform"), "id": bid, "grup": x.get("grup"),
                                 "aciklama": x.get("aciklama"), "pencere": x.get("pencere"), "kalan": x.get("kalan"),
                                 "sifirlama": x.get("sifirlama")})
                if isinstance(agy_sonuc, dict):
                    for w, bid in kovalar.items():
                        x = agy_sonuc.get(bid)
                        if x:
                            pen[w] = {"kalan": x["kalan"], "sifirlama": x.get("sifirlama"), "kaynak": "agy_usage"}
                else:                                         # eski biçim: (grup, pencere, kalan, sıfırlama)
                    grup = str(h.get("agy_grup") or "").lower()
                    for g, w, k, r in agy_sonuc or []:
                        if grup and grup in g.lower():
                            pen[w] = {"kalan": k, "sifirlama": r or None, "kaynak": "agy_usage"}
                if pen:
                    anlik["havuzlar"][hid] = _havuz_kaydi("ok", pen, ["agy okuması ±0.01 oynak (en düşük alındı)"])
                else:
                    anlik["havuzlar"][hid] = _havuz_kaydi("bilinmiyor", notlar=[
                        "agy_kovalar eşlemesi yok ya da kova okunamadı" if not kovalar else "agy kovası bulunamadı"])
            elif ok == "bedava_api":
                api = veri.api_ayari(h.get("platform"))
                fn = adaptor.get("bedava")
                pen, neden = fn(hid, api, simdi) if fn else bedava_limits(hid, api, simdi)
                # anahtar yoksa çağrı kesin başarısız olur: havuz kapalı (bilinmiyor değil; seçici aday saymaz)
                kapali = not pen and kapali_neden_mi(neden)
                anlik["havuzlar"][hid] = _havuz_kaydi("ok", pen, [neden] if neden else []) if pen else \
                    _havuz_kaydi("kapali" if kapali else "bilinmiyor", notlar=[neden] if neden else [])
                sn = (((durum_oku().get("bedava") or {}).get(hid)) or {}).get("sinirlar")
                if pen and sn:
                    anlik["havuzlar"][hid]["sinirlar"] = sn
                pd_ = (veri.platformlar.get(h.get("platform")) or {}).get("durum", "aktif")
                if pen and pd_ != "aktif":
                    anlik["havuzlar"][hid]["notlar"].append(
                        f"anahtar ve bakiye okundu ama platform durumu '{pd_}': seçilmesi için platformlar.json "
                        f"'{h.get('platform')}' durum=aktif yap (bakiyeyi önce gözle doğrula)")
            elif ok == "claude_get_usage":
                anlik["havuzlar"][hid] = _havuz_kaydi("bilinmiyor", notlar=[CLAUDE_OKU_NOTU])
            elif ok == "claude_api_defter":
                # aboneliğe dahil API kredisi: kalan = aylık kredi - defter harcaması (TAHMİN; ağ ve model yok)
                from . import claude_api
                anlik["havuzlar"][hid] = claude_api.kota_kaydi(veri, simdi)
            elif _yerel_havuz(veri, h):
                anlik["havuzlar"][hid] = _havuz_kaydi("ok", {})
            else:
                anlik["havuzlar"][hid] = _havuz_kaydi("bilinmiyor", notlar=[f"okuyucu yok: {ok}"])
        except Exception as e:                       # bir havuzun hatası diğerlerini düşürmez
            anlik["havuzlar"][hid] = _havuz_kaydi("hata", notlar=[f"OKUNAMADI ({type(e).__name__})"])
    _claude_ekle(anlik, veri, cl, simdi)
    _bitis_uygula(anlik, veri, simdi)
    anlik.pop("_agy_aday_bakildi", None)
    anlik["notlar"].extend(n for n in NOTLAR if n not in anlik["notlar"])
    aday_kova_notlari(anlik)
    if onbellek and not yazim_kapali():
        try:
            atomik_yaz(anlik_yolu(), anlik)
            gecmis_ekle(anlik, simdi)
            aday_kova_kaydet(anlik, simdi)
        except OSError:
            pass
    return anlik


ADAY_KOVA_EN_COK = 200            # data/temizlik.json bellek.aday_kova_en_cok yoksa


def aday_kova_yolu():
    return durum_dizini() / "aday-kovalar.json"


def aday_kova_notlari(anlik):
    """Okunan ama hiçbir havuza bağlanmamış kova/alt sayaç: tek satır not; kapasiteye katılmaz, adı bir modelin hattını
    içeriyorsa seçici onu o modelin zincirine 'bilinmiyor = iç içe' güvenliğiyle ekler (secici._ek_kisitlar)."""
    for x in anlik.get("aday_kovalar") or []:
        n = (f"yeni kova: {x.get('platform')}/{x.get('id')} (aday; kalan %{float(x.get('kalan') or 0) * 100:.1f}): "
             f"sınıflanana kadar havuz kapasitesine katılmaz, adı eşleşen model iç içe sayılır (orkestra güncelle)")
        if n not in anlik.setdefault("notlar", []):
            anlik["notlar"].append(n)


def aday_kova_kaydet(anlik, simdi=None):
    """~/.orkestra/aday-kovalar.json: {platform/id: {ilk_gorulme, son_gorulme, bulgu_sayisi, son_kalan, grup,
    aciklama, pencere}}. Yalnız sayı/ad (hesap/anahtar yok). Kuru kipte yazılmaz."""
    L = anlik.get("aday_kovalar") or []
    if not L or yazim_kapali():
        return {}
    simdi = simdi or simdi_utc()
    try:
        d = json_oku(aday_kova_yolu()) if aday_kova_yolu().exists() else {}
    except VeriHatasi:
        d = {}
    d = d if isinstance(d, dict) else {}
    t = simdi.isoformat(timespec="seconds")
    for x in L:
        k = f"{x.get('platform')}/{x.get('id')}"
        e = d.get(k) or {"ilk_gorulme": t, "bulgu_sayisi": 0}
        e.update(son_gorulme=t, bulgu_sayisi=int(e.get("bulgu_sayisi") or 0) + 1, son_kalan=x.get("kalan"),
                 grup=x.get("grup"), aciklama=x.get("aciklama"), pencere=x.get("pencere"),
                 sifirlama=x.get("sifirlama"))
        d[k] = e
    en_cok = int((disk.politika().get("bellek") or {}).get("aday_kova_en_cok") or ADAY_KOVA_EN_COK)
    if len(d) > en_cok:                                          # en eski görülenler atılır: dosya sınırsız büyümesin
        for k in sorted(d, key=lambda a: str((d[a] or {}).get("son_gorulme") or ""))[:len(d) - en_cok]:
            d.pop(k, None)
    try:
        atomik_yaz(aday_kova_yolu(), d)
    except OSError:
        pass
    return d


# ================================================================== kota geçmişi ve kalibrasyon (tasarım 8.3, 8.6)
def gecmis_yolu():
    return durum_dizini() / "kota-gecmis.jsonl"


def gecmis_oku(yol=None):
    """Kota geçmişi (eskiden yeniye); yalnız dosyanın kuyruk penceresi belleğe alınır (disk.okuma_ayari)."""
    yol = Path(yol or gecmis_yolu())
    return disk.jsonl_oku(yol) if yol.is_file() else []


GECMIS_SAKLA_GUN = 14
GECMIS_DISI_KAYNAK = {"tahmin", "soguma", "get_usage_bayat", "senaryo"}


def gecmis_ekle(anlik, simdi=None, yol=None):
    """Taze GERÇEK okumayı (yalnız değişen havuz/pencere) kota-gecmis.jsonl'a ekler; tahmin, soğuma ve bayat önbellek
    kaynaklı değerler yazılmaz (kalibrasyonu kirletmez). 14 günden eski satırlar ve bayt tavanını aşan eski satırlar
    atomik olarak budanır (disk.jsonl_buda). İçerik yok: zaman, havuz, pencere, kalan, sıfırlama."""
    simdi = simdi or simdi_utc()
    yol = Path(yol or gecmis_yolu())
    if yazim_kapali() or (anlik or {}).get("onbellek"):
        return []
    eski = gecmis_oku(yol)
    sinir = simdi - timedelta(days=GECMIS_SAKLA_GUN)
    tut = [k for k in eski if (zaman_coz(k.get("zaman")) or simdi) >= sinir]
    if len(tut) < len(eski):
        try:
            t = disk.tavan("kota-gecmis.jsonl") or {"azami_bayt": 1024 * 1024, "hedef_oran": 0.5}
            disk.jsonl_buda(yol, t["azami_bayt"], GECMIS_SAKLA_GUN, t["hedef_oran"], simdi=simdi)
        except OSError:
            pass
    son = {}
    for k in tut:
        son[(k.get("havuz"), k.get("pencere"))] = k
    yeni = []
    for hid, x in ((anlik or {}).get("havuzlar") or {}).items():
        if (x or {}).get("durum") != "ok":
            continue
        for w, p in (x.get("pencereler") or {}).items():
            if str(p.get("kaynak") or "") in GECMIS_DISI_KAYNAK:
                continue
            k = {"zaman": simdi.isoformat(timespec="seconds"), "havuz": hid, "pencere": w, "kalan": p.get("kalan"),
                 "sifirlama": p.get("sifirlama")}
            o = son.get((hid, w))
            if not o or o.get("kalan") != k["kalan"] or o.get("sifirlama") != k["sifirlama"]:
                yeni.append(k)
    if yeni:
        disk.jsonl_ekle_cok(yol, yeni, ad="kota-gecmis.jsonl")     # tavanı aşınca eski satırlar atılır
    return yeni


def kalibre(hid, pencere, gecmis, olc, esik_pp=10.0, alfa=0.3, onceki=None):
    """K̂ = Σc / Δk: aynı pencere döneminde (arada sıfırlama yok) iki okuma arası düşüş Δk >= esik_pp iken o aralıktaki
    olc maliyet toplamı (`maliyet_usd_e` ya da `pay_tahmin` × öncül K). EMA α ile önceki ölçümle birleşir.
    Dönüş {"K", "n", "son"} ya da None (yetersiz kanıt)."""
    L = sorted((k for k in gecmis if k.get("havuz") == hid and k.get("pencere") == pencere
                and isinstance(k.get("kalan"), (int, float))), key=lambda k: str(k.get("zaman")))
    en_iyi = None
    for a_i in range(len(L)):
        for b_i in range(a_i + 1, len(L)):
            a, b = L[a_i], L[b_i]
            if a.get("sifirlama") != b.get("sifirlama"):
                continue
            dk = (float(a["kalan"]) - float(b["kalan"])) * 100
            if dk < esik_pp:
                continue
            za, zb = zaman_coz(a["zaman"]), zaman_coz(b["zaman"])
            c = sum(float(x.get("maliyet_usd_e") or 0) for x in olc if x.get("havuz") == hid
                    and za and zb and zaman_coz(x.get("zaman")) and za <= zaman_coz(x["zaman"]) <= zb)
            if c > 0:
                en_iyi = (c / (dk / 100.0), b["zaman"])
            break
    if not en_iyi:
        return None
    K, son = en_iyi
    if onceki and onceki.get("K"):
        K = alfa * K + (1 - alfa) * float(onceki["K"])
    return {"K": round(K, 4), "n": int((onceki or {}).get("n") or 0) + 1, "son": son}


def kalibrasyon_hesapla(veri, gecmis, olc, durum=None):
    """K_p ölçümü (açık iş 8): ana havuz dışındaki her havuz/pencere için kalibre(); sonuç durum.kapasite_kalibre'ye
    yazılır ve seçici K_p öncülü yerine (öncülün 0.25-4 katı içindeyse) bunu kullanır. Ana havuz lider ile ortak
    olduğundan (Δk liderin de harcamasını içerir) kendiliğinden kalibre edilmez. Dönüş {hid: {w: {K, n, son}}}."""
    s = veri.siniflar.get("olc") or {}
    esik, alfa = float(s.get("kalibrasyon_esigi_pp", 10)), float(s.get("kalibrasyon_ema_alfa", 0.3))
    eski = (durum or {}).get("kapasite_kalibre") or {}
    ana = veri.ana_havuzlar()
    out = {}
    for hid, h in sorted(veri.havuzlar.items()):
        if hid in ana or h.get("bedava") or h.get("tur") == "yerel":
            continue
        for pn in h.get("pencereler") or []:
            w = pn.get("ad") if isinstance(pn, dict) else None
            if not w:
                continue
            onceki = (eski.get(hid) or {}).get(w)
            r = kalibre(hid, w, gecmis, olc, esik, alfa, onceki)
            if r and (not onceki or onceki.get("son") != r.get("son")):
                out.setdefault(hid, {})[w] = r
    return out


CLAUDE_TAZE_SN = 2700         # get_usage değeri kendi önbelleğinde 45 dk geçerli (genel anlık 10 dk)
CLAUDE_5S_TAZE_SN = 900       # 5 saatlik pencere hızlı değişir (ultracode): 15 dk'dan eski 5s değeri "bilinmiyor"


def claude_yolu():
    return durum_dizini() / "claude-kota.json"


def claude_gozlem_yolu():
    return durum_dizini() / "claude-gozlem.json"


def statusline_gozlemi(simdi=None):
    """Claude Code durum satırının (statusLine) stdin'deki `rate_limits` alanından yazdığı gözlem dosyası
    (`~/.claude/scripts/durum_satiri.py`; Avenox avenoxstatusline/limit deseni, OAuth token'a dokunmaz).
    Biçim: {"zaman": ISO, "seven_day": {"utilization": kullanılan%, "resets_at": ISO}, "five_hour": {...}}.
    45 dk'dan eski ya da bozuk gözlem yok sayılır; sıfırlama zamanı geçmiş pencere bayattır, atılır.
    Dönüş: `claude_coz`un okuduğu OAuth biçimi ya da None."""
    simdi = simdi or simdi_utc()
    p = claude_gozlem_yolu()
    try:
        g = json_oku(p) if p.exists() else None
    except VeriHatasi:
        return None
    if not isinstance(g, dict):
        return None
    z = zaman_coz(g.get("zaman"))
    if not z or not 0 <= (simdi - z).total_seconds() < CLAUDE_TAZE_SN:
        return None
    out = {}
    for k in _CLAUDE_ANAHTAR:
        w = g.get(k)
        if not isinstance(w, dict):
            continue
        u = w.get("utilization")
        if isinstance(u, bool) or not isinstance(u, (int, float)) or not 0 <= u <= 100:
            continue
        s = zaman_coz(w.get("resets_at")) if w.get("resets_at") else None
        if s and s <= simdi:
            continue
        out[k] = {"utilization": float(u), "resets_at": w.get("resets_at")}
    if out:
        out["_zaman"] = z
    return out or None


def gozlem_sec(simdi=None):
    """Gözlem yalnız liderin son get_usage kaydından (claude-kota.json) daha yeniyse kullanılır."""
    simdi = simdi or simdi_utc()
    g = statusline_gozlemi(simdi)
    if not g:
        return None
    z = g.pop("_zaman")
    try:
        on = json_oku(claude_yolu()) if claude_yolu().exists() else None
    except VeriHatasi:
        on = None
    oz = zaman_coz((on or {}).get("zaman")) if isinstance(on, dict) else None
    return None if oz and oz >= z else g


CLAUDE_OKU_NOTU = "get_usage ile oku ve ver: ork kota --claude hafta=<kalan%>[,5s=<kalan%>] (yalnız görünen pencereler)"


def _alt_kaydi_gecerli(x):
    return isinstance(x, dict) and isinstance(x.get("ad"), str) and x["ad"] and \
        isinstance(x.get("kalan"), (int, float)) and not isinstance(x.get("kalan"), bool)


def _claude_api_tazele(anlik, veri, simdi=None):
    """Aboneliğe dahil API kredisi (claude_api) kaydı yerel deftere dayanır (ağ ve model yok, ucuz): önbellekten ya da
    servis anlığından gelen bayat kayıt yerine her okumada yeniden hesaplanır (kilit/dönem değişimi kaçmaz)."""
    try:
        for hid, h in veri.havuzlar.items():
            if h.get("okuyucu") == "claude_api_defter":
                from . import claude_api
                anlik.setdefault("havuzlar", {})[hid] = claude_api.kota_kaydi(veri, simdi)
    except Exception:                        # defter okunamazsa mevcut kayıt kalır; kota okuması düşmez
        pass


def _claude_ekle(anlik, veri, cl, simdi=None):
    """get_usage değeri verildiyse yazılır ve kendi önbelleğine kaydedilir; verilmediyse 45 dk içindeki son değer
    'bayat' notuyla kullanılır (genel anlık yenilense de Claude sessizce 'bilinmiyor'a düşmez).
    Kayda `plan_pencereleri` (planın bildirdiği pencereler) yazılır: bayat önbellekte 15 dk'yı aşan 5s değeri
    düşer ama plan onu bildirdiyse seçici "bilinmiyor" sayar; plan hiç bildirmediyse (Ultra) pencere yoktur.
    Servis (Cetvel) kaydındaki tahmin, yalnız son kayıtta var olan pencereler için korunur."""
    simdi = simdi or simdi_utc()
    notu = None
    plan, alt, taze = None, [], bool(cl)
    if cl:
        plan = sorted(set(SON_PLAN_PENCERELERI) | set(cl))
        alt = [dict(x) for x in SON_ALT_SAYACLAR]
        if not yazim_kapali():
            try:
                atomik_yaz(claude_yolu(), {"zaman": simdi.isoformat(timespec="seconds"), "pencereler": cl,
                                           "plan_pencereleri": plan, "alt_sayaclar": alt})
            except OSError:
                pass
    else:
        try:
            on = json_oku(claude_yolu()) if claude_yolu().exists() else None
        except VeriHatasi:
            on = None
        on = on if isinstance(on, dict) else None
        z = zaman_coz((on or {}).get("zaman"))
        if z and 0 <= (simdi - z).total_seconds() < CLAUDE_TAZE_SN and isinstance(on.get("pencereler"), dict) \
                and on["pencereler"]:
            yas = (simdi - z).total_seconds()
            # eski önbellekte plan alanı yok: o anda okunan pencereler planın bildirdikleridir
            pp = on.get("plan_pencereleri")
            plan = sorted({str(w) for w in (pp if isinstance(pp, list) else on["pencereler"]) if isinstance(w, str)})
            cl = {w: dict(p, kaynak="get_usage_bayat") for w, p in on["pencereler"].items()
                  if isinstance(p, dict) and not (w == "5s" and yas >= CLAUDE_5S_TAZE_SN)}
            alt = [dict(x) for x in on.get("alt_sayaclar") or [] if _alt_kaydi_gecerli(x)]
            notu = f"Claude kotası {int(yas // 60)} dk önceki get_usage okuması (bayat olabilir)" + \
                (" · 5s penceresi 15 dk'dan eski: bilinmiyor (get_usage yeniden oku)"
                 if yas >= CLAUDE_5S_TAZE_SN and "5s" in on["pencereler"] else "")
    if not cl:
        # önbellekteki genel anlık eski bir Claude değeri taşıyorsa (45 dk'yı aşmış) sessizce kullanılmaz
        for hid, h in veri.havuzlar.items():
            if h.get("okuyucu") == "claude_get_usage" and ((anlik.get("havuzlar") or {}).get(hid) or {}).get(
                    "durum") == "ok":
                anlik["havuzlar"][hid] = _havuz_kaydi("bilinmiyor", notlar=[CLAUDE_OKU_NOTU])
        return
    for hid, h in veri.havuzlar.items():
        if h.get("okuyucu") == "claude_get_usage":
            eski = (anlik.get("havuzlar") or {}).get(hid)
            kay = _havuz_kaydi("ok", cl, [notu] if notu else [])
            if plan:
                kay["plan_pencereleri"] = list(plan)
            if alt:
                bilinen = set(veri.alt_sayac_tanimlari(hid))
                kay["alt_sayaclar"] = {x["ad"]: dict(x, durum="bilinen" if x["ad"] in bilinen else "aday")
                                       for x in alt}
                if taze:                  # aday kova kaydı (bulgu sayısı) yalnız taze okumadan
                    for x in alt:
                        if x["ad"] not in bilinen:
                            anlik.setdefault("aday_kovalar", []).append(dict(x, platform=h.get("platform"),
                                                                             id=f"{hid}:{x['ad']}", grup=hid))
            th = tahmin_suz(tahmin_coz((eski or {}).get("tahmin")), kay) if isinstance(eski, dict) else {}
            if th:
                kay["tahmin"] = th
            anlik.setdefault("havuzlar", {})[hid] = kay


# ================================================================== Cetvel tahmini (orkestra-uyum sözleşme 2)
def _tahminleri_temizle(anlik):
    """Servis anlığındaki her havuzun `tahmin` alanını doğrular ve kayda göre süzer; boş kalırsa alan silinir."""
    for kay in ((anlik or {}).get("havuzlar") or {}).values():
        if isinstance(kay, dict) and "tahmin" in kay:
            th = tahmin_suz(tahmin_coz(kay.get("tahmin")), kay)
            if th:
                kay["tahmin"] = th
            else:
                kay.pop("tahmin", None)


def _bitis_uygula(anlik, veri, simdi):
    for hid, h in veri.havuzlar.items():
        b = zaman_coz(h.get("bitis") or (veri.platformlar.get(h.get("platform")) or {}).get("bitis"))
        if b and b <= simdi:
            anlik.setdefault("havuzlar", {})[hid] = _havuz_kaydi("kapali", notlar=[f"bitiş geçti ({h.get('bitis')})"])


# ================================================================== metin çıktısı
def _sure_metni(sn):
    """Kısa süre: ≈2 g 4 sa · ≈3 sa 10 dk · ≈25 dk."""
    dk = max(int(round(sn / 60.0)), 1)
    g, kalan = divmod(dk, 1440)
    sa, d = divmod(kalan, 60)
    if g:
        return f"≈{g} g {sa} sa" if sa else f"≈{g} g"
    if sa:
        return f"≈{sa} sa {d} dk" if d else f"≈{sa} sa"
    return f"≈{d} dk"


def _saat_kisa(t, ref):
    """Aralık ucu: bitişle aynı UTC günündeyse yalnız saat, değilse ay-gün + saat."""
    return f"{t:%H:%M}Z" if t.date() == ref.date() else f"{t:%m-%d %H:%M}Z"


def tahmin_metni(w, t, simdi):
    """Tek satır tahmin özeti ya da None (geçmişte kalmış/eksik tahmin gösterilmez)."""
    b = zaman_coz(t.get("bitis"))
    ek = []
    if t.get("guven") is not None:
        ek.append(f"güven %{float(t['guven']) * 100:.0f}")
    if t.get("durum") and t["durum"] != "hazir":
        ek.append(str(t["durum"]))
    kuyruk = (" · " + " · ".join(ek)) if ek else ""
    if b is None or b <= simdi:
        if t.get("sifirlanmadan_biter") is False:
            return f"TAHMİN {w}: sıfırlanmaya yetiyor (bu tempoda bitmez){kuyruk}"
        return None
    e, g = zaman_coz(t.get("erken")), zaman_coz(t.get("gec"))
    aralik = f"; aralık {_saat_kisa(e, b)}–{_saat_kisa(g, b)}" if (e and g) else ""
    sonuc = {True: " · sıfırlanmadan önce biter", False: " · sıfırlanmaya yetiyor"}.get(t.get("sifirlanmadan_biter"), "")
    return (f"TAHMİN {w}: bitiş ~{b:%Y-%m-%d %H:%M}Z ({_sure_metni((b - simdi).total_seconds())} sonra{aralik})"
            f"{sonuc}{kuyruk}")


def hareketsiz_metni(w, hz, simdi):
    """Uzun süredir hareketsiz ya da patlamalı kullanılan agy kovası: "X günde biter" yerine kalan tam pencere sayısı
    ve hakkın ne zaman yanacağı."""
    bosta = float(hz.get("bosta_sn") or 0)
    if hz.get("patlamali"):
        parca = [f"PATLAMALI {w}: kullanım pencere başına tek patlama, gün/saat bitiş tahmini üretilmez"]
    else:
        parca = [f"HAREKETSİZ {w}: {_sure_metni(bosta)} kullanım yok, ortalama hızla bitiş tahmini üretilmez"]
    tam = hz.get("tam_pencere")
    if isinstance(tam, (int, float)) and not isinstance(tam, bool):
        parca.append(f"kalan ≈{tam:.1f} tam 5s penceresi".replace(".", ","))
    r = zaman_coz(hz.get("sifirlama"))
    if r and (hz.get("kalan") or 0) > 0:
        kalan_sn = (r - simdi).total_seconds()
        parca.append(f"hak {r:%Y-%m-%d %H:%M}Z sıfırlanmasında yanar" + (f" ({_sure_metni(kalan_sn)} sonra)"
                                                                         if kalan_sn > 0 else ""))
    return " · ".join(parca)


def metin(anlik, simdi=None, yalniz=None):
    simdi = simdi or simdi_utc()
    s = ["== KALAN KOTA (model çağrısı yapılmadı) ==" + (" [önbellek]" if anlik.get("onbellek") else "")]
    for hid, x in sorted((anlik.get("havuzlar") or {}).items()):
        if yalniz and hid != yalniz:
            continue
        if x.get("durum") != "ok" or not x.get("pencereler"):
            s.append(f"{hid:16s} {x.get('durum', '?').upper()}" + (f" ({'; '.join(x.get('notlar') or [])})"
                                                                     if x.get("notlar") else ""))
            continue
        th = tahmin_suz(tahmin_coz(x.get("tahmin")), x)
        for w, p in sorted(x["pencereler"].items()):
            r = zaman_coz(p.get("sifirlama"))
            s.append(f"{hid:16s} {w:6s} %{p['kalan'] * 100:5.1f}" + (f"  sıfırlama {r:%Y-%m-%d %H:%M}Z" if r else ""))
            hz = (x.get("hareketsiz") or {}).get(w) if isinstance(x.get("hareketsiz"), dict) else None
            tm = hareketsiz_metni(w, hz, simdi) if isinstance(hz, dict) else (
                tahmin_metni(w, th[w], simdi) if w in th else None)
            if tm:
                s.append(f"{'':16s} {tm}")
            tn = (x.get("tahmin_notu") or {}).get(w) if isinstance(x.get("tahmin_notu"), dict) else None
            if tn and tm and not isinstance(hz, dict):
                s.append(f"{'':16s} NOT {w}: {tn}")
        alts = x.get("alt_sayaclar")
        for ad, a in sorted(alts.items() if isinstance(alts, dict) else []):
            if not isinstance(a, dict) or not isinstance(a.get("kalan"), (int, float)) or isinstance(a["kalan"], bool):
                continue
            r = zaman_coz(a.get("sifirlama"))
            s.append(f"{'':16s} ALT {ad} %{float(a['kalan']) * 100:5.1f}"
                     + (f"  sıfırlama {r:%Y-%m-%d %H:%M}Z" if r else "")
                     + (" (yeni: sınıflanmamış, iç içe sayılır)" if a.get("durum") == "aday" else ""))
            k = next((k for k in th if k.startswith("alt:") and k[4:].strip().lower().replace(" ", "_") == ad), None)
            tm = tahmin_metni(k, th[k], simdi) if k else None
            if tm:
                s.append(f"{'':16s} {tm}")
        for n in x.get("notlar") or []:
            s.append(f"{'':16s} NOT {n}")
        if x.get("sinirlar"):
            sn_ = {k: v for k, v in x["sinirlar"].items() if v is not None and k != "kredi"}
            kr_ = x["sinirlar"].get("kredi")
            if isinstance(kr_, dict):
                sn_["kredi"] = f"{kr_.get('kullanilabilir_cr')} CR (kalan {kr_.get('kalan_cr')}, tutulan {kr_.get('tutulan_cr')})"
            s.append(f"{'':16s} sınırlar " + ", ".join(f"{k}={v}" for k, v in sn_.items()))
    sg = soguma_oku(simdi)
    if sg:
        s.append(f"SOĞUMA: {soguma_metni(sg)}")
    for n in anlik.get("notlar") or []:
        s.append(f"NOT {n}")
    return "\n".join(s)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ork kota", description="Kalan kotayı model çağırmadan okur.")
    ap.add_argument("--taze", action="store_true", help="10 dk önbelleği atla")
    ap.add_argument("--json", action="store_true", help="kota-anlik sözleşmesinde JSON yaz")
    ap.add_argument("--havuz", help="yalnız bu havuz")
    ap.add_argument("--claude", help="get_usage kalan yüzdeleri (yalnız görünen pencereler): hafta=91[,5s=32] ya da JSON dosyası")
    ap.add_argument("--agy", action="store_true", default=None,
                    help="agy kotasını da oku (agy_otomatik açıksa zaten okunur; 0 token)")
    ap.add_argument("--servis", help="Rust servis anlığı yolu (varsayılan: ORKESTRA_KOTA_KAYNAGI, yoksa Cetvel keşfi; "
                                     "'kapali' servisi kapatır)")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    veri = Veri.yukle()
    anlik = oku(veri, taze=a.taze, agy=a.agy, claude=a.claude, servis_yolu=a.servis)
    if a.json:
        print(json.dumps(anlik if not a.havuz else {**anlik, "havuzlar": {a.havuz: anlik["havuzlar"].get(a.havuz)}},
                         ensure_ascii=False, indent=2))
    else:
        print(metin(anlik, yalniz=a.havuz))
        from . import claude_api
        if claude_api.ayar_var_mi(veri):                 # kullanıcı kuralı varsa tek satır: kredi, dönem sonu, anahtar
            print(claude_api.durum_satiri(veri))
    return 0
