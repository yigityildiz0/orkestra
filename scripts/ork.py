"""Orkestra tek giriş noktası. Yalnız Python standart kitaplığı (3.10+; 3.12'de doğrulandı); model çağırmaz.
Kısaltma: `ork` = `python -I "<skill klasörü>/scripts/ork.py"` (Claude Code'da "${CLAUDE_SKILL_DIR}/scripts/ork.py").

  ork sec --sinif kod --alan kod --alt-alan gunluk --veri genel [--boyut mikro..cok_buyuk] [--kipler metin,gorsel]
          [--duzenle] [--sure-dk N] [--parca N] [--kip hafif|ultra] [--zorla rol[:efor]] [--dis-onay] [--ciddi]
          [--dis-kanit test_tam|kapali_cevap|sema_dogrulayici|kaynak_kapisi|sayim_kapisi] [--tok-tahmin giris:cikis]
          [--brief dosya] [--is-turu T] [--brif-duzeyi B3] [--dar]
          [--sor-yanit kod] [--sef rol:efor] [--tavan-yok] [--kullanici-yok] [--json] [--kuru]
                        çıkış: 0 seçildi/rota/elle, 4 SOR ya da onay gerekli, 5 BEKLE/ERTELENDİ, 3 hata, 2 geçersiz ad
                        --sor-yanit bu_is[:havuz] | sifirlanana_kadar:<havuz>: taban delme onayı (SOR T1)
                        --sef: şef tavanı (R16; verilmezse oturum kaydı > algılama > faz.lider_rol, uyarılı)
  ork sec --plan parcalar.json [--suru-plani suru.json] [--claude hafta=..[,5s=..]]   (çok parçalı iş, tek çağrı)
  ork suru calistir --plan suru.json [--paralel N] [--kuru] [--dusus izinli|yok]   (dış işçiler tek Bash'te)
  ork suru calistir --devam <is_id> [--kullanici-yok]   (yarım işi kaldığı yerden; tamamlanan öğeler atlanır)
  ork suru durum --is <is_id>  |  ork suru temizle --agy [--gun 7] [--uygula]
  ork devam [--is X] [--kisa] [--json] [--kapat X]   (yarım işler, yüzde, kalan süre; model çağırmaz)
  ork yok ac [--saat 12] | kapat | durum   (kullanıcı yok kipi: SOR yanıtsız -> güvenli varsayılan/ertele)
  ork plan [--json]                (hafta planı: havuz başına hedef/gün, ρ, ÖNDE/GERİDE, bugünkü sıra)
  ork gizlilik tara --dosya f      (değer basmadan bulgu türü + satır)
  ork neden <rol|kimlik> <sinif> [--alan ..] [--alt ..]
  ork alanlar                      (geçerli alan / alt alan / sınıf adları)
  ork kota [--taze] [--json] [--havuz ad] [--claude hafta=91[,5s=32]] [--agy]
  ork claude-api durum | calistir --kimlik K --efor E --brief f [--cikti f] [--veri genel] | defter --kalan USD | bayrak
                        (aboneliğe dahil API kredisi, havuz claude_api: anahtar yalnız ORKESTRA_CLAUDE_API_KEY; çıkış 6 =
                        abonelik/Agent yolu gerek; kullanıcı kuralı claude_api.acik=true ile açılır)
  ork kesif [--json] [--yaz] [--port] [--agy] [--giris] [--surum]
  ork agy-sabitle [--kuru]         (agy güncellenince: Authenticode Google LLC doğrula + sha256'yı yeniden sabitle)
  ork guncelle [hizli|tam|platform|model <ad>] [--kuru] [--agy] [--json]  |  ork guncelle uygula --web sonuc.json
  ork guncelle platform-ekle <ad> [--kuru]  |  ork guncelle "<ad> platformunu ekledim"  |  uygula --platform f.json
  ork platform yoksay|kabul <id>   (yeni platform sinyali kararı)
  ork surum [--json]               (bu becerinin sürümü ile GitHub'daki son sürüm; yalnız okur. `ork guncelle surum` aynısıdır)
  ork rol <rol> <sinif> --dogrulayici <üreten rol|kimlik> [--veri ..] [--sef rol:efor] [--tavan-yok]
  ork olc kaydet [--taslak <sec çıktısındaki olc_taslak JSON>] --durum ok ...  |  ork olc ozet
  ork brief --rol <hedef rol> [--sablon brief.json] [--hafif] [--efor high] [--is-turu T] | --denetle <brif dosyası>
  ork kapi --tur arastirma --dosya f [--basliklar a,b] [--ag] | sayim --spec f | sema --dosya f --sema s | kapsam --izinli g
                        (deterministik kabul kapısı; çıkış 0 doğrulandı, 1 çürütüldü, 5 doğrulanamadı)
  ork ajanlar --denetle | --yaz [--kuru]
  ork kur [--denetle] [--kuru]     (menü komutu ~/.claude/commands, kişisel dosyalar ~/.orkestra)
  ork disa-aktar --kuru | --hedef <klasör>
  ork bedava calistir --model slug[:efor] --istem dosya --veri genel [--kuru]
  ork durum                        (soğuma ve histerezis durumu)
  ork temizle [--kuru | --uygula [--yedekleri-de]] [--kural ad] [--dizin yol] [--json]
                        (kaynak koruma: Orkestra'nın kendi ürettiği günlük/iş/özet/geçici dosyaları data/temizlik.json
                        politikasına göre döndürür; VARSAYILAN KURU: ne silineceğini ve kazancı gösterir. Yedek,
                        kişisel kural, defter, platformlar asla silinmez. Günde bir kez otomatik ucuz rotasyon çalışır)
  ork kontrol                      (tüm testler + veri denetimi + temizlik politikası; yaklaşık 3 dk, arka planda çalıştır)
"""
import sys

