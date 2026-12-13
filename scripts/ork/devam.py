"""Kesinti dayanıklılığı (karar h, 2026-11-20): iş kaydı, yarım iş listesi ve kaldığı yerden devam.

- `~/.orkestra/is/<is_id>.json`: sürü planının kopyası + sha256, öğe durumları (bekliyor | suruyor | ok | kismi | hata |
  engel | bekle), çıktı yolu, bekleyen sorular, süreç kimliği (pid + açılış zamanı) ve kalp atışı. Her öğe değişiminde
  atomik yazılır; süreç ya da bilgisayar ölürse kayıt kalır.
- `ork devam [--is X] [--kisa] [--json] [--kapat X]`: yalnız okur, model çağırmaz. Yarım işleri listeler (yüzde,
  biten/kalan, tahmini kalan süre, bekleyen soru, ölü süreç), sonraki komutu yazar.
- `ork suru calistir --devam <is_id>`: `ok` olup çıktısı duran öğeleri atlar, kalanları yeniden yürütür; kota taze
  okunur, seçim yeniden yapılır, bekleyen soru yeniden sorulur.
- Zamanlanmış otomatik başlatma YOK: açılışta yalnız bildirim (oturum kancası `ork devam --kisa` ya da dosya taraması).
Yalnız standart kitaplık; ağ yok; kişisel veri yok (yalnız iş kimliği, öğe kimliği, yol, durum).
"""
import argparse
import hashlib
import json
import os
import sys
import threading
import time
from pathlib import Path

from . import disk
from .veri import atomik_yaz, durum_dizini, json_oku, simdi_utc, zaman_coz

SEMA = 1
BITTI = {"bitti", "kapandi"}
TAMAM = {"ok"}                                 # yeniden yürütülmeyen öğe durumu (çıktısı da duruyorsa)
KALP_BAYAT_SN = 3 * 3600                      # canlı pid'e rağmen kalp atışı bu kadar eskiyse ölü sayılır


def is_dizini():
    return durum_dizini() / "is"


def is_yolu(is_id):
    guvenli = "".join(c if (c.isalnum() or c in "-_.") else "_" for c in str(is_id or "is"))[:120] or "is"
    return is_dizini() / f"{guvenli}.json"


def devir_dizini():
    return durum_dizini() / "devir"


def acilis_zamani():
    """Bilgisayarın açılış zamanı (epoch sn, ±birkaç sn) ya da None. Yeniden başlatma sonrası pid yeniden kullanımını
    ayırmak için: kayıttaki açılış ile bugünkü açılış farklıysa kaydı yazan süreç kesin ölüdür."""
    try:
        if os.name == "nt":
            import ctypes
            f = ctypes.windll.kernel32.GetTickCount64
            f.restype = ctypes.c_ulonglong
            return round(time.time() - f() / 1000.0)
        p = Path("/proc/uptime")
        if p.is_file():
            return round(time.time() - float(p.read_text().split()[0]))
    except Exception:
        return None
    return None


def pid_canli(pid):
    """Süreç yaşıyor mu (stdlib; Windows'ta OpenProcess + GetExitCodeProcess, POSIX'te sinyal 0). Bilinmiyorsa None."""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return None
    if pid <= 0:
        return False
    if os.name == "nt":
        try:
            import ctypes
            k = ctypes.windll.kernel32
            h = k.OpenProcess(0x1000, False, pid)            # PROCESS_QUERY_LIMITED_INFORMATION
            if not h:
                return False
            try:
                kod = ctypes.c_ulong()
                if not k.GetExitCodeProcess(h, ctypes.byref(kod)):
                    return None
                return kod.value == 259                      # STILL_ACTIVE
            finally:
                k.CloseHandle(h)
        except Exception:
            return None
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return None


