# Amaran Banjir Kilat

**[Buka peta cuaca Malaysia](https://suwari2000.github.io/amaran-banjir-kilat/)** · [Cuba simulasi banjir](https://suwari2000.github.io/amaran-banjir-kilat/demo.html) · [JPS](https://publicinfobanjir.water.gov.my/) · [MET Malaysia](https://www.met.gov.my/)

Peta boleh dibuka pada telefon atau komputer tanpa pemasangan. Pilih titik, nama dalam jadual atau senarai lokasi untuk melihat suhu, keadaan cuaca, jumlah hujan 6 dan 24 jam serta ramalan 7 hari. Jadual meletakkan jumlah hujan 6 jam tertinggi di atas.

> **Ini alat kesiapsiagaan komuniti.** Peta menggunakan anggaran model cuaca. Ia tidak mengesahkan kejadian banjir, kedalaman air atau keselamatan laluan. Ikut arahan pihak berkuasa dan hubungi 999 jika nyawa terancam.

## Membaca peta

- **Liputan** merangkumi 29 titik rujukan di 13 negeri dan 3 Wilayah Persekutuan. Satu titik tidak mewakili seluruh daerah. Semenanjung dan Malaysia Timur dipaparkan pada skala berbeza.
- **Titik rendah ≤ 10 m** menapis lokasi berdasarkan anggaran ketinggian grid Open-Meteo dari aras laut. Contohnya Klang, Teluk Intan dan Sibu. Nilai simpanan dalam `docs/lokasi.js` digunakan jika ketinggian tidak tersedia. Had ini ialah pilihan paparan, bukan ambang amaran rasmi. Ia tidak mengubah pengiraan Telegram. Lekukan setempat, aras sungai, saliran, air pasang dan hujan di hulu juga penting.
- **Warna titik** menunjukkan hujan terkumpul selama 6 jam bermula dari awal jam model semasa. Hijau bermaksud 0 mm, biru melebihi 0 tetapi kurang 5 mm, kuning 5 hingga kurang 10 mm, merah 10 mm atau lebih dan kelabu tiada data. Jumlah harian menggunakan hari kalendar Malaysia. Tanda sengkang menunjukkan data tiada.
- **Kemas kini** berlaku apabila halaman dibuka, setiap 15 minit semasa aktif atau apabila butang Muat semula ditekan. Masa model boleh kekal sama antara permintaan. Data cuaca lebih sejam disembunyikan. Jika sambungan gagal, bacaan terakhir yang masih dalam had masa boleh kekal dengan notis kegagalan. Pastikan jam peranti tepat.
- **Sumber** ialah [Open-Meteo Forecast API](https://open-meteo.com/en/docs) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)) dan sempadan negeri Malaysia yang diringkaskan daripada [Natural Earth 1:10m](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-1-states-provinces/). Permintaan pelayar menghantar koordinat rujukan yang sama untuk semua pengguna. Tiada akses GPS diperlukan.

## Hujan, amaran dan pusat pemindahan

Pilih **Main 12 jam** atau seret peluncur. Setiap langkah memaparkan hujan model bagi satu jam. Anak panah menunjukkan arah angin 10 m menuju. Angin permukaan tidak semestinya mengikut arah ribut. Peta haba hanya mewarnakan sekitar titik sampel, tanpa menganggar keluasan sebenar hujan. Gunakan [radar MET Malaysia](https://www.met.gov.my/radar-malaysia/) untuk pergerakan hujan yang dicerap. Sempadan negeri diringkaskan daripada [Natural Earth di GitHub](https://github.com/nvkelso/natural-earth-vector).

- [Ramalan negeri](https://api.data.gov.my/weather/forecast) dan [amaran MET Malaysia](https://api.data.gov.my/weather/warning) melalui data.gov.my disemak setiap 15 minit. Amaran bertempoh dipaparkan untuk seluruh negara. Buka tajuk untuk menyemak daerah dan tempoh. Ramalan negeri berbeza daripada anggaran titik Open-Meteo.
- **PPS** perlu disahkan melalui [InfoBencana JKM](https://infobencanajkmv2.jkm.gov.my/) dan [NADMA](https://portalbencana.nadma.gov.my/). Paparan terbenam tertakluk kepada kebenaran portal. Tiada suapan PPS automatik. Jika tiada rekod, status tidak diketahui.
- Untuk merekodkan pembukaan, penyelenggara perlu menyemak laporan asal dan mengemas kini `pps.json` di cabang `gh-pages` (salinan tempatan di `docs`). Setiap objek memerlukan `nama`, `daerah`, `negeri`, `agensi` yang dinyatakan membuka pusat, `status` bernilai `dibuka`, `masa` laporan dalam MYT seperti YYYY-MM-DDTHH:mm dan `sumber` pautan HTTPS laporan kerajaan .gov.my. Keluarkan rekod sebaik pusat ditutup. Laporan disembunyikan selepas sejam. Jangan terbitkan maklumat peribadi penghuni.
- **Media** disemak setiap jam melalui GitHub Actions. Hanya tajuk RSS berkaitan banjir atau pemindahan dalam 24 jam dipautkan kepada penerbit. Indeks yang melebihi tiga jam disembunyikan. Ketiadaan tajuk atau gangguan RSS tidak membuktikan keadaan selamat. Laporan media tidak mengaktifkan status PPS atau amaran Telegram.

## Peta, simulasi dan amaran setempat

| Fungsi | Cara menggunakan | Sumber |
|---|---|---|
| Peta cuaca | Buka pautan di atas atau `docs/peta.html` | Open-Meteo melalui pelayar |
| Latihan | Buka simulasi atau `docs/latihan.html` | Data rekaan dan senarai semak |
| Semakan kawasan | Jalankan menu Windows atau `python banjir.py semak` | Konfigurasi kawasan, model hujan dan stesen JPS yang tersedia |

GitHub Pages menerbitkan akar cabang `gh-pages`. Halaman utamanya ialah salinan `docs/peta.html` dengan pautan ke `demo.html`. Fail peta lain dikongsi dengan folder `docs` di `main`. Perubahan pada `main` tidak menerbitkan semula laman secara automatik. Jangan terbitkan `docs/data.js` daripada semakan lokasi peribadi.


## Mula di Windows

[Muat turun ZIP GitHub](https://github.com/suwari2000/amaran-banjir-kilat/archive/refs/heads/main.zip) · [Python Windows](https://www.python.org/downloads/windows/) · [Senarai semak PDF](docs/Siaga.pdf)

1. Klik kanan ZIP → **Extract All**. Pasang Python 3.12 atau lebih baharu.
2. Klik dua kali **Mula.cmd**. Pilih **1** untuk simulasi, **2** untuk tetapan lokasi dan **3** untuk satu semakan dalam talian. Pilih **4** untuk latihan komuniti. Buka **docs/windows.html** untuk panduan lengkap. Pada Linux atau macOS, jalankan `python3 mula.py`.
3. Menu tidak menghantar Telegram. Lokasi menu disimpan dalam kawasan.tempatan.json dan tidak menukar konfigurasi GitHub Actions. Setiap semakan menghantar koordinat kepada Open-Meteo dan menggantikan docs/data.js. Jangan kongsikan fail ini jika mengandungi lokasi sensitif.

**Sumbangan** — Lihat [panduan penyumbang](CONTRIBUTING.md). [Lesen MIT](LICENSE) meliputi kod projek. Terma sumber data pihak ketiga kekal terpakai.


## Pengiraan amaran setempat

Amaran awal untuk kawasan rendah yang banjir selepas hujan lebat beberapa jam, bukan hujan berhari-hari.

Sistem ini menyemak ramalan hujan setiap jam, mengira hujan terkumpul 1, 3, 6 dan 8 jam, dan membandingkannya dengan ambang banjir kawasan. Amaran serta senarai persediaan untuk jabatan dan penghuni dihantar melalui Telegram.

> Bukan amaran rasmi. Keputusan pemindahan perlu merujuk [JPS](https://publicinfobanjir.water.gov.my), MET Malaysia dan NADMA.

## Seawal mana?

| Tempoh | Tahap tertinggi | Kegunaan |
|---|---|---|
| 3-7 hari | BERJAGA-JAGA | Cuci longkang, semak pam |
| 48-72 jam | BERJAGA-JAGA | Sahkan petugas dan bekalan |
| 24-48 jam | AMARAN | Letak pam, maklumkan penghuni |
| 0-24 jam | BAHAYA | Pindahkan barang, sedia berpindah |

Tahap ramalan jauh dihadkan kerana lokasi dan masa hujan lebat tempatan belum pasti.

## Cara tahap ditentukan

| Tahap | Hujan berbanding ambang | Atau kebarangkalian melepasi ambang |
|---|---|---|
| BERJAGA-JAGA | 50% | 10% |
| AMARAN | 75% | 30% |
| BAHAYA | 100% | 50% |

- Hujan yang sudah turun turut dikira. Bacaan sehingga tiga tolok hujan JPS dalam 10 km direkod setiap jam dan digabungkan dengan ramalan. Nilai lebih tinggi antara model dan tolok digunakan.
- Ambang diturunkan sehingga 25% jika tanah sudah basah akibat hujan 72 jam sebelumnya.
- Kebarangkalian ialah purata beberapa model ensemble.
- Jika data gagal dibaca, status menjadi **TIDAK DIKETAHUI**, bukan NORMAL.

Peratusan ini ialah nilai permulaan dan boleh diubah dalam `kawasan.json`.

## Persediaan

### 1. Tetapkan kawasan

Edit `kawasan.json`. Klik kanan pada titik terendah kawasan dalam Google Maps untuk mendapatkan `lat` dan `lon`. Buang `"contoh": true`; selagi ada, amaran Telegram tidak dihantar.

### 2. Kalibrasi ambang (paling penting)

Ambang asal (40/60/80/90 mm) ialah anggaran, bukan nilai rasmi. Isi tarikh dan masa banjir lalu, dari 2022 ke atas, dalam `data/kejadian.csv`:

```
kawasan_id,masa_mula_banjir,catatan
kampung-a,2025-09-15 04:00,air naik 0.5 m
```

Kemudian jalankan `python banjir.py kalibrasi`. Masukkan nilai yang dicadangkan ke dalam `kawasan.json` dan tukar `ambang_disahkan` kepada `true`.

### 3. Telegram

1. Cipta bot melalui @BotFather dan masukkan bot ke dalam kumpulan.
2. Di GitHub: Settings > Secrets and variables > Actions. Tambah `TELEGRAM_BOT_TOKEN` dan `TELEGRAM_CHAT_ID`.
3. Uji di komputer dengan `python banjir.py uji-telegram`, selepas menetapkan dua pemboleh ubah yang sama.

Jangan simpan token dalam fail repo.

## Penggunaan

```
python banjir.py demo       # data rekaan, tanpa internet
python banjir.py semak      # ramalan sebenar
python -m unittest discover -s tests
```

Buka `docs/index.html` selepas itu. Python 3.9 ke atas, tanpa pakej tambahan.

Di GitHub, workflow **Semak banjir** berjalan setiap jam. Ringkasan status dipaparkan pada halaman larian, dan dashboard boleh dimuat turun sebagai artifact.

## Had sistem

- Model cuaca melihat grid beberapa kilometer hingga berpuluh kilometer, jadi ribut petir setempat boleh terlepas. Tolok hujan JPS membantu selepas hujan bermula, tetapi stesen terdekat mungkin beberapa kilometer jauhnya. Sensor aras air di tapak ialah penambahbaikan paling bernilai.
- Data stesen JPS dibaca daripada fail laman Public InfoBanjir yang tidak didokumenkan. Jika ia berubah, sistem terus berjalan dengan ramalan sahaja dan memaparkan nota.
- Hujan antara bacaan terakhir hari ini dan tengah malam tidak dapat dikira daripada tolok JPS.
- Hanya hujan dikira. Air pasang, limpahan sungai, pelepasan empangan dan longkang tersumbat tidak dimodelkan.
- Jadual GitHub Actions boleh lewat atau terlepas. Jangan jadikan ini satu-satunya saluran amaran.
- Open-Meteo percuma untuk kegunaan bukan komersial. Semak syaratnya sebelum penggunaan rasmi jabatan.

## Projek rujukan

Cara membaca data stesen JPS dirujuk daripada [malaysia-flood-map](https://github.com/MoistMalone76/malaysia-flood-map) (lesen MIT). Kod dalam repo ini ditulis semula. Projek itu juga sesuai jika anda perlukan peta aras sungai seluruh negara.
