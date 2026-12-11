// trades_<d>.dbn.zst -> trades_<d>.csv (tsRecvMs,priceTicks,size,side); bars_<d> -> bars_<d>.csv (tsMs,o,h,l,c,v) front contract only
import { readFileSync, writeFileSync } from "node:fs";
import { decodeDbn, unzstd } from "/home/user/orderflow-platform/packages/databento/src/index.ts";
const [dir, d] = process.argv.slice(2);
const recs = (f: string) => decodeDbn(unzstd(new Uint8Array(readFileSync(`${dir}/${f}`)))).records as any[];
const b = recs(`bars_${d}.dbn.zst`).filter((r) => r.kind === "ohlcv");
const inst = b[0].instrumentId;
writeFileSync(`${dir}/bars_${d}.csv`, b.filter((r) => r.instrumentId === inst).map((r) => [r.tsEvent.ms, r.open / 1e9, r.high / 1e9, r.low / 1e9, r.close / 1e9, r.volume].join(",")).join("\n"));
const t = recs(`trades_${d}.dbn.zst`).filter((r) => r.kind === "trade" && r.instrumentId === inst);
writeFileSync(`${dir}/trades_${d}.csv`, t.map((r) => [r.tsRecv.ms, Math.round(r.price / 2.5e8), r.size, r.side].join(",")).join("\n"));
console.log(d, inst, b.length, t.length);
