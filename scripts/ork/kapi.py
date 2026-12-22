"""Deterministik kabul kapısı: `ork kapi` (plan 2026-12-13 F3). Yalnız standart kitaplık; model çağırmaz, kota harcamaz.

Türler: arastirma (kaynak kapısı), sayim, sema, kapsam. Çıktı üç değerli: dogrulandi / curutuldu / dogrulanamadi.
Ağ yalnız --ag ve açık --veri genel ile (varsayılan bilinmiyor); ham girdide kişi/sağlık biçimi varsa URL
çekilmez. URL 403/429/zaman aşımı = doğrulanamadı (yükseltme
sebebi değil; ikinci arama yolu denenir). Kapı biçimi ve tutarlılığı denetler, anlamı değil: kalibrasyonda örneklem
doğrulaması yine gerekir (Goodhart)."""
import argparse
import ast
import fnmatch
import json
import operator
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .veri import ad_sade, sema_dogrula

DOGRU, CURUK, BELIRSIZ = "dogrulandi", "curutuldu", "dogrulanamadi"
KAPI_DEGERI = {DOGRU: "gecti", CURUK: "kaldi", BELIRSIZ: "dogrulanamadi"}     # olc-kayit.schema kapi alanı
CIKIS = {DOGRU: 0, CURUK: 1, BELIRSIZ: 5}
GORUNUR = {DOGRU: "doğrulandı", CURUK: "çürütüldü", BELIRSIZ: "doğrulanamadı"}
# kural -> olc yukseltme_nedeni (plan §3 enum); doğrulanamadı bulgusu yükseltme sebebi değildir
NEDEN = {"url_bicimi": "url_dogrulanamadi", "url_icerik": "url_dogrulanamadi", "kaynaksiz_sayi": "alinti_yok",
         "alinti_yok": "alinti_yok", "sayi_alinti": "alinti_yok", "taban_tutarliligi": "celiski",
         "efor_etiketi": "bitti_eksik", "tarih_etiketi": "bitti_eksik", "bulunamadi_iki_yol": "bitti_eksik",
         "sablon_basligi": "bitti_eksik", "bos": "bos", "sayim": "celiski", "sema": "sema", "kapsam": "diger"}

URL_RE = re.compile(r"https?://[^\s<>\"'“”`)\]|]+")
# şemasız kaynak yolu (ör. "artificialanalysis.ai/models/..."): açılan sayfa değil, kopyalanmış iz
CIPLAK_URL_RE = re.compile(r"(?<![\w/@.:-])(?:[a-z0-9-]+\.)+(?:com|org|net|ai|io|dev|edu|gov|co|info|app)"
                           r"/[^\s<>\"'“”`)\]|,;]+", re.I)
ALINTI_RE = re.compile(r"“([^”]{3,})”|\"([^\"]{3,})\"|«([^»]{3,})»")
KOD_RE = re.compile(r"`[^`]*`")
ETIKET_RE = re.compile(r"\[[^\]]*\]")
TARIH_RE = re.compile(r"\b20\d\d-\d\d-\d\d\b")
SAYI = r"\d+(?:[.,]\d+)?"
OLGU_DESENLERI = (
    re.compile(rf"%\s?({SAYI})|({SAYI})%(?!\d)"),                                # yüzde (%39,2 ya da 39.2%)
    re.compile(rf"({SAYI})\s?(?:kat\b|×|x\b)", re.I),                            # çarpan
    re.compile(rf"({SAYI})\s?(?:\$|USD\b|dolar)|\$\s?({SAYI})", re.I),           # para
    re.compile(r"(?<![\d.,])(\d+,\d+)(?![\d,])"),                                # Türkçe ondalık (nokta sürüm sayılır)
    re.compile(r"\b(?:AA|TB|SWE-Bench(?: Pro)?|Terminal-Bench|GPQA|HLE|MMLU|ARC-AGI|Elo|endeksi?|skor|puan)\b"
               r"[^\d%\n]{0,14}?(\d+(?:,\d+)?)(?![.\d])", re.I),               # ölçüt değeri
)
OLCUT_RE = re.compile(r"\b(?:AA|TB|SWE-Bench|Terminal-Bench|GPQA|HLE|MMLU|ARC-AGI|Elo|benchmark|endeks)", re.I)
EFOR_RE = re.compile(r"\b(?:low|medium|high|xhigh|max|minimal|none)\b|\befor", re.I)
KAT_RE = re.compile(rf"(\w+)(?:'\w+)?\s+göre|({SAYI})\s?(?:kat\b|×)", re.I)
BULUNAMADI_RE = re.compile(r"bulunamad[ıi]|not found", re.I)
ARAMA_YOLLARI = ("gh api", "gh search", "github arama", "websearch", "web araması", "webfetch", "google", "bing",
                 "duckduckgo", "algolia", "reddit", "scrapling", "curl", "pubmed", "pedro", "cochrane", "site:",
                 "arama:", "context7")
