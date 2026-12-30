"use strict";
const get = id => document.getElementById(id);
const finite = Number.isFinite;
const nilai = (v, unit) => finite(v) ? Number(v.toFixed(1)) + unit : "—";
const mm = v => nilai(v, " mm");
const suhu = v => nilai(v, "°C");
const waktu = s => Date.parse(s + "+08:00");

function cuaca(k) {
  if (k === 0) return "Cerah";
  if ([1,2].includes(k)) return "Separa berawan";
  if (k === 3) return "Mendung";
  if ([45,48].includes(k)) return "Berkabus";
  if ([51,53,55].includes(k)) return "Renyai";
  if ([61,63,65,80,81,82].includes(k)) return "Hujan";
  if ([95,96,99].includes(k)) return "Ribut petir";
  return "—";
}

// Nilai hujan Open-Meteo ialah jumlah bagi jam yang berakhir pada cap masa itu.
function jumlah(hourly, masa, jam) {
  const mula = Math.floor(waktu(masa) / 3600000) * 3600000;
  const i = hourly?.time?.findIndex(s => waktu(s) === mula);
  if (!(i >= 0)) return null;
  let total = 0;
  for (let n=1; n<=jam; n++) {
    const v = hourly.precipitation?.[i+n];
    if (waktu(hourly.time[i+n]) !== mula+n*3600000 || !finite(v) || v < 0) return null;
    total += v;
  }
  return Math.round(total*10)/10;
}

function baca(d) {
  const masa = d?.current?.time;
  const umur = Date.now() - waktu(masa);
  if (!(umur >= -300000 && umur <= 3600000)) return null;
  return {masa, suhu:d.current.temperature_2m, kod:d.current.weather_code,
    enam:jumlah(d.hourly,masa,6), hari:jumlah(d.hourly,masa,24), harian:d.daily};
}

let data = [], pilihan = 0, gagal = false, terakhir = 0;
const rendah = m => finite(m) && m <= 10;
function unsur(tag, teks) {
  const e = document.createElement(tag);
  if (teks != null) e.textContent = teks;
  return e;
}

function butiran(r) {
  const f = get("forecast");
  f.replaceChildren();
  if (!r) {
    f.append(unsur("p","Tiada titik yang memenuhi penapis dengan data ketinggian tersedia."));
    return;
  }
  const {nama,negeri,m,d} = r;
  f.append(unsur("h2",nama),unsur("small",negeri+" · "+nilai(m," m")+" "+(rendah(m)?"· Titik rendah":"")));
  if (rendah(m)) f.append(unsur("p","Semak paras sungai dan keadaan saliran berdekatan."));
  if (!d) {
    f.append(unsur("p","Cuaca tidak diketahui. Rujuk JPS dan MET Malaysia."));
    return;
  }
  const t = unsur("div",suhu(d.suhu)+" · "+cuaca(d.kod));
  t.className = "big";
  f.append(t,unsur("small","Masa model "+d.masa.replace("T"," ")+" MYT"));
  const box = unsur("div");
  box.className = "metrics";
  for (const [jam,hujan] of [[6,d.enam],[24,d.hari]]) {
    const kad = unsur("div");
    kad.append(unsur("small","Hujan "+jam+" jam"),unsur("b",mm(hujan)));
    box.append(kad);
  }
  f.append(box,unsur("h2","Ramalan 7 hari"));
  const a = d.harian;
  const jadual = unsur("table"), kepala = jadual.createTHead().insertRow();
  for (const label of ["Tarikh","Cuaca","Min–maks °C","Hujan"]) kepala.append(unsur("th",label));
  const badan = jadual.createTBody();
  for (let i=0;i<7;i++) {
    const tr = badan.insertRow();
    const tarikh = a?.time?.[i]?.slice(5).split("-").reverse().join("/");
    const julat = [a?.temperature_2m_min?.[i],a?.temperature_2m_max?.[i]];
    for (const teks of [tarikh || "—",cuaca(a?.weather_code?.[i]),julat.every(finite)?julat.map(Math.round).join("–"):"—",mm(a?.precipitation_sum?.[i])])
      tr.insertCell().textContent = teks;
  }
  f.append(jadual, unsur("small","— = data tidak tersedia. Jumlah harian mengikut hari kalendar."));
}

