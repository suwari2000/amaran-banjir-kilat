import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import banjir as b

T = b.baca_konfig()["tetapan"]
KINI = datetime(2026, 12, 30, 21, 20)
AWAL = datetime(2026, 12, 26, 21)
MASA = [AWAL + timedelta(hours=i) for i in range(270)]  # indeks 96 = jam semasa
AMBANG = {"1": 40, "3": 60, "6": 80, "8": 90}


def hujan(mula, jam, mm):
    h = [0.0] * len(MASA)
    for i in range(mula, mula + jam):
        h[i] = mm
    return h


def jalan(h, ens=()):
    return b.analisis(MASA, h, list(ens), KINI, AMBANG, T)


class Analisis(unittest.TestCase):
    def test_kering(self):
        r = jalan(hujan(0, 0, 0))
        self.assertEqual((r["tahap"], r["sebab"]), (0, None))

    def test_hujan_8_jam_dikesan_awal(self):
        # 12 mm/jam x 8 = 96 mm, bermula 10 jam dari sekarang; tiada satu jam pun melepasi ambang 1 jam.
        r = jalan(hujan(106, 8, 12))
        self.assertEqual(r["tahap"], 3)
        self.assertEqual(r["sebab"]["tetingkap_jam"], 8)
        self.assertEqual(datetime.fromisoformat(r["lepas_ambang"]), MASA[113])

    def test_ramalan_jauh_dihadkan(self):
        self.assertEqual(jalan(hujan(96 + 30, 8, 20))["tahap"], 2)
        self.assertEqual(jalan(hujan(96 + 55, 8, 20))["tahap"], 1)

    def test_hujan_sudah_turun_dikira(self):
        # 7 jam sudah berlalu, satu jam lagi.
        self.assertEqual(jalan(hujan(90, 8, 12))["tahap"], 3)

    def test_banjir_lama_tidak_dikira(self):
        self.assertEqual(jalan(hujan(40, 8, 12))["tahap"], 0)

    def test_tanah_basah_turunkan_ambang(self):
        h = hujan(106, 8, 9)  # 72 mm
        kering = jalan(h)["sebab"]["nisbah"]
        for i in range(50, 70):
            h[i] = 5
        self.assertAlmostEqual(jalan(h)["sebab"]["nisbah"], kering / 0.75, places=1)

    def test_kebarangkalian_naikkan_tahap(self):
        ahli = [hujan(106, 8, 15)] * 4 + [hujan(0, 0, 0)] * 6
        r = jalan(hujan(0, 0, 0), [(MASA, ahli)])
        self.assertEqual((r["tahap"], r["sebab"]["kebarangkalian"]), (2, 40))

    def test_data_tidak_lengkap_bukan_normal(self):
        h = hujan(0, 0, 0)
        h[100] = None
        for i in range(100, 130):
            h[i] = None
        with self.assertRaises(b.RalatData):
            jalan(h)


class Tolok(unittest.TestCase):
    def test_kenaikan_dan_tengah_malam(self):
        j = b.hujan_tolok({"1": [["2026-12-30T22:15", 10], ["2026-12-30T23:15", 30], ["2026-12-31T00:15", 8]]})
        self.assertAlmostEqual(j[datetime(2026, 12, 30, 23)], 15)
        self.assertAlmostEqual(sum(j.values()), 28)

    def test_bacaan_rosak_diabaikan(self):
        self.assertEqual(b.hujan_tolok({"1": [["2026-12-30T20:00", 0], ["2026-12-30T21:00", 900]]}), {})

    def test_hujan_sebenar_naikkan_tahap(self):
        bacaan = [[(datetime(2026, 12, 30, 14) + timedelta(hours=i)).isoformat(), 13.0 * i] for i in range(8)]
        kering = hujan(0, 0, 0)
        self.assertEqual(jalan(kering)["tahap"], 0)
        self.assertEqual(jalan(b.gabung(MASA, kering, b.hujan_tolok({"1": bacaan})))["tahap"], 3)

    def test_pilih_stesen(self):
        def st(i, lat, masa="30/12/2026 21:00", harian="5"):
            return {"station_id": i, "station_name": i, "latitude": lat, "longitude": "101.7",
                    "cum_daily": harian, "rf_date_time": masa}
        data = [st("jauh", "4.0"), st("lama", "2.93", "29/12/2026 21:00"), st("rosak", "2.93", harian="-9999"),
                st("b", "2.96"), st("a", "2.93")]
        r = b.stesen_berdekatan(data, {"lat": 2.93, "lon": 101.7}, KINI, T["jps"])
        self.assertEqual([x["id"] for x in r], ["a|a", "b|b"])


class Hantar(unittest.TestCase):
    def k(self, tahap, ralat=None):
        return {"nama": "A", "tahap": tahap, "ralat": ralat, "sebab": None, "ambang_disahkan": True}

    def test_naik_ulang_turun(self):
        baru = {"tahap": 2, "dihantar": KINI.isoformat()}
        self.assertTrue(b.perlu_hantar(self.k(2), {}, KINI, 6))
        self.assertIsNone(b.perlu_hantar(self.k(2), baru, KINI + timedelta(hours=1), 6))
        self.assertTrue(b.perlu_hantar(self.k(2), baru, KINI + timedelta(hours=6), 6))
        self.assertTrue(b.perlu_hantar(self.k(3), baru, KINI + timedelta(hours=1), 6))
        self.assertIn("DITURUNKAN", b.perlu_hantar(self.k(0), baru, KINI, 6))
        self.assertIsNone(b.perlu_hantar(self.k(0), {}, KINI, 6))

    def test_ralat_sekali_sahaja(self):
        self.assertIn("bukan normal", b.perlu_hantar(self.k(None, "x"), {}, KINI, 6))
        self.assertIsNone(b.perlu_hantar(self.k(None, "x"), {"ralat": True}, KINI, 6))


class Lain(unittest.TestCase):
    def test_met(self):
        a = {"heading_bm": "Hujan", "text_bm": "Hujan lebat di Putrajaya", "valid_to": "2026-12-30T23:00:00"}
        lama = dict(a, valid_to="2026-12-30T20:00:00")
        self.assertEqual(len(b.tapis_met([a, a, lama], ["putrajaya"], KINI)), 1)
        self.assertEqual(b.tapis_met([a], ["Kelantan"], KINI), [])

    def test_kalibrasi(self):
        h = hujan(100, 8, 12)
        for i in range(200, 208):
            h[i] = 13
        r = b.cadang_ambang(MASA, h, [MASA[107]], [8])
        self.assertIn("cadangan 96 mm", r[0])
        r = b.cadang_ambang(MASA, hujan(0, 0, 0), [MASA[107]], [8])
        self.assertIn("Jangan guna", r[0])


if __name__ == "__main__":
    unittest.main()
