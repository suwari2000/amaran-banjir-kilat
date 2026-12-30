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

function jamModel(d, n) {
  const a = d?.hourly;
  const jam = waktu(d?.current?.time?.slice(0,13)+":00") + n*3600000;
  const i = a?.time?.findIndex(t=>waktu(t)===jam);
  if (!(i>=0)) return {};
  const hujan=a.precipitation?.[i], arah=a.wind_direction_10m?.[i], laju=a.wind_speed_10m?.[i];
  return {hujan:finite(hujan) && hujan>=0 ? hujan : null, laju,
    arah:finite(arah) && arah>=0 && arah<=360 && laju>0 ? (arah+180)%360 : null};
}

function baca(d) {
  const masa = d?.current?.time;
  const umur = Date.now() - waktu(masa);
  if (!(umur >= -300000 && umur <= 3600000)) return null;
  return {masa, suhu:d.current.temperature_2m, kod:d.current.weather_code,
    enam:jumlah(d.hourly,masa,6), hari:jumlah(d.hourly,masa,24), harian:d.daily};
}

let tempoh = 0, haba = true, pemain;
let data = [], pilihan = 0, gagal = false, terakhir = 0;
const rendah = m => finite(m) && m <= 10;
function unsur(tag, teks) {
  const e = document.createElement(tag);
  if (teks != null) e.textContent = teks;
  return e;
}

function ikonCuaca(k) {
  const el = unsur("div");
  el.className = "weather";
  el.setAttribute("aria-hidden","true");
  const jenis = cuaca(k);
  const suria = '<circle cx="60" cy="29" r="21" fill="#ffbe48"/>';
  const awan = '<path d="M21 62a16 16 0 0 1 0-32 24 24 0 0 1 46 5 14 14 0 1 1 5 27Z" fill="#bfdef2" stroke="#267499" stroke-width="3"/>';
  const hujan = '<path d="M26 71l-5 10m24-10-5 10m24-10-5 10" stroke="#168ac0" stroke-linecap="round" stroke-width="5"/>';
  const kilat = '<path d="M47 49L32 72h12l-2 17 17-25H46Z" fill="#ffbb29" stroke="#975600"/>';
  el.innerHTML = '<svg viewBox="0 0 95 95">'+(k<=2?suria:"")+(k===0?"":awan)+
    (jenis==="Ribut petir"?kilat:["Hujan","Renyai"].includes(jenis)?hujan:"")+"</svg>";
  return el;
}

function cartaJam(r) {
  const chart=unsur("div");
  chart.className="chart";
  const nilaiJam=Array.from({length:12},(_,i)=>jamModel(data[r.i],i+1).hujan);
  const max=Math.max(1,...nilaiJam.filter(finite));
  const mula=Number(r.d.masa.slice(11,13));
  nilaiJam.forEach((v,i)=>{
    const btn=unsur("button"), bar=unsur("span");
    const jam=String((mula+i)%24).padStart(2,"0");
    btn.title=jam+":00 · "+(finite(v)?mm(v):"Tiada data");
    btn.setAttribute("aria-label",btn.title);
    btn.setAttribute("aria-pressed",String(i+1===tempoh));
    if (finite(v)) bar.style.height=(v===0?0:3+v/max*42)+"px";
    else bar.textContent="–";
    btn.append(bar,unsur("small",jam));
    btn.onclick=()=>{henti();tukarJam(i+1);get("forecast").querySelectorAll(".chart button")[i].focus({preventScroll:true});};
    chart.append(btn);
  });
  return chart;
}

