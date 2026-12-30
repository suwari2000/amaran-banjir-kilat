"use strict";
// Waktu tempatan Malaysia. Jangan gunakan tarikh UTC pelayar untuk memilih hari.
function tarikhMY(ms = Date.now()) {
  return new Date(ms + 8*3600000).toISOString().slice(0,16);
}

function sahMY(s) {
  if (typeof s !== "string" || !/^\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d)?$/.test(s)) return NaN;
  return Date.parse(s + "+08:00");
}

function amaranAktif(senarai, kini = Date.now()) {
  return senarai.filter(a => sahMY(a?.valid_from) <= kini && kini < sahMY(a.valid_to)
    && typeof a.text_bm === "string" && a.text_bm.trim());
}

function ppsSah(senarai, kini = Date.now()) {
  return senarai.filter(p => {
    const umur = kini - sahMY(p?.masa);
    if (!(umur >= 0 && umur < 3600000) || p.status !== "dibuka") return false;
    if (![p.nama,p.daerah,p.negeri,p.agensi].every(v=>typeof v==="string" && v.trim())) return false;
    try {
      const u = new URL(p.sumber);
      return u.protocol==="https:" && u.hostname.endsWith(".gov.my") && !u.username && !u.password;
    } catch { return false; }
  });
}

let rasmi = {}, sedang = false, semakan = 0;
const sumber = {
  negeri:"https://api.data.gov.my/weather/forecast?contains=St@location__location_id&limit=120",
  amaran:"https://api.data.gov.my/weather/warning?limit=50",
  pps:"pps.json"
};

async function bacaRasmi(url) {
  const c = new AbortController();
  const timer = setTimeout(()=>c.abort(),15000);
  try {
    const r = await fetch(url,{cache:"no-store",signal:c.signal});
    if (!r.ok) return null;
    const rows = await r.json();
    return Array.isArray(rows) ? rows : null;
  } catch { return null; }
  finally { clearTimeout(timer); }
}

function ramalanNegeri(negeri) {
  const tempat = negeri.replace("W.P.","WP");
  return rasmi.negeri?.find(r=>r?.location?.location_name===tempat && r.date===tarikhMY().slice(0,10));
}

function panelNegeri(negeri) {
  const area = unsur("div");
  area.className = "met";
  const r = ramalanNegeri(negeri);
  area.append(unsur("b","MET Malaysia · "+negeri+" · "+tarikhMY().slice(0,10)));
  if (!r) area.append(unsur("p",sedang?"Memuatkan ramalan negeri…":"Ramalan negeri tidak tersedia."));
  else for (const [nama,key] of [["Pagi","morning"],["Petang","afternoon"],["Malam","night"]]) {
    const ayat = unsur("p");
    ayat.append(unsur("strong",nama+"  "),r[key+"_forecast"] || "—");
    area.append(ayat);
  }
  return area;
}

function paparRasmi() {
  const a = get("warnings"), p = get("centres");
  a.replaceChildren();
  p.replaceChildren();
  const aktif = amaranAktif(rasmi.amaran || []);
  get("alertLink").textContent=aktif.length ? aktif.length+" amaran MET Malaysia · Seluruh negara" :
    rasmi.amaran ? "Tiada amaran bertempoh aktif dalam respons MET" : "Amaran MET tidak dapat disemak";
  get("headline").textContent=aktif.length ? aktif.map(w=>w.heading_bm || "Amaran cuaca").join("  ·  ") : "Semak portal MET Malaysia untuk kepastian.";
  get("alertLink").closest("a").classList.toggle("aktif",aktif.length>0);
  a.append(unsur("small","Semakan MYT "+tarikhMY(semakan).replace("T"," ")+" · Seluruh Malaysia"));
  if (!aktif.length) a.append(unsur("p",rasmi.amaran ?
    "Tiada amaran bertempoh aktif dalam respons. Semak juga MET Malaysia." :
    "Amaran tidak dapat disemak. Rujuk MET Malaysia."));
  for (const w of aktif) {
    const d = unsur("details");
    d.append(unsur("summary",(w.heading_bm || "Amaran cuaca")+" · hingga "+w.valid_to.slice(0,16).replace("T"," ")),
      unsur("p",w.text_bm));
    a.append(d);
  }
  const pusat = ppsSah(rasmi.pps || []);
  if (!pusat.length) p.append(unsur("strong","Status PPS belum disahkan di sini. Semak terus dengan JKM."));
  for (const item of pusat) {
    const pautan = unsur("a","Laporan rasmi");
    pautan.href=item.sumber;
    p.append(unsur("h3",item.nama+" · "+item.daerah+", "+item.negeri),
      unsur("p","Dilaporkan dibuka oleh "+item.agensi+" · "+item.masa.replace("T"," ")+" MYT"),pautan);
  }
}

async function muatRasmi() {
  if (sedang) return;
  sedang=true;
  berita();
  const entries = await Promise.all(Object.entries(sumber).map(async ([k,url])=>[k,await bacaRasmi(url)]));
  rasmi=Object.fromEntries(entries);
  semakan=Date.now();
  sedang=false;
  paparRasmi();
  papar();
}

function semakRasmi() {
  if (document.hidden) return;
  if (Date.now()-semakan>=900000) {
    if (semakan && !sedang) {
      rasmi={};
      paparRasmi();
      papar();
    }
    muatRasmi();
  } else if (semakan) {
    // Padam laporan tamat tanpa menutup butiran yang masih sah.
    const bil = amaranAktif(rasmi.amaran || []).length;
    if (bil!==get("warnings").querySelectorAll("details").length ||
        ppsSah(rasmi.pps || []).length!==get("centres").querySelectorAll("h3").length) paparRasmi();
    if (tarikhMY(semakan).slice(0,10)!==tarikhMY().slice(0,10)) muatRasmi();
  }
}

const akhbar = {"BH":"bharian.com.my","NST":"nst.com.my","Utusan":"utusan.com.my"};
async function berita() {
  const panel=get("feed");
  let hasil;
  try {
    const res=await fetch("berita.json",{cache:"no-store",signal:AbortSignal.timeout(12000)});
    if (res.ok) hasil=await res.json();
  } catch { /* Kekalkan pautan penerbit semasa gangguan. */ }
  panel.replaceChildren();
  const umur=Date.now()-Date.parse(hasil?.masa);
  const segar=umur>=0 && umur<3*3600000;
  panel.append(unsur("small",segar?"Semakan RSS "+tarikhMY(Date.parse(hasil.masa)).replace("T"," ")+" MYT":"Suapan semasa tidak tersedia."));
  for (const [nama,domain] of Object.entries(akhbar)) {
    const items=segar && hasil.media?.[nama];
    const pautan=unsur("a",nama+" ↗");
    pautan.href="https://www."+domain+"/";
    panel.append(pautan);
    let bil=0;
    for (const v of Array.isArray(items)?items:[]) {
      const ms=Date.parse(v?.masa);
      if (!(ms<=Date.now() && ms>Date.now()-86400000)) continue;
      let u;
      try {u=new URL(v.link);} catch {continue;}
      if (u.protocol!=="https:" || ![domain,"www."+domain].includes(u.hostname)) continue;
      const link=unsur("a",tarikhMY(ms).replace("T"," ")+" MYT · "+v.tajuk);
      link.href=u.href;
      panel.append(link);
      bil++;
    }
    if (!bil) panel.append(unsur("small",Array.isArray(items)?"Tiada tajuk sepadan dalam suapan.":"Suapan tidak dapat disahkan."));
  }
}
