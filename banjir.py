#!/usr/bin/env python3
"""Amaran awal banjir kilat untuk kawasan rendah. Python 3.9+, tanpa pakej tambahan.

  python banjir.py semak        semak ramalan, jana dashboard, hantar amaran
  python banjir.py demo         jana dashboard daripada data rekaan (tanpa internet)
  python banjir.py kalibrasi    cadang ambang hujan daripada data/kejadian.csv
  python banjir.py uji-telegram hantar mesej ujian
"""
import csv
import json
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

AKAR = Path(__file__).resolve().parent
TAHAP = ["NORMAL", "BERJAGA-JAGA", "AMARAN", "BAHAYA"]
# (jam mula, jam akhir, tahap maksimum). Ramalan jauh kurang pasti, jadi tahapnya dihadkan.
TEMPOH = [(0, 12, 3), (12, 24, 3), (24, 48, 2), (48, 72, 1), (72, 168, 1)]

TINDAKAN = {
    0: {"jabatan": ["Teruskan pemantauan biasa.", "Pastikan jadual cuci longkang dipatuhi."],
        "penghuni": ["Tiada tindakan khas.", "Simpan nombor kecemasan dan pelan laluan keluar."]},
    1: {"jabatan": ["Periksa longkang, pembetung, perangkap sampah dan pintu air.",
                    "Uji pam, genset dan bahan api.", "Sahkan pegawai bertugas dan senarai penghuni rentan."],
        "penghuni": ["Bersihkan longkang di hadapan rumah.", "Cas telefon, power bank dan lampu suluh.",
                     "Simpan dokumen penting dalam beg kalis air."]},
    2: {"jabatan": ["Tempatkan pam dan petugas di titik rendah.", "Maklumkan kepada JPS, PBT dan APM.",
                    "Sediakan PPS dan penghalang jalan."],
        "penghuni": ["Naikkan barang elektrik dan perabot.", "Alihkan kenderaan ke kawasan tinggi.",
                     "Bantu warga emas, OKU dan kanak-kanak bersiap awal."]},
    3: {"jabatan": ["Aktifkan bilik gerakan dan PPS.", "Tutup jalan di kawasan rendah.",
                    "Mulakan pemindahan awal, utamakan golongan rentan."],
        "penghuni": ["Bersedia berpindah segera dan patuhi arahan pihak berkuasa.",
                     "Matikan bekalan elektrik utama hanya jika lantai kering dan selamat.",
                     "Jangan redah air banjir. Kecemasan: 999."]},
}


class RalatData(Exception):
    pass


# ---------- Data ----------

def ambil(url, parameter=None, cubaan=3):
    if parameter:
        url += "?" + urllib.parse.urlencode(parameter, safe=",@")
    ralat = None
    for n in range(cubaan):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "amaran-banjir-kilat/1.0"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            ralat = "HTTP %s: %s" % (e.code, e.read(200).decode("utf-8", "replace"))
            if e.code < 500 and e.code != 429:
                break
        except (OSError, ValueError) as e:
            ralat = str(e)
        if n < cubaan - 1:
            time.sleep(2 ** (n + 1))
    raise RalatData("%s: %s" % (urllib.parse.urlsplit(url).netloc, ralat))


def ke_masa(senarai):
    return [datetime.fromisoformat(t) for t in senarai]


def ambil_ramalan(k):
    d = ambil("https://api.open-meteo.com/v1/forecast", {
        "latitude": k["lat"], "longitude": k["lon"], "hourly": "precipitation",
        "past_days": 4, "forecast_days": 8, "timezone": "Asia/Kuala_Lumpur"})
    try:
        return ke_masa(d["hourly"]["time"]), d["hourly"]["precipitation"]
    except (KeyError, TypeError) as e:
        raise RalatData("format ramalan tidak dijangka: %s" % e)


