"""Becerinin kendi sürümü: `ork surum` (`ork guncelle surum` aynı şeydir).

Yerel sürüm ve depo adresi SKILL.md `metadata` alanından (yoksa UPDATE.md bloğundan) okunur, GitHub'daki son sürümle
karşılaştırılır. Yalnız okur: dosya yazmaz, indirmez, istekte kişisel bilgi göndermez; ağ yoksa bunu söyler ve durur.
Model listesini tazeleyen `ork guncelle hizli|tam` ayrı iştir. Güncelleme adımları UPDATE.md'dedir.
"""
import argparse
import json
import re
import urllib.error
import urllib.request

from .veri import skill_kok, utf8_cikti

API = "https://api.github.com/repos/{}/releases/latest"
SURE_SN = 10
EN_COK_BAYT = 1 << 20
_SURUM = re.compile(r"^v?(\d+)\.(\d+)(?:\.(\d+))?(?:-([0-9A-Za-z.-]+))?(?:\+.*)?$")
_DEPO = re.compile(r"^https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git)?/?$")


def anahtar(surum):
    """Karşılaştırma anahtarı ya da None. Ön sürüm (4.1.0-beta.2) kendi kararlı sürümünden küçüktür."""
    m = _SURUM.match(str(surum or "").strip())
    if not m:
        return None
    on = m.group(4)
    parca = tuple((0, int(x), "") if x.isdigit() else (1, 0, x) for x in on.split(".")) if on else ()
    return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)), on is None, parca


def yerel(kok=None):
    """{"surum", "depo"}: bu kopyanın sürümü ve geldiği depo; bulunamayan alan None."""
    kok = kok or skill_kok()

    def oku(ad):
        try:
            return (kok / ad).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return ""

    def bul(metin, *desenler):
        for d in desenler:
            m = re.search(d, metin)
            if m:
                return m.group(1).strip()
        return None

    s = re.match(r"\A---\r?\n(.*?)\r?\n---", oku("SKILL.md"), re.S)
    on, blok = (s.group(1) if s else ""), oku("UPDATE.md")
    return {"surum": bul(on, r'(?m)^[ \t]+version:[ \t]*"?([^"\r\n]+)"?') or bul(blok, r'"version":\s*"([^"]+)"'),
            "depo": bul(on, r'(?m)^[ \t]+repository:[ \t]*"?([^"\r\n]+)"?') or bul(blok, r'"repository":\s*"([^"]+)"')}


def _ag(url):
    istek = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "orkestra-surum"})
    with urllib.request.urlopen(istek, timeout=SURE_SN) as r:                # noqa: S310 (adres sabit: api.github.com)
        return json.loads(r.read(EN_COK_BAYT).decode("utf-8"))


def denetle(kok=None, ag=_ag):
    """{"yerel", "son", "depo", "durum": guncel | yeni_var | yerel_yeni | bilinmiyor, "neden", "sayfa"}."""
    y = yerel(kok)
    out = {"yerel": y["surum"], "son": None, "depo": y["depo"], "durum": "bilinmiyor", "neden": None, "sayfa": None}
    m = _DEPO.match(y["depo"] or "")
    if not m or anahtar(y["surum"]) is None:
        out["neden"] = "bu kopyada depo adresi ya da sürüm yazmıyor (SKILL.md metadata, UPDATE.md)"
        return out
    out["sayfa"] = f"https://github.com/{m.group(1)}/releases/latest"
    try:
        etiket = str((ag(API.format(m.group(1))) or {}).get("tag_name") or "")
    except urllib.error.HTTPError as e:
        out["neden"] = "depoda yayınlanmış sürüm yok" if e.code == 404 else f"GitHub yanıtı {e.code}; sonra yeniden dene"
        e.close()
        return out
    except (ValueError, AttributeError):
        out["neden"] = "GitHub yanıtı anlaşılamadı; sonra yeniden dene"
        return out
    except OSError as e:                                                     # URLError ve zaman aşımı OSError'dır
        out["neden"] = f"GitHub'a ulaşılamadı ({type(e).__name__}); bağlantı gelince yeniden dene"
        return out
    a, b = anahtar(y["surum"]), anahtar(etiket)
    if b is None:
        out["neden"] = f"son sürüm etiketi okunamadı: {etiket[:40]!r}"
        return out
    out.update(son=etiket.lstrip("v"), durum="guncel" if a == b else "yeni_var" if a < b else "yerel_yeni")
    return out


def satirlar(r):
    if r["durum"] == "bilinmiyor":
        return [f"SÜRÜM {r['yerel'] or '?'} · son sürüm okunamadı: {r['neden']}"]
    if r["durum"] == "yeni_var":
        return [f"SÜRÜM {r['yerel']} · yeni sürüm var: {r['son']} · {r['sayfa']}",
                "Güncellemek için UPDATE.md adımlarını izle (yerel değişiklikler ve ~/.orkestra korunur)."]
    return [f"SÜRÜM {r['yerel']} · " + ("güncel" if r["durum"] == "guncel" else f"yayındakinden yeni (yayında {r['son']})")]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ork surum", description="Bu becerinin sürümünü GitHub'daki son sürümle karşılaştırır "
                                 "(yalnız okur). Çıkış: 0 karşılaştırıldı, 5 okunamadı.")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    utf8_cikti()
    r = denetle()
    print(json.dumps(r, ensure_ascii=False, indent=2) if a.json else "\n".join(satirlar(r)))
    return 5 if r["durum"] == "bilinmiyor" else 0
