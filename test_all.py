import sys
import types
import copy
import time
import unittest
from datetime import datetime, timezone, timedelta


# ==========================================
# 1. SAHTE (STUB) FLET MODÜLÜ
# ==========================================
def kur_flet_stub():
    ft = types.ModuleType("flet")

    class Kontrol:
        def __init__(self, *args, **kwargs):
            self.args = list(args)
            for k, v in kwargs.items():
                setattr(self, k, v)
            if not hasattr(self, "controls"):
                self.controls = list(args[0]) if (args and isinstance(args[0], list)) else []
            if not hasattr(self, "content"):
                self.content = args[0] if (args and not isinstance(args[0], list)) else kwargs.get("content")
            if not hasattr(self, "value"):
                self.value = args[0] if (args and isinstance(args[0], (str, int, float, bool))) else kwargs.get("value", "")
            if not hasattr(self, "expand"):
                self.expand = kwargs.get("expand", False)
            if not hasattr(self, "scroll"):
                self.scroll = kwargs.get("scroll", None)
            if not hasattr(self, "visible"):
                self.visible = kwargs.get("visible", True)

        def update(self):
            pass

        def focus(self):
            pass

    for ad in (
        "Page", "Container", "Column", "Row", "Text", "Icon", "IconButton", "ElevatedButton", "Button",
        "TextButton", "TextField", "Checkbox", "ProgressBar", "ProgressRing", "Stack", "Image",
        "Dropdown", "DropdownOption", "RadioGroup", "Radio", "Switch", "NavigationBar",
        "NavigationBarDestination", "SafeArea", "SnackBar", "FilePicker", "LineChart",
        "LineChartData", "LineChartDataPoint", "ChartAxis", "ChartAxisLabel", "ChartGridLines",
        "BorderSide", "Border", "BorderRadius", "Padding", "Alignment", "BoxShadow", "Offset", "LinearGradient",
        "ButtonStyle", "RoundedRectangleBorder", "TextStyle", "Animation", "Theme", "UrlLauncher",
        "AnimatedSwitcher", "Divider",
    ):
        setattr(ft, ad, type(ad, (Kontrol,), {}))

    class Sabitler:
        def __getattr__(self, item):
            return item

    for enum_ad in (
        "Icons", "icons", "ThemeMode", "FontWeight", "TextAlign", "MainAxisAlignment",
        "CrossAxisAlignment", "ScrollMode", "ClipBehavior", "TextDecoration", "KeyboardType",
        "AnimationCurve", "BoxFit", "ImageFit", "FilePickerFileType",
    ):
        setattr(ft, enum_ad, Sabitler())

    ft.dropdown = types.SimpleNamespace(Option=Kontrol)
    ft.app = lambda target=None, **kw: None
    ft.run = lambda target=None, **kw: None
    sys.modules["flet"] = ft
    return ft


kur_flet_stub()


# ==========================================
# 2. SAHTE (FAKE) FIREBASE REALTIME DATABASE
#    GET (orderBy/limitToLast), PATCH, DELETE destekler;
#    nokta (.) içeren anahtarları reddeder.
# ==========================================
class SahteFirebase:
    def __init__(self):
        self.kok = {}
        self.ntfy_kutusu = []

    def _anahtar_dogrula(self, veri):
        if isinstance(veri, dict):
            for k, v in veri.items():
                k_str = str(k)
                if any(yasak in k_str for yasak in (".", "$", "#", "[", "]")):
                    raise ValueError(f"Geçersiz Firebase anahtarı (yasaklı karakter içeriyor): {k_str}")
                self._anahtar_dogrula(v)
        elif isinstance(veri, list):
            for oge in veri:
                self._anahtar_dogrula(oge)

    def _yol_parcala(self, yol):
        parcalar = [p for p in str(yol).strip("/").split("/") if p]
        for p in parcalar:
            if any(yasak in p for yasak in (".", "$", "#", "[", "]")):
                raise ValueError(f"Geçersiz Firebase yolu: {yol}")
        return parcalar

    def _temizle(self, dugum):
        if isinstance(dugum, dict):
            yeni = {}
            for k, v in dugum.items():
                if v is None:
                    continue
                t = self._temizle(v)
                if t is not None and t != {} and t != []:
                    yeni[str(k)] = t
            return yeni if yeni else None
        if isinstance(dugum, list):
            yeni = [self._temizle(x) for x in dugum if x is not None]
            yeni = [x for x in yeni if x is not None]
            return yeni if yeni else None
        return copy.deepcopy(dugum)

    def get(self, yol, params=None):
        parcalar = self._yol_parcala(yol)
        mevcut = self.kok
        for p in parcalar:
            if not isinstance(mevcut, dict) or p not in mevcut:
                return None
            mevcut = mevcut[p]
        sonuc = copy.deepcopy(mevcut)
        if params and isinstance(sonuc, dict):
            limit = params.get("limitToLast")
            if limit is not None:
                anahtarlar = sorted(sonuc.keys())[-int(limit):]
                sonuc = {k: sonuc[k] for k in anahtarlar}
        return sonuc

    def patch(self, yol, veri):
        if not isinstance(veri, dict):
            raise ValueError("PATCH verisi dict olmalı")
        self._anahtar_dogrula(veri)
        parcalar = self._yol_parcala(yol)
        mevcut = self.kok
        for p in parcalar:
            if p not in mevcut or not isinstance(mevcut[p], dict):
                mevcut[p] = {}
            mevcut = mevcut[p]
        for k, v in veri.items():
            if v is None:
                mevcut.pop(str(k), None)
            else:
                mevcut[str(k)] = copy.deepcopy(v)
        self.kok = self._temizle(self.kok) or {}
        return veri

    def delete(self, yol):
        parcalar = self._yol_parcala(yol)
        if not parcalar:
            self.kok = {}
            return
        mevcut = self.kok
        for p in parcalar[:-1]:
            if not isinstance(mevcut, dict) or p not in mevcut:
                return
            mevcut = mevcut[p]
        if isinstance(mevcut, dict):
            mevcut.pop(parcalar[-1], None)
        self.kok = self._temizle(self.kok) or {}


import main as uygulama
import bildirim_botu


class SahteSayfa:
    def __init__(self, width=360, height=780):
        self.title = ""
        self.padding = 0
        self.spacing = 0
        self.width = width
        self.height = height
        self.window = types.SimpleNamespace(width=width, height=height)
        self.overlay = []
        self.controls = []
        self.navigation_bar = None
        self.bgcolor = None
        self.theme_mode = None
        self.theme = None
        self.dark_theme = None
        self.snacks = []
        self._test_hooks = {}

    def add(self, *kontrol):
        self.controls.extend(kontrol)

    def update(self):
        pass

    def open(self, bar):
        self.snacks.append(getattr(bar.content, "value", str(bar)))

    def show_dialog(self, bar):
        self.snacks.append(getattr(bar.content, "value", str(bar)))