def ambil_ensemble(k, model):
    d = ambil("https://ensemble-api.open-meteo.com/v1/ensemble", {
        "latitude": k["lat"], "longitude": k["lon"], "hourly": "precipitation", "models": model,
        "past_days": 3, "forecast_days": 8, "timezone": "Asia/Kuala_Lumpur"})
    try:
        ahli = [v for n, v in d["hourly"].items()
                if n.startswith("precipitation") and any(x is not None for x in v)]
        return ke_masa(d["hourly"]["time"]), ahli
    except (KeyError, TypeError, AttributeError) as e:
        raise RalatData("format ensemble tidak dijangka: %s" % e)


def ambil_amaran_met():
    d = ambil("https://api.data.gov.my/weather/warning", {"limit": 50})
    if not isinstance(d, list):
        raise RalatData("format amaran MET tidak dijangka")
    return d


def ambil_jps():
    # Fail yang digunakan oleh laman Public InfoBanjir sendiri. Tidak didokumenkan, jadi boleh berubah.
    d = ambil("https://publicinfobanjir.water.gov.my/wp-content/themes/enlighten/data/latestreadings.json")
    if not isinstance(d, list) or not d:
        raise RalatData("format data JPS tidak dijangka")
    return d


def nombor(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) and x > -9000 else None


def jarak_km(lat1, lon1, lat2, lon2):
    a, b = math.radians(lat1), math.radians(lat2)
    h = math.sin((b - a) / 2) ** 2 + math.cos(a) * math.cos(b) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def stesen_berdekatan(data, k, kini, tetapan):
    """Stesen hujan JPS terdekat yang bacaannya masih segar."""
    hasil = []
    for x in data:
        lat, lon, harian = (nombor(x.get(n)) for n in ("latitude", "longitude", "cum_daily"))
        if None in (lat, lon, harian) or harian < 0:
            continue
        j = jarak_km(k["lat"], k["lon"], lat, lon)
        if j > tetapan["radius_km"]:
            continue
        try:
            masa = datetime.strptime(str(x.get("rf_date_time")), "%d/%m/%Y %H:%M")
        except ValueError:
            continue
        if not timedelta(minutes=-30) <= kini - masa <= timedelta(hours=tetapan["had_umur_jam"]):
            continue
        hasil.append({"id": "%s|%s" % (x.get("station_id"), x.get("station_name")), "nama": x.get("station_name") or "?", "jarak_km": round(j, 1),
                      "masa": masa.isoformat(timespec="minutes"), "hujan_hari_ini": round(harian, 1),
                      "aras": x.get("wl_severity_level") or None})
    return sorted(hasil, key=lambda x: x["jarak_km"])[:tetapan["bil_stesen"]]


def kemas_tolok(lama, stesen, kini):
    """Simpan bacaan terkumpul harian setiap stesen bagi 30 jam terakhir."""
    baru = {}
    for sid, bacaan in (lama or {}).items():
        b = [x for x in bacaan if kini - datetime.fromisoformat(x[0]) <= timedelta(hours=30)]
        if b:
            baru[sid] = b
    for x in stesen:
        b = baru.setdefault(x["id"], [])
        if not b or x["masa"] > b[-1][0]:
            b.append([x["masa"], x["hujan_hari_ini"]])
    return baru


def hujan_tolok(tolok):
    """Tukar bacaan terkumpul kepada hujan sejam. Kunci ialah masa tamat jam, sama seperti Open-Meteo."""
    maks = {}
    for bacaan in tolok.values():
        jam = {}
        for (t0, v0), (t1, v1) in zip(bacaan, bacaan[1:]):
            a, b = datetime.fromisoformat(t0), datetime.fromisoformat(t1)
            tambah = v1 - v0 if v1 >= v0 else v1  # jumlah harian bermula semula pada tengah malam
            tempoh = (b - a).total_seconds()
            if tempoh <= 0 or tambah <= 0 or tambah / max(tempoh / 3600, 0.25) > 200:  # bacaan rosak
                continue
            t = a
            while t < b:
                tamat = t.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
                had = min(tamat, b)
                jam[tamat] = jam.get(tamat, 0) + tambah * (had - t).total_seconds() / tempoh
                t = had
        for t, v in jam.items():
            maks[t] = max(maks.get(t, 0), v)
    return maks


