"""Plan dalgaları: hangi parça paralel, hangisi sırayla. Saf fonksiyonlar; dosya, ağ ve model yok.

İki tür sıra vardır:
- `bagimli`: parça, öncekinin sonucunu kullanır; önceki başarısızsa yürütülmez.
- `sonra_basla`: sonuç gerekmez, yalnız aynı anda çalışamazlar (aynı dosya, klasör, repo ya da servise yazıyorlar).
  Planda yazılabilir; yazılmamışsa `cikti` ve `yazar` alanlarının çakışmasından otomatik eklenir.
"""
import posixpath


def alan_yolu(x):
    """Karşılaştırma için sade yol ya da kaynak adı (`repo:site`, `servis:takvim` gibi adlar da geçer)."""
    x = str(x or "").strip().replace("\\", "/")
    return posixpath.normpath(x).casefold() if x else ""


def yazilanlar(parca):
    """Parçanın yazdığı her şey: `cikti` ve `yazar` (dosya, klasör ya da kaynak adı listesi)."""
    y = parca.get("yazar")
    y = [y] if isinstance(y, str) else list(y or [])
    return {a for a in (alan_yolu(x) for x in [parca.get("cikti"), *y]) if a}


def ortusur(a, b):
    """Aynı yol ya da biri ötekinin içinde. '.' bulunulan klasörün tamamıdır."""
    if a == b:
        return True
    for ust, ic in ((a, b), (b, a)):
        if ic.startswith(ust.rstrip("/") + "/") or (ust == "." and not ic.startswith(("/", "../")) and ":" not in ic):
            return True
    return False


def liste(x):
    return [str(v) for v in ([x] if isinstance(x, (str, int)) else (x or []))]


def ajan_payi(sinir, claude, dis):
    """Aynı anda en çok `sinir` ajan: {toplam, claude, dis}. Claude parçalarını lider, dış parçaları koşucu ayrı açtığı için
    sınır ikisine bölünür (toplam aşılmaz). sinir yoksa None."""
    if not sinir:
        return None
    n = max(2, int(sinir))
    if not (claude and dis):
        return {"toplam": n, "claude": n, "dis": n}
    c = min(n - 1, max(1, round(n * claude / (claude + dis))))
    return {"toplam": n, "claude": c, "dis": n - c}


def dalgala(parcalar, tamamlanan=(), grup=None, pay=None):
    """Parça listesi -> {sonra: {id: [id]}, dalgalar: [[id]], uyarilar: [str], hatalar: {id: str}, dis: {id: [id]}}.
    `dis`: planda olmayan, tamamlandığı da bildirilmeyen bağımlılıklar (çağıran karar verir: hata ya da bekle).
    `grup` {id: "claude"|"dis"} ve `pay` (ajan_payi) verilirse bir dalgada grup başına en çok o kadar parça olur;
    dalgada açılabilecek dış parça yoksa Claude payı sınırın tamamıdır."""
    tamam = {str(x) for x in tamamlanan or ()}
    idler = [str(p.get("id")) for p in parcalar]
    kume = set(idler)
    hatalar = {x: f"yinelenen parça kimliği: {x}" for x in kume if idler.count(x) > 1}
    onceki, sonra, dis = {}, {}, {}
    for pid, p in zip(idler, parcalar):
        istenen = liste(p.get("bagimli")) + liste(p.get("sonra_basla"))
        onceki[pid] = {b for b in istenen if b in kume and b not in tamam}
        sonra[pid] = [b for b in liste(p.get("sonra_basla"))]
        d = [b for b in istenen if b not in kume and b not in tamam]
        if d:
            dis[pid] = sorted(set(d))

    def ulasir(a, b):
        """a, b'yi (dolaylı da olsa) bekliyor mu."""
        yigin, gorulen = [a], set()
        while yigin:
            for x in onceki.get(yigin.pop(), ()):
                if x == b:
                    return True
                if x not in gorulen:
                    gorulen.add(x)
                    yigin.append(x)
        return False

    for pid in idler:
        if pid not in hatalar and ulasir(pid, pid):
            hatalar[pid] = f"bağımlılık döngüsü: {pid} dolaylı olarak kendini bekliyor"
    uyarilar = []
    yazan = [(pid, yazilanlar(p)) for pid, p in zip(idler, parcalar) if pid not in hatalar and pid not in tamam]
    for n, (b, yb) in enumerate(yazan):
        for a, ya in yazan[:n]:
            ortak = sorted({min(x, y, key=len) for x in ya for y in yb if ortusur(x, y)})
            if ortak and not ulasir(b, a) and not ulasir(a, b):
                onceki[b].add(a)
                sonra[b].append(a)
                uyarilar.append(f"{a} ve {b} aynı yere yazıyor ({', '.join(ortak[:2])}): {b}, {a} bitince başlar")
    dalgalar, kalan, biten = [], [x for x in idler if x not in hatalar], tamam | set(hatalar)
    while kalan:
        d = [x for x in kalan if onceki[x] <= biten]
        if not d:                                        # döngüye bağlı kalanlar: hata sahibi zaten işaretli
            break
        if pay:
            sayi, sigan = {}, []
            sinir = pay if any((grup or {}).get(x) == "dis" for x in d) else {**pay, "claude": pay["toplam"]}
            for x in d:
                g = (grup or {}).get(x)
                sayi[g] = sayi.get(g, 0) + 1
                if g not in sinir or sayi[g] <= sinir[g]:
                    sigan.append(x)
            d = sigan
        dalgalar.append(d)
        biten |= set(d)
        kalan = [x for x in kalan if x not in d]
    return {"sonra": {k: v for k, v in sonra.items() if v}, "dalgalar": dalgalar, "uyarilar": uyarilar,
            "hatalar": hatalar, "dis": dis}