function butiran(r) {
  const f = get("forecast");
  const terbuka=f.querySelector("details")?.open;
  f.replaceChildren();
  if (!r) {
    f.append(unsur("p","Tiada titik yang memenuhi penapis dengan data ketinggian tersedia."));
    return;
  }
  const {negeri,m,d} = r;
  if (!d) {
    f.append(unsur("p","Cuaca semasa tidak diketahui. Rujuk JPS dan MET Malaysia."),panelNegeri(negeri));
    return;
  }
  const hero=unsur("div"), label=unsur("div");
  hero.className="current";
  label.append(unsur("b",suhu(d.suhu)),unsur("span",cuaca(d.kod)),
    unsur("small","Model "+d.masa.slice(11)+" MYT · "+nilai(m," m")+(rendah(m)?" · Titik rendah":"")));
  hero.append(label);
  if(cuaca(d.kod)!=="—") hero.append(ikonCuaca(d.kod));
  f.append(hero);
  const j = jamModel(data[r.i],tempoh || 1);
  const box = unsur("div");
  box.className = "metrics";
  for (const [jam,hujan] of [[6,d.enam],[24,d.hari]]) {
    const kad = unsur("div");
    kad.append(unsur("small","Hujan "+jam+" jam"),unsur("b",mm(hujan)));
    box.append(kad);
  }
  const n=tempoh||1;
  const h=String((Number(d.masa.slice(11,13))+n-1)%24).padStart(2,"0");
  f.append(box,unsur("h3","Hujan setiap jam · 12 jam"),cartaJam(r),
    unsur("small",h+":00 · "+mm(j.hujan)+" · Angin "+nilai(j.laju," km/j")+
      (finite(j.arah)?" menuju "+j.arah+"° dari utara":"")),panelNegeri(negeri));
  const lanjut=unsur("details");
  lanjut.open=!!terbuka;
  lanjut.append(unsur("summary","Ramalan 7 hari"));
  f.append(lanjut);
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
  lanjut.append(jadual, unsur("small","— = data tidak tersedia. Jumlah harian mengikut hari kalendar."));
}