def gabung(masa, hujan, cerapan):
    """Guna nilai lebih tinggi antara model dan tolok hujan, supaya hujan sebenar tidak terlepas."""
    return [max(h or 0, cerapan[t]) if t in cerapan else h for t, h in zip(masa, hujan)]


def tapis_met(amaran, kata_kunci, kini):
    hasil, dilihat = [], set()
    for a in amaran:
        teks = " ".join(str(a.get(x) or "") for x in ("heading_bm", "text_bm", "heading_en", "text_en"))
        if not any(kk.lower() in teks.lower() for kk in kata_kunci):
            continue
        try:
            tamat = datetime.fromisoformat(str(a.get("valid_to")).replace("Z", "")).replace(tzinfo=None)
        except ValueError:
            continue
        if tamat < kini:
            continue
        tajuk = a.get("heading_bm") or a.get("heading_en") or "Amaran cuaca"
        isi = a.get("text_bm") or a.get("text_en") or ""
        if (tajuk, isi) not in dilihat:
            dilihat.add((tajuk, isi))
            hasil.append({"tajuk": tajuk, "teks": isi[:600], "tamat": tamat.isoformat(timespec="minutes")})
    return hasil


# ---------- Analisis ----------

def nisbah_pada(hujan, i, ambang, basah):
    """Nisbah tertinggi hujan terkumpul berbanding ambang bagi tetingkap yang berakhir pada jam i."""
    terbaik = None
    for jam, had in ambang.items():
        mula = i - jam + 1
        if mula < 0 or any(x is None for x in hujan[mula:i + 1]):
            continue
        jumlah = sum(hujan[mula:i + 1])
        # Tanah yang sudah basah kurang menyerap air, jadi ambang diturunkan.
        dahulu = sum(x or 0 for x in hujan[max(0, mula - basah["jam"]):mula])
        faktor = 1 - basah["potongan_maks"] * min(1, dahulu / basah["hujan_penuh_mm"])
        n = jumlah / (had * faktor)
        if terbaik is None or n > terbaik["nisbah"]:
            terbaik = {"nisbah": n, "tetingkap_jam": jam, "hujan_mm": jumlah, "ambang_mm": had * faktor}
    return terbaik


def tahap_nilai(nilai, had):
    return sum(nilai >= had[x] for x in ("berjaga", "amaran", "bahaya"))


def analisis(masa, hujan, ensembel, kini, ambang, tetapan):
    """ensembel: senarai (masa, senarai ahli), satu bagi setiap model."""
    ambang = {int(j): float(v) for j, v in ambang.items()}
    basah = tetapan["kebasahan"]
    kini = kini.replace(minute=0, second=0, microsecond=0)
    titik = {}
    for i, t in enumerate(masa):
        if t >= kini:
            p = nisbah_pada(hujan, i, ambang, basah)
            if p:
                titik[t] = p
    if sum(1 for t in titik if t <= kini + timedelta(hours=24)) < 24:
        raise RalatData("data ramalan 24 jam tidak lengkap")

    # Puncak setiap ahli dikira sekali bagi setiap jam.
    siri = []
    for tm, ahli in ensembel:
        idx = [(i, t) for i, t in enumerate(tm) if t >= kini]
        siri.append([{t: p["nisbah"] for i, t in idx for p in [nisbah_pada(a, i, ambang, basah)] if p}
                     for a in ahli])

    tempoh, tahap = [], 0
    for a, b, had_tahap in TEMPOH:
        def dalam(t):
            j = (t - kini).total_seconds() / 3600
            return (a < j or a == 0) and j <= b
        calon = [(p["nisbah"], t, p) for t, p in titik.items() if dalam(t)]
        if not calon:
            continue
        n, t_puncak, p = max(calon, key=lambda x: (x[0], -x[1].timestamp()))
        # Purata kebarangkalian antara model, supaya model dengan ahli lebih ramai tidak menguasai.
        pk = []
        for ahli in siri:
            maks = [max(v) for m in ahli for v in [[x for t, x in m.items() if dalam(t)]] if v]
            if maks:
                pk.append(100 * sum(x >= 1 for x in maks) / len(maks))
        kb = round(sum(pk) / len(pk)) if pk else None
        th = tahap_nilai(n, tetapan["nisbah_tahap"])
        if kb is not None:
            th = max(th, tahap_nilai(kb, tetapan["kebarangkalian_tahap"]))
        th = min(th, had_tahap)
        tahap = max(tahap, th)
        tempoh.append({"dari": a, "hingga": b, "tahap": th, "nisbah": round(n, 2), "kebarangkalian": kb,
                       "masa_puncak": t_puncak.isoformat(timespec="minutes"),
                       "tetingkap_jam": p["tetingkap_jam"], "hujan_mm": round(p["hujan_mm"], 1),
                       "ambang_mm": round(p["ambang_mm"], 1)})

    # Tempoh terawal yang mencapai tahap semasa menentukan masa untuk bersedia.
    sebab = next((x for x in tempoh if x["tahap"] == tahap), None) if tahap else None
    lepas = next((t for t in sorted(titik) if titik[t]["nisbah"] >= 1), None)
    j = max(ambang)
    jam = []
    for i, t in enumerate(masa):
        if kini - timedelta(hours=12) <= t <= kini + timedelta(hours=72) and hujan[i] is not None:
            w = hujan[max(0, i - j + 1):i + 1]
            jam.append([t.isoformat(timespec="minutes"), round(hujan[i], 1), round(sum(x or 0 for x in w), 1)])
    return {"tahap": tahap, "sebab": sebab, "tempoh": tempoh, "jam": jam, "tetingkap_carta": j,
            "ambang_carta": ambang[j],
            "lepas_ambang": lepas.isoformat(timespec="minutes") if lepas else None}


