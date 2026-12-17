// Sample weeks worked out by hand from the award schedules. Run: node --test test/
const test = require("node:test");
const assert = require("node:assert");
const C = require("../src/calc.js");
const R = require("../src/rates.js");

const person = (o) => Object.assign({ award: "retail", level: "L1", age: 21, moreThan6Months: false, state: "NSW", schoolStudent: false }, o);
const total = (shift, p) => {
  const r = C.calcShift(shift, person(p));
  if (r.error) throw new Error(r.error);
  return r;
};

test("1. Retail L1, 16, Saturday 9-3 with 30 min break", () => {
  assert.strictEqual(total({ date: "2027-01-09", start: "09:00", end: "15:00", breakMins: 30 }, { age: 16 }).total, 114.79);
});

test("2. Retail L1, 17, Thursday 4-9 pm splits at 6 pm", () => {
  assert.strictEqual(total({ date: "2027-01-07", start: "16:00", end: "21:00" }, { age: 17 }).total, 116.84);
});

test("3. Retail L1, 18 with more than 6 months, Sunday 10-4, 30 min break", () => {
  assert.strictEqual(total({ date: "2027-01-10", start: "10:00", end: "16:00", breakMins: 30 }, { age: 18, moreThan6Months: true }).total, 200.81);
});

test("4. Retail L1 adult, Christmas Day NSW", () => {
  assert.strictEqual(total({ date: "2026-12-25", start: "08:00", end: "12:00" }, {}).total, 278.12);
});

test("5. Fast food L1, 17, Friday 6 pm to 12:30 am crosses into Saturday", () => {
  const r = total({ date: "2027-01-08", start: "18:00", end: "00:30" }, { award: "fastfood", age: 17 });
  assert.strictEqual(r.total, 141.02);
});

test("6. Fast food Sunday: level 2 gets 175%, level 1 gets 150%", () => {
  assert.strictEqual(total({ date: "2027-01-10", start: "11:00", end: "15:00" }, { award: "fastfood", level: "L2", age: 16 }).total, 103.12);
  assert.strictEqual(total({ date: "2027-01-10", start: "11:00", end: "15:00" }, { award: "fastfood", level: "L1", age: 16 }).total, 83.48);
});

test("7. Retail minimum 3 hours, and 1.5 hours for a school student after school", () => {
  const a = total({ date: "2027-01-12", start: "16:00", end: "18:00" }, { age: 15 });
  assert.strictEqual(a.total, 46.92);
  const b = total({ date: "2027-01-12", start: "16:00", end: "18:00" }, { age: 15, schoolStudent: true });
  assert.strictEqual(b.total, 31.28);
});

test("8. Christmas Eve is a part-day holiday from 6 pm in Queensland, not in NSW", () => {
  assert.strictEqual(total({ date: "2026-12-24", start: "16:00", end: "20:00" }, { state: "QLD" }).total, 208.58);
  assert.strictEqual(total({ date: "2026-12-24", start: "16:00", end: "20:00" }, { state: "NSW" }).total, 152.96);
});

test("9. Fast food L1, 19 with more than 6 months: new rate from 1 Dec, old rate before", () => {
  assert.strictEqual(total({ date: "2027-01-11", start: "04:00", end: "10:00" }, { award: "fastfood", age: 19, moreThan6Months: true }).total, 184.40);
  assert.strictEqual(total({ date: "2026-11-30", start: "04:00", end: "10:00" }, { award: "fastfood", age: 19, moreThan6Months: true }).total, 173.54);
});

test("10. Unpaid break comes off the lowest-paid time", () => {
  assert.strictEqual(total({ date: "2027-01-08", start: "14:00", end: "20:00", breakMins: 30 }, {}).total, 205.10);
});

test("11. Boxing Day 2026 is a Saturday holiday in NSW but not in Tasmania", () => {
  assert.strictEqual(total({ date: "2026-12-26", start: "09:00", end: "13:00" }, { state: "NSW" }).total, 278.12);
  assert.strictEqual(total({ date: "2026-12-26", start: "09:00", end: "13:00" }, { state: "TAS" }).total, 166.88);
});

test("12. December rise for an 18 year old in retail", () => {
  assert.deepStrictEqual(C.decemberRise("retail", "L1", 18), { before: 24.34, after: 26.08, diff: 1.74 });
});

test("Retail hours after 9 pm are flagged as possible overtime", () => {
  const r = total({ date: "2027-01-07", start: "17:00", end: "22:00" }, {});
  assert.ok(r.issues.some(i => /outside the Retail Award/.test(i.text)));
});

test("Shifts outside the rate period are refused", () => {
  assert.ok(C.calcShift({ date: "2027-07-01", start: "09:00", end: "12:00" }, person({})).error);
  assert.ok(C.calcShift({ date: "2026-06-30", start: "09:00", end: "12:00" }, person({})).error);
});

test("Payslip comparison", () => {
  assert.deepStrictEqual(C.compare(200, 180), { status: "short", gap: 20 });
  assert.deepStrictEqual(C.compare(200, 200.3), { status: "ok", gap: 0 });
});

// Cross-check: the junior casual tables should match the adult casual rate x junior percentage,
// within a cent or two of rounding. A bigger gap means a typo when copying a figure.
test("Every copied rate is consistent with the adult rate and junior percentage", () => {
  const pct = {
    retail: { u16: .45, a16: .5, a17: .6, a18s: .7, a18l: .75, a19s: .8, a19l: .85, a20s: .9, a20l: 1, adult: 1 },
    fastfood: { u16: .4, a16: .5, a17: .6, a18s: .7, a18l: .75, a19s: .8, a19l: .85, a20s: .9, a20l: .95, adult: 1 },
  };
  const colPct = {
    retail: [1.25, 1.5, 1.5, 1.75, 2.5],
    fastfood: { L1: [1.25, 1.35, 1.4, 1.5, 1.5, 2.5], other: [1.25, 1.35, 1.4, 1.5, 1.75, 2.5] },
  };
  const base = { retail: { L1: 27.81, L2: 28.45, L3: 28.89 }, fastfood: { L1: 27.81, L2: 29.45, L3a: 29.91, L3b: 30.27 } };
  for (const award of ["retail", "fastfood"]) {
    for (const [lvl, data] of Object.entries(R.awards[award].levels)) {
      const cols = award === "retail" ? colPct.retail : (lvl === "L1" ? colPct.fastfood.L1 : colPct.fastfood.other);
      for (const [key, row] of Object.entries(data.rates)) {
        row.forEach((v, i) => {
          const expect = base[award][lvl] * pct[award][key] * cols[i];
          assert.ok(Math.abs(v - expect) <= 0.03, `${award} ${lvl} ${key} col ${i}: ${v} vs ${expect.toFixed(3)}`);
        });
      }
    }
  }
});

test("Manual public holiday tick works for days not in the list", () => {
  assert.strictEqual(total({ date: "2026-10-05", start: "09:00", end: "13:00", publicHoliday: true }, {}).total, 278.12);
});