sys.dont_write_bytecode = True                     # depo ağacına kullanıcı yolu içeren .pyc yazılmaz

import argparse  # noqa: E402
import difflib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import unittest  # noqa: E402
from pathlib import Path  # noqa: E402

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI))

from ork import araclar, claude_api, devam, guncelle, kapi, kesif, kota, secici, surum, suru, temizle  # noqa: E402
from ork.veri import Veri, VeriHatasi, ad_sade, skill_kok, utf8_cikti  # noqa: E402


def _istek_ekle(ap):
    ap.add_argument("--alan", type=ad_sade)
    ap.add_argument("--alt-alan", "--alt", dest="alt_alan", type=ad_sade)
    ap.add_argument("--sinif", type=ad_sade)
    ap.add_argument("--sinyal", action="append", default=[], type=ad_sade, help="zorluk sinyali (tekrarlanabilir)")
    ap.add_argument("--belirsiz", action="store_true")
    ap.add_argument("--kip", default="normal", type=ad_sade, choices=["normal", "ultra", "hafif"])
    ap.add_argument("--veri", type=ad_sade, choices=["genel", "kisisel", "gizli", "saglik", "bilinmiyor"])
    ap.add_argument("--dis-onay", dest="dis_onay", action="store_true",
                    help="kullanıcı bu konuşmada sağlık/gizli verinin host dışı sağlayıcıya gitmesini onayladı")
    ap.add_argument("--boyut", type=ad_sade, choices=["mikro", "kucuk", "orta", "buyuk", "cok_buyuk"])
    ap.add_argument("--ciddi", action="store_true", help="ciddi zor iş: Opus kapısı (ölçülü eşdeğer yoksa Opus)")
    ap.add_argument("--dis-kanit", dest="dis_kanit", type=ad_sade, help="tam dış kanıt türü (kanıtlı kaskad; kaynak_kapisi, "
                    "sayim_kapisi = ork kapi)")
    ap.add_argument("--is-turu", dest="is_turu", type=araclar.is_turu_norm, help="iş türü modülü (arastirma_toplama, sayim_envanter, ...): "
                    "kalibrasyon hücresi ve ucuz işçi yasağı")
    ap.add_argument("--brif-duzeyi", dest="brif_duzeyi", choices=["B1", "B2", "B3", "Gemini-B2"])
    ap.add_argument("--dar", action="store_true", help="dar, bağımsız parça (ucuz işçi kaskadının ön koşulu)")
    ap.add_argument("--tok-tahmin", dest="tok_tahmin", type=_tok_tahmin,
                    help="giris:cikis token tahmini (iş birimi yerine; >= 0)")
    ap.add_argument("--brief", help="brief dosyası: boyutundan token tahmini (tek atımlık dış çağrı)")
    ap.add_argument("--sor-yanit", dest="sor_yanit", help="kullanıcının SOR yanıtı (bu iş için; "
                    "sifirlanana_kadar:<havuz> havuz sıfırlanana kadar saklanır)")
    ap.add_argument("--kullanici-yok", dest="kullanici_yok", action="store_true",
                    help="kullanıcı başında değil: SOR yanıtsız -> güvenli varsayılan ya da ERTELE (taban delinmez)")
    ap.add_argument("--suru", action="store_true", help="sürü içi rol (tekil_secim=false modeller açılır)")
    ap.add_argument("--plan", help="parça listesi JSON (data/sema/sec-plan.schema.json)")
    ap.add_argument("--suru-plani", dest="suru_plani", help="dış parçaların koşucu planını bu dosyaya yaz")
    ap.add_argument("--ib", type=float)
    ap.add_argument("--sure-dk", "--sure", dest="sure_dk", type=float)
    ap.add_argument("--parca", type=int, help="paralel parça sayısı (iş birimi parça başına bölünür)")
    ap.add_argument("--kipler", help="metin,gorsel,pdf,ses,video")
    ap.add_argument("--duzenle", "--duzenleme", dest="duzenleme", action="store_true")
    ap.add_argument("--olgu", action="store_true")
    ap.add_argument("--zorla", help="rol[:efor] ya da kesin kimlik")
    ap.add_argument("--sef", help="şefin (liderin) model:efor tavanı, ör. opus:high (oturumda saklanır; R16)")
    ap.add_argument("--tavan-yok", dest="tavan_yok", action="store_true",
                    help="kullanıcı bu iş için şef tavanını açıkça kaldırdı (çıktıya uyarı düşer)")
    ap.add_argument("--host")
    ap.add_argument("--dizin", default=os.getcwd())
    ap.add_argument("--dogrulayici-var", dest="dogrulayici_var", action="store_true")
    ap.add_argument("--deterministik", action="store_true")
    ap.add_argument("--claude", help="get_usage kalan yüzdeleri (yalnız görünen pencereler): hafta=91[,5s=32]")
    ap.add_argument("--taze", action="store_true")
    ap.add_argument("--ornek-kabul", dest="ornek_kabul", action="store_true",
                    help="kişisel dosya yokken örnek verilerle seçime izin ver")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--kuru", action="store_true", help="durum dosyasına yazma")