# ---------- Amaran ----------

def fmt_masa(s):
    return datetime.fromisoformat(s).strftime("%d/%m/%Y %H:%M")


def mesej(k):
    b = ["%s: %s" % (TAHAP[k["tahap"]], k["nama"])]
    s = k.get("sebab")
    if s:
        b.append("Risiko dalam %d-%d jam. Puncak dijangka sekitar %s." % (s["dari"], s["hingga"], fmt_masa(s["masa_puncak"])))
        b.append("Hujan %.0f mm dalam %d jam (ambang %.0f mm)." % (s["hujan_mm"], s["tetingkap_jam"], s["ambang_mm"]))
        if s["kebarangkalian"] is not None:
            b.append("Kebarangkalian melepasi ambang: %d%%." % s["kebarangkalian"])
    for tajuk, kunci in (("Jabatan", "jabatan"), ("Penghuni", "penghuni")):
        b.append("\n%s:" % tajuk)
        b += ["- " + x for x in TINDAKAN[k["tahap"]][kunci]]
    if not k["ambang_disahkan"]:
        b.append("\nNota: ambang kawasan ini belum dikalibrasi.")
    b.append("\nBukan amaran rasmi. Rujuk JPS: https://publicinfobanjir.water.gov.my")
    return "\n".join(b)


def perlu_hantar(k, lama, kini, ulang_jam):
    """Pulangkan teks yang perlu dihantar, atau None."""
    lama = lama or {}
    if k["ralat"]:
        if not lama.get("ralat"):
            return "SISTEM GAGAL MEMBACA DATA: %s\nStatus tidak diketahui, bukan normal. Rujuk JPS: " \
                   "https://publicinfobanjir.water.gov.my" % k["nama"]
        return None
    dulu = lama.get("tahap", 0)
    if k["tahap"] > dulu:
        return mesej(k)
    if k["tahap"] >= 2 and lama.get("dihantar"):
        if kini - datetime.fromisoformat(lama["dihantar"]) >= timedelta(hours=ulang_jam):
            return mesej(k)
    if dulu >= 2 and k["tahap"] < 2:
        return "TAHAP DITURUNKAN: %s kini %s.\nIni berdasarkan ramalan hujan. Jika air masih tinggi, " \
               "ikut arahan pihak berkuasa." % (k["nama"], TAHAP[k["tahap"]])
    if lama.get("ralat"):
        return "Data pulih: %s kini %s." % (k["nama"], TAHAP[k["tahap"]])
    return None


