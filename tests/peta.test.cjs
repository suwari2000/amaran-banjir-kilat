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