def _tok_tahmin(x):
    """argparse türü: giris:cikis, ikisi de >= 0 (geçersizse çıkış 2)."""
    try:
        return list(secici.tok_tahmin_coz(x))
    except secici.SecimHatasi as e:
        raise argparse.ArgumentTypeError(str(e))


def _istek(a):
    i = {k: getattr(a, k) for k in ("alan", "alt_alan", "sinif", "belirsiz", "kip", "veri", "boyut", "ib", "sure_dk",
                                     "duzenleme", "olgu", "zorla", "host", "dizin", "dogrulayici_var", "deterministik",
                                     "dis_onay", "ciddi", "dis_kanit", "tok_tahmin", "sor_yanit", "suru", "brief",
                                     "tavan_yok", "kullanici_yok", "is_turu", "brif_duzeyi", "dar")
         if getattr(a, k, None) not in (None, False)}
    if a.sinyal:
        i["sinyaller"] = a.sinyal
    if getattr(a, "parca", None) and a.parca > 1:
        i["parca"] = a.parca
    if a.kipler:
        i["kipler"] = [ad_sade(x) for x in a.kipler.split(",") if x.strip()]
    return i


def _ad_dogrula(a, veri):
    """Bilinmeyen alan/alt alan/sınıf: çıkış 2 + yakın eşleşme önerisi (sessizce genel Z'ye düşülmez)."""
    s = veri.siniflar
    alanlar = s.get("alanlar") or {}
    takma = s.get("alan_takma") or secici.ALAN_TAKMA_VARSAYILAN
    gecerli_alan = set(alanlar) | set(takma) | {"genel"}
    gecerli_alt = {x for v in alanlar.values() for x in (v or [])}
    hatalar = []
    for ad, deger, kume in (("alan", a.alan, gecerli_alan), ("alt alan", a.alt_alan, gecerli_alt),
                            ("sınıf", a.sinif, set(s.get("q") or {}))):
        if deger and deger not in kume:
            yakin = difflib.get_close_matches(deger, sorted(kume), n=3)
            hatalar.append(f"bilinmeyen {ad}: {deger}" + (f" (yakın: {', '.join(yakin)})" if yakin else "")
                           + " · liste: ork alanlar")
    if a.alan and a.alt_alan and a.alan in alanlar and a.alt_alan in gecerli_alt and \
            a.alt_alan not in (alanlar.get(a.alan) or []):
        hatalar.append(f"{a.alt_alan} alt alanı {a.alan} alanında değil ({secici.alan_bul(a.alt_alan, s)})")
    return hatalar


def _ornek_engeli(veri, a):
    ornek = [ad for ad, yol in (veri.kaynaklar or {}).items() if str(yol or "").endswith(".ornek.json")]
    if ornek and not getattr(a, "ornek_kabul", False):
        return (f"HATA kişisel dosya yok, örnek veri yüklendi ({', '.join(ornek)}): `ork kur` ile kopyala ve "
                f"kendi planına göre düzenle; yalnız denemek için --ornek-kabul")
    return None


def _notlar(veri):
    for n in veri.notlar:
        if "ÖRNEK" in n or "skill klasöründe" in n:
            print(f"NOT {n}")


def _baglam(a):
    """--kuru: kota okuması hiçbir dosya yazmaz (claude-kota, kota-anlik, kota-gecmis, durum)."""
    veri = Veri.yukle()
    anlik = kota.oku(veri, taze=a.taze, claude=a.claude, yaz=not getattr(a, "kuru", False))
    durum = kota.durum_oku()
    durum["soguma"] = kota.soguma_secici_icin()
    try:                                          # harcama hızı (SOR T1 tahmini bitiş) için; yalnız okunur
        durum["_kota_gecmis"] = kota.gecmis_oku()[-400:]
    except Exception:
        durum["_kota_gecmis"] = []
    return veri, anlik, durum


def kullanici_yok_mu(durum):
    """`ork yok ac` kaydı (durum.kullanici_yok {acik, bitis}) süresi geçmemişse True."""
    x = (durum or {}).get("kullanici_yok") or {}
    if not isinstance(x, dict) or not x.get("acik"):
        return False
    b = secici.zaman_coz(x.get("bitis"))
    return b is None or b > secici.simdi_utc()


SOR_OTURUM_KODLARI = {secici.AGY_KABUL, secici.AGY_RET}


def _sor_yaniti_kaydet(a, veri, durum, anlik=None):
    """Oturum kapsamlı SOR yanıtı (T4: agy_kabul / agy_ret) durum.sor_kararlari'na yazılır (karar_suresi_saat);
    sifirlanana_kadar:<havuz> (T1) havuzun bağlayıcı penceresi sıfırlanana kadar; diğer yanıtlar yalnız bu iş içindir
    (--sor-yanit her çağrıda verilir)."""
    kod = getattr(a, "sor_yanit", None)
    if not kod or a.kuru:
        return
    tk = secici.taban_karari(kod, veri, anlik)
    if tk:
        def ft(d):
            d["sor_kararlari"] = [x for x in (d.get("sor_kararlari") or []) if isinstance(x, dict)
                                  and x.get("kod") != tk["kod"]] + [tk]
        kota.durum_guncelle(ft)
        durum["sor_kararlari"] = [x for x in (durum.get("sor_kararlari") or []) if isinstance(x, dict)
                                  and x.get("kod") != tk["kod"]] + [tk]
        print(f"NOT taban kararı kaydedildi: {tk['havuz']} tabanı {tk['bitis']} sıfırlanmasına kadar açık "
              f"(geri almak: ork yok durum / durum.json sor_kararlari)")
        return
    if kod not in SOR_OTURUM_KODLARI:
        return
    from datetime import timedelta
    simdi = secici.simdi_utc()
    saat = float(veri.sor_ayari().get("karar_suresi_saat") or 5)
    kayit = {"kod": kod, "kapsam": "oturum", "zaman": simdi.isoformat(timespec="seconds"),
             "bitis": (simdi + timedelta(hours=saat)).isoformat(timespec="seconds")}

    def f(d):
        L = [x for x in (d.get("sor_kararlari") or []) if isinstance(x, dict) and x.get("kod") not in SOR_OTURUM_KODLARI]
        d["sor_kararlari"] = L + [kayit]
    kota.durum_guncelle(f)
    durum.setdefault("sor_kararlari", [])
    durum["sor_kararlari"] = [x for x in durum["sor_kararlari"] if isinstance(x, dict)
                              and x.get("kod") not in SOR_OTURUM_KODLARI] + [kayit]


