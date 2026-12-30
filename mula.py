"""Menu tempatan tanpa penghantaran Telegram."""
import json
import webbrowser
from pathlib import Path

import banjir

AKAR = Path(__file__).resolve().parent
TEMPATAN = AKAR / "kawasan.tempatan.json"


def lokasi(nama, lat, lon, daerah):
    nama, daerah = nama.strip(), daerah.strip()
    lat, lon = float(lat), float(lon)
    if not nama or not daerah:
        raise ValueError("Masukkan nama kawasan dan daerah.")
    if not (0.5 <= lat <= 7.6 and 99 <= lon <= 119.5):
        raise ValueError("Semak koordinat Malaysia dan urutan latitud, longitud.")
    return {"id": f"lokal-{lat}-{lon}", "nama": nama, "lat": lat, "lon": lon,
            "kata_kunci_met": [daerah], "ambang_disahkan": False,
            "ambang_mm": {"1": 40, "3": 60, "6": 80, "8": 90}}


def pilih():
    print("Koordinat dihantar ke Open-Meteo apabila anda menyemak ramalan.")
    print("Gunakan titik awam, bukan alamat rumah. Ambang awal belum disahkan.")
    k = lokasi(input("Nama kawasan: "), float(input("Latitud (cth. 2.9264): ")),
               float(input("Longitud (cth. 101.6964): ")), input("Daerah atau wilayah untuk MET: "))
    if input(f"Simpan {k['nama']} menggantikan pilihan tempatan? [y/T] ").lower() == "y":
        sementara = TEMPATAN.with_suffix(".json.tmp")
        sementara.write_text(json.dumps(k, ensure_ascii=False, indent=2), encoding="utf-8")
        sementara.replace(TEMPATAN)


def buka(fail):
    halaman = AKAR / "docs" / fail
    print("Buka", halaman)
    webbrowser.open(halaman.as_uri())


def utama():
    while True:
        print("\nSIAGA BANJIR KILAT  |  Bukan amaran rasmi  |  Kecemasan 999")
        print("1 Demo luar talian    2 Tetapkan lokasi    3 Semak ramalan sekali")
        print("4 Latihan komuniti    5 Panduan Windows    0 Keluar")
        try:
            pilihan = input("Pilihan: ").strip()
            if pilihan == "0":
                return
            if pilihan == "1":
                banjir.demo()
                buka("index.html")
            elif pilihan == "2":
                pilih()
            elif pilihan == "3":
                konfig = banjir.baca_konfig()
                if TEMPATAN.exists():
                    k = json.loads(TEMPATAN.read_text(encoding="utf-8"))
                    konfig["kawasan"] = [lokasi(k["nama"], k["lat"], k["lon"], k["kata_kunci_met"][0])]
                print("Lokasi:", ", ".join(k["nama"] for k in konfig["kawasan"]))
                print("Mengambil data. Sila tunggu...")
                if banjir.semak(konfig, hantar=False):
                    print("Data tidak lengkap. Semak JPS dan MET Malaysia.")
                buka("index.html")
            elif pilihan == "4":
                buka("latihan.html")
            elif pilihan == "5":
                buka("windows.html")
        except (ValueError, KeyError, IndexError, TypeError, OSError, banjir.RalatData) as e:
            print("Operasi gagal. Semak tetapan dan sambungan.", e)
        except (EOFError, KeyboardInterrupt):
            return


if __name__ == "__main__":
    utama()