def hantar_telegram(teks):
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not (token and chat):
        return False
    data = urllib.parse.urlencode({"chat_id": chat, "text": teks}).encode()
    try:
        with urllib.request.urlopen("https://api.telegram.org/bot%s/sendMessage" % token, data, timeout=30) as r:
            json.load(r)
    except urllib.error.HTTPError as e:
        raise RalatData("Telegram HTTP %s" % e.code) from None
    except (OSError, ValueError):
        raise RalatData("Telegram tidak dapat dihubungi") from None
    return True


# ---------- Output ----------

def baca_konfig():
    d = json.loads((AKAR / "kawasan.json").read_text(encoding="utf-8"))
    dilihat = set()
    for k in d["kawasan"]:
        if k["id"] in dilihat:
            raise SystemExit("ID kawasan berulang: " + k["id"])
        dilihat.add(k["id"])
        if not (0.5 <= k["lat"] <= 7.6 and 99 <= k["lon"] <= 119.5):
            raise SystemExit("Koordinat di luar Malaysia (lat/lon terbalik?): " + k["id"])
        if not k["ambang_mm"] or any(float(v) <= 0 for v in k["ambang_mm"].values()):
            raise SystemExit("Ambang hujan mesti lebih daripada 0: " + k["id"])
    return d


def tulis_dashboard(hasil, kini, demo=False):
    d = {"dijana": kini.isoformat(timespec="minutes"), "demo": demo, "tahap": TAHAP,
         "tindakan": TINDAKAN, "kawasan": hasil}
    teks = json.dumps(d, ensure_ascii=False).replace("<", "\\u003c")
    (AKAR / "docs" / "data.js").write_text("window.DATA_BANJIR = %s;\n" % teks, encoding="utf-8")


def ringkasan_md(hasil, kini):
    b = ["## Status banjir kilat, %s" % kini.strftime("%d/%m/%Y %H:%M"), "",
         "| Kawasan | Tahap | Tempoh risiko | Hujan / ambang | Kebarangkalian |", "|---|---|---|---|---|"]
    for k in hasil:
        s = k.get("sebab")
        nama = k["nama"].replace("|", "/") + (" (contoh)" if k["contoh"] else "")
        if k["ralat"]:
            b.append("| %s | **TIDAK DIKETAHUI** | %s | | |" % (nama, k["ralat"].replace("|", "/").replace("\n", " ")))
        elif s:
            kb = "-" if s["kebarangkalian"] is None else "%d%%" % s["kebarangkalian"]
            b.append("| %s | **%s** | %d-%d jam | %.0f / %.0f mm dalam %d jam | %s |" % (
                nama, TAHAP[k["tahap"]], s["dari"], s["hingga"], s["hujan_mm"], s["ambang_mm"], s["tetingkap_jam"], kb))
        else:
            b.append("| %s | %s | - | - | - |" % (nama, TAHAP[0]))
        for n in k["nota"]:
            b.append("\n> %s: %s\n" % (nama, n))
    return "\n".join(b) + "\n"


def waktu_kini(konfig):
    return datetime.now(timezone(timedelta(hours=konfig["tetapan"]["zon_masa_jam"]))).replace(tzinfo=None)


def asas(k):
    return {"id": k["id"], "nama": k["nama"], "contoh": bool(k.get("contoh")), "lat": k["lat"], "lon": k["lon"],
            "ambang_disahkan": bool(k.get("ambang_disahkan")), "ralat": None, "nota": [], "met": [], "stesen": [], "tahap": None}