GORMEZDEN = ("[ÇIKARIM]",)                    # liderin kendi çıkarımı: kaynak istenmez


def _bulgu(kural, sonuc, mesaj, satir=None):
    return {"kural": kural, "sonuc": sonuc, "mesaj": mesaj, "satir": satir}


def sonuc_birlestir(bulgular, tur, notlar=None):
    sonuclar = {b["sonuc"] for b in bulgular}
    s = CURUK if CURUK in sonuclar else (BELIRSIZ if BELIRSIZ in sonuclar else DOGRU)
    ilk = next((b for b in bulgular if b["sonuc"] == CURUK), None)
    return {"tur": tur, "sonuc": s, "kapi": KAPI_DEGERI[s], "bulgular": bulgular, "notlar": list(notlar or []),
            "yukseltme_nedeni": NEDEN.get(ilk["kural"], "diger") if ilk else None}


def _sayi(x):
    """Karşılaştırma biçimi: virgül/nokta ondalık aynı, baştaki ve ondalık sondaki sıfırlar atılır."""
    x = x.replace(",", ".")
    if "." in x:
        x = x.rstrip("0").rstrip(".")
    return x.lstrip("0") or "0"


def olgu_sayilari(satir):
    """Kaynak isteyen sayılar (yüzde, çarpan, para, virgüllü ondalık, ölçüt değeri). URL, alıntı, kod ve [etiket]
    çıkarıldıktan sonra aranır; tarih, yıl, sürüm (nokta) ve düz sayaçlar olgu sayılmaz."""
    t = ETIKET_RE.sub(" ", ALINTI_RE.sub(" ", KOD_RE.sub(" ", URL_RE.sub(" ", satir))))
    out = []
    for d in OLGU_DESENLERI:
        for m in d.finditer(t):
            g = next((x for x in m.groups() if x), None)
            if g and _sayi(g) not in out:
                out.append(_sayi(g))
    return out


def _alinti_sayilari(alintilar):
    return {_sayi(x) for a in alintilar for x in re.findall(SAYI, a)}


def _metin_normal(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or "")).strip().casefold()


def getir_url(url, zaman_asimi=15):
    """(durum kodu, metin). Ağ hatası/zaman aşımı: (None, '')."""
    istek = urllib.request.Request(url, headers={"User-Agent": "orkestra-kapi/1.0"})
    try:
        with urllib.request.urlopen(istek, timeout=zaman_asimi) as y:          # noqa: S310 (yalnız http/https)
            return y.status, y.read(2_000_000).decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except (urllib.error.URLError, OSError, ValueError):
        return None, ""


BULGU_ALANLARI = ("iddia", "sayi", "url", "alinti", "erisim", "etiket")     # efor yalnız ölçüt değerinde


def _yapi(mesaj):
    return _bulgu("yapi", BELIRSIZ, mesaj)


