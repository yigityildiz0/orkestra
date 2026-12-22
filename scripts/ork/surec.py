"""Kaynak koruma, süreç katmanı: Orkestra'nın başlattığı alt süreçler zaman aşımında ya da kesintide ağaçla birlikte
sonlanır, yetim kalmaz; aynı işin iki kopyası aynı anda çalışmaz. Yalnız standart kitaplık; başka Orkestra modülünü
içe aktarmaz.

Neden `subprocess.run` yetmez: Windows'ta zaman aşımında yalnız doğrudan çocuk öldürülür; torunlar (codex/agy'nin
başlattığı yardımcı süreçler) sürer ve stdout borusunu tuttuklarından `communicate()` torunlar bitene dek döner.
`calistir` aynı imzayı korur ama zaman aşımında bütün ağacı öldürür; Windows'ta çocuk, KILL_ON_JOB_CLOSE işli bir
iş nesnesine (job object) konur: Orkestra'nın kendisi çökse ya da öldürülse bile ağaç düşer. Normal bitişte işaret
kaldırılır (çocuğun bilerek bıraktığı yardımcı süreç, ör. kalıcı sunucu, öldürülmez).

Makinedeki başka süreçlere dokunulmaz: yalnız bu modülün başlattığı çocuğun ağacı öldürülür.
"""
import contextlib
import os
import subprocess
import threading
import time

NT = os.name == "nt"
_JOB_KAPSAM = 9                        # JobObjectExtendedLimitInformation
_JOB_KAPAT_OLDUR = 0x2000              # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
_CREATE_NO_WINDOW = 0x08000000


# ------------------------------------------------------------------ Windows iş nesnesi
def _kernel():
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = wintypes.HANDLE
    k.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    k.SetInformationJobObject.restype = wintypes.BOOL
    k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    k.AssignProcessToJobObject.restype = wintypes.BOOL
    k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    k.TerminateJobObject.restype = wintypes.BOOL
    k.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    k.CloseHandle.restype = wintypes.BOOL
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    return k


def _kapsam_yapisi():
    import ctypes

    class Temel(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                    ("LimitFlags", ctypes.c_uint32), ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", ctypes.c_uint32),
                    ("Affinity", ctypes.c_size_t), ("PriorityClass", ctypes.c_uint32),
                    ("SchedulingClass", ctypes.c_uint32)]

    class Sayac(ctypes.Structure):
        _fields_ = [(ad, ctypes.c_uint64) for ad in ("ReadOps", "WriteOps", "OtherOps", "ReadBytes", "WriteBytes",
                                                     "OtherBytes")]

    class Genis(ctypes.Structure):
        _fields_ = [("Basic", Temel), ("Io", Sayac), ("ProcessMemoryLimit", ctypes.c_size_t),
                    ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t),
                    ("PeakJobMemoryUsed", ctypes.c_size_t)]
    return Genis


class Is:
    """Bir çocuğun ağacını tutan iş nesnesi (yalnız Windows). Kurulamazsa `tamam` False: çağıran taskkill'e düşer."""

    def __init__(self, surec):
        self.tamam = False
        self.h = None
        if not NT:
            return
        try:
            import ctypes
            self.k = _kernel()
            h = self.k.CreateJobObjectW(None, None)
            if not h:
                return
            self.h = h
            Genis = _kapsam_yapisi()
            self._Genis = Genis
            bilgi = Genis()
            bilgi.Basic.LimitFlags = _JOB_KAPAT_OLDUR
            if not self.k.SetInformationJobObject(h, _JOB_KAPSAM, ctypes.byref(bilgi), ctypes.sizeof(bilgi)):
                self.kapat()
                return
            if not self.k.AssignProcessToJobObject(h, int(surec._handle)):
                self.kapat()
                return
            self.tamam = True
        except Exception:
            self.kapat()

    def oldur(self):
        """İş nesnesindeki bütün süreçleri (torunlar dahil) sonlandırır."""
        if self.h:
            try:
                return bool(self.k.TerminateJobObject(self.h, 1))
            except Exception:
                return False
        return False

    def birak(self):
        """Normal bitiş: öldürme işaretini kaldırıp tutamacı kapatır (bilerek sürdürülen yardımcı süreç ölmez)."""
        if self.h and self.tamam:
            try:
                import ctypes
                bilgi = self._Genis()
                self.k.SetInformationJobObject(self.h, _JOB_KAPSAM, ctypes.byref(bilgi), ctypes.sizeof(bilgi))
            except Exception:
                pass
        self.kapat()

    def kapat(self):
        if self.h:
            try:
                self.k.CloseHandle(self.h)
            except Exception:
                pass
            self.h = None


# ------------------------------------------------------------------ başlatma ve öldürme
def baslat(argv, **kw):
    """`subprocess.Popen` ile aynı; Windows'ta çocuk iş nesnesine konur (`p._ork_is`), POSIX'te kendi oturumunda
    başlar (`killpg` ile ağaç öldürülür). Dönen nesne `agac_oldur` ve `birak` ile kullanılır."""
    if not NT:
        kw.setdefault("start_new_session", True)
    p = subprocess.Popen(argv, **kw)
    p._ork_is = Is(p) if NT else None
    return p