function papar() {
  const semua = lokasi.map(([nama,negeri,lat,lon,alt],i) =>
    ({nama,negeri,lat,lon,i,m:data[i]?.elevation ?? alt,d:baca(data[i])}));
  const aktif = semua.filter(r => r.d);
  get("status").textContent = (gagal ? "Kemas kini gagal. " : "") +
    (aktif.length ? "Data model tersedia untuk "+aktif.length+" daripada "+semua.length+" lokasi." :
      "Tiada data cuaca terkini. Semak sumber rasmi.");
  const senarai = semua.filter(r => !get("low").checked || rendah(r.m));
  if (!senarai.some(r => r.i===pilihan)) pilihan = senarai[0]?.i;
  const pilih = i => { pilihan=i; papar(); };
  get("place").replaceChildren();
  get("rows").replaceChildren();
  get("barat").replaceChildren();
  get("timur").replaceChildren();
  get("count").textContent = senarai.length+" lokasi · Hujan 6 jam tertinggi dahulu";
  for (const r of senarai) {
    const {nama,i,lat,lon,d} = r;
    get("place").add(new Option(nama+" · "+r.negeri,i,false,i===pilihan));
    const barat = lon < 106;
    const [x,y,w,h] = barat ? [99.35,6.95,5.35,5.95] : [109.2,7.55,10.5,6.95];
    const pin = unsur("button");
    pin.className = "pin "+(!finite(d?.enam)?"unknown":d.enam>=10?"wet":d.enam>0?"light":"");
    pin.style.left = ((lon-x)/w*100)+"%";
    pin.style.top = ((y-lat)/h*100)+"%";
    pin.title = nama+" · "+mm(d?.enam);
    pin.setAttribute("aria-label",pin.title);
    pin.setAttribute("aria-pressed",String(i===pilihan));
    if (i===pilihan) {
      const namaPin = unsur("span",nama);
      namaPin.className="namaPin";
      namaPin.style.left = Math.max(24,Math.min(76,(lon-x)/w*100))+"%";
      namaPin.style.top = pin.style.top;
      get(barat?"barat":"timur").append(namaPin);
    }
    pin.onclick = () => { pilih(i); get("forecast").scrollIntoView({block:"nearest"}); };
    get(barat?"barat":"timur").append(pin);
  }
  senarai.sort((a,b) => (b.d?.enam??-1)-(a.d?.enam??-1));
  for (const {nama,negeri,i,m,d} of senarai) {
    const tr = get("rows").insertRow();
    if (i===pilihan) tr.className="selected";
    const btn = unsur("button",nama);
    btn.onclick = () => { pilih(i); get("forecast").scrollIntoView(); };
    tr.insertCell().append(btn,unsur("small",negeri));
    for (const teks of [d?suhu(d.suhu)+" · "+cuaca(d.kod):"Tiada data",mm(d?.enam),mm(d?.hari),nilai(m," m")])
      tr.insertCell().textContent = teks;
  }
  butiran(semua[pilihan]);
}

async function muat() {
  if (get("refresh").disabled) return;
  get("refresh").disabled=true;
  get("status").textContent="Menghubungi Open-Meteo…";
  const kawal = new AbortController();
  const had = setTimeout(()=>kawal.abort(),20000);
  try {
    const url = "https://api.open-meteo.com/v1/forecast?latitude="+lokasi.map(x=>x[2]).join(",")+
      "&longitude="+lokasi.map(x=>x[3]).join(",")+
      "&current=temperature_2m,weather_code&hourly=precipitation"+
      "&daily=temperature_2m_min,temperature_2m_max,precipitation_sum,weather_code&timezone=Asia%2FKuala_Lumpur&forecast_days=7";
    const res = await fetch(url,{signal:kawal.signal,cache:"no-store"});
    if (!res.ok) throw Error(res.status);
    const hasil = await res.json();
    if (!Array.isArray(hasil) || hasil.length!==lokasi.length) throw Error("Bilangan lokasi tidak sepadan");
    data=hasil;
    gagal=false;
  } catch {
    gagal=true;
  } finally {
    clearTimeout(had);
    terakhir=Date.now();
    get("refresh").disabled=false;
    papar();
  }
}
get("place").onchange=e=>{pilihan=Number(e.target.value);papar();};
get("low").onchange=papar;
get("refresh").onclick=muat;
function semak() {
  if (document.hidden || get("refresh").disabled) return;
  if (data.some(d=>!baca(d))) papar();
  if (Date.now()-terakhir>=900000) muat();
}
document.addEventListener("visibilitychange",semak);
setInterval(semak,60000);
muat();