def _json_satirlari(metin, bulgular):
    """Araştırma modülünün JSON şablonu (brief-rehberi §6; {"bulgular": [...]} ya da düz liste) satır biçimine
    çevrilir; bulunamayanlar burada denetlenir. (satırlar, denetlenen öğe sayısı); JSON nesne/liste değilse
    (metin, None). Eksik ya da bozuk yapı doğrulanamadı bulgusu olur."""
    try:
        x = json.loads(metin)
    except ValueError:
        return metin, None
    if isinstance(x, list):
        x = {"bulgular": x}
    if not isinstance(x, dict):
        return metin, None
    liste, yok = x.get("bulgular", []), x.get("bulunamayanlar") or []
    if not isinstance(liste, list) or not isinstance(yok, list):
        bulgular.append(_yapi("JSON yapısı tanınmadı: 'bulgular' ve 'bulunamayanlar' liste olmalı"))
        return "", 0
    satir = []
    for k, b in enumerate(liste, 1):
        eksik = [a for a in BULGU_ALANLARI if a not in b] if isinstance(b, dict) else list(BULGU_ALANLARI)
        if eksik or not str(b.get("iddia", "")).strip():
            bulgular.append(_yapi(f"bulgu #{k}: eksik alan: {', '.join(eksik or ['iddia'])}"))
            continue
        satir.append(f"- {b['iddia']} {b['sayi']} {b['url']} \"{b['alinti']}\" ({b['erisim']}) [{b['etiket']}]"
                     + (f" efor {b['efor']}" if b.get("efor") else ""))
    for k, y in enumerate(yok, 1):
        if not isinstance(y, dict) or not isinstance(y.get("arama_yollari", []), list):
            bulgular.append(_yapi(f"bulunamayan #{k}: eksik alan: ne/arama_yollari (liste)"))
            continue
        yol = {str(v).strip().casefold() for v in y.get("arama_yollari", []) if str(v).strip()}
        if len(yol) < 2:
            bulgular.append(_bulgu("bulunamadi_iki_yol", CURUK, f"bulunamayan #{k} ({y.get('ne', '?')}): "
                                   f"{len(yol)} arama yolu (en az 2)"))
    return "\n".join(satir), len(yok)


