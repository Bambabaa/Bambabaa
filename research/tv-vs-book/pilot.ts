// Rebuild the full book for one day from local MBO pieces; once a second write levels within ±80 ticks (20 pts) of mid.
import { readFileSync, readdirSync, createWriteStream } from "node:fs";
import { unzstd, scanDbn } from "/home/user/orderflow-platform/packages/databento/src/index.ts";
import { OrderBook, MBO_RECORD } from "/home/user/orderflow-platform/packages/core/src/index.ts";
const [dir, out] = process.argv.slice(2);
const INST = 261401, FIX = 250_000_000, BAND = 80, T32 = 2 ** 32;
const files = readdirSync(dir).filter((f) => f.endsWith(".dbn.zst")).sort((a, b) => ((+a.slice(0, 4) + 100) % 2400) - ((+b.slice(0, 4) + 100) % 2400));
const book = new OrderBook(); const w = createWriteStream(out);
let sec = -1, rows = 0, recs = 0, peak = 0; const t0 = Date.now();
const emit = (s: number) => {
  const bb = book.bestBid(), ba = book.bestAsk(); if (bb == null || ba == null) return;
  const mid = (bb + ba) / 2;
  const lv = (side: "B" | "A") => book.depth(side, 200).filter((l) => Math.abs(l.ticks - mid) <= BAND).map((l) => l.ticks + ":" + l.size).join(",");
  w.write(s + "|" + bb + "|" + ba + "|" + lv("B") + "|" + lv("A") + "\n"); rows++;
};
for (const f of files) {
  const bytes = unzstd(new Uint8Array(readFileSync(`${dir}/${f}`)));
  scanDbn(bytes, (v, o) => {
    if (v.getUint8(o + 1) !== MBO_RECORD.rtype || v.getUint32(o + 4, true) !== INST) return;
    const s = Math.floor((v.getUint32(o + MBO_RECORD.tsRecv + 4, true) * T32 + v.getUint32(o + MBO_RECORD.tsRecv, true)) / 1e9);
    if (sec !== -1 && s !== sec) emit(sec);
    book.applyRaw(v, o, FIX); sec = s; recs++;
  });
  peak = Math.max(peak, process.memoryUsage().rss);
}
emit(sec); w.end();
console.log(JSON.stringify({ files: files.length, first: files[0], recs, rows, secs: (Date.now() - t0) / 1000, peakRssMB: Math.round(peak / 1e6), unknown: (book as any).unknown, outOfRange: (book as any).outOfRange }));
