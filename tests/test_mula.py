import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import banjir
import mula


class Menu(unittest.TestCase):
    def test_koordinat(self):
        for lat, lon in [(101, 3), (float("nan"), 101), (3, 0)]:
            with self.assertRaises(ValueError):
                mula.lokasi("A", lat, lon, "KL")

    def test_simpan(self):
        with tempfile.TemporaryDirectory() as folder:
            fail = Path(folder) / "lokal.json"
            with patch.object(mula, "TEMPATAN", fail), patch(
                    "builtins.input", side_effect=[" A ", "3", "101", "KL", "y"]):
                mula.pilih()
            self.assertEqual(json.loads(fail.read_text()), mula.lokasi("A", 3, 101, "KL"))

    def test_met_kekal_tanpa_ramalan(self):
        konfig = banjir.baca_konfig()
        konfig["kawasan"] = [mula.lokasi("A", 3, 101, "Kuala Lumpur")]
        amaran = [{"heading_bm": "Hujan di Kuala Lumpur", "valid_to": "2099-12-31T12:00:00"}]
        with tempfile.TemporaryDirectory() as folder:
            akar = Path(folder)
            (akar / "docs").mkdir()
            with patch.object(banjir, "AKAR", akar), \
                    patch.object(banjir, "ambil_amaran_met", return_value=amaran), \
                    patch.object(banjir, "ambil_jps", return_value=[]), \
                    patch.object(banjir, "ambil_ramalan", side_effect=banjir.RalatData("gagal")), \
                    patch.object(banjir, "hantar_telegram") as hantar, \
                    patch.dict("os.environ", {"GITHUB_STEP_SUMMARY": ""}):
                self.assertEqual(banjir.semak(konfig, hantar=False), 1)
                hantar.assert_not_called()
            self.assertFalse((akar / "keadaan/keadaan.json").exists())
            js = (akar / "docs/data.js").read_text(encoding="utf-8")
            k = json.loads(js.split(" = ", 1)[1].strip()[:-1])["kawasan"][0]
            self.assertIsNone(k["tahap"])
            self.assertEqual(k["met"][0]["tajuk"], amaran[0]["heading_bm"])