def _sef_coz(a, veri, durum):
    """R16: --sef > oturum kaydı > otomatik algılama > faz.lider_rol (uyarılı). a.sef_deger'e yazar; notları basar."""
    deger, notlar = araclar.sef_belirle(veri, durum, acik=getattr(a, "sef", None), kuru=getattr(a, "kuru", False))
    a.sef_deger = deger
    for n in notlar:
        print(f"NOT {n}")
    return deger


def _not_yaz(u):
    print(u if str(u).startswith("NOT ") else f"NOT {u}")


def _ikili_doldur(cagri, veri):
    """Çağrı satırındaki {ikili} alanı keşifle doldurulur (imzalar.json desenleri, sürüme göre en yeni)."""
    if not cagri or "{ikili}" not in str(cagri.get("komut") or ""):
        return
    p = veri.platformlar.get(cagri.get("platform"), {})
    imza = next((x for x in kesif.imza_listesi(veri.imzalar) if x.get("id") == (p.get("imza") or
                                                                              cagri.get("platform"))), None)
    bul = kesif.ikili_bul((imza or {}).get("ikili")) if imza else None
    if bul and bul.get("yol"):
        cagri["komut"] = cagri["komut"].replace("{ikili}", f'"{bul["yol"]}"')
        cagri["bos_alanlar"] = [x for x in cagri.get("bos_alanlar") or [] if x != "ikili"]


def k_sec(argv):
    ap = argparse.ArgumentParser(prog="ork sec", description="İş -> platform/model/efor + gerekçe")
    _istek_ekle(ap)
    a = ap.parse_args(argv)
    veri, anlik, durum = _baglam(a)
    eng = _ornek_engeli(veri, a)
    if a.plan:
        if eng:
            print(eng)
            return 2
        _sef_coz(a, veri, durum)
        return _sec_plan(a, veri, anlik, durum, ap)
    hata = _ad_dogrula(a, veri)
    if hata or eng:
        for h in hata + ([eng] if eng else []):
            print(h if h.startswith("HATA") else f"HATA {h}")
        return 2
    _sor_yaniti_kaydet(a, veri, durum, anlik)
    ist = _istek(a)
    if kullanici_yok_mu(durum):
        ist["kullanici_yok"] = True
    sef = _sef_coz(a, veri, durum)
    if sef:
        ist["sef"] = sef
    r = secici.sec(ist, veri, anlik, durum)
    if not a.kuru:
        kota.durum_birlestir(r.get("durum_guncel"))
    r.pop("durum_guncel", None)
    ca_uyari = claude_api.anahtar_uyarilari(veri)           # anahtar bitişine ≤ 7 gün kala (düz tarih; gizli değil)
    if ca_uyari:
        r["uyarilar"] = list(r.get("uyarilar") or []) + ca_uyari
    _ikili_doldur(r.get("cagri"), veri)
    _ikili_doldur(r.get("cagri_elle"), veri)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2, default=str))
    else:
        _notlar(veri)
        print(r.get("gerekce", r.get("durum")))
        if r.get("sef"):
            sf = r["sef"]
            print(f"ŞEF {sf['etiket']} · tavan Z {sf['z']:g} + bant {sf['bant']:g}"
                  + (f" · {sf['kaynak']}" if sf.get("kaynak") else "")
                  + (f" · KALDIRILDI ({sf['kalkti']})" if sf.get("kalkti") else ""))
        if r.get("cagri"):
            print("ÇAĞRI " + json.dumps({k: v for k, v in r["cagri"].items() if k != "olc_taslak"}, ensure_ascii=False))
            print("OLC_TASLAK " + json.dumps(r["cagri"].get("olc_taslak"), ensure_ascii=False))
        for u in r.get("uyarilar") or []:
            _not_yaz(u)
        if r.get("durum") == "sor":
            print("SOR " + json.dumps({"soru": r.get("soru"), "secenekler": r.get("secenekler"),
                                       "varsayilan": r.get("varsayilan")}, ensure_ascii=False))
        if r.get("durum") == "ertelendi":
            print("ERTELENDİ " + json.dumps(r.get("bekleyen_soru"), ensure_ascii=False))
    return secici.CIKIS_KODU.get(r.get("durum"), 3)