def _dizgeler(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from _dizgeler(v)
    elif isinstance(x, list):
        for v in x:
            yield from _dizgeler(v)


def _ag_yasak(ham, veri):
    """URL yalnız veri açıkça 'genel' ve ham girdi (JSON'un tüm alanları, URL sorguları dahil) temizse çekilir."""
    if veri != "genel":
        return f"veri={veri}"
    from .araclar import kisi_saglik_tara
    try:
        parca = list(_dizgeler(json.loads(ham)))           # \u kaçışlı alanlar da çözülmüş hâliyle taranır
    except ValueError:
        parca = []
    urller = [re.sub(r"[_=&?+/]", " ", urllib.parse.unquote(u)) for u in URL_RE.findall("\n".join([ham, *parca]))]
    return "metinde kişi/sağlık kaydı biçimi" if kisi_saglik_tara("\n".join([ham, *parca, *urller])) else None


def arastirma(metin, basliklar=(), ag=False, getir=None, veri="bilinmiyor"):
    """Kaynak kapısı (brief-rehberi §6 araştırma modülü kuralları): sayı başına açılan URL + birebir alıntı + tarih,
    sayı alıntıda geçer, ölçüt değerinde efor, aynı çarpan tek tabanda, 'bulunamadı' iki arama yoluyla, şablon
    başlıkları tam. --ag: sayıyı içeren alıntı o satırın açılan sayfasında var mı (403/429 doğrulanamadı); yalnız
    veri='genel' ve ham girdi kişi/sağlık biçiminden temizse. Denetlenecek öğe yoksa doğrulanamadı."""
    if not (metin or "").strip():
        return sonuc_birlestir([_bulgu("bos", CURUK, "boş çıktı")], "arastirma")
    bulgular, notlar = [], []
    ham = metin
    metin, denetlenen = _json_satirlari(metin, bulgular)
    denetlenen = (denetlenen or 0) + len([b for b in basliklar or () if b.strip()])
    yasak = _ag_yasak(ham, veri) if ag else None
    if yasak:
        notlar.append(f"ağ kapalı: {yasak} (URL çekilmez)")
    getir = getir or getir_url
    tabanlar = {}
    kontrol = []
    satirlar = metin.splitlines()
    bolum_bulunamadi = False
    for no, satir in enumerate(satirlar, 1):
        s = satir.strip()
        if s.startswith("#"):
            bolum_bulunamadi = bool(BULUNAMADI_RE.search(s))      # "### BULUNAMADI" altındaki her satır bir iddia
            continue
        sonraki = satirlar[no].strip() if no < len(satirlar) else ""
        if not s or re.fullmatch(r"[|:\- ]+", s) or (s.startswith("|") and re.fullmatch(r"\|[|:\- ]+", sonraki)):
            continue                                                # boş, tablo ayracı ya da tablo başlık satırı
        for m in CIPLAK_URL_RE.finditer(URL_RE.sub(" ", s)):
            bulgular.append(_bulgu("url_bicimi", CURUK, f"şemasız kaynak yolu (açılan URL değil): {m.group(0)}", no))
        if BULUNAMADI_RE.search(s) or bolum_bulunamadi:
            denetlenen += 1
            yol = {y for y in ARAMA_YOLLARI if y in s.replace("`", "").casefold()}
            if len(yol) < 2:
                bulgular.append(_bulgu("bulunamadi_iki_yol", CURUK, f"'bulunamadı' için {len(yol)} arama yolu "
                                       f"kaydı var (en az 2)", no))
        temiz = ALINTI_RE.sub(" ", URL_RE.sub(" ", KOD_RE.sub(" ", s)))
        son = None
        for m in KAT_RE.finditer(temiz):
            if m.group(1):
                son = m.group(1).casefold()
            elif son:
                tabanlar.setdefault(_sayi(m.group(2)), {}).setdefault(son, no)
        sayilar = olgu_sayilari(s)
        if not sayilar or any(g in s for g in GORMEZDEN):
            continue
        denetlenen += 1
        urller = URL_RE.findall(s)
        alintilar = [next(x for x in m.groups() if x) for m in ALINTI_RE.finditer(s)]
        if not urller:
            bulgular.append(_bulgu("kaynaksiz_sayi", CURUK, f"sayı kaynaksız (açılan URL yok): {', '.join(sayilar)}",
                                   no))
        elif not alintilar:
            bulgular.append(_bulgu("alinti_yok", CURUK, f"birebir alıntı yok: {', '.join(sayilar)}", no))
        else:
            eksik = [x for x in sayilar if x not in _alinti_sayilari(alintilar)]
            if eksik:
                bulgular.append(_bulgu("sayi_alinti", CURUK, f"sayı alıntıda geçmiyor: {', '.join(eksik)}", no))
            else:
                kontrol.append((no, urller, {x: [a for a in alintilar if x in _alinti_sayilari([a])]
                                             for x in sayilar}))
            if not TARIH_RE.search(s):
                bulgular.append(_bulgu("tarih_etiketi", CURUK, "erişim tarihi yok (YYYY-AA-GG)", no))
        if OLCUT_RE.search(s) and not EFOR_RE.search(s):
            bulgular.append(_bulgu("efor_etiketi", CURUK, f"ölçüt değerinde efor yok: {', '.join(sayilar)}", no))
    for sayi, tb in sorted(tabanlar.items()):
        if len(tb) > 1:
            bulgular.append(_bulgu("taban_tutarliligi", CURUK, f"{sayi} kat iki farklı tabana bağlı: "
                                   + ", ".join(f"'{k} göre' (satır {v})" for k, v in tb.items()), min(tb.values())))
    for b in basliklar or ():
        if not re.search(rf"(?mi)^#{{1,6}}\s*{re.escape(b.strip())}\b", metin):
            bulgular.append(_bulgu("sablon_basligi", CURUK, f"şablon başlığı eksik: {b.strip()}"))
    if ag and not yasak:
        sayfa = {}
        for no, urller, destek in kontrol:
            govdeler, kirik, acilmadi = [], False, False
            for url in dict.fromkeys(urller):
                if url not in sayfa:
                    sayfa[url] = getir(url)
                kod, govde = sayfa[url]
                if kod in (403, 429) or kod is None:
                    bulgular.append(_bulgu("url_icerik", BELIRSIZ, f"{url} açılamadı ({kod or 'ağ hatası'}); ikinci "
                                           "arama yolu dene", no))
                    acilmadi = True
                elif kod >= 400:
                    bulgular.append(_bulgu("url_icerik", CURUK, f"{url} {kod} döndü", no))
                    kirik = True
                else:
                    govdeler.append(_metin_normal(govde))
            # her sayı, onu içeren bir alıntıyla bu satırın açılan sayfasında desteklenmeli (ilgisiz alıntı sayılmaz)
            eksik = [x for x, als in destek.items() if not any(_metin_normal(a) in g for a in als for g in govdeler)]
            if eksik and govdeler and not (kirik or acilmadi):
                bulgular.append(_bulgu("url_icerik", CURUK, f"sayıyı içeren alıntı açılan sayfada yok "
                                       f"({', '.join(eksik)}): {', '.join(urller)}", no))
    if not denetlenen and not bulgular:
        bulgular.append(_yapi("denetlenecek öğe yok (kaynaklı sayı, 'bulunamadı' ya da şablon başlığı bulunmadı)"))
    return sonuc_birlestir(bulgular, "arastirma", notlar)


# ------------------------------------------------------------------ sayım
_ISLEM = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def _aritmetik(ifade):
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _ISLEM:
            return _ISLEM[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -ev(n.operand)
        raise ValueError("yalnız sayı ve + - * / izinli")
    return ev(ast.parse(str(ifade), mode="eval"))


def _sayi_mi(x):
    if isinstance(x, bool):
        return False
    try:
        float(x)
    except (TypeError, ValueError, OverflowError):
        return False
    return True


def sayim(ogeler, dizin=None, zaman_asimi=120):
    """Her sayı yeniden üretilir: {ad, iddia, ifade (yalnız aritmetik) | komut (argv listesi; çıktının son sayısı)}.
    Girdi düz liste ya da brif şablonundaki {"sayimlar": [...]} nesnesi. Komut kabuksuz çalışır (spec'i lider yazar).
    Boş liste, bozuk tip ya da eksik alan doğrulanamadı (denetim yapılmadan 'gecti' yazılmaz)."""
    if isinstance(ogeler, dict) and "sayimlar" in ogeler:
        ogeler = ogeler["sayimlar"]
    if not isinstance(ogeler, list):
        return sonuc_birlestir([_yapi("sayım girdisi liste ya da {\"sayimlar\": [...]} olmalı")], "sayim")
    if not ogeler:
        return sonuc_birlestir([_yapi("denetlenecek öğe yok (sayım listesi boş)")], "sayim")
    bulgular = []
    for k, o in enumerate(ogeler, 1):
        if not isinstance(o, dict):
            bulgular.append(_yapi(f"sayım #{k}: nesne değil; eksik alan: ad, iddia, ifade|komut"))
            continue
        ad, iddia = o.get("ad") or f"#{k}", o.get("iddia")
        eksik = [a for a, ok in (("iddia", _sayi_mi(iddia)),
                                 ("ifade|komut", "ifade" in o or (isinstance(o.get("komut"), list) and o["komut"]
                                                                  and all(isinstance(x, str) for x in o["komut"]))),
                                 ("tolerans", _sayi_mi(o.get("tolerans", 0)))) if not ok]
        if eksik:
            bulgular.append(_yapi(f"{ad}: eksik alan (ya da bozuk): {', '.join(eksik)} (komut argv listesi olmalı)"))
            continue
        try:
            if "ifade" in o:
                deger = _aritmetik(o["ifade"])
            else:
                p = subprocess.run(list(o["komut"]), cwd=dizin, capture_output=True, text=True,
                                   timeout=zaman_asimi, encoding="utf-8", errors="replace")
                sayilar = re.findall(r"-?\d+(?:\.\d+)?", p.stdout or "")
                if p.returncode != 0 or not sayilar:
                    raise ValueError(f"komut çıkışı {p.returncode}, sayı yok" if not sayilar else
                                     f"komut çıkışı {p.returncode}")
                deger = float(sayilar[-1])
        except (KeyError, TypeError, ValueError, SyntaxError, OSError, ZeroDivisionError, OverflowError,
                RecursionError, subprocess.TimeoutExpired) as e:
            bulgular.append(_bulgu("sayim", BELIRSIZ, f"{ad}: yeniden üretilemedi ({e})"))
            continue
        tol = float(o.get("tolerans", 0))
        ok = abs(float(iddia) - float(deger)) <= tol
        bulgular.append(_bulgu("sayim", DOGRU if ok else CURUK,
                               f"{ad}: iddia {iddia}, yeniden üretilen {deger:g}"))
    return sonuc_birlestir(bulgular, "sayim")


def sema_kapisi(metin, sema):
    try:
        x = json.loads(metin)
    except ValueError as e:
        return sonuc_birlestir([_bulgu("sema", CURUK, f"JSON okunamadı: {e}")], "sema")
    hatalar = sema_dogrula(x, sema)
    return sonuc_birlestir([_bulgu("sema", CURUK, h) for h in hatalar[:20]], "sema")


def _git_dosyalari(dizin):
    out = []
    for argv in (["diff", "--name-only", "HEAD"], ["ls-files", "--others", "--exclude-standard"]):
        p = subprocess.run(["git", "-C", str(dizin), *argv], capture_output=True, text=True, timeout=60,
                           encoding="utf-8", errors="replace")
        if p.returncode != 0:
            raise OSError((p.stderr or "").strip()[:200] or "git hatası")
        out += [x.strip() for x in p.stdout.splitlines() if x.strip()]
    return sorted(set(out))


def kapsam(izinli, dizin=None, dosyalar=None):
    """Değişen dosyalar (git diff --name-only HEAD + izlenmeyenler ya da verilen liste) izinli glob'larda mı.
    fnmatch: '*' alt klasörü de kapsar."""
    if dosyalar is None:
        try:
            dosyalar = _git_dosyalari(dizin or ".")
        except (OSError, subprocess.TimeoutExpired) as e:
            return sonuc_birlestir([_bulgu("kapsam", BELIRSIZ, f"git diff okunamadı ({e})")], "kapsam")
    disari = [f for f in dosyalar if not any(fnmatch.fnmatch(f.replace("\\", "/"), g) for g in izinli)]
    return sonuc_birlestir([_bulgu("kapsam", CURUK, "izinli yolların dışında: " + ", ".join(disari))]
                           if disari else [], "kapsam")


# ------------------------------------------------------------------ CLI
def main(argv):
    ap = argparse.ArgumentParser(prog="ork kapi", description="deterministik kabul kapısı (çıkış: 0 doğrulandı, "
                                 "1 çürütüldü, 5 doğrulanamadı, 3 hata)")
    ap.add_argument("--tur", required=True, type=ad_sade, choices=["arastirma", "sayim", "sema", "kapsam"])
    ap.add_argument("--dosya", help="arastirma: rapor; sema: JSON çıktı")
    ap.add_argument("--basliklar", help="arastirma: zorunlu şablon başlıkları, virgülle")
    ap.add_argument("--ag", action="store_true", help="arastirma: alıntıyı açılan sayfada ara (yalnız --veri genel ve kişi/sağlık biçimi yoksa)")
    ap.add_argument("--veri", default="bilinmiyor", type=ad_sade, choices=["genel", "kisisel", "gizli", "saglik", "bilinmiyor"])
    ap.add_argument("--spec", help="sayim: [{ad, iddia, ifade|komut}] JSON")
    ap.add_argument("--sema", help="sema: JSON şema dosyası")
    ap.add_argument("--izinli", help="kapsam: izinli glob'lar, virgülle")
    ap.add_argument("--dizin", help="kapsam/sayim: çalışma dizini")
    ap.add_argument("--dosyalar", help="kapsam: git yerine değişen dosya listesi, virgülle")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.tur == "arastirma":
            r = arastirma(Path(a.dosya).read_text(encoding="utf-8-sig"),
                          [x for x in (a.basliklar or "").split(",") if x.strip()], ag=a.ag, veri=a.veri)
        elif a.tur == "sayim":
            r = sayim(json.loads(Path(a.spec).read_text(encoding="utf-8-sig")), a.dizin)
        elif a.tur == "sema":
            r = sema_kapisi(Path(a.dosya).read_text(encoding="utf-8-sig"),
                            json.loads(Path(a.sema).read_text(encoding="utf-8-sig")))
        else:
            r = kapsam([x.strip() for x in (a.izinli or "").split(",") if x.strip()], a.dizin,
                       [x.strip() for x in a.dosyalar.split(",") if x.strip()] if a.dosyalar else None)
    except (OSError, TypeError, ValueError) as e:
        print(f"HATA kapı girdisi okunamadı: {e}")
        return 3
    if a.json:
        print(json.dumps(r, ensure_ascii=False))
    else:
        print(f"KAPI {GORUNUR[r['sonuc']]} · tür {r['tur']} · olc kapi={r['kapi']}"
              + (f" · yukseltme_nedeni={r['yukseltme_nedeni']}" if r["yukseltme_nedeni"] else ""))
        for b in r["bulgular"]:
            if b["sonuc"] != DOGRU:
                print(f"  {GORUNUR[b['sonuc']]} [{b['kural']}]" + (f" satır {b['satir']}" if b["satir"] else "")
                      + f": {b['mesaj']}")
        for n in r["notlar"]:
            print(f"  NOT {n}")
    return CIKIS[r["sonuc"]]