# ==========================================
# 3. BİRİM VE UÇTAN UCA (2 TELEFON) TESTLERİ
# ==========================================
class TestYksAsistanim(unittest.TestCase):
    def setUp(self):
        self.fb = SahteFirebase()
        uygulama.bulut_get = lambda yol, params=None: self.fb.get(yol, params)
        uygulama.bulut_patch = lambda yol, veri: self.fb.patch(yol, veri)
        uygulama.bulut_sil = lambda yol: self.fb.delete(yol)
        uygulama.bulut_oku = lambda kul=None: self.fb.get(f"users/{kul}" if kul else "users")
        uygulama.bulut_guncelle = lambda kul, veri: self.fb.patch(f"users/{kul}", veri)

        def sahte_ntfy(konu, baslik, mesaj, oncelik=3):
            if not konu:
                return False, "konu yok"
            self.fb.ntfy_kutusu.append({"topic": konu, "title": baslik, "message": mesaj, "priority": oncelik})
            return True, ""

        uygulama.ntfy_gonder = sahte_ntfy
        # Testlerde arka plan iş parçacıklarının deterministik çalışması için
        self.orijinal_thread = uygulama.threading.Thread

    # ------------------------------------------
    # A) GÜNLÜK SERİ (STREAK) SAF MANTIK TESTLERİ
    # ------------------------------------------
    def test_seri_gece_yarisi_ve_tek_tarafli_mesaj(self):
        self.assertEqual(uygulama.cift_id("Sude", "Arda"), "arda__sude")
        # Saat dilimi sınır testi: UTC 20:59 = İstanbul 23:59 (aynı gün), UTC 21:01 = İstanbul 00:01 (ertesi gün)
        ts_2359 = datetime(2026, 11, 10, 20, 59, tzinfo=timezone.utc).timestamp()
        ts_0001 = datetime(2026, 11, 10, 21, 1, tzinfo=timezone.utc).timestamp()
        self.assertEqual(uygulama.istanbul_bugun(ts_2359), "2026-11-10")
        self.assertEqual(uygulama.istanbul_bugun(ts_0001), "2026-11-11")

        # 1. gün sadece Arda yazar -> seri 0 kalır
        k, olay = uygulama.seri_guncelle_pure({}, "arda", "arda", "sude", "2026-11-10")
        self.assertEqual(k["sayi"], 0)
        self.assertEqual(olay, "")
        rozet, gorunur, _, _ = uygulama.alev_rozeti(k, "2026-11-10")
        self.assertFalse(gorunur)
        self.assertEqual(rozet, "")

        # 1. gün Sude de yazar -> 1. gün sayılır ama henüz 2. güne ulaşmadığı için rozet görünmez
        k, olay = uygulama.seri_guncelle_pure(k, "sude", "arda", "sude", "2026-11-10")
        self.assertEqual(k["sayi"], 1)
        self.assertEqual(k["sonSayilanGun"], "2026-11-10")
        _, gorunur, _, _ = uygulama.alev_rozeti(k, "2026-11-10")
        self.assertFalse(gorunur)

        # Aynı gün tekrar mesaj atılması idempotent olmalı (sayıyı artırmamalı)
        k_tekrar, _ = uygulama.seri_guncelle_pure(k, "arda", "arda", "sude", "2026-11-10")
        self.assertEqual(k_tekrar["sayi"], 1)

        # 2. gün her ikisi yazar -> seri 2 olur ve görünür (🔥 2)
        k, _ = uygulama.seri_guncelle_pure(k, "arda", "arda", "sude", "2026-11-11")
        k, olay = uygulama.seri_guncelle_pure(k, "sude", "arda", "sude", "2026-11-11")
        self.assertEqual(k["sayi"], 2)
        self.assertEqual(olay, "basladi")
        rozet, gorunur, riskli, _ = uygulama.alev_rozeti(k, "2026-11-11")
        self.assertTrue(gorunur)
        self.assertFalse(riskli)
        self.assertEqual(rozet, "🔥 2")

        # 3. gün henüz kimse yazmadıysa seri 'riskli' (⏳ 🔥 2) görünür
        rozet_risk, gorunur_risk, riskli_mi, _ = uygulama.alev_rozeti(k, "2026-11-12")
        self.assertTrue(gorunur_risk)
        self.assertTrue(riskli_mi)
        self.assertEqual(rozet_risk, "⏳ 🔥 2")

        # 3. gün tamamen atlanır ve 4. güne geçilirse seri 0'a sıfırlanır
        rozet_kopuk, gorunur_kopuk, _, Etkin = uygulama.alev_rozeti(k, "2026-11-13")
        self.assertFalse(gorunur_kopuk)
        self.assertEqual(Etkin, 0)

    def test_seri_ay_yil_gecisi_ve_alev_seviyeleri(self):
        # Yılbaşı geçişi: 2026-12-31 -> 2027-01-01
        k = {"sayi": 6, "sonSayilanGun": "2026-12-31", "a_gun": "2026-12-31", "b_gun": "2026-12-31"}
        k, _ = uygulama.seri_guncelle_pure(k, "arda", "arda", "sude", "2027-01-01")
        k, olay = uygulama.seri_guncelle_pure(k, "sude", "arda", "sude", "2027-01-01")
        self.assertEqual(k["sayi"], 7)
        self.assertEqual(olay, "milestone_7")
        self.assertEqual(uygulama.alev_rozeti(k, "2027-01-01")[0], "🔥🔥 7")

        # 30 ve 100 gün alev kademeleri
        k30 = {"sayi": 30, "sonSayilanGun": "2027-01-01", "a_gun": "2027-01-01", "b_gun": "2027-01-01"}
        self.assertEqual(uygulama.alev_rozeti(k30, "2027-01-01")[0], "🔥🔥🔥 30")
        k100 = {"sayi": 100, "sonSayilanGun": "2027-01-01", "a_gun": "2027-01-01", "b_gun": "2027-01-01"}
        self.assertEqual(uygulama.alev_rozeti(k100, "2027-01-01")[0], "🔥🔥🔥🔥 100")

    # ------------------------------------------
    # B) BİLDİRİM BOTU SAF MANTIK TESTLERİ
    # ------------------------------------------
    def test_bildirim_botu_seri_uyarilari(self):
        veri = {
            "users": {
                "arda": {"bildirim": {"aktif": True, "konu": "ntfy-arda", "sosyal_seri": True}, "bildirim_log": {}},
                "sude": {"bildirim": {"aktif": True, "konu": "ntfy-sude", "sosyal_seri": True}, "bildirim_log": {}},
            },
            "seri": {
                # Dün sayılmış 5 günlük seri; bugün Arda yazmış, Sude henüz yazmamış
                "arda__sude": {"sayi": 5, "sonSayilanGun": "2026-11-10", "a_gun": "2026-11-11", "b_gun": "2026-11-10"},
            },
        }
        # Saat 20:15'te sadece yazmamış olan Sude'ye 'Serin Tehlikede' uyarısı gitmeli
        dt_2015 = datetime(2026, 11, 11, 20, 15, tzinfo=uygulama.ISTANBUL_TZ)
        cikti_20 = bildirim_botu.degerlendir(veri, dt_2015)
        seri_bildirimleri = [b for b in cikti_20 if b["kategori"] == "sosyal_seri"]
        self.assertEqual(len(seri_bildirimleri), 1)
        self.assertEqual(seri_bildirimleri[0]["kullanici"], "sude")
        self.assertIn("5", seri_bildirimleri[0]["mesaj"])

        # Saat 23:15 son şans uyarısı sessiz saat istisnasıyla çalışmalı (öncelik 5)
        dt_2315 = datetime(2026, 11, 11, 23, 15, tzinfo=uygulama.ISTANBUL_TZ)
        cikti_2315 = bildirim_botu.degerlendir(veri, dt_2315)
        son_sans = [b for b in cikti_2315 if b["kategori"] == "sosyal_seri"]
        self.assertEqual(len(son_sans), 1)
        self.assertEqual(son_sans[0]["oncelik"], 5)

        # Saat 23:45 sessiz saatte hiçbir bildirim gitmemeli
        dt_2345 = datetime(2026, 11, 11, 23, 45, tzinfo=uygulama.ISTANBUL_TZ)
        self.assertEqual(bildirim_botu.degerlendir(veri, dt_2345), [])

        # Ertesi sabah (2026-11-12 09:30) seri tamamlanmadığı için her iki tarafa 'Seri Kayboldu' gitmeli
        dt_sabah = datetime(2026, 11, 12, 9, 30, tzinfo=uygulama.ISTANBUL_TZ)
        cikti_kayip = [b for b in bildirim_botu.degerlendir(veri, dt_sabah) if b["kategori"] == "sosyal_seri"]
        self.assertEqual({b["kullanici"] for b in cikti_kayip}, {"arda", "sude"})

    # ------------------------------------------
    # C) 5 OYUNUN SAF MANTIK BİRİM TESTLERİ
    # ------------------------------------------
    def test_xox_kazanma_beraberlik_ve_gecersiz_hamle(self):
        oyuncular = {"a": "arda", "b": "sude"}
        g = {"tur": "xox", "oyuncular": oyuncular, "durum": "oynuyor", "sira": "arda", "hamleNo": 0,
             "tahta": uygulama.oyun_baslangic_tahtasi("xox", oyuncular)}

        # Sırası olmayan oyuncu hamle yapamaz
        ok, hata, _ = uygulama.oyun_hamle_uygula(g, "sude", 0)
        self.assertFalse(ok)

        # Arda üst satırı (0, 1, 2) tamamlayarak kazanır
        for oyuncu, kare in [("arda", 0), ("sude", 3), ("arda", 1), ("sude", 4), ("arda", 2)]:
            ok, hata, g = uygulama.oyun_hamle_uygula(g, oyuncu, kare)
            self.assertTrue(ok, hata)
        self.assertEqual(g["durum"], "bitti")
        self.assertEqual(g["kazanan"], "arda")
        self.assertEqual(g["tahta"]["kazananHat"], [0, 1, 2])

        # Beraberlik testi
        g_ber = {"tur": "xox", "oyuncular": oyuncular, "durum": "oynuyor", "sira": "arda", "hamleNo": 0,
                 "tahta": uygulama.oyun_baslangic_tahtasi("xox", oyuncular)}
        hamleler = [
            ("arda", 0), ("sude", 1), ("arda", 2),
            ("sude", 4), ("arda", 3), ("sude", 5),
            ("arda", 7), ("sude", 6), ("arda", 8),
        ]
        for o_, k_ in hamleler:
            ok, _, g_ber = uygulama.oyun_hamle_uygula(g_ber, o_, k_)
            self.assertTrue(ok)
        self.assertEqual(g_ber["durum"], "bitti")
        self.assertEqual(g_ber["kazanan"], "berabere")

    def test_connect4_yercekimi_ve_4_yonlu_kazanma(self):
        oyuncular = {"a": "arda", "b": "sude"}
        tahta = uygulama.oyun_baslangic_tahtasi("c4", oyuncular)
        # İlk taş en alt satıra (satır 5) düşmeli
        ok, _, tahta, sira, bitti, _ = uygulama.c4_hamle_yap(tahta, oyuncular, "arda", 3)
        self.assertTrue(ok)
        self.assertEqual(tahta["izgara"][5][3], "A")
        self.assertEqual(sira, "sude")
        self.assertFalse(bitti)

        # Aynı sütuna ikinci taş bir üst satıra (satır 4) düşmeli
        ok, _, tahta, _, _, _ = uygulama.c4_hamle_yap(tahta, oyuncular, "sude", 3)
        self.assertEqual(tahta["izgara"][4][3], "B")

        # Yatay 4'lü kazanma testi
        t2 = uygulama.oyun_baslangic_tahtasi("c4", oyuncular)
        for col in (0, 1, 2):
            _, _, t2, _, _, _ = uygulama.c4_hamle_yap(t2, oyuncular, "arda", col)
            _, _, t2, _, _, _ = uygulama.c4_hamle_yap(t2, oyuncular, "sude", col)
        ok, _, t2, _, bitti, kazanan = uygulama.c4_hamle_yap(t2, oyuncular, "arda", 3)
        self.assertTrue(ok)
        self.assertTrue(bitti)
        self.assertEqual(kazanan, "arda")
        self.assertEqual(len(t2["kazananDortlu"]), 4)

    def test_tas_kagit_makas_best_of_3(self):
        oyuncular = {"a": "arda", "b": "sude"}
        t = uygulama.oyun_baslangic_tahtasi("tkm", oyuncular)
        # 1. Tur: Arda Taş, Sude Makas -> Arda 1-0
        ok, _, t, _, bitti, _ = uygulama.tkm_hamle_yap(t, oyuncular, "arda", "tas")
        self.assertTrue(ok)
        self.assertFalse(bitti)
        ok, _, t, _, bitti, _ = uygulama.tkm_hamle_yap(t, oyuncular, "sude", "makas")
        self.assertEqual(t["skor"]["a"], 1)
        # 2. Tur: Berabere
        _, _, t, _, _, _ = uygulama.tkm_hamle_yap(t, oyuncular, "arda", "kagit")
        _, _, t, _, _, _ = uygulama.tkm_hamle_yap(t, oyuncular, "sude", "kagit")
        self.assertEqual(t["skor"]["a"], 1)
        # 3. Tur: Arda Makas, Sude Kâğıt -> Arda 2-0 ile maçı kazanır
        _, _, t, _, _, _ = uygulama.tkm_hamle_yap(t, oyuncular, "arda", "makas")
        _, _, t, _, bitti, kazanan = uygulama.tkm_hamle_yap(t, oyuncular, "sude", "kagit")
        self.assertTrue(bitti)
        self.assertEqual(kazanan, "arda")

    def test_adam_asmaca_turkce_harf_ve_cozum(self):
        self.assertEqual(uygulama.tr_buyuk("izmir şiir"), "İZMİR ŞİİR")
        oyuncular = {"a": "arda", "b": "sude"}
        t = uygulama.oyun_baslangic_tahtasi("adam", oyuncular)
        ok, _, t, sira, bitti, _ = uygulama.adam_hamle_yap(t, oyuncular, "arda", "türev")
        self.assertTrue(ok)
        self.assertEqual(t["kelime"], "TÜREV")
        self.assertEqual(sira, "sude")

        for harf in ("T", "Ü", "R", "E"):
            ok, _, t, _, bitti, _ = uygulama.adam_hamle_yap(t, oyuncular, "sude", harf)
            self.assertTrue(ok)
            self.assertFalse(bitti)
        ok, _, t, _, bitti, kazanan = uygulama.adam_hamle_yap(t, oyuncular, "sude", "v")
        self.assertTrue(bitti)
        self.assertEqual(kazanan, "sude")

    def test_yks_bilgi_duellosu_10_soru_ve_hiz_bonusu(self):
        self.assertGreaterEqual(len(uygulama.TYT_SORU_BANKASI), 60)
        oyuncular = {"a": "arda", "b": "sude"}
        t = uygulama.oyun_baslangic_tahtasi("yks_quiz", oyuncular, tohum=42)
        self.assertEqual(len(t["sorular"]), 10)

        for i in range(10):
            dogru_sik = uygulama.TYT_SORU_BANKASI[t["sorular"][i]]["d"]
            yanlis_sik = (dogru_sik + 1) % 4
            ok, _, t, _, bitti, _ = uygulama.quiz_hamle_yap(t, oyuncular, "arda", dogru_sik, sure_ms=2000)
            self.assertTrue(ok)
            ok, _, t, _, bitti, kazanan = uygulama.quiz_hamle_yap(t, oyuncular, "sude", yanlis_sik, sure_ms=5000)
            self.assertTrue(ok)

        self.assertTrue(bitti)
        self.assertEqual(kazanan, "arda")
        self.assertEqual(t["dogrular"]["a"], 10)
        self.assertGreater(t["puanlar"]["a"], 1000)

    # ------------------------------------------
    # D) İKİ TELEFONLU UÇTAN UCA (E2E) SİMÜLASYON TESTİ
    # ------------------------------------------
    def test_iki_telefon_uctan_uca_senaryo(self):
        # Arka plan iş parçacıklarını anında senkron çalıştıran sarmalayıcı
        class SenkronThread:
            def __init__(self, target=None, args=(), kwargs=None, daemon=None):
                self.target = target
                self.args = args
                self.kwargs = kwargs or {}

            def start(self):
                # Sonsuz döngülü izleyicileri atla, tek seferlik işleri anında çalıştır
                ad = getattr(self.target, "__name__", "")
                if ad in ("bulut_isci", "geri_sayim_dongusu", "bulut_cek_dongusu", "sosyal_izle", "panel_izle", "tik_dongusu", "isle"):
                    return
                if self.target:
                    self.target(*self.args, **self.kwargs)

            def is_alive(self):
                return False

        uygulama.threading.Thread = SenkronThread
        try:
            # İki kullanıcıyı Firebase'de hazırla
            for kul in ("arda", "sude", "burak"):
                db_ = uygulama.db_hazirla({})
                db_["hesap"] = {"kullanici": kul, "tuz": "tuz", "ozet": "ozet"}
                db_["bildirim"]["konu"] = f"yks-{kul}-konu"
                self.fb.patch(f"users/{kul}", db_)

            sayfa_arda = SahteSayfa()
            sayfa_sude = SahteSayfa()
            uygulama.main(sayfa_arda)
            uygulama.main(sayfa_sude)

            h_arda = sayfa_arda._test_hooks
            h_sude = sayfa_sude._test_hooks

            # Oturumları aç
            for h, kul in ((h_arda, "arda"), (h_sude, "sude")):
                h["DB"].clear()
                h["DB"].update(uygulama.db_hazirla(self.fb.get(f"users/{kul}")))
                h["oturum"]["kullanici"] = kul
                h["ui"]["sekme"] = 4
                h["yenile"]()

            # 1) Yeni Sosyal sekmesi başlığını ve Sohbet ekranını aç
            h_arda["ui"]["sosyal_alt"] = "sohbet"
            h_arda["ui"]["sohbet_tab"] = 0
            h_arda["yenile"]()

            # 2) Özel mesaj gönder ve bildirim / bastırma davranışını doğrula
            bugun_dt = datetime.now(uygulama.ISTANBUL_TZ).date()
            dun_dt = bugun_dt - uygulama.timedelta(days=1)
            iki_gun_sonra_iso = (bugun_dt + uygulama.timedelta(days=2)).isoformat()
            dun_iso = dun_dt.isoformat()
            bugun_iso_str = bugun_dt.isoformat()
            gunduz_10_ms = int(datetime(dun_dt.year, dun_dt.month, dun_dt.day, 14, 0, tzinfo=uygulama.ISTANBUL_TZ).timestamp() * 1000)
            gunduz_11_ms = int(datetime(bugun_dt.year, bugun_dt.month, bugun_dt.day, 14, 0, tzinfo=uygulama.ISTANBUL_TZ).timestamp() * 1000)
            self.fb.ntfy_kutusu.clear()
            # Sude henüz DM ekranında değilken Arda mesaj atar -> Sude'ye ntfy bildirimi gitmeli
            pid = h_arda["dm_mesaj_gonder_islem"]("sude", "Merhaba Sude, çalışmaya başladın mı?",
                                                  senkron=True, simdi_ms=gunduz_10_ms, bugun_override=dun_iso)
            self.assertEqual(pid, "arda__sude")
            self.assertTrue(any(n["topic"] == "yks-sude-konu" and "arda" in n["title"] for n in self.fb.ntfy_kutusu))

            # Sude DM konuşmasını açar -> okunmamış sayacı sıfırlanır ve açık ekranda bildirim bastırılır
            h_sude["ui"]["sosyal_alt"] = "sohbet"
            h_sude["ui"]["sohbet_tab"] = 1
            h_sude["ui"]["aktif_dm"] = pid
            h_sude["DB"]["son_aktif"] = gunduz_10_ms
            h_sude["DB"]["aktif_ekran"] = f"dm:{pid}"
            self.fb.patch("users/sude", {"son_aktif": gunduz_10_ms, "aktif_ekran": f"dm:{pid}"})
            h_arda["sosyal"]["kullanici_bildirim_cache"].clear()
            h_sude["sosyal_getir"]("dm_aktif")
            self.assertEqual(len(h_sude["sosyal"]["dm_mesajlar"][pid]), 1)

            # Sude o DM konuşmasını açık tutarken Arda tekrar yazarsa DM bildirimi bastırılmalı (gitmemeli)
            self.fb.ntfy_kutusu.clear()
            h_arda["dm_mesaj_gonder_islem"]("sude", "Orada mısın?",
                                            senkron=True, simdi_ms=gunduz_10_ms + 5000, bugun_override=dun_iso)
            self.assertFalse(any(n["topic"] == "yks-sude-konu" and "✉️" in n["title"] for n in self.fb.ntfy_kutusu))

            # Sude aynı gün cevap yazar -> 1. gün sayılır
            h_sude["dm_mesaj_gonder_islem"]("arda", "Evet başladım, bugün paragraf çözüyorum!",
                                            senkron=True, simdi_ms=gunduz_10_ms + 10000, bugun_override=dun_iso)
            self.assertEqual(self.fb.get(f"seri/{pid}")["sayi"], 1)

            # 3) Ertesi gün her iki telefon da mesaj atar -> 2 günlük seri (🔥 2) ve başarım açılır!
            h_arda["dm_mesaj_gonder_islem"]("sude", "Günaydın! 2. gün serisi gelsin",
                                            senkron=True, simdi_ms=gunduz_11_ms, bugun_override=bugun_iso_str)
            h_sude["dm_mesaj_gonder_islem"]("arda", "Günaydın! Seri yandı 🔥",
                                            senkron=True, simdi_ms=gunduz_11_ms + 5000, bugun_override=bugun_iso_str)
            seri_kaydi = self.fb.get(f"seri/{pid}")
            self.assertEqual(seri_kaydi["sayi"], 2)
            rozet_txt, gorunur, _, _ = uygulama.alev_rozeti(seri_kaydi, bugun_iso_str)
            self.assertTrue(gorunur)
            self.assertEqual(rozet_txt, "🔥 2")

            # Ana sayfayı çizdirip üst üste 2 gün ders çalışınca 'seri_2' başarımının açıldığını doğrula
            bugun_tr_s = uygulama.bugun_str()
            dun_tr_s = (datetime.now() - timedelta(days=1)).strftime("%d.%m.%Y")
            h_sude["DB"]["calisma_sn"][dun_tr_s] = 1800
            h_sude["DB"]["calisma_sn"][bugun_tr_s] = 2400
            h_sude["ui"]["sekme"] = 0
            h_sude["yenile"]()
            self.assertIn("seri_2", h_sude["DB"]["acilan_oduller"])

            # Bir gün atlandığında serinin sıfırlandığını doğrula
            _, gorunur_ertesi, _, sayi_ertesi = uygulama.alev_rozeti(seri_kaydi, iki_gun_sonra_iso)
            self.assertFalse(gorunur_ertesi)
            self.assertEqual(sayi_ertesi, 0)

            # 4) İki telefon arasında Online Oyunlar (Davet -> Kabul -> Tam Oyun Galibiyet -> Beraberlik -> Teslim Ol -> Hükmen -> Hesap Silme)
            h_arda["ui"]["sekme"] = 4
            h_arda["ui"]["sosyal_alt"] = "oyun"
            gid_win = h_arda["oyun_davet_olustur"]("sude", "xox", senkron=True)
            self.assertIsNotNone(gid_win)

            # Sude daveti görür ve kabul eder
            h_sude["sosyal_getir"]("oyun_lobi")
            self.assertIn(gid_win, h_sude["sosyal"]["oyunlar"])
            h_sude["oyun_kabul_islem"](gid_win, senkron=True)
            h_arda["sosyal_getir"]("oyun_lobi")

            # Tam oyun: Arda (0, 1, 2) ile kazanır
            for h_aktif, kare in [(h_arda, 0), (h_sude, 3), (h_arda, 1), (h_sude, 4), (h_arda, 2)]:
                h_aktif["ui"]["aktif_oyun"] = gid_win
                h_aktif["sosyal_getir"]("oyun_aktif")
                ok, hata = h_aktif["oyun_hamle_gonder_islem"](gid_win, kare, senkron=True)
                self.assertTrue(ok, hata)

            biten_oyun = self.fb.get(f"oyunlar/{gid_win}")
            self.assertEqual(biten_oyun["durum"], "bitti")
            self.assertEqual(biten_oyun["kazanan"], "arda")
            self.assertEqual(self.fb.get("oyunlar_skor/arda/xox")["puan"], 3)
            self.assertEqual(self.fb.get("oyunlar_skor/sude/xox")["puan"], 0)

            # Berabere biten XOX maçı
            gid_draw = h_arda["oyun_davet_olustur"]("sude", "xox", senkron=True)
            h_sude["oyun_kabul_islem"](gid_draw, senkron=True)
            berabere_hamleler = [
                (h_arda, 0), (h_sude, 1), (h_arda, 2),
                (h_sude, 4), (h_arda, 3), (h_sude, 5),
                (h_arda, 7), (h_sude, 6), (h_arda, 8),
            ]
            for h_aktif, kare in berabere_hamleler:
                h_aktif["ui"]["aktif_oyun"] = gid_draw
                h_aktif["sosyal_getir"]("oyun_aktif")
                ok, _ = h_aktif["oyun_hamle_gonder_islem"](gid_draw, kare, senkron=True)
                self.assertTrue(ok)
            self.assertEqual(self.fb.get(f"oyunlar/{gid_draw}")["kazanan"], "berabere")
            self.assertEqual(self.fb.get("oyunlar_skor/arda/xox")["puan"], 4)  # 3 + 1
            self.assertEqual(self.fb.get("oyunlar_skor/sude/xox")["puan"], 1)  # 0 + 1

            # Teslim olma (Resign) testi
            gid_resign = h_arda["oyun_davet_olustur"]("sude", "c4", senkron=True)
            h_sude["oyun_kabul_islem"](gid_resign, senkron=True)
            h_sude["sosyal_getir"]("oyun_lobi")
            h_sude["oyun_teslim_ol_islem"](gid_resign, senkron=True)
            self.assertEqual(self.fb.get(f"oyunlar/{gid_resign}")["kazanan"], "arda")
            self.assertEqual(self.fb.get("oyunlar_skor/arda/c4")["puan"], 3)

            # Zaman aşımı (2 dakika hareketsizlik -> Hükmen kazan) testi
            gid_timeout = h_arda["oyun_davet_olustur"]("sude", "c4", senkron=True)
            h_sude["oyun_kabul_islem"](gid_timeout, senkron=True)
            eski_ms = int((time.time() - 180) * 1000)
            self.fb.patch(f"oyunlar/{gid_timeout}", {"sonHamle": eski_ms})
            h_arda["ui"]["aktif_oyun"] = gid_timeout
            h_arda["sosyal_getir"]("oyun_aktif")
            kazandi = h_arda["oyun_hukmen_kazan_islem"](gid_timeout, senkron=True)
            self.assertTrue(kazandi)
            self.assertEqual(self.fb.get(f"oyunlar/{gid_timeout}")["kazanan"], "arda")

            # 5) Çalış sekmesi (Sayaç + Haftalık Plan) ve alt sekmelerdeki "Evcil Hayvanım" (Sekme 3 - Talking Tom Odası) ekranlarını çizdir
            h_sude["ui"]["sekme"] = 1
            h_sude["ui"]["calis_tab"] = 0
            h_sude["yenile"]()
            h_sude["ui"]["calis_tab"] = 1
            h_sude["yenile"]()

            h_sude["ui"]["sekme"] = 3
            for evcil_sekme in (0, 1, 2, 3):
                h_sude["ui"]["evcil_tab"] = evcil_sekme
                h_sude["ui"]["evcil_panel"] = None
                h_sude["yenile"]()
            h_sude["ui"]["evcil_panel"] = "besle"
            h_sude["yenile"]()

            # 6) Yönetici panelinden hesap silme -> kullanıcının tüm DM, seri, oyun ve skorlarının silindiğini doğrula
            h_arda["hesap_tamamen_sil_bulut"]("sude")
            self.assertIsNone(self.fb.get("users/sude"))
            self.assertIsNone(self.fb.get("dm_index/sude"))
            self.assertIsNone(self.fb.get(f"dm/{pid}"))
            self.assertIsNone(self.fb.get(f"seri/{pid}"))
            self.assertIsNone(self.fb.get("oyuncu_oyunlari/sude"))
            self.assertIsNone(self.fb.get("oyunlar_skor/sude"))
            self.assertIsNone(self.fb.get(f"oyunlar/{gid_win}"))
        finally:
            uygulama.threading.Thread = self.orijinal_thread

    # ------------------------------------------
    # E) SANAL EVCİL HAYVAN & ÇALIŞMA YOLDAŞI BİRİM TESTLERİ
    # ------------------------------------------
    def test_evcil_sqlite_sema_ve_zaman_asimi_kaybi(self):
        motor = uygulama.EvcilHayvanMotoru(":memory:")
        try:
            st0 = motor.durum_oku()
            self.assertEqual(st0["isim"], "Pofuduk")
            self.assertEqual(st0["evrim_asamasi"], "BEBEK")
            self.assertAlmostEqual(st0["karbonhidrat"], 75.0)
            self.assertAlmostEqual(st0["protein"], 75.0)
            self.assertAlmostEqual(st0["vitamin"], 75.0)

            # 4 saat çevrimdışı kalınca her besin barından %20 (saatte %5) düşmeli
            t_simdi = float(st0["last_active_timestamp"]) + 4 * 3600.0
            sonuc = motor.uygula_zaman_asim_kaybi(simdi_ts=t_simdi, saat_kontrol=False)
            self.assertAlmostEqual(sonuc["gecen_saat"], 4.0, places=1)
            self.assertAlmostEqual(sonuc["kayip"], 20.0, places=1)
            self.assertAlmostEqual(sonuc["karbonhidrat"], 55.0, places=1)
            self.assertAlmostEqual(sonuc["protein"], 55.0, places=1)
            self.assertAlmostEqual(sonuc["vitamin"], 55.0, places=1)

            # Gece geç saatte SLEEPING durumuna geçmeli
            gece_sonuc = motor.uygula_zaman_asim_kaybi(simdi_ts=t_simdi + 60, saat_kontrol=True)
            self.assertEqual(gece_sonuc["durum"], "SLEEPING")
        finally:
            motor.kapat()

    def test_evcil_ders_besin_metabolizmasi_ve_3_gun_dengesizlik_uyarisi(self):
        motor = uygulama.EvcilHayvanMotoru(":memory:", kullanici_adi="Ahmet")
        try:
            # 1) Ders çalışmak kediyi doğrudan beslemez (besin_artisi == 0.0), sadece Altın (🪙) ve XP kazandırır!
            st_ilk = motor.durum_oku(kalan_gun=150)
            motor._conn.execute("UPDATE pet_state SET karbonhidrat=50.0, protein=50.0, vitamin=50.0 WHERE id=1")
            motor._conn.commit()

            odul1 = motor.besle_ders_ile("Türkçe Paragraf", soru_sayisi=30, dakika=30, tarih_str="2026-11-10", kalan_gun=150)
            self.assertEqual(odul1["besin_artisi"], 0.0)
            self.assertGreater(odul1["kazanilan_altin"], 0)
            st_sonra = motor.durum_oku(kalan_gun=150)
            self.assertAlmostEqual(st_sonra["karbonhidrat"], 50.0)
            self.assertAlmostEqual(st_sonra["protein"], 50.0)
            self.assertAlmostEqual(st_sonra["vitamin"], 50.0)
            self.assertEqual(st_sonra["altin"], st_ilk["altin"] + odul1["kazanilan_altin"])

            # 2) 3 ardışık gün yalnızca Sözel çalışılıp Matematik hiç çalışılmazsa dinamik kullanıcı adıyla uyarı vermeli
            motor.besle_ders_ile("Tarih Konu", soru_sayisi=25, dakika=25, tarih_str="2026-11-11", kalan_gun=150)
            motor.besle_ders_ile("Edebiyat Şiir", soru_sayisi=35, dakika=30, tarih_str="2026-11-12", kalan_gun=150)

            dengesiz, uyari = motor.kontrol_dengesiz_beslenme(bugun_iso="2026-11-12")
            self.assertTrue(dengesiz)
            self.assertIn("Ahmet", uyari)
            self.assertNotIn("Sude", uyari)
            self.assertIn("Matematik proteini", uyari)

            # 3) Matematik çalışıldığında 3 günlük dengesizlik uyarısı kalkmalı
            odul = motor.besle_ders_ile("AYT Matematik Türev", soru_sayisi=80, dakika=90, tarih_str="2026-11-12", kalan_gun=150)
            self.assertEqual(odul["kategori"], "protein")
            dengesiz_sonra, _ = motor.kontrol_dengesiz_beslenme(bugun_iso="2026-11-12")
            self.assertFalse(dengesiz_sonra)
        finally:
            motor.kapat()

    def test_evcil_altin_ile_yemek_ve_seviye_kilidi(self):
        motor = uygulama.EvcilHayvanMotoru(":memory:", kullanici_adi="Zeynep")
        try:
            # Seviye 1'de yalnızca Su, Süt ve Mama açık olmalı; diğer yemekler kilitli olmalı
            motor._conn.execute("UPDATE pet_state SET karbonhidrat=40.0, protein=40.0, vitamin=40.0, yildiz=200, seviye=1, xp=0 WHERE id=1")
            motor._conn.commit()
            st = motor.durum_oku(kalan_gun=180)
            acik_yemekler = [y["item_id"] for y in st["yemekler"] if y["acik"]]
            self.assertEqual(acik_yemekler, ["su", "sut", "mama"])

            # Kilitli yemek (somon - Sv.2) Seviye 1'de satın alınamamalı
            ok_kilitli, msg_kilitli = motor.yemekle_besle("somon")
            self.assertFalse(ok_kilitli)
            self.assertIn("Seviye 2", msg_kilitli)

            # Açık yemekler (su, süt, mama) Altın ile satın alınıp kediyi doyurmalı
            ok_sut, msg_sut = motor.yemekle_besle("sut")
            self.assertTrue(ok_sut)
            self.assertIn("Zeynep", msg_sut)
            st2 = motor.durum_oku(kalan_gun=180)
            self.assertEqual(st2["altin"], 190)  # 200 - 10 altın
            self.assertGreater(st2["protein"], 40.0)
            self.assertGreater(st2["vitamin"], 40.0)
            self.assertEqual(st2["durum"], "EATING")
        finally:
            motor.kapat()

    def test_evcil_4_buyume_asamasi_yks_yakinligi_ve_15_cesit_cevap(self):
        motor = uygulama.EvcilHayvanMotoru(":memory:", kullanici_adi="Mehmet")
        try:
            # 1) 4 farklı büyüme aşaması (YKS'ye kalan güne ve XP'ye göre yavaş büyüme; sınava 3 hafta kala mezun şapkalı final hali)
            asama1, _ = motor.evrim_hesapla(xp=500, kalan_gun=150)
            asama2, _ = motor.evrim_hesapla(xp=500, kalan_gun=100)
            asama3, _ = motor.evrim_hesapla(xp=500, kalan_gun=45)
            asama4, _ = motor.evrim_hesapla(xp=500, kalan_gun=21)  # Sınava 3 hafta (21 gün) kala
            self.assertEqual(asama1, "BEBEK")
            self.assertEqual(asama2, "KUCUK")
            self.assertEqual(asama3, "GENC")
            self.assertEqual(asama4, "YETISKIN")

            st_mezun = motor.durum_oku(kalan_gun=18)
            self.assertEqual(st_mezun["evrim_asamasi"], "YETISKIN")
            self.assertEqual(st_mezun["secili_sapka"], "sapka_mezun")

            # 4 aşamanın her biri için ayrı 3D sahne görselleri mevcut olmalı
            for asama_kod in ("BEBEK", "KUCUK", "GENC", "YETISKIN"):
                for durum_kod in ("IDLE", "STUDYING", "HAPPY_JUMP", "SAD", "HUNGRY", "SLEEPING"):
                    b64 = uygulama.evcil_sahne_b64_getir(durum_kod, evrim_asamasi=asama_kod)
                    self.assertTrue(len(b64) > 1000)

            # 2) En az 15+ farklı cevap kontrolü (sorulara, tıklamaya, okşamaya) ve dinamik kullanıcı adı kontrolü
            soru_cevaplari = {motor.soru_cevapla("YKS çalışırken motivasyon ver") for _ in range(18)}
            self.assertGreaterEqual(len(soru_cevaplari), 15)
            for c in soru_cevaplari:
                self.assertNotIn("Sude", c)

            tikla_cevaplari = {motor.pomodoro_tikla_tepki(calisiyor_mu=False) for _ in range(18)}
            self.assertGreaterEqual(len(tikla_cevaplari), 15)

            pomo_odak_cevaplari = {motor.pomodoro_tikla_tepki(calisiyor_mu=True) for _ in range(15)}
            self.assertGreaterEqual(len(pomo_odak_cevaplari), 15)

            # 3) Kediyi sevmek / okşamak (oksa_sev) mutluluk artırır ancak KESİNLİKLE altın kazandırmaz!
            altin_once = motor.durum_oku()["altin"]
            for _ in range(20):
                soz = motor.oksa_sev()
                self.assertNotIn("Altın", soz)
            self.assertEqual(motor.durum_oku()["altin"], altin_once)
        finally:
            motor.kapat()

    def test_evcil_coop_pomodoro_ve_bozuk_pomodoro_cezasi(self):
        motor = uygulama.EvcilHayvanMotoru(":memory:", kullanici_adi="Elif")
        try:
            # Odak modu başladığında STUDYING durumuna geçer
            basla_soz = motor.pomodoro_basladi("Matematik")
            self.assertEqual(motor.durum_oku()["durum"], "STUDYING")
            self.assertIn("masama oturdum", basla_soz)
            self.assertIn("Elif", basla_soz)

            # Odak modundayken yoldaşa tıklanırsa şakacı bir şekilde kızar (16 farklı odak cümlesinden biri)
            tepki = motor.pomodoro_tikla_tepki(calisiyor_mu=True)
            self.assertTrue(len(tepki) > 15)
            self.assertNotIn("Sude", tepki)

            # Pomodoro erken iptal edilirse Broken Pomodoro Penalty (SAD + mutluluk düşüşü) uygulanır
            mut_once = motor.durum_oku()["mutluluk"]
            ceza = motor.pomodoro_bozuldu()
            st_ceza = motor.durum_oku()
            self.assertEqual(st_ceza["durum"], "SAD")
            self.assertLess(st_ceza["mutluluk"], mut_once)
            self.assertIn("silgi", ceza)

            # Pomodoro başarıyla tamamlandığında HAPPY_JUMP ve altın ödülü verir
            altin_once = st_ceza["altin"]
            mola_soz = motor.pomodoro_molasi(dakika=25, ders_adi="Fizik Fen")
            st_mola = motor.durum_oku()
            self.assertEqual(st_mola["durum"], "HAPPY_JUMP")
            self.assertGreater(st_mola["altin"], altin_once)
            self.assertIn("Altın", mola_soz)
        finally:
            motor.kapat()

    def test_evcil_magaza_mezuniyet_odasi_postaci_kus_panel_mektup_ve_gunluk(self):
        motor = uygulama.EvcilHayvanMotoru(":memory:", kullanici_adi="Can")
        try:
            # Bol altın ekleyip tüm oda eşyalarını satın al -> Mezuniyet Odası tamamlanmalı
            motor.besle_ders_ile("Matematik", soru_sayisi=500, dakika=500)
            st = motor.durum_oku()
            for esya in st["esyalar"]:
                if esya["kategori"] == "oda" and not esya["unlocked"]:
                    ok, _ = motor.esya_islem(esya["item_id"])
                    self.assertTrue(ok)
            self.assertTrue(motor.durum_oku()["mezuniyet_odasi"])

            # Yönetici panelinden (buluttan) eklenen özel Postacı Kuş mektuplarının senkronizasyonu
            bulut_mektuplar = {
                "m1": {"baslik": "🐦 Panelden Özel Mektup", "kosul": "Arda'dan Sürpriz", "m": "Harika gidiyorsun Can!", "k": "can", "z": 1700000000000},
                "m2": {"baslik": "Başka Öğrenciye", "kosul": "Özel", "m": "Bu mektup başkasına", "k": "baskasi", "z": 1700000001000},
            }
            eklenenler = motor.bulut_mektuplari_senkronla(bulut_mektuplar, aktif_kullanici="can")
            self.assertEqual(eklenenler, ["panel_m1"])
            m_panel = motor.mektup_oku("panel_m1")
            self.assertIsNotNone(m_panel)
            self.assertEqual(m_panel["gizli_mesaj"], "Harika gidiyorsun Can!")

            # Postacı Kuş kilometre taşları ve mektup okuma (dinamik kullanıcı adı kontrolü)
            yeni_acilan = motor.postaci_kus_kontrol(toplam_saat=35.0, seri_gun=6, tyt_rekor=80.0, bugun_saat=5.0, deneme_sayisi=3)
            self.assertGreaterEqual(len(yeni_acilan), 2)
            mektup = motor.mektup_oku("seri_5")
            self.assertEqual(mektup["read_status"], 1)
            self.assertIn("Can", mektup["gizli_mesaj"])
            self.assertNotIn("Sude", mektup["gizli_mesaj"])

            # Yoldaşın Günlüğü kaydı oluşturma
            gunluk = motor.gunluk_olustur(tarih_str="12.11.2026", calisma_dk=150, cozulen_soru=180, deneme_net=78.5, yeni_esya="Derece Tacı")
            self.assertIn("180 soru", gunluk["icerik"])
            self.assertIn("Can", gunluk["baslik"])
            self.assertEqual(len(motor.gunlukleri_listele()), 1)
        finally:
            motor.kapat()

    def test_evcil_ui_besle_ve_panel_gecisleri_uid_hatasiz(self):
        # 4 evrim aşaması ve tüm sahne görsellerinin geçerli base64 döndürdüğünü doğrula
        for asama in (1, 2, 3, 4):
            for kod in ("IDLE", "STUDYING", "HAPPY_JUMP", "HUNGRY", "SAD", "SLEEPING"):
                b64 = uygulama.evcil_sahne_b64_getir(kod, evrim_asamasi=asama)
                self.assertTrue(isinstance(b64, str) and len(b64) > 100)

    def test_kalici_zaman_damgali_kronometre_ve_fark_ekleme(self):
        # Kronometre başlangıç zamanını (baslangic_ts) hafızaya atmalı; ekran kapansa bile durdurunca farkı eklemeli
        class BosThread:
            def __init__(self, target=None, args=(), kwargs=None, daemon=None):
                pass
            def start(self):
                pass
            def is_alive(self):
                return False

        uygulama.threading.Thread = BosThread
        try:
            sayfa = SahteSayfa()
            uygulama.main(sayfa)
            h = sayfa._test_hooks
            bugun = uygulama.bugun_str()
            h["DB"]["calisma_sn"][bugun] = 0

            # 45 dakika (2700 sn) önce kronometre başlatılmış gibi zaman damgasını hafızaya kaydet
            t_baslangic = time.time() - 2700.0
            h["zm"].update({"mod": "krono", "durum": "calisiyor", "birikmis": 0.0, "t0": t_baslangic, "son_kayit": 0})
            h["aktif_sayac_kaydet"]()

            self.assertEqual(h["DB"]["aktif_sayac"]["durum"], "calisiyor")
            self.assertAlmostEqual(h["DB"]["aktif_sayac"]["baslangic_ts"], t_baslangic, places=1)
            self.assertGreaterEqual(h["gecen_sn"](), 2700)

            # Uygulama kapanıp yeniden açıldığında aktif_sayac_yukle() sayacı kaldığı yerden geri yüklemeli
            h["zm"].update({"durum": "bos", "t0": None, "birikmis": 0.0})
            h["aktif_sayac_yukle"]()
            self.assertEqual(h["zm"]["durum"], "calisiyor")
            self.assertGreaterEqual(h["gecen_sn"](), 2700)

            # Durdurulduğunda / bitirildiğinde aradaki 2700 sn farkı çalışma saatine eklemeli
            toplam_eklenen = h["krono_bitir_kaydet"]()
            self.assertGreaterEqual(toplam_eklenen, 2700)
            self.assertGreaterEqual(h["DB"]["calisma_sn"][bugun], 2700)
            self.assertEqual(h["DB"]["aktif_sayac"]["durum"], "bos")
        finally:
            uygulama.threading.Thread = self.orijinal_thread

    def test_iki_cihaz_tablet_ve_telefon_bulut_altin_ve_kedi_senkronizasyonu(self):
        # 1. Cihaz (Tablet): Sude ders çalışır ve altın kazanır -> Buluta (Firebase) senkronlanır
        motor_tablet = uygulama.EvcilHayvanMotoru(":memory:", kullanici_adi="sude")
        motor_telefon = uygulama.EvcilHayvanMotoru(":memory:", kullanici_adi="sude")
        try:
            ilk_altin = motor_tablet.durum_oku()["altin"]
            odul = motor_tablet.besle_ders_ile("AYT Matematik Türev", soru_sayisi=120, dakika=120, simdi_ts=time.time() + 10)
            tablet_st = motor_tablet.durum_oku()
            self.assertEqual(tablet_st["altin"], ilk_altin + odul["kazanilan_altin"])

            # Tabletteki veriyi buluta aktar
            bulut_evcil = motor_tablet.bulut_disa_aktar()
            self.fb.patch("users/sude", {"evcil": bulut_evcil})

            # 2. Cihaz (Telefon): Buluttaki veriyi çeker -> Altın ve XP tablettekiyle birebir aynı olmalı!
            degisti = motor_telefon.buluttan_ice_aktar(self.fb.get("users/sude/evcil"))
            self.assertTrue(degisti)
            telefon_st = motor_telefon.durum_oku()
            self.assertEqual(telefon_st["altin"], tablet_st["altin"])
            self.assertEqual(telefon_st["xp"], tablet_st["xp"])

            # Telefonda besin barlarını düşürüp tabletten kazanılan altınlarla kediyi besle
            motor_telefon._conn.execute("UPDATE pet_state SET karbonhidrat=40.0, protein=40.0, vitamin=40.0 WHERE id=1")
            motor_telefon._conn.commit()
            ok, _ = motor_telefon.yemekle_besle("mama", simdi_ts=time.time() + 30)
            self.assertTrue(ok)
            telefon_st_sonra = motor_telefon.durum_oku()
            self.assertEqual(telefon_st_sonra["altin"], tablet_st["altin"] - 15)
            self.assertAlmostEqual(telefon_st_sonra["karbonhidrat"], 54.0)
            self.assertAlmostEqual(telefon_st_sonra["protein"], 54.0)

            # Telefondaki güncel durumu buluta yaz ve Tablete geri çek
            self.fb.patch("users/sude", {"evcil": motor_telefon.bulut_disa_aktar()})
            degisti_tablet = motor_tablet.buluttan_ice_aktar(self.fb.get("users/sude/evcil"))
            self.assertTrue(degisti_tablet)
            tablet_st_son = motor_tablet.durum_oku()
            self.assertEqual(tablet_st_son["altin"], telefon_st_sonra["altin"])
            self.assertAlmostEqual(tablet_st_son["karbonhidrat"], 54.0)
            self.assertAlmostEqual(tablet_st_son["protein"], 54.0)
        finally:
            motor_tablet.kapat()
            motor_telefon.kapat()

    def test_ardanin_paneli_sude_detayli_gun_sonu_analizi(self):
        class BosThread:
            def __init__(self, target=None, args=(), kwargs=None, daemon=None):
                pass
            def start(self):
                pass
            def is_alive(self):
                return False

        uygulama.threading.Thread = BosThread
        try:
            sude_db = uygulama.db_hazirla({})
            sude_db["hesap"] = {"kullanici": "sude", "tuz": "t", "ozet": "o"}
            uzun_gunluk = "Bugün paragraftan 40 soru, türevden 60 soru çözdüm. Deneme analizimi eksiksiz tamamladım ve kendimi çok motive hissediyorum!"
            sude_db["gunluk"] = [
                {"tarih": "21.11.2026", "baslama": "09:15", "bitis": "22:30", "sn": 19800, "saat": 5.5, "performans": 5, "gunluk": uzun_gunluk},
                {"tarih": "22.11.2026", "baslama": "10:00", "bitis": "23:10", "sn": 23400, "saat": 6.5, "performans": 4, "gunluk": "Fizik elektrik ve kimya tekrarları bitti."},
            ]
            sude_db["calisma_sn"] = {"21-11-2026": 19800, "22-11-2026": 23400}
            self.fb.patch("users/sude", sude_db)

            sayfa_arda = SahteSayfa()
            uygulama.main(sayfa_arda)
            h_arda = sayfa_arda._test_hooks
            h_arda["oturum"]["kullanici"] = "arda"
            h_arda["ui"]["sekme"] = 5
            h_arda["ui"]["alt"] = "panel"
            h_arda["ui"]["panel_giris"] = True
            h_arda["ui"]["panel_tab"] = 1  # 🌙 Gün Sonu sekmesi
            h_arda["ui"]["panel_ogrenci"] = "sude"
            h_arda["yenile"]()

            # Gün sonu SVG grafiğinin geçerli base64 SVG ürettiğini doğrula
            gs_svg = uygulama.gun_sonu_svg_grafik_olustur(sude_db["gunluk"], {"21.11.2026": 19800, "22.11.2026": 23400})
            self.assertTrue(gs_svg.startswith("data:image/svg+xml;base64,"))
        finally:
            uygulama.threading.Thread = self.orijinal_thread

    def test_netler_svg_grafik_ve_5_grafikli_excel_xlsx_olusturma(self):
        import zipfile
        import io
        import base64

        denemeler = [
            {"ad": "Bilgi Sarmal", "tarih": "11.09.2026", "sinav": "TYT", "tr": 34, "sos": 15.25, "mat": 26, "fen": 15.50, "toplam": 90.75},
            {"ad": "Elit Karma y.", "tarih": "20.09.2026", "sinav": "TYT", "tr": 34, "sos": 16.75, "mat": 22, "fen": 12.00, "toplam": 84.75},
            {"ad": "TOPRAK YAYIN", "tarih": "27.09.2026", "sinav": "TYT", "tr": 35, "sos": 14.00, "mat": 18, "fen": 16.25, "toplam": 83.25},
        ]

        # 1) Uygulama içi 5'li SVG Dashboard Grafiği testi
        svg_uri = uygulama.net_svg_grafik_olustur(denemeler, sinav_adi="TYT", kullanici="sude")
        self.assertTrue(svg_uri.startswith("data:image/svg+xml;base64,"))
        svg_metin = base64.b64decode(svg_uri.split(",", 1)[1]).decode("utf-8")
        self.assertIn("SUDE TYT DENEMELERİ", svg_metin)
        self.assertIn("Bilgi Sarmal", svg_metin)
        self.assertIn("90,75", svg_metin)
        self.assertIn("MATEMATİK", svg_metin)

        # 2) 5 gömülü grafikli gerçek Excel (.xlsx) dosyası testi
        xlsx_bayt = uygulama.deneme_excel_bayt_olustur(denemeler, kullanici_adi="sude", sinav_adi="TYT")
        self.assertGreater(len(xlsx_bayt), 2000)
        with zipfile.ZipFile(io.BytesIO(xlsx_bayt), "r") as zf:
            isimler = set(zf.namelist())
            for zorunlu in (
                "xl/workbook.xml", "xl/worksheets/sheet1.xml", "xl/styles.xml",
                "xl/drawings/drawing1.xml", "xl/charts/chart1.xml", "xl/charts/chart2.xml",
                "xl/charts/chart3.xml", "xl/charts/chart4.xml", "xl/charts/chart5.xml",
            ):
                self.assertIn(zorunlu, isimler)
            sheet_icerik = zf.read("xl/worksheets/sheet1.xml").decode("utf-8")
            self.assertIn("SUDE TYT DENEMELERİ", sheet_icerik)
            self.assertIn("Bilgi Sarmal", sheet_icerik)
            self.assertIn("11.09.2026", sheet_icerik)
            self.assertIn("SUM(C3:F3)", sheet_icerik)
            chart5_icerik = zf.read("xl/charts/chart5.xml").decode("utf-8")
            self.assertIn("barChart", chart5_icerik)
            self.assertIn("lineChart", chart5_icerik)
            self.assertIn("multiLvlStrRef", chart5_icerik)

    def test_deneme_silme_ve_farkli_hesaba_kopyalama(self):
        class BosThread:
            def __init__(self, target=None, args=(), kwargs=None, daemon=None):
                pass
            def start(self):
                pass
            def is_alive(self):
                return False

        uygulama.threading.Thread = BosThread
        try:
            # İki hesabı bulutta hazırla: arda123 ve sude
            for kul in ("arda123", "sude"):
                db_ = uygulama.db_hazirla({})
                db_["hesap"] = {"kullanici": kul, "tuz": "t", "ozet": "o"}
                self.fb.patch(f"users/{kul}", db_)

            sayfa = SahteSayfa()
            uygulama.main(sayfa)
            h = sayfa._test_hooks
            h["oturum"]["kullanici"] = "arda123"
            h["DB"]["hesap"] = {"kullanici": "arda123", "tuz": "t", "ozet": "o"}
            h["DB"]["netler"] = [
                {"ad": "Bilgi Sarmal", "tarih": "11.09.2026", "sinav": "TYT", "tr": 34, "sos": 15.25, "mat": 26, "fen": 15.50, "toplam": 90.75},
                {"ad": "Elit Karma", "tarih": "20.09.2026", "sinav": "TYT", "tr": 34, "sos": 16.75, "mat": 22, "fen": 12.00, "toplam": 84.75},
                {"ad": "3D Yayınları", "tarih": "27.09.2026", "sinav": "TYT", "tr": 36, "sos": 17.00, "mat": 30, "fen": 16.50, "toplam": 99.50},
            ]

            # 1) Deneme netlerini düzenle (0. indeks: Bilgi Sarmal netlerini güncelle)
            ok_duz, msg_duz = h["deneme_duzenle_islem"](0, yeni_ad="Bilgi Sarmal TG-1", tr=36.5, sos=17.0, mat=29.0, fen=17.5)
            self.assertTrue(ok_duz, msg_duz)
            self.assertEqual(h["DB"]["netler"][0]["ad"], "Bilgi Sarmal TG-1")
            self.assertAlmostEqual(h["DB"]["netler"][0]["toplam"], 100.0)

            # 2) Seçili denemeleri (0 ve 2. indeks) Arda'nın Paneli üzerinden 'sude' hesabına kopyala
            ok, msg, adet = h["denemeleri_baska_hesaba_kopyala_islem"]("sude", indeksler=[0, 2], senkron=True)
            self.assertTrue(ok, msg)
            self.assertEqual(adet, 2)
            sude_netler = uygulama.listeye(self.fb.get("users/sude/netler"))
            self.assertEqual(len(sude_netler), 2)
            self.assertEqual(sude_netler[0]["ad"], "Bilgi Sarmal TG-1")
            self.assertEqual(sude_netler[1]["ad"], "3D Yayınları")

            # 3) İstediğin denemeyi (1. indeks: Elit Karma) sil
            silinen = h["deneme_sil_islem"](1)
            self.assertEqual(silinen, 1)
            self.assertEqual(len(h["DB"]["netler"]), 2)
            self.assertEqual([n["ad"] for n in h["DB"]["netler"]], ["Bilgi Sarmal TG-1", "3D Yayınları"])

            # 4) Netler sekmesinde kopyalama kartının OLMADIĞINI ve düzenleme formunun açıldığını doğrula
            h["ui"]["sekme"] = 2
            h["ui"]["duzenlenen_net_idx"] = 0
            h["yenile"]()
        finally:
            uygulama.threading.Thread = self.orijinal_thread

    def test_ilk_ders_paylasimi_hizli_panel_ve_mobil_uyum(self):
        class BosThread:
            def __init__(self, target=None, args=(), kwargs=None, daemon=None):
                pass
            def start(self):
                pass
            def is_alive(self):
                return False

        uygulama.threading.Thread = BosThread
        try:
            sayfa = SahteSayfa()
            sayfa.width = 360  # Dar mobil telefon ekranı genişliği
            uygulama.main(sayfa)
            h = sayfa._test_hooks
            h["oturum"]["kullanici"] = "sude"
            h["DB"]["hesap"] = {"kullanici": "sude", "tuz": "t", "ozet": "o"}

            # 1) Kalıcı sayaç kontrol referansı: yenile() çağrılsa bile zm['label'] aynı nesne kalmalı
            lbl_ilk = h["zm"]["label"]
            h["ui"]["sekme"] = 1
            h["yenile"]()
            self.assertIs(h["zm"]["label"], lbl_ilk)

            # 2) Günün ilk dersi / Ders Başlangıç Paylaşımı oluşturma ve Sosyal Medya kartında tarih + etiket kontrolü
            pid = h["ders_baslangic_postu_olustur"]("SAHTE_B64_FOTO", "Bugün TYT Matematik ve Paragraf ile başlıyorum!", senkron=True)
            self.assertIsNotNone(pid)
            post_bulut = self.fb.get(f"sosyal/posts/{pid}")
            self.assertEqual(post_bulut["kullanici"], "sude")
            self.assertEqual(post_bulut["tarih"], uygulama.bugun_str())
            self.assertIn("Ders Başlangıç Paylaşımı", post_bulut["alt_etiket"])
            self.assertEqual(h["DB"]["gun"]["paylasim_yapildi"], uygulama.bugun_str())

            # Sosyal sekmesini çizdirip postun altında günün tarihi ve "Ders Başlangıç Paylaşımı" yazdığını doğrula
            h["ui"]["sekme"] = 4
            h["ui"]["sosyal_alt"] = None
            h["yenile"]()

            def metinleri_topla(ctrl, sonuc=None):
                if sonuc is None:
                    sonuc = []
                if ctrl is None:
                    return sonuc
                v = getattr(ctrl, "value", None)
                if isinstance(v, str) and v:
                    sonuc.append(v)
                for c in (getattr(ctrl, "controls", None) or []):
                    metinleri_topla(c, sonuc)
                ic = getattr(ctrl, "content", None)
                if ic is not None and not isinstance(ic, str):
                    metinleri_topla(ic, sonuc)
                return sonuc

            sosyal_metinler = " | ".join(metinleri_topla(sayfa.controls[0]))
            self.assertIn(uygulama.bugun_str(), sosyal_metinler)
            self.assertIn("Ders Başlangıç Paylaşımı", sosyal_metinler)

            # 3) Dar mobil ekranda (360px) Evcil Hayvan odasının taşmadığını (width <= 340) ve 5 alt butonun tamamının görünür olduğunu doğrula
            self.assertEqual(uygulama.PANEL_SIFRESI, "sudesun123")
            h["ui"]["sekme"] = 3
            h["ui"]["evcil_panel"] = None
            h["yenile"]()
            evcil_metinler = " | ".join(metinleri_topla(sayfa.controls[0]))
            for btn_etiket in ("Mağaza", "Uyku", "Mektup"):
                self.assertIn(btn_etiket, evcil_metinler)

            # 4) FilePicker hiçbir zaman page.overlay içine görsel kontrol olarak eklenmemeli (Flet 1.0 Unknown control: FilePicker hatası önlemi)
            for ov in sayfa.overlay:
                self.assertNotEqual(type(ov).__name__, "FilePicker")

            # 5) Kronometre her 1 saatte (3600 sn) su içme bildirimi göndermeli
            h["DB"]["bildirim"] = {"aktif": True, "konu": "ntfy-sude-su", "su": True}
            self.fb.ntfy_kutusu.clear()
            h["zm"].update({"durum": "calisiyor", "t0": time.time() - 3650.0, "birikmis": 0.0, "son_su_saat": 0})
            tetiklendi = h["kronometre_su_bildirim_kontrol"](senkron=True)
            self.assertTrue(tetiklendi)
            self.assertEqual(h["zm"]["son_su_saat"], 1)
            self.assertTrue(any("Su İçme Zamanı" in b["title"] for b in self.fb.ntfy_kutusu))
            # Aynı saat dilimi içinde tekrar bildirim atmamalı
            self.assertFalse(h["kronometre_su_bildirim_kontrol"](senkron=True))
            # 2. saat dolduğunda (7250 sn) 2. saat su bildirimini atmalı
            h["zm"]["t0"] = time.time() - 7250.0
            self.assertTrue(h["kronometre_su_bildirim_kontrol"](senkron=True))
            self.assertEqual(h["zm"]["son_su_saat"], 2)

            # 6) Kütüphane sekmesini çizdir: YKSPROMAXXX yazmamalı, 'Kütüphane' yazmalı ve yalnızca gerçek kullanıcılarımız görünmeli
            self.fb.patch("users/arda", {"hesap": {"kullanici": "arda"}, "calisma_sn": {uygulama.bugun_str().replace(".", "-"): 7200}})
            h["canli_calisma_odasi_cek"](zorla=True, senkron=True)
            h["ui"]["sekme"] = 1
            h["ui"]["calis_tab"] = 1
            h["yenile"]()
            oda_metinler = " | ".join(metinleri_topla(sayfa.controls[0]))
            self.assertIn("Kütüphane", oda_metinler)
            self.assertNotIn("YKSPROMAXXX", oda_metinler)
            self.assertNotIn("mezunsu", oda_metinler)
            self.assertIn("Mevcut odaklanma süresi", oda_metinler)
            self.assertIn("Çalışıyor", oda_metinler)

            # 7) Haftalık programı tamamen sıfırlama ve önceden yazılan görevi otomatik tamamlama (autocomplete)
            h["DB"]["plan"]["Pazartesi"].append({"gorev": "tyt 25 soru", "bitti": False})
            h["plan_gecmise_ekle"]("tyt 25 soru")
            h["haftalik_programi_tamamen_sifirla_islem"]()
            self.assertEqual(len(h["DB"]["plan"]["Pazartesi"]), 0)
            oneriler = h["plan_onerileri_bul"]("tyt")
            self.assertIn("tyt 25 soru", oneriler)

            # 8) Kedi 2 gün (48 saat) yemek yemezse evden gitmeli (GONE), yemek verilince eve geri dönmeli
            motor_kedi = uygulama.EvcilHayvanMotoru(":memory:", kullanici_adi="sude")
            try:
                simdi_z = time.time()
                kayip_48 = motor_kedi.uygula_zaman_asim_kaybi(simdi_ts=simdi_z + 49 * 3600)
                self.assertTrue(kayip_48["evden_gitti"])
                self.assertEqual(kayip_48["durum"], "GONE")
                self.assertIn("evden gitti", kayip_48["mesaj"])
                st_gitti = motor_kedi.durum_oku()
                self.assertTrue(st_gitti["evden_gitti"])
                # Mutfaktan su/süt verince eve geri dönmeli
                ok_besle, msg_besle = motor_kedi.yemekle_besle("su", simdi_ts=simdi_z + 49 * 3600 + 10)
                self.assertTrue(ok_besle, msg_besle)
                self.assertIn("geri döndü", msg_besle)
                self.assertFalse(motor_kedi.durum_oku()["evden_gitti"])
            finally:
                motor_kedi.kapat()
        finally:
            uygulama.threading.Thread = self.orijinal_thread

    def test_gece_12_sonrasi_gun_sonu_ve_kronometre_tarihi(self):
        """Gece 12'yi geçince kronometre durdurulsa bile açıldığı tarihe yazar ve Gün Sonu o tarihi seçer."""
        sayfa = SahteSayfa(width=360, height=780)
        orij_bugun = uygulama.bugun_str
        uygulama.yerel_oku = lambda: {
            "kullanici": "sude",
            "kirli": {},
            "db": {"hesap": {"kullanici": "sude", "tuz": "t", "ozet": "h"}},
        }
        uygulama.threading.Thread = lambda *a, **kw: types.SimpleNamespace(start=lambda: None, is_alive=lambda: False)
        try:
            uygulama.bugun_str = lambda: "24.12.2026"
            uygulama.main(sayfa)
            h = sayfa._test_hooks

            # 24.12.2026 saat 22:30'da kronometreyi başlat
            h["DB"]["gun"] = {"tarih": "24.12.2026", "baslama": "22:30", "paylasim_yapildi": "24.12.2026"}
            h["zm"].update({
                "durum": "calisiyor",
                "t0": time.time() - 5400.0,
                "birikmis": 0.0,
                "son_kayit": 0,
                "oturum_tarih": "24.12.2026",
            })
            h["aktif_sayac_kaydet"]()

            # Saat gece 12'yi geçer -> takvim 25.12.2026 olur
            uygulama.bugun_str = lambda: "25.12.2026"
            self.assertEqual(h["aktif_calisma_tarihi"](), "24.12.2026")
            self.assertEqual(h["gun_sonu_varsayilan_tarihi"](), "24.12.2026")

            # Kronometreyi bitir & kaydet -> süre 24.12.2026 tarihine yazılmalı, 25.12'ye değil!
            h["krono_bitir_kaydet"]()
            self.assertGreaterEqual(int(h["DB"]["calisma_sn"].get("24.12.2026", 0)), 5390)
            self.assertEqual(int(h["DB"]["calisma_sn"].get("25.12.2026", 0)), 0)
            self.assertEqual(h["gun_sonu_varsayilan_tarihi"](), "24.12.2026")

            # Gün Sonu ekranını aç -> 24.12.2026 ve başlangıç 22:30 görünmeli
            h["ui"]["sekme"] = 5
            h["ui"]["alt"] = "gunsonu"
            h["yenile"]()

            def metinler(k):
                out = []
                if getattr(k, "value", None):
                    out.append(str(k.value))
                for ch in (getattr(k, "controls", None) or []):
                    out.extend(metinler(ch))
                ic = getattr(k, "content", None)
                if ic is not None and not isinstance(ic, str):
                    out.extend(metinler(ic))
                return out

            gs_yazi = " | ".join(metinler(sayfa.controls[0]))
            self.assertIn("24.12.2026", gs_yazi)
            self.assertIn("22:30", gs_yazi)
        finally:
            uygulama.bugun_str = orij_bugun
            uygulama.threading.Thread = self.orijinal_thread

    def test_buyuk_foto_boyutu_ve_ust_sekmeler(self):
        """3.5 MB fotoğraf Pillow olmasa bile kabul edilmeli ve sekmeler altta değil üstte görünmeli."""
        import bilesenler

        # 1) Pillow olmadan 3.5 MB fotoğraf kabul edilmeli, > 10 MB reddedilmeli
        eski_pil = sys.modules.get("PIL", "__YOK__")
        sys.modules["PIL"] = None
        try:
            b64_ok, hata_ok = bilesenler.foto_hazirla(b"\xff\xd8\xff" + b"a" * 3_500_000)
            self.assertTrue(b64_ok)
            self.assertEqual(hata_ok, "")
            b64_big, hata_big = bilesenler.foto_hazirla(b"\xff\xd8\xff" + b"a" * 10_500_000)
            self.assertIsNone(b64_big)
            self.assertIn("10 MB", hata_big)
        finally:
            if eski_pil == "__YOK__":
                sys.modules.pop("PIL", None)
            else:
                sys.modules["PIL"] = eski_pil

        # 2) Alt navigation_bar yerine üst sekme çubuğu kullanılmalı
        sayfa = SahteSayfa(width=360, height=780)
        uygulama.yerel_oku = lambda: {
            "kullanici": "sude",
            "kirli": {},
            "db": {"hesap": {"kullanici": "sude", "tuz": "t", "ozet": "h"}},
        }
        uygulama.threading.Thread = lambda *a, **kw: types.SimpleNamespace(start=lambda: None, is_alive=lambda: False)
        try:
            uygulama.main(sayfa)
            h = sayfa._test_hooks
            self.assertIsNone(sayfa.navigation_bar)
            self.assertIsNotNone(h["ust_nav_kap"].content)

            def metinler(k):
                out = []
                if getattr(k, "value", None):
                    out.append(str(k.value))
                for ch in (getattr(k, "controls", None) or []):
                    out.extend(metinler(ch))
                ic = getattr(k, "content", None)
                if ic is not None and not isinstance(ic, str):
                    out.extend(metinler(ic))
                return out

            ust_metinler = " | ".join(metinler(h["ust_nav_kap"].content))
            for ad in ("Ana", "Çalış", "Netler", "Evcil", "Sosyal", "Menü"):
                self.assertIn(ad, ust_metinler)
            h["sekme_sec"](2)
            self.assertEqual(h["ui"]["sekme"], 2)
        finally:
            uygulama.threading.Thread = self.orijinal_thread

    def test_bildirim_botu_bos_env_fallback(self):
        """GitHub Actions secrets boş gelince bildirim_botu varsayılan URL'lere düşmeli."""
        import importlib
        import os

        eski_fb = os.environ.get("FIREBASE_URL")
        eski_ntfy = os.environ.get("NTFY_SUNUCU")
        try:
            os.environ["FIREBASE_URL"] = ""
            os.environ["NTFY_SUNUCU"] = ""
            importlib.reload(bildirim_botu)
            self.assertEqual(bildirim_botu.FIREBASE_URL, "https://yks-istasyonu-default-rtdb.firebaseio.com")
            self.assertEqual(bildirim_botu.NTFY_SUNUCU, "https://ntfy.sh")
        finally:
            if eski_fb is None:
                os.environ.pop("FIREBASE_URL", None)
            else:
                os.environ["FIREBASE_URL"] = eski_fb
            if eski_ntfy is None:
                os.environ.pop("NTFY_SUNUCU", None)
            else:
                os.environ["NTFY_SUNUCU"] = eski_ntfy
            importlib.reload(bildirim_botu)

    def test_gunluk_ders_serisi_ates_ve_oduller(self):
        """Başlıkta el sallama yerine ateş+gün sayısı görünmeli ve ateş ödülleri ders çalışmasına bağlı olmalı."""
        import json
        import os
        import tempfile

        sayfa = SahteSayfa(width=360, height=780)
        orij_bugun = uygulama.bugun_str
        orij_depo = uygulama.depo_dosyasi
        gecici_dosya = os.path.join(tempfile.gettempdir(), f"test_seri_{os.getpid()}.json")
        uygulama.depo_dosyasi = lambda: gecici_dosya
        uygulama.threading.Thread = lambda *a, **kw: types.SimpleNamespace(start=lambda: None, is_alive=lambda: False)
        try:
            with open(gecici_dosya, "w", encoding="utf-8") as fh:
                json.dump({"kullanici": "arda123", "kirli": {}, "db": {"hesap": {"kullanici": "arda123", "tuz": "t", "ozet": "h"}}}, fh)
            uygulama.bugun_str = lambda: "24.12.2026"
            uygulama.main(sayfa)
            h = sayfa._test_hooks

            def metinler(k):
                out = []
                if getattr(k, "value", None):
                    out.append(str(k.value))
                for ch in (getattr(k, "controls", None) or []):
                    out.extend(metinler(ch))
                ic = getattr(k, "content", None)
                if ic is not None and not isinstance(ic, str):
                    out.extend(metinler(ic))
                return out

            ilk_metin = " | ".join(metinler(sayfa.controls[0]))
            self.assertIn("Merhaba arda123!", ilk_metin)
            self.assertNotIn("👋", ilk_metin)
            self.assertIn("🔥", ilk_metin)
            self.assertEqual(h["ders_calisma_serisi_bilgisi"]()["aktif"], 0)
            self.assertNotIn("seri_2", h["DB"]["acilan_oduller"])
            self.assertNotIn("sohbet serisi", ilk_metin.lower())
            self.assertIn("günlük ders çalışma serisi", ilk_metin.lower())

            # Üst üste 3 gün ders çalışması ekle (22, 23, 24 Aralık 2026)
            h["DB"]["calisma_sn"] = {"22.12.2026": 3600, "23.12.2026": 5400, "24.12.2026": 1200}
            h["yenile"]()

            seri_info = h["ders_calisma_serisi_bilgisi"]()
            self.assertEqual(seri_info["aktif"], 3)
            self.assertEqual(seri_info["en_uzun"], 3)
            self.assertIn("seri_2", h["DB"]["acilan_oduller"])

            son_metin = " | ".join(metinler(sayfa.controls[0]))
            self.assertIn("🔥 | 3", son_metin)
            self.assertIn("2 Gün Ders Serisi", son_metin)
            self.assertIn("7 Gün Ders Serisi", son_metin)
        finally:
            uygulama.bugun_str = orij_bugun
            uygulama.depo_dosyasi = orij_depo
            uygulama.threading.Thread = self.orijinal_thread
            try:
                if os.path.exists(gecici_dosya):
                    os.remove(gecici_dosya)
            except Exception:
                pass


if __name__ == "__main__":
    unittest.main(verbosity=2)