PLAN_VARSAYILAN = ("zorla", "kip", "dis_onay", "ciddi")            # --plan ile verilirse alanı boş her parçaya uygulanır
PLAN_KENDI = ("plan", "suru_plani", "json", "kuru", "claude", "taze", "ornek_kabul", "sef", "tavan_yok", "kullanici_yok", "dizin")


def _plan_bayraklari(a, ap, plan):
    """Tek iş bayrakları planda sessizce kaybolmasın: geneli etkileyenler parçalara varsayılan olur, kalanlar söylenir."""
    cikis = sys.stderr if a.json else sys.stdout
    verilen = [x.dest for x in ap._actions if x.dest != "help" and getattr(a, x.dest, None) != ap.get_default(x.dest)]
    for k in [k for k in verilen if k in PLAN_VARSAYILAN]:
        n = 0
        for p_ in plan["parcalar"]:
            if isinstance(p_, dict) and p_.get(k) in (None, ""):
                p_[k], n = getattr(a, k), n + 1
        print(f"NOT --{k.replace('_', '-')} {n} parçaya uygulandı (alanı dolu parça kendi değerini korur)", file=cikis)
    kalan = [k for k in verilen if k not in PLAN_VARSAYILAN + PLAN_KENDI]
    if kalan:
        print("NOT --plan ile şu bayraklar kullanılmadı, parçanın kendisine yaz: "
              + ", ".join("--" + k.replace("_", "-") for k in kalan), file=cikis)


def _sec_plan(a, veri, anlik, durum, ap):
    from ork.veri import json_oku
    plan = json_oku(a.plan)
    if not isinstance(plan, dict) or not isinstance(plan.get("parcalar"), list):
        print("HATA plan okunamadı (beklenen: {is_id, parcalar: [...]})")
        return 3
    _plan_bayraklari(a, ap, plan)
    if kullanici_yok_mu(durum) or a.kullanici_yok:
        for p_ in plan["parcalar"]:
            if isinstance(p_, dict):
                p_["kullanici_yok"] = True
    # parça adları tekil yolla aynı denetimden geçer (bilinmeyen alan sessizce genel Z'ye düşmez)
    import types
    for p_ in plan["parcalar"]:
        if not isinstance(p_, dict):
            continue
        for k in ("alan", "alt_alan", "sinif", "veri", "boyut", "kip"):
            if isinstance(p_.get(k), str):
                p_[k] = ad_sade(p_[k])
        ns = types.SimpleNamespace(alan=p_.get("alan"), alt_alan=p_.get("alt_alan"), sinif=p_.get("sinif"))
        h = _ad_dogrula(ns, veri)
        if p_.get("tok_tahmin") is not None:
            try:
                secici.tok_tahmin_coz(p_["tok_tahmin"])
            except secici.SecimHatasi as e:
                h.append(str(e))
        if h:
            p_["_hata"] = h
    # R16: açık --sef plan değerini ezer (T6 sef_yukselt yolu); yoksa plan ile oturum/algılama şefinin sıkı olanı
    sd = getattr(a, "sef_deger", None)
    if sd and getattr(a, "sef", None):
        if plan.get("sef") and plan["sef"] != sd:
            print(f"NOT plan şefi ({plan['sef']}) yerine açık --sef {a.sef} uygulandı")
        plan["sef"] = sd
    elif sd or plan.get("sef"):
        try:
            sec_, oturum_mu = secici.sef_siki(sd, plan.get("sef"), veri)
        except secici.SecimHatasi as e:
            print(f"HATA plan şefi çözülemedi: {e}")
            return 3
        if sd and plan.get("sef") and not oturum_mu:
            print(f"NOT plan şefi oturum şefinden sıkı: {plan['sef']}")
        elif sd and plan.get("sef") and plan["sef"] != sd:
            print("NOT plan şefi oturum şefinden gevşek: oturum şefi uygulandı (yükseltmek için açık --sef)")
        plan["sef"] = sec_
    if getattr(a, "tavan_yok", False):
        plan["tavan_yok"] = True
    r = secici.plan_sec(plan, veri, anlik, durum)
    if not a.kuru:
        kota.durum_birlestir(r.get("durum_guncel"))
    r.pop("durum_guncel", None)
    if a.suru_plani:
        from ork.veri import atomik_yaz
        atomik_yaz(a.suru_plani, dict(r["suru_plani"], claude_tasarruf_usd_e=r["tasarruf"]["tasarruf_usd_e"]))
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2, default=str))
    else:
        for p in r["parcalar"]:
            print(f"{p['id']}: {p.get('gerekce')}")
            for u in p.get("uyarilar") or []:
                if str(u).startswith("UYARI"):
                    print(f"{p['id']}: {u}")
        print(f"PLAN {r['ozet']} · Claude tasarrufu ≈ {r['tasarruf']['tasarruf_usd_e']} USD-e"
              + (f" (%{r['tasarruf']['oran'] * 100:.0f})" if r["tasarruf"].get("oran") is not None else ""))
        for u in r["uyarilar"]:
            print(f"NOT {u}")
        if len(r["dalgalar"]) > 1:
            print("DALGA " + " -> ".join(", ".join(d) for d in r["dalgalar"]) + " (dalga içi paralel, sonraki öncekini bekler"
                  + (f"; aynı anda en çok {r['ajan_payi']['toplam']} ajan" if r.get("ajan_payi") else "") + ")")
        for c in r["claude_isleri"]:
            print(f"CLAUDE {c['id']}: {c['cagri']} · {c['sozlesme']}"
                  + (f" · DALGA {c['dalga']}" if len(r["dalgalar"]) > 1 and c.get("dalga") else "") + (f" · ÖNCE {', '.join(c['once'])}" if c["once"] else ""))
        if r.get("sor"):
            print("SOR " + json.dumps(r["sor"], ensure_ascii=False))
        if a.suru_plani:
            print(f"SÜRÜ planı -> {a.suru_plani} · yürüt: ork suru calistir --plan {a.suru_plani}")
    return 4 if r.get("sor") else 0