def plan_ozeti(plan):
    return hashlib.sha256(json.dumps(plan, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()


class IsKaydi:
    """Tek iş kaydı; iş parçacığı güvenli, her değişimde atomik yazım. kuru=True: hiçbir şey yazılmaz."""

    def __init__(self, plan, kuru=False, onceki=None, kullanici_yok=False):
        self.kuru = kuru
        self.kilit = threading.Lock()
        self.is_id = str(plan.get("is_id") or f"is-{simdi_utc().strftime('%Y%m%d%H%M%S')}")
        self.yol = is_yolu(self.is_id)
        simdi = simdi_utc().isoformat(timespec="seconds")
        ogeler = {}
        for o in plan.get("isler") or []:
            oid = str(o.get("id"))
            ogeler[oid] = {"durum": "bekliyor", "cikti": o.get("cikti")}
        if onceki and isinstance(onceki.get("ogeler"), dict):
            for oid, x in onceki["ogeler"].items():
                if oid in ogeler and isinstance(x, dict):
                    ogeler[oid].update({k: v for k, v in x.items() if k != "cikti" or v})
        self.k = {"sema": SEMA, "is_id": self.is_id, "durum": "suruyor", "plan": plan, "plan_sha": plan_ozeti(plan),
                  "basladi": (onceki or {}).get("basladi") or simdi, "devam_sayisi": int((onceki or {}).get(
                      "devam_sayisi") or 0) + (1 if onceki else 0), "pid": os.getpid(), "acilis": acilis_zamani(),
                  "kalp": simdi, "kullanici_yok": bool(kullanici_yok), "ogeler": ogeler,
                  "bekleyen_sorular": [], "notlar": []}
        self.yaz()

    def yaz(self):
        if self.kuru:
            return
        try:
            self.yol.parent.mkdir(parents=True, exist_ok=True)
            atomik_yaz(self.yol, self.k)
        except OSError:
            pass

    def suruyor(self, idler):
        with self.kilit:
            t = simdi_utc().isoformat(timespec="seconds")
            for oid in idler:
                x = self.k["ogeler"].setdefault(str(oid), {})
                if x.get("durum") not in TAMAM:
                    x.update(durum="suruyor", basladi=t)
            self.k["kalp"] = t
            self.yaz()

    def sonuc(self, oid, r):
        with self.kilit:
            t = simdi_utc().isoformat(timespec="seconds")
            x = self.k["ogeler"].setdefault(str(oid), {})
            x.update(durum=(r or {}).get("durum") or "hata", bitti=t, ozet=str((r or {}).get("ozet") or "")[:160])
            if (r or {}).get("cikti"):
                x["cikti"] = r["cikti"]
            if x.get("basladi"):
                b, s = zaman_coz(x["basladi"]), zaman_coz(t)
                if b and s:
                    x["sure_sn"] = round((s - b).total_seconds(), 1)
            if (r or {}).get("soru"):
                self.k["bekleyen_sorular"] = [q for q in self.k["bekleyen_sorular"] if q.get("oge") != str(oid)] + \
                    [dict(r["soru"], oge=str(oid))]
            self.k["kalp"] = t
            self.yaz()

    def bitir(self, ozet=None):
        with self.kilit:
            d = [x.get("durum") for x in self.k["ogeler"].values()]
            self.k["durum"] = "bitti" if d and all(v in TAMAM for v in d) else "yarim"
            self.k["bitti"] = simdi_utc().isoformat(timespec="seconds")
            if ozet:
                self.k["sayac"] = ozet.get("sayac")
            self.yaz()


class KayitliSonuclar(dict):
    """Kosucu.sonuclar yerine: her atama iş kaydına da yazılır (öğe biter bitmez diske)."""

    def __init__(self, kayit, *a, **k):
        super().__init__(*a, **k)
        self._kayit = kayit

    def __setitem__(self, oid, r):
        super().__setitem__(oid, r)
        if self._kayit is not None:
            self._kayit.sonuc(oid, r)

    def setdefault(self, oid, r=None):
        if oid not in self:
            self[oid] = r
        return self[oid]


def oku(is_id):
    try:
        x = json_oku(is_yolu(is_id))
    except Exception:
        return None
    return x if isinstance(x, dict) else None


_IMZA = {"png": (b"\x89PNG\r\n\x1a\n",), "jpg": (b"\xff\xd8\xff",), "jpeg": (b"\xff\xd8\xff",), "pdf": (b"%PDF",),
         "zip": (b"PK\x03\x04",), "mp3": (b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"), "webp": (b"RIFF",),
         "wav": (b"RIFF",), "mp4": ()}
GECERLI_BICIMLER = ("json", "md", "txt") + tuple(_IMZA)


def cikti_gecerli(yol, kural=None):
    """Çıktı gerçekten kullanılabilir mi (Avenox dayanıklılık deseni: `exists` yetmez). Dosya var, en az `min_bayt`
    (varsayılan 1) ve `bicim` verildiyse biçim tutar: json ayrıştırılır, md/txt boş olmayan UTF-8, ikili biçimde
    dosya imzası. (gecerli, neden) döner; model çağırmaz."""
    if not yol:
        return True, ""
    p = Path(os.path.expanduser(str(yol)))
    if not p.is_file():
        return False, "dosya yok"
    k = kural if isinstance(kural, dict) else {}
    boyut = p.stat().st_size
    en_az = max(1, int(k.get("min_bayt") or 1))
    if boyut < en_az:
        return False, f"{boyut} bayt < en az {en_az}"
    bicim = str(k.get("bicim") or "").lower().lstrip(".")
    if not bicim:
        return True, ""
    if bicim not in GECERLI_BICIMLER:
        return False, f"bilinmeyen biçim: {bicim}"
    if bicim in ("json", "md", "txt"):
        try:
            metin = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            return False, "UTF-8 metin değil"
        if not metin.strip():
            return False, "boş metin"
        if bicim == "json":
            try:
                json.loads(metin)
            except ValueError:
                return False, "json ayrıştırılamadı"
        return True, ""
    with p.open("rb") as f:
        bas = f.read(16)
    if bicim == "mp4":
        return (True, "") if bas[4:8] == b"ftyp" else (False, "mp4 imzası yok")
    if not any(bas.startswith(s) for s in _IMZA[bicim]):
        return False, f"{bicim} imzası yok"
    if bicim in ("webp", "wav") and bas[8:12] != (b"WEBP" if bicim == "webp" else b"WAVE"):
        return False, f"{bicim} imzası yok"
    return True, ""


def icerik_hash(yol):
    """Yinelenen çıktı denetimi için içerik sha256 (okunamazsa None)."""
    try:
        h = hashlib.sha256()
        with Path(os.path.expanduser(str(yol))).open("rb") as f:
            for parca in iter(lambda: f.read(1 << 20), b""):
                h.update(parca)
        return h.hexdigest()
    except OSError:
        return None


def tamamlanan_sonuclar(kayit, kurallar=None):
    """Devamda atlanacak öğeler: durum ok ve (çıktı yolu varsa) dosyası geçerli (`cikti_gecerli`; öğenin plandaki
    `gecerli` kuralı `kurallar[id]` ile verilir). Kaybolan, boş ya da biçimi bozuk çıktı yeniden yürütülür."""
    out = {}
    for oid, x in ((kayit or {}).get("ogeler") or {}).items():
        if not isinstance(x, dict) or x.get("durum") not in TAMAM:
            continue
        c = x.get("cikti")
        if c and not cikti_gecerli(c, (kurallar or {}).get(str(oid)))[0]:
            continue                                  # çıktı kaybolmuş ya da geçersiz: yeniden yürüt
        out[str(oid)] = {"id": str(oid), "durum": x["durum"], "ozet": x.get("ozet") or "önceki koşuda tamamlandı",
                         "cikti": c, "devam": "atlandı (önceki koşu)"}
    return out


def _canli_mi(k):
    """Kaydı yazan süreç hâlâ çalışıyor mu: açılış zamanı farklıysa (yeniden başlatma) ölü; pid ölüyse ölü; kalp
    atışı çok eskiyse ölü sayılır (pid yeniden kullanımı)."""
    if not k.get("pid"):
        return False
    a0, a1 = k.get("acilis"), acilis_zamani()
    if a0 and a1 and abs(int(a0) - int(a1)) > 120:
        return False
    c = pid_canli(k["pid"])
    if c is False:
        return False
    kalp = zaman_coz(k.get("kalp"))
    if kalp and (simdi_utc() - kalp).total_seconds() > KALP_BAYAT_SN:
        return False
    return bool(c) if c is not None else True


def durum_ozeti(k):
    og = k.get("ogeler") or {}
    n = len(og)
    say = {}
    for x in og.values():
        d = (x or {}).get("durum") or "bekliyor"
        say[d] = say.get(d, 0) + 1
    biten = say.get("ok", 0)
    canli = _canli_mi(k) if k.get("durum") == "suruyor" else False
    sureler = [float(x["sure_sn"]) for x in og.values() if isinstance(x, dict) and x.get("sure_sn")]
    kalan = n - biten
    paralel = max(1, int((k.get("plan") or {}).get("paralel") or 1))
    tahmini_sn = round(sum(sureler) / len(sureler) * kalan / paralel) if (sureler and kalan) else None
    durum = k.get("durum")
    if durum == "suruyor" and not canli:
        durum = "yarim (süreç öldü)"
    return {"is_id": k.get("is_id"), "durum": durum, "toplam": n, "biten": biten, "kalan": kalan,
            "yuzde": round(100.0 * biten / n) if n else 100, "sayac": say, "canli": canli,
            "tahmini_kalan_sn": tahmini_sn, "bekleyen_soru": len(k.get("bekleyen_sorular") or []),
            "kullanici_yok": bool(k.get("kullanici_yok")), "basladi": k.get("basladi"), "kalp": k.get("kalp"),
            "sonraki": None if canli else f"ork suru calistir --devam {k.get('is_id')}"}


def yarim_isler():
    out = []
    d = is_dizini()
    if d.is_dir():
        for f in sorted(d.glob("*.json")):
            if not disk.json_boyut_kontrol(f)[0]:
                continue                               # sınır dışı büyük dosya (disk.okuma_ayari): belleğe alınmaz
            try:
                k = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue                               # bozuk/kısmi kayıt: atla (atomik yazım bunu önler)
            if not isinstance(k, dict) or k.get("durum") in BITTI:
                continue
            out.append(durum_ozeti(k))
    dv = devir_dizini()
    if dv.is_dir():
        for f in sorted(dv.glob("*.json")):
            if not disk.json_boyut_kontrol(f)[0]:
                continue
            try:
                x = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            oz = [o for o in (x or {}).get("ozellikler") or [] if isinstance(o, dict)]
            acik = [o for o in oz if o.get("durum") not in ("gecti",)]
            if x.get("durum") in BITTI or not acik:
                continue
            out.append({"is_id": f"devir:{f.stem}", "durum": "devir", "toplam": len(oz), "biten": len(oz) - len(acik),
                        "kalan": len(acik), "yuzde": round(100.0 * (len(oz) - len(acik)) / len(oz)) if oz else 0,
                        "hedef": str(x.get("hedef") or "")[:120], "bekleyen_soru": 0, "canli": False,
                        "sonraki": f"devir dosyasını oku: {f}"})
    return out


def kapat(is_id):
    k = oku(is_id)
    if not k:
        return False
    k["durum"] = "kapandi"
    k["kapandi"] = simdi_utc().isoformat(timespec="seconds")
    atomik_yaz(is_yolu(is_id), k)
    return True


def kisa_satir(L):
    if not L:
        return ""
    p = []
    for x in L[:3]:
        s = f"{x['is_id']} ({x['biten']}/{x['toplam']} bitti"
        if x.get("bekleyen_soru"):
            s += f", {x['bekleyen_soru']} soru bekliyor"
        if x.get("canli"):
            s += ", çalışıyor"
        p.append(s + ")")
    ek = f" +{len(L) - 3}" if len(L) > 3 else ""
    return "Orkestra: yarım iş var: " + "; ".join(p) + ek + " -> ork devam"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ork devam", description="Yarım işleri listeler (model çağırmaz); devam komutu "
                                 "verir. Zamanlanmış otomatik başlatma yok.")
    ap.add_argument("--is", dest="is_id")
    ap.add_argument("--kisa", action="store_true", help="tek satır (oturum açılış bildirimi); yarım iş yoksa sessiz")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--kapat", help="işi kapandı say (artık listelenmez)")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if a.kapat:
        print("KAPANDI " + a.kapat if kapat(a.kapat) else f"HATA iş kaydı yok: {a.kapat}")
        return 0
    if a.is_id:
        k = oku(a.is_id)
        if not k:
            print(f"HATA iş kaydı yok: {a.is_id}")
            return 3
        oz = durum_ozeti(k)
        if a.json:
            print(json.dumps(dict(oz, ogeler=k.get("ogeler"), bekleyen_sorular=k.get("bekleyen_sorular")),
                             ensure_ascii=False, indent=2))
        else:
            _yazdir([oz])
            for q in k.get("bekleyen_sorular") or []:
                print(f"SOR {q.get('oge')}: {q.get('tetik')} · {q.get('soru')}")
        return 0
    L = yarim_isler()
    if a.kisa:
        s = kisa_satir(L)
        if s:
            print(s)
        return 0
    if a.json:
        print(json.dumps(L, ensure_ascii=False, indent=2))
        return 0
    if not L:
        print("yarım iş yok")
        return 0
    _yazdir(L)
    return 0


def _yazdir(L):
    for x in L:
        ts = x.get("tahmini_kalan_sn")
        print(f"{x['is_id']}: {x['durum']} · %{x['yuzde']} ({x['biten']}/{x['toplam']}, kalan {x['kalan']})"
              + (f" · tahmini kalan ≈ {ts / 60:.0f} dk" if ts else "")
              + (f" · {x['bekleyen_soru']} soru bekliyor" if x.get("bekleyen_soru") else "")
              + (" · kullanıcı yok kipi" if x.get("kullanici_yok") else "")
              + (f" · sonraki: {x['sonraki']}" if x.get("sonraki") else ""))