def semak(konfig=None, *, hantar=True):
    if konfig is None:
        konfig = baca_konfig()
    t, kini = konfig["tetapan"], waktu_kini(konfig)
    try:
        met, ralat_met = ambil_amaran_met(), None
    except RalatData as e:
        met, ralat_met = [], str(e)
    try:
        jps, ralat_jps = ambil_jps(), None
    except RalatData as e:
        jps, ralat_jps = [], str(e)
    fail = AKAR / "keadaan" / ("keadaan.json" if hantar else "tempatan.json")
    keadaan = json.loads(fail.read_text(encoding="utf-8")) if fail.exists() else {}
    hasil = []
    for k in konfig["kawasan"]:
        h = asas(k)
        h["stesen"] = stesen_berdekatan(jps, k, kini, t["jps"])
        rekod = keadaan.setdefault(k["id"], {})
        rekod["tolok"] = kemas_tolok(rekod.get("tolok"), h["stesen"], kini)
        cerapan = hujan_tolok(rekod["tolok"])
        if ralat_jps:
            h["nota"].append("Tolok hujan JPS tidak dapat dibaca: " + ralat_jps)
        elif not h["stesen"]:
            h["nota"].append("Tiada tolok hujan JPS yang aktif dalam %s km. Hujan semasa hanya anggaran model."
                             % t["jps"]["radius_km"])
        h["met"] = tapis_met(met, k.get("kata_kunci_met", []), kini)
        if ralat_met:
            h["nota"].append("Amaran MET Malaysia tidak dapat dibaca: " + ralat_met)
        try:
            masa, hujan = ambil_ramalan(k)
            hujan = gabung(masa, hujan, cerapan)
            ens = []
            for m in t["model_ensemble"]:
                try:
                    tm, ahli = ambil_ensemble(k, m)
                    if ahli:
                        ens.append((tm, [gabung(tm, a, cerapan) for a in ahli]))
                except RalatData as e:
                    h["nota"].append("Model %s tiada (%s)" % (m, e))
            if not ens:
                h["nota"].append("Kebarangkalian tidak tersedia, tahap berdasarkan satu ramalan sahaja.")
            h["bil_ahli"] = sum(len(a) for _, a in ens)
            h.update(analisis(masa, hujan, ens, kini, k["ambang_mm"], t))
        except RalatData as e:
            h["ralat"] = str(e)
        hasil.append(h)
        print("%-24s %s" % (h["nama"], h["ralat"] or TAHAP[h["tahap"]]))
        for n in h["nota"]:
            print("  nota:", n)

    tulis_dashboard(hasil, kini)
    md = ringkasan_md(hasil, kini)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(md)

    gagal = False
    for h in hasil:
        lama = keadaan.get(h["id"], {})
        teks = perlu_hantar(h, lama, kini, t["ulang_amaran_jam"])
        dihantar = lama.get("dihantar")
        if hantar and teks and not h["contoh"]:
            try:
                if not hantar_telegram(teks):
                    print("Telegram belum ditetapkan. Amaran tidak dihantar:\n" + teks)
                    continue
                dihantar = kini.isoformat(timespec="seconds")
            except RalatData as e:
                print("RALAT:", e)
                gagal = True
                continue  # keadaan tidak dikemas kini supaya dicuba lagi
        keadaan[h["id"]] = {"tahap": lama.get("tahap", 0) if h["ralat"] else h["tahap"],
                            "ralat": bool(h["ralat"]), "dihantar": dihantar, "tolok": lama["tolok"]}
    fail.parent.mkdir(exist_ok=True)
    fail.write_text(json.dumps(keadaan, indent=1), encoding="utf-8")
    # Larian ditanda gagal supaya GitHub memaklumkan pemilik repo.
    return 1 if gagal or any(h["ralat"] for h in hasil) else 0


def demo():
    konfig = baca_konfig()
    t, kini = konfig["tetapan"], waktu_kini(konfig)
    awal = kini.replace(minute=0, second=0, microsecond=0) - timedelta(days=4)
    masa = [awal + timedelta(hours=i) for i in range(12 * 24)]

    def siri(skala, anjak):
        # Hujan lebat selama 8 jam, memuncak kira-kira 20 jam dari sekarang.
        return [round(max(0.0, skala * 19 * math.exp(-((i - 96 - 20 - anjak) / 3.2) ** 2)
                          + (1.5 if i % 24 in (16, 17) else 0)), 1) for i in range(len(masa))]
    ahli = [siri(0.35 + 0.045 * n, (n % 7) - 3) for n in range(30)]
    k = konfig["kawasan"][0]
    h = asas(k)
    h.update(analisis(masa, siri(1, 0), [(masa, ahli)], kini, k["ambang_mm"], t))
    h["bil_ahli"] = len(ahli)
    tulis_dashboard([h], kini, demo=True)
    print("LATIHAN SAHAJA. Data rekaan, bukan ramalan sebenar.")
    print(mesej(h))
    print("\nBuka docs/index.html untuk melihat dashboard.")
    return 0