def k_plan(argv):
    ap = argparse.ArgumentParser(prog="ork plan", description="Hafta planı (model çağırmaz): havuz başına kalan, taban, "
                                 "R(t), hedef/gün, ρ, ÖNDE/GERİDE, bugünkü sıra")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--claude")
    ap.add_argument("--taze", action="store_true")
    ap.add_argument("--kuru", action="store_true", help="uyarlanır ağırlığı ve kalibrasyonu durum.json'a yazma")
    a = ap.parse_args(argv)
    veri, anlik, durum = _baglam(a)
    olc7, gecmis = araclar.olc_oku(7), kota.gecmis_oku()
    p = secici.hafta_plani(veri, anlik, durum, olc=olc7, gecmis=gecmis)
    kal = kota.kalibrasyon_hesapla(veri, gecmis, araclar.olc_oku(14), durum)
    for hid, ws in kal.items():
        for w, x in ws.items():
            p["notlar"].append(f"{hid}.{w}: K_p ölçüm {x['K']} USD-e (n={x['n']}; öncülün 0.25-4 katıysa seçici kullanır)")
    if not a.kuru:
        ek = {}
        if p.get("tempo_agirlik_uyarlanmis"):
            ek["tempo_agirlik_uyarlanmis"] = p["tempo_agirlik_uyarlanmis"]
        if kal:
            ek["kapasite_kalibre"] = kal
        if ek:
            kota.durum_birlestir(ek)
    if a.json:
        print(json.dumps(p, ensure_ascii=False, indent=2, default=str))
        return 0
    print(f"{'havuz':16s} {'kalan':>6s} {'taban':>6s} {'R(t)':>6s} {'gün':>5s} {'hedef/gün':>10s} {'ρ':>6s} "
          f"{'o·ρ':>6s} durum")
    for x in p["havuzlar"]:
        kalan = "     ?" if x["kalan"] is None else f"{x['kalan']:6.2f}"
        print(f"{x['havuz']:16s} {kalan} {x['taban']:6.2f} {x['R']:6.3f} {x['gun']:5.1f} "
              f"{x['hedef_pp_gun']:9.1f}pp {x['rho']:6.2f} {x['o_rho']:6.2f} {x['durum']}")
    print("SIRA bugün: " + " -> ".join(p["sira"]))
    for n in p["notlar"]:
        print(f"NOT {n}")
    if claude_api.ayar_var_mi(veri):
        print(claude_api.durum_satiri(veri))
    return 0


def k_gizlilik(argv):
    ap = argparse.ArgumentParser(prog="ork gizlilik", description="Kamu/dış havuza gönderim öncesi tarama (değer "
                                 "basılmaz: bulgu türü + satır numarası)")
    ap.add_argument("eylem", choices=["tara"])
    ap.add_argument("--dosya", required=True)
    a = ap.parse_args(argv)
    veri = Veri.yukle()
    gz = veri.kurallar.get("gizlilik") or {}
    sozluk = list(gz.get("ek_sozluk") or []) + araclar.otomatik_sozluk()
    toplam = 0
    for n, satir in enumerate(Path(a.dosya).read_text(encoding="utf-8").splitlines(), 1):
        b = araclar.tara(satir, kisisel=True, sozluk=sozluk, yollar=list(gz.get("yasak_yol") or []),
                         degerler=araclar.anahtar_degerleri(veri)) + araclar.kisi_saglik_tara(satir)
        for tur in sorted({t for t, _ in b}):
            print(f"BULGU satır {n}: {tur}")
            toplam += 1
    print("TEMİZ (kamu/dış havuza gidebilir; 'genel' beyanı yine liderin)" if not toplam else
          f"ENGEL {toplam} bulgu: kamu/dış havuza gönderilmez; kişisel parçayı ayır ya da yeniden yaz")
    return 0 if not toplam else 1


def k_neden(argv):
    ap = argparse.ArgumentParser(prog="ork neden")
    ap.add_argument("hedef")
    ap.add_argument("sinif_ad", type=ad_sade)
    _istek_ekle(ap)
    a = ap.parse_args(argv)
    veri, anlik, durum = _baglam(a)
    ist = _istek(a)
    sef = _sef_coz(a, veri, durum)
    if sef:
        ist["sef"] = sef
    satirlar, _ = secici.neden(a.hedef, a.sinif_ad, veri, anlik, durum, istek=ist)
    print("\n".join(satirlar))
    return 0


def k_alanlar(argv):
    ap = argparse.ArgumentParser(prog="ork alanlar", description="Geçerli alan, alt alan ve sınıf adları")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    s = Veri.yukle().siniflar
    if a.json:
        print(json.dumps({"siniflar": s.get("q"), "alanlar": s.get("alanlar")}, ensure_ascii=False, indent=2))
        return 0
    print("SINIF " + ", ".join(f"{k} (Q{v})" for k, v in sorted((s.get("q") or {}).items(), key=lambda x: x[1])))
    for alan, alts in (s.get("alanlar") or {}).items():
        print(f"{alan:14s} " + ", ".join(alts or []))
    print("genel          (alt alan yok: genel Z)")
    return 0