function papar() {
  const semua = lokasi.map(([nama,negeri,lat,lon,alt],i) =>
    ({nama,negeri,lat,lon,i,m:data[i]?.elevation ?? alt,d:baca(data[i])}));
  const aktif = semua.filter(r => r.d);
  get("status").textContent = (gagal ? "Kemas kini gagal. " : "") +
    (aktif.length ? "Open-Meteo · "+aktif.length+" daripada "+semua.length+" lokasi mempunyai data semasa" :
      "Tiada data cuaca terkini. Semak sumber rasmi.");
  const masaAsas = aktif[0]?.d.masa.slice(0,13);
  const mula = waktu(masaAsas+":00");
  const dari = mula+Math.max(0,tempoh-1)*3600000;
  get("slot").textContent = finite(mula) ? tarikhMY(dari).replace("T"," ")+" hingga "+
    tarikhMY(mula+(tempoh||6)*3600000).replace("T"," ")+" MYT" : "Masa model belum tersedia";
  const senarai = semua.filter(r => !get("low").checked || rendah(r.m));
  if (!senarai.some(r => r.i===pilihan)) pilihan = senarai[0]?.i;
  const pilih = i => { henti(); pilihan=i; papar(); };
  get("place").replaceChildren();
  get("rows").replaceChildren();
  get("barat").replaceChildren();
  get("timur").replaceChildren();
  for (const r of senarai) {
    const {nama,i,lat,lon,d} = r;
    get("place").add(new Option(nama+" · "+r.negeri,i,false,i===pilihan));
    const barat = lon < 106;
    const [x,y,w,h] = barat ? [99.35,6.95,5.35,5.95] : [109.2,7.55,10.5,6.95];
    const pin = unsur("button");
    const j = jamModel(data[i],tempoh || 1);
    const sama = d && d.masa.slice(0,13)===masaAsas;
    const hujan = sama ? (tempoh ? j.hujan : d.enam) : null;
    pin.className = "pin "+(!finite(hujan)?"unknown":hujan>=10?"heavy":hujan>=5?"wet":hujan>0?"light":"");
    if (tempoh && sama && finite(j.arah)) {
      const anak = unsur("span");
      anak.className = "wind";
      anak.style.transform = "translate(-50%,-50%) rotate("+j.arah+"deg) translateY(-15px)";
      pin.append(anak);
    }
    pin.style.left = ((lon-x)/w*100)+"%";
    pin.style.top = ((y-lat)/h*100)+"%";
    if (haba && hujan>0) {
      const halo=unsur("div");
      halo.className=pin.className.replace("pin","halo");
      halo.style.left=pin.style.left;
      halo.style.top=pin.style.top;
      halo.style.opacity=String(Math.min(1,0.38+hujan/12));
      get(barat?"barat":"timur").append(halo);
    }
    pin.title = nama+" · "+mm(hujan);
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
  const carian=get("search").value.trim().toLowerCase();
  const padanan=senarai.filter(r=>(r.nama+" "+r.negeri).toLowerCase().includes(carian));
  get("count").textContent="Lokasi pemantauan ("+padanan.length+")";
  get("empty").hidden=padanan.length>0;
  for (const {nama,negeri,i,m,d} of padanan) {
    const tr = get("rows").insertRow();
    if (i===pilihan) tr.className="selected";
    const btn = unsur("button",nama);
    btn.onclick = () => { pilih(i); get("forecast").scrollIntoView(); };
    tr.insertCell().append(btn,unsur("small",negeri));
    for (const teks of [d?suhu(d.suhu)+" · "+cuaca(d.kod):"Tiada data",mm(d?.enam),mm(d?.hari),nilai(m," m")])
      tr.insertCell().textContent = teks;
  }
  get("slider").setAttribute("aria-valuetext",get("period").selectedOptions[0].textContent);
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
      "&current=temperature_2m,weather_code&hourly=precipitation,wind_speed_10m,wind_direction_10m"+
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
get("place").onchange=e=>{henti();pilihan=Number(e.target.value);papar();};
get("search").oninput=()=>{henti();papar();};
get("low").onchange=papar;
for (let n=1;n<=12;n++) get("period").add(new Option("Jam ke-"+n+" · Hujan dan angin",n));
function henti() {
  clearInterval(pemain);
  pemain=null;
  get("play").textContent=tempoh>0 && tempoh<12?"▶ Sambung":"▶ Main 12 jam";
  get("play").classList.remove("aktif");
}
function tukarJam(n) {
  tempoh=n;
  if (!pemain) get("play").textContent=n>0 && n<12?"▶ Sambung":"▶ Main 12 jam";
  get("period").value=n;
  get("slider").value=n;
  papar();
}
get("period").onchange=get("slider").oninput=e=>{henti();tukarJam(Number(e.target.value));};
get("heat").onclick=()=>{haba=!haba;get("heat").setAttribute("aria-pressed",String(haba));papar();};
get("play").onclick=()=>{
  if (pemain) return henti();
  tukarJam(tempoh>0 && tempoh<12 ? tempoh : 1);
  get("play").textContent="Ⅱ Jeda";
  get("play").classList.add("aktif");
  pemain=setInterval(()=>{if(tempoh===12 || document.hidden) henti(); else tukarJam(tempoh+1);},1800);
};
function jamKini() {get("clock").textContent=new Date().toLocaleString("ms-MY",{timeZone:"Asia/Kuala_Lumpur",day:"numeric",month:"short",hour:"2-digit",minute:"2-digit",hour12:false})+" MYT";}
jamKini();
setInterval(jamKini,15000);
get("refresh").onclick=()=>{muat();muatRasmi();};
for (const box of document.querySelectorAll(".portal")) box.ontoggle=()=>{
  const frame=box.querySelector("iframe");
  if (box.open && !frame.hasAttribute("src")) frame.src=frame.dataset.src;
};
document.addEventListener("visibilitychange",semakRasmi);
setInterval(semakRasmi,60000);
muatRasmi();
function semak() {
  if (document.hidden || get("refresh").disabled) return;
  if (data.some(d=>!baca(d))) papar();
  if (Date.now()-terakhir>=900000) muat();
}
document.addEventListener("visibilitychange",semak);
setInterval(semak,60000);
muat();