def kalibrasi():
    konfig = baca_konfig()
    with open(AKAR / "data" / "kejadian.csv", encoding="utf-8-sig", newline="") as f:
        rekod = [r for r in csv.DictReader(f) if (r.get("kawasan_id") or "").strip()]
    if not rekod:
        print("Isi data/kejadian.csv dahulu, contohnya:\nkampung-a,2025-09-15 04:00,air naik 0.5 m")
        return 1
    kini = waktu_kini(konfig)
    for k in konfig["kawasan"]:
        kejadian = [datetime.fromisoformat(r["masa_mula_banjir"].strip()) for r in rekod
                    if r["kawasan_id"].strip() == k["id"]]
        if not kejadian:
            continue
        d = ambil("https://historical-forecast-api.open-meteo.com/v1/forecast", {
            "latitude": k["lat"], "longitude": k["lon"], "hourly": "precipitation",
            "start_date": "2022-01-01", "end_date": (kini - timedelta(days=2)).date().isoformat(),
            "timezone": "Asia/Kuala_Lumpur"})
        masa, hujan = ke_masa(d["hourly"]["time"]), d["hourly"]["precipitation"]
        print("\n%s: %d kejadian" % (k["nama"], len(kejadian)))
        for baris in cadang_ambang(masa, hujan, kejadian, [int(j) for j in k["ambang_mm"]]):
            print("  " + baris)
        if len(kejadian) < 5:
            print("  Kurang daripada 5 kejadian: anggap cadangan ini sementara.")
    return 0


def cadang_ambang(masa, hujan, kejadian, tetingkap):
    hasil = []
    tahun = max(len(masa) / 8766, 0.1)
    for j in sorted(tetingkap):
        jumlah = {}
        for i in range(j - 1, len(masa)):
            w = hujan[i - j + 1:i + 1]
            if None not in w:
                jumlah[masa[i]] = sum(w)
        # Hujan maksimum dari 12 jam sebelum hingga 3 jam selepas banjir bermula.
        puncak = []
        for e in kejadian:
            v = [x for t, x in jumlah.items() if e - timedelta(hours=12) <= t <= e + timedelta(hours=3)]
            if v:
                puncak.append(max(v))
        if not puncak:
            hasil.append("%d jam: tiada data hujan bagi tarikh kejadian" % j)
            continue
        cadangan = math.floor(min(puncak))
        if cadangan < 5:
            hasil.append("%d jam: model tidak mengesan hujan bagi sekurang-kurangnya satu kejadian (%.0f mm). "
                         "Jangan guna; perlu tolok hujan setempat." % (j, min(puncak)))
            continue
        palsu = {t.date() for t, x in jumlah.items() if x >= cadangan
                 and not any(abs(t - e) <= timedelta(hours=24) for e in kejadian)}
        hasil.append("%d jam: cadangan %d mm (julat kejadian %.0f-%.0f mm), kira-kira %.1f hari amaran palsu setahun"
                     % (j, cadangan, min(puncak), max(puncak), len(palsu) / tahun))
    return hasil


def uji_telegram():
    if hantar_telegram("Ujian sistem amaran banjir kilat. Tiada tindakan diperlukan."):
        print("Mesej ujian dihantar.")
        return 0
    print("Tetapkan TELEGRAM_BOT_TOKEN dan TELEGRAM_CHAT_ID dahulu.")
    return 1


if __name__ == "__main__":
    arahan = {"semak": semak, "demo": demo, "kalibrasi": kalibrasi, "uji-telegram": uji_telegram}
    if len(sys.argv) != 2 or sys.argv[1] not in arahan:
        raise SystemExit(__doc__)
    for aliran in (sys.stdout, sys.stderr):
        aliran.reconfigure(encoding="utf-8", errors="replace")
    try:
        raise SystemExit(arahan[sys.argv[1]]())
    except RalatData as e:
        raise SystemExit("RALAT: %s" % e)