def k_platform(argv):
    ap = argparse.ArgumentParser(prog="ork platform", description="Yeni platform sinyali kararı (yanlış pozitif "
                                 "yoksayılır; kabul, aday platformun aktifleşme koşullarından biridir: + giriş + "
                                 "otomatik çağrı izni + ücretsiz/abonelik + erişim; kayıt `ork guncelle platform-ekle`)")
    ap.add_argument("eylem", choices=["yoksay", "kabul", "liste"])
    ap.add_argument("id", nargs="?")
    a = ap.parse_args(argv)
    if a.eylem == "liste":
        print(json.dumps(guncelle.platform_kararlari(), ensure_ascii=False))
        return 0
    if not a.id:
        ap.error("platform kimliği gerekli")
    d = guncelle.platform_karari_yaz(a.eylem, a.id)
    print(f"PLATFORM {a.id}: {a.eylem} · yoksay {len(d['yoksay'])}, kabul {len(d['kabul'])}")
    return 0


def k_durum(argv):
    print(kota.soguma_metni(kota.soguma_oku()) or "soğuma yok")
    d = kota.durum_oku()
    print(json.dumps({k: d.get(k) for k in ("sef", "onde", "tercihli", "son_secim", "agy_otomatik_kapali",
                                            "sor_kararlari", "basari")}, ensure_ascii=False, indent=2))
    return 0


def k_yok(argv):
    ap = argparse.ArgumentParser(prog="ork yok", description="Kullanıcı yok kipi (karar e): SOR yanıtsız kalırsa güvenli "
                                 "varsayılan (agy_ret, once_sor_ret) ya da ERTELE; taban, gizlilik dışı gönderim, ek "
                                 "ücret ve yayın asla kendiliğinden onaylanmaz.")
    ap.add_argument("eylem", choices=["ac", "kapat", "durum"])
    ap.add_argument("--saat", type=float, default=12.0, help="kip süresi (varsayılan 12 sa)")
    a = ap.parse_args(argv)
    from datetime import timedelta
    if a.eylem == "durum":
        d = kota.durum_oku()
        print(json.dumps({"kullanici_yok": d.get("kullanici_yok"), "acik": kullanici_yok_mu(d),
                          "sor_kararlari": d.get("sor_kararlari")}, ensure_ascii=False, indent=2))
        return 0
    simdi = secici.simdi_utc()
    kay = {"acik": a.eylem == "ac", "zaman": simdi.isoformat(timespec="seconds"),
           "bitis": (simdi + timedelta(hours=a.saat)).isoformat(timespec="seconds") if a.eylem == "ac" else None}
    kota.durum_birlestir({"kullanici_yok": kay})
    print("KULLANICI YOK kipi " + ("açık, bitiş " + kay["bitis"] if kay["acik"] else "kapalı"))
    return 0


