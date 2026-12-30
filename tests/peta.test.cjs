// Jalankan dengan node --test tests/peta.test.cjs
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const ctx = vm.createContext({Date});
const skrip = fs.readFileSync("docs/peta.js","utf8");
vm.runInContext(skrip.slice(0,skrip.indexOf("get(\"place\").onchange")),ctx);

test("Jumlah menggunakan jam tamat dan melintasi tengah malam", () => {
  const time = Array.from({length:25}, (_,i) =>
    new Date(Date.UTC(2026,0,1,22+i)).toISOString().slice(0,16));
  const precipitation = Array(25).fill(2);
  precipitation[0] = 100;
  const jam = {time,precipitation};
  const mula = "2026-01-01T22:45";
  assert.equal(ctx.jumlah(jam,mula,6),12);
  assert.equal(ctx.jumlah(jam,mula,24),48);
  precipitation[10] = null;
  assert.equal(ctx.jumlah(jam,mula,24),null);
  assert.equal(ctx.jumlah(jam,mula,6),12);
  time[3]=time[2];
  assert.equal(ctx.jumlah(jam,mula,6),null);
});

test("Masa tidak sah dan data lama tidak dipaparkan", () => {
  for (const time of ["2001-01-01T00:00","rosak",undefined])
    assert.equal(ctx.baca({current:{time}}),null);
});

vm.runInContext(fs.readFileSync("docs/rasmi.js","utf8"),ctx);
ctx.URL=URL;
test("Arah angin menuju dan jam hujan diselaraskan",()=>{
  const d={current:{time:"2026-12-31T23:45"},hourly:{time:["2027-01-01T00:00"],
    wind_direction_10m:[270],wind_speed_10m:[5],precipitation:[8]}};
  assert.equal(ctx.jamModel(d,1).arah,90);
  assert.equal(ctx.jamModel(d,1).hujan,8);
  assert.equal(ctx.jamModel(d,2).hujan,undefined);
});
test("Amaran dan PPS luput, pautan media tidak mengesahkan PPS",()=>{
  const now=Date.parse("2026-01-01T00:00:00+08:00");
  const w={valid_from:"2025-12-31T23:00:00",valid_to:"2026-01-01T00:30:00",text_bm:"Contoh"};
  assert.equal(ctx.amaranAktif([w],now).length,1);
  assert.equal(ctx.amaranAktif([w],now+1800000).length,0);
  const p={masa:"2025-12-31T23:30",agensi:"Contoh",nama:"Contoh",daerah:"A",negeri:"B",status:"dibuka",sumber:"https://www.jkm.gov.my/"};
  assert.equal(ctx.ppsSah([p],now).length,1);
  assert.equal(ctx.ppsSah([p],now+1800000).length,0);
  assert.equal(ctx.ppsSah([{...p,sumber:"https://media.example/"},{...p,status:"tutup"}],now).length,0);
});