def agac_oldur(p, bekle_sn=5.0):
    """Çocuğu ve bütün torunlarını öldürür, çocuğu bekler. Sahte (test) süreç nesnelerinde `kill()` ile yetinir."""
    isn = getattr(p, "_ork_is", None)
    pid = getattr(p, "pid", None)
    if isn is not None and isn.tamam:
        isn.oldur()
    elif isinstance(pid, int) and pid > 0:
        if NT:
            with contextlib.suppress(Exception):
                subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, timeout=10,
                               stdin=subprocess.DEVNULL, creationflags=_CREATE_NO_WINDOW)
        else:
            with contextlib.suppress(Exception):
                import signal
                # baslat() çocuğu kendi oturumunda açar: grup kimliği = pid. getpgid(pid) çocuk bitip toplanınca
                # hata verir, torun sağ kalır ve işçinin çıktısı kaybolurdu (Linux ve macOS).
                os.killpg(pid, signal.SIGKILL)
    with contextlib.suppress(Exception):
        p.kill()
    wait = getattr(p, "wait", None)
    if wait:
        with contextlib.suppress(Exception):
            wait(timeout=bekle_sn)
    if isn is not None:
        isn.kapat()


def birak(p):
    """Normal bitişte iş nesnesini serbest bırakır (öldürmeden)."""
    isn = getattr(p, "_ork_is", None)
    if isn is not None:
        isn.birak()


BORU_MUHLET_SN = 3.0              # çocuk bitti ama boru kapanmadı: torun tutuyor; bu kadar sonra ağaç öldürülür


def calistir(argv, *, input=None, capture_output=True, text=False, encoding=None, errors=None, timeout=None,
             stdin=None, env=None, cwd=None):
    """`subprocess.run` yerine: aynı sonuç (CompletedProcess) ve aynı `TimeoutExpired`. Farklar: zaman aşımında
    ağacın tamamı öldürülür; çocuk bitip bir torun stdout/stderr borusunu tutmaya devam ederse (`subprocess.run`
    bu durumda torun bitene dek, yani zaman aşımına dek asılır) kısa bir mühletten sonra o torun da öldürülür ve
    çocuğun gerçek çıkış kodu ile o ana dek okunan çıktı döner."""
    kw = {"stdin": stdin if input is None else subprocess.PIPE, "env": env, "cwd": cwd}
    if capture_output:
        kw.update(stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if text or encoding or errors:
        kw.update(text=True, encoding=encoding, errors=errors)
    p = baslat(argv, **kw)
    sonuc = {}

    def oku():
        try:
            sonuc["cikti"] = p.communicate(input=input)
        except BaseException as e:                                  # noqa: BLE001 (iş parçacığı sınırı)
            sonuc["hata"] = e
    iplik = threading.Thread(target=oku, daemon=True)
    iplik.start()
    son = None if timeout is None else time.monotonic() + float(timeout)
    try:
        try:
            p.wait(timeout=None if son is None else max(0.0, son - time.monotonic()))
        except subprocess.TimeoutExpired:
            agac_oldur(p)
            iplik.join(5.0)
            out, err = sonuc.get("cikti", (None, None))
            raise subprocess.TimeoutExpired(argv, timeout, output=out, stderr=err) from None
        iplik.join(BORU_MUHLET_SN if son is None else min(BORU_MUHLET_SN, max(0.1, son - time.monotonic())))
        if iplik.is_alive():                                        # torun boruyu tutuyor
            agac_oldur(p)
            iplik.join(5.0)
        else:
            birak(p)
    except BaseException:
        agac_oldur(p)
        raise
    if "hata" in sonuc:
        raise sonuc["hata"]
    out, err = sonuc.get("cikti", (None, None))
    return subprocess.CompletedProcess(argv, p.returncode, out, err)


# ------------------------------------------------------------------ tek kopya
def _canli(pid):
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return None
    if pid <= 0:
        return False
    if NT:
        try:
            import ctypes
            k = ctypes.windll.kernel32
            h = k.OpenProcess(0x1000, False, pid)
            if not h:
                return False
            try:
                kod = ctypes.c_ulong()
                if not k.GetExitCodeProcess(h, ctypes.byref(kod)):
                    return None
                return kod.value == 259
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


class BaskaKopya(Exception):
    """Aynı iş başka bir süreçte sürüyor."""

    def __init__(self, ad, pid):
        super().__init__(f"{ad} başka bir süreçte çalışıyor (pid {pid})")
        self.ad = ad
        self.pid = pid


@contextlib.contextmanager
def tek_kopya(yol, ad="iş", bayat_sn=1800.0, bekle_sn=0.0):
    """Dosya tabanlı tek kopya kilidi (`O_EXCL`, içinde pid). Kilidi tutan süreç ölmüşse ya da kilit `bayat_sn`'den
    eskiyse devralınır. `bekle_sn` > 0 ise o kadar bekler; yine alınamazsa `BaskaKopya` atar. Çıkışta kilit bırakılır."""
    yol = str(yol)
    os.makedirs(os.path.dirname(yol) or ".", exist_ok=True)
    son = time.monotonic() + max(0.0, bekle_sn)
    tutulan = False
    while True:
        try:
            fd = os.open(yol, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            try:
                os.write(fd, str(os.getpid()).encode())
            finally:
                os.close(fd)
            tutulan = True
            break
        except (FileExistsError, PermissionError):
            pid = None
            eski = False
            try:
                with open(yol, "rb") as f:
                    pid = int((f.read(32) or b"0").decode("ascii", "ignore").strip() or 0)
                eski = time.time() - os.path.getmtime(yol) > bayat_sn
            except (OSError, ValueError):
                pass
            if pid == os.getpid():
                break                                          # aynı süreç (yeniden giriş): kilit zaten bizde
            if eski or _canli(pid) is False:
                try:
                    os.unlink(yol)                             # sahibi ölmüş ya da bayat: devral
                    continue
                except OSError:
                    pass
            if time.monotonic() >= son:
                raise BaskaKopya(ad, pid) from None
            time.sleep(0.05)
    try:
        yield
    finally:
        if tutulan:
            with contextlib.suppress(OSError):
                os.unlink(yol)
