# Sumbangan komuniti

1. Buka [Issues](https://github.com/suwari2000/amaran-banjir-kilat/issues) untuk cadangan atau masalah. Nyatakan versi Python, sistem operasi, langkah mengulang masalah dan hasil yang dijangka. Padam koordinat sensitif, nama, token dan ID sembang.
2. Fork repositori dan buat cabang baharu. Gunakan Python 3.9+ dan data rekaan untuk ujian. Jangan hantar mesej kepada kumpulan sebenar.
3. Jalankan `python -m unittest discover -s tests -v` dan `python banjir.py demo`. Buka docs/index.html. Periksa paparan telefon serta label simulasi.
4. Hantar pull request bersama keputusan ujian. Nyatakan sumber, lesen data dan had penggunaan. Jangan sertakan keadaan/, docs/data.js atau fail tetapan tempatan.

Untuk perubahan ambang atau model AI, bandingkan dengan kaedah sedia ada menggunakan tempoh ujian yang lebih lewat dan berasingan daripada data latihan. Laporkan bilangan kejadian terlepas, amaran palsu dan masa amaran awal mengikut kawasan. Uji kegagalan sumber. Data hilang mesti menghasilkan status tidak diketahui jika ramalan asas gagal. Semakan manusia diperlukan sebelum menggunakan model untuk amaran komuniti.