def k_agy_sabitle(argv):
    """agy güncellenince 'değişmemiş ikili' güvencesini yeniden sabitle (ork kesif --agy bunu yapmaz; 2026-11-29 ve 2026-12-11'de
    sürüm 1.5.28'e güncellenince çalıştırma engellendi)."""
    import hashlib
    import shutil
    import subprocess
    ap = argparse.ArgumentParser(prog="ork agy-sabitle", description="agy ikilisinin Authenticode imzasını (Google LLC, "
                                 "Valid) doğrular ve sha256'sını durum.json agy_ikili kaydına yazar. Windows'a özgüdür; "
                                 "imza doğrulanamazsa dokunmaz.")
    ap.add_argument("--kuru", action="store_true", help="yalnız göster, yazma")
    ap.add_argument("--ikili", help="agy.exe yolu (varsayılan: PATH ya da %%LOCALAPPDATA%%\\agy\\bin\\agy.EXE)")
    a = ap.parse_args(argv)
    exe = a.ikili or shutil.which("agy") or os.path.join(os.environ.get("LOCALAPPDATA", ""), "agy", "bin", "agy.EXE")
    if not os.path.isfile(exe):
        print(f"HATA agy ikilisi bulunamadı: {exe}")
        return 3
    if os.name != "nt":
        print("HATA imza doğrulaması yalnız Windows'ta (Authenticode); elle sabitleme için kota.durum_yaz kullan")
        return 3
    yol_ps = exe.replace("'", "''")
    ps51 = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
    r = subprocess.run([ps51, "-NoProfile", "-NonInteractive", "-Command",
                        f"$s=Get-AuthenticodeSignature -LiteralPath '{yol_ps}'; $s.Status; $s.SignerCertificate.Subject"],
                       capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL,
                       env={k: v for k, v in os.environ.items() if k.upper() != "PSMODULEPATH"})   # PS7'den miras modül yolu 5.1'i bozar
    satir = (r.stdout or "").splitlines()
    if len(satir) < 2 or not kesif.agy_imza_gecerli(satir[0], satir[1]):
        print(f"RED imza geçersiz ya da Google LLC değil ({satir[:1]}); sabitlenmedi, agy'yi Codex'e yedekle")
        return 4
    h = hashlib.sha256()
    with open(exe, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    ozet = h.hexdigest()
    eski = (kota.durum_oku().get("agy_ikili") or {}).get("sha256")
    if eski == ozet:
        print("AYNI agy ikilisi zaten sabit")
        return 0
    if a.kuru:
        print(f"KURU yeni sha256 {ozet[:16]} (eski {str(eski)[:16]})")
        return 0
    kota.durum_birlestir({"agy_ikili": {"sha256": ozet, "zaman": secici.simdi_utc().isoformat(timespec="seconds"),
                                        "not": "Google LLC Authenticode geçerli; ork agy-sabitle"}})
    print(f"SABİTLENDİ agy {ozet[:16]} (eski {str(eski)[:16]}), imza Google LLC Valid")
    return 0


def _atlananlar(sonuc):
    out = {}
    for _, neden in sonuc.skipped:
        out[neden] = out.get(neden, 0) + 1
    return out


def k_kontrol(argv):
    argparse.ArgumentParser(prog="ork kontrol", description="Bütün testler, veri denetimi ve temizlik politikası. Model "
                            "çağırmaz; yaklaşık 3 dakika sürer: arka planda ya da en az 300 sn sınırla çalıştır.").parse_args(argv)
    testler = skill_kok() / "tests"
    ortam = {k: os.environ.get(k) for k in ("ORKESTRA_DIR", "ORKESTRA_KISISEL", "ORKESTRA_KOTA_KAYNAGI",
                                                  "ORKESTRA_KOTA_ANLIK")}
    paket = unittest.defaultTestLoader.discover(str(testler), pattern="test_*.py", top_level_dir=str(testler))
    sonuc = unittest.TextTestRunner(verbosity=1).run(paket)
    for k, v in ortam.items():                    # testler durum dizinini geçici klasöre yönlendirir: geri al
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
    for neden, n in sorted(_atlananlar(sonuc).items()):
        print(f"ATLANDI {n} test: {neden}")
    hata = []
    try:
        v = Veri.yukle()
        hata = v.denetle(skill_kok() / "data" / "sema")
        _notlar(v)
        try:                                       # G10: kişisel defter yoksa sessiz; biçim bozuksa kontrol düşmez
            dd = guncelle.defter_denetle(v)
            ds = guncelle.defter_satiri(dd)
        except Exception:
            dd = ds = None
        if ds:
            print(ds)
        if dd and dd.get("tekrar"):                 # aynı Gnn iki satırda: kanıt ve durum karışır
            hata.append("DEFTER kimlik tekrarı: " + ", ".join(dd["tekrar"]))
    except VeriHatasi as e:
        hata = [str(e)]
    for h in hata[:30]:
        print(f"VERİ {h}")
    th = temizle.politika_denetle()                  # kaynak koruma politikası (data/temizlik.json) tutarlı mı
    for h in th[:30]:
        print(f"TEMİZLİK {h}")
    try:
        for u in guncelle.alanlar_bayat():
            print(f"UYARI {u}")
    except Exception as e:                           # noqa: BLE001 (uyarı kontrolü asla düşürmez)
        print(f"UYARI alan tablosu denetlenemedi ({type(e).__name__})")
    try:                                             # Claude API kredisi politikası: yalnız UYARI (çıkış kodunu bozmaz)
        for u in claude_api.denetle(Veri.yukle()):
            print(f"UYARI {u}")
    except Exception as e:                           # noqa: BLE001 (denetim kontrolü asla düşürmez)
        print(f"UYARI claude_api denetimi çalışmadı ({type(e).__name__})")
    return 0 if sonuc.wasSuccessful() and not hata and not th else 1


KOMUTLAR = {"sec": k_sec, "neden": k_neden, "alanlar": k_alanlar, "kota": kota.main, "kesif": kesif.main,
            "guncelle": guncelle.main, "platform": k_platform, "durum": k_durum, "kontrol": k_kontrol,
            "rol": araclar.rol_main, "olc": araclar.olc_main, "brief": araclar.brief_main,
            "ajanlar": araclar.ajanlar_main, "kur": araclar.kur_main, "disa-aktar": araclar.disa_aktar_main,
            "bedava": araclar.bedava_main, "suru": suru.main, "plan": k_plan, "gizlilik": k_gizlilik,
            "devam": devam.main, "yok": k_yok, "temizle": temizle.main, "claude-api": claude_api.main,
            "agy-sabitle": k_agy_sabitle, "kapi": kapi.main, "surum": surum.main}

# Günlük otomatik rotasyonu tetiklemeyen komutlar (kendisi temizlik, test koşusu ya da dosya yazmayan yardımcı)
OTOMATIK_TEMIZLIK_ATLA = {"surum", "temizle", "kontrol", "kur", "disa-aktar", "gizlilik", "alanlar"}


def _otomatik_temizlik(komut):
    """Her komuttan sonra günde bir kez ucuz rotasyon (taze işaret varken ≈0,1 ms). ORKESTRA_OTOMATIK_TEMIZLIK=0 kapatır."""
    if komut in OTOMATIK_TEMIZLIK_ATLA or os.environ.get("ORKESTRA_OTOMATIK_TEMIZLIK") == "0":
        return
    try:
        temizle.otomatik()
    except Exception:
        pass                                          # rotasyon asla komutun sonucunu bozmaz


def main(argv=None):
    utf8_cikti()
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help") or argv[0] not in KOMUTLAR:
        print(__doc__)
        return 0 if (not argv or argv[0] in ("-h", "--help")) else 2
    try:
        kod = KOMUTLAR[argv[0]](argv[1:]) or 0
    except VeriHatasi as e:
        print(f"HATA {e}")
        kod = 3
    _otomatik_temizlik(argv[0])
    return kod


if __name__ == "__main__":
    sys.exit(main())
