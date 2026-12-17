// Pay maths for Paid Right. Pure functions, no page code, so they can be tested in Node.
(function (root) {
  const RATES = typeof module !== "undefined" ? require("./rates.js") : root.RATES;

  const DAY_NAMES = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
  const JUNIOR_CHANGE = "2026-12-01";

  function pad(n) { return String(n).padStart(2, "0"); }
  function isoDate(d) { return d.getUTCFullYear() + "-" + pad(d.getUTCMonth() + 1) + "-" + pad(d.getUTCDate()); }
  function parseDate(s) {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s || "");
    if (!m) return null;
    const d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]));
    return isoDate(d) === s ? d : null;
  }
  function parseTime(s) {
    const m = /^(\d{1,2}):(\d{2})$/.exec(s || "");
    if (!m) return null;
    const h = +m[1], mi = +m[2];
    if (h > 23 || mi > 59) return null;
    return h * 60 + mi;
  }
  function cents(x) { return Math.round(x * 100 + 1e-7) / 100; }
  // Pay for some minutes at an hourly rate, worked in whole cents and rounded half up.
  function payFor(minutes, rate) { return Math.round(minutes * Math.round(rate * 100) / 60 + 1e-7) / 100; }

  // Which row of the junior table applies.
  function ageKey(age, moreThan6Months, dateIso) {
    if (age < 16) return "u16";
    if (age === 16) return "a16";
    if (age === 17) return "a17";
    if (age >= 21) return "adult";
    // The longer-service rows only exist from 1 December 2026.
    const long = moreThan6Months && dateIso >= JUNIOR_CHANGE;
    return "a" + age + (long ? "l" : "s");
  }

  function holidayAt(state, dateIso, minuteOfDay) {
    const list = (RATES.holidays[state] || []);
    for (const h of list) {
      if (h[0] !== dateIso) continue;
      if (!h[1]) return true;
      const from = parseTime(h[1]);
      const to = h[2] === "24:00" ? 1440 : parseTime(h[2]);
      if (minuteOfDay >= from && minuteOfDay < to) return true;
    }
    return false;
  }

  // Rate category for one minute of work, by calendar day and time of that minute.
  function categoryFor(award, level, dow, minuteOfDay, isHoliday) {
    if (isHoliday) return "ph";
    if (dow === 0) return "sun";
    if (dow === 6) return "sat";
    if (award === "retail") return minuteOfDay >= 18 * 60 ? "eve" : "ord";
    if (minuteOfDay >= 22 * 60) return "late";
    if (minuteOfDay < 6 * 60) return "night";
    return "ord";
  }

  // Retail span of ordinary hours, clause 15.1 Table 2.
  function outsideRetailSpan(dow, minuteOfDay) {
    if (dow >= 1 && dow <= 5) return minuteOfDay < 7 * 60 || minuteOfDay >= 21 * 60;
    if (dow === 6) return minuteOfDay < 7 * 60 || minuteOfDay >= 18 * 60;
    return minuteOfDay < 9 * 60 || minuteOfDay >= 18 * 60;
  }

  function rateTable(award, level, key) {
    const a = RATES.awards[award];
    if (!a || !a.levels[level]) throw new Error("Unknown award or level");
    const row = a.levels[level].rates[key];
    const out = {};
    a.columns.forEach((c, i) => { out[c] = row[i]; });
    return out;
  }

  // shift: { date: "YYYY-MM-DD", start: "HH:MM", end: "HH:MM", breakMins: number }
  // person: { award, level, age, moreThan6Months, state, schoolStudent }
  function calcShift(shift, person) {
    const issues = [];
    const d = parseDate(shift.date);
    const s = parseTime(shift.start), e = parseTime(shift.end);
    if (!d || s === null || e === null) return { error: "Add a date, start time and finish time." };
    if (shift.date < "2026-07-01" || shift.date > RATES.meta.validTo) {
      return { error: "This checker has rates for shifts from 1 July 2026 to 30 June 2027 only." };
    }
    let length = e - s;
    if (length <= 0) length += 1440; // finishes after midnight
    const breakMins = Math.max(0, Math.round(+shift.breakMins || 0));
    if (breakMins >= length) return { error: "The unpaid break is as long as the shift." };

    const key = ageKey(person.age, person.moreThan6Months, shift.date);
    if (shift.date < "2026-12-01" && !shift.publicHoliday) {
      issues.push({ type: "info", text: "Public holidays before December 2026 aren't marked automatically. If this day was a public holiday, tick the public holiday box." });
    }
    const minutes = []; // one entry per minute worked: { cat, rate }
    let outside = 0;
    for (let i = 0; i < length; i++) {
      const abs = s + i;
      const day = new Date(d.getTime() + Math.floor(abs / 1440) * 86400000);
      const dIso = isoDate(day);
      const dow = day.getUTCDay();
      const mod = abs % 1440;
      const hol = holidayAt(person.state, dIso, mod) || (!!shift.publicHoliday && dIso === shift.date);
      const minuteKey = ageKey(person.age, person.moreThan6Months, dIso);
      const rates = rateTable(person.award, person.level, minuteKey);
      const cat = categoryFor(person.award, person.level, dow, mod, hol);
      minutes.push({ cat, rate: rates[cat], holiday: hol });
      if (person.award === "retail" && !hol && outsideRetailSpan(dow, mod)) outside++;
    }

    // Unpaid break: take it from the lowest-paid minutes, so the total is never overstated.
    const order = minutes.map((m, i) => i).sort((a, b) => minutes[a].rate - minutes[b].rate || a - b);
    const unpaid = new Set(order.slice(0, breakMins));
    const paid = minutes.filter((m, i) => !unpaid.has(i));

    const byCat = {};
    for (const m of paid) {
      byCat[m.cat] = byCat[m.cat] || { minutes: 0, rate: m.rate };
      byCat[m.cat].minutes++;
    }

    // Minimum engagement (Retail cl. 11.2-11.3, Fast Food cl. 11.3): paid at least 3 hours.
    let minMins = RATES.awards[person.award].minEngagementHours * 60;
    const dow0 = d.getUTCDay();
    const withinSchoolWindow = s >= 15 * 60 && s + length <= 18 * 60 + 30 && length < 1440;
    if (person.award === "retail" && person.schoolStudent && dow0 >= 1 && dow0 <= 5 && withinSchoolWindow && !paid.some(m => m.holiday)) {
      minMins = 90;
      issues.push({ type: "info", text: "Counted with the 1.5-hour minimum for high school students working between 3 pm and 6:30 pm on a school day, because you said a parent agreed. If this was during school holidays, the minimum is 3 hours: untick that box." });
    }
    let topUp = null;
    if (paid.length < minMins) {
      const lowest = paid.reduce((lo, m) => (m.rate < lo.rate ? m : lo), paid[0]);
      topUp = { minutes: minMins - paid.length, rate: lowest.rate, cat: lowest.cat };
      issues.push({ type: "warn", text: `You worked less than the ${minMins / 60}-hour minimum shift. You must be paid for at least ${minMins / 60} hours, so ${fmtMins(topUp.minutes)} has been added.` });
    }

    if (outside > 0) {
      issues.push({ type: "warn", text: `${fmtMins(outside)} of this shift fell outside the Retail Award's normal hours (7 am to 9 pm weekdays, 7 am to 6 pm Saturday, 9 am to 6 pm Sunday). Those hours can count as overtime at a higher rate, unless your store trades later (normal hours can run to 11 pm). This check uses the lower rate, so you could be owed more.` });
    }
    if (paid.length > 9 * 60) {
      issues.push({ type: "warn", text: "This shift is over 9 hours. Long shifts can include overtime, which pays more than this check counts." });
    }

    const lines = Object.keys(byCat).map(cat => ({
      cat,
      minutes: byCat[cat].minutes,
      rate: byCat[cat].rate,
      amount: payFor(byCat[cat].minutes, byCat[cat].rate),
    }));
    if (topUp) lines.push({ cat: topUp.cat, minutes: topUp.minutes, rate: topUp.rate, amount: payFor(topUp.minutes, topUp.rate), topUp: true });
    const total = cents(lines.reduce((t, l) => t + l.amount, 0));
    return {
      date: shift.date,
      day: DAY_NAMES[dow0],
      ageKey: key,
      paidMinutes: paid.length + (topUp ? topUp.minutes : 0),
      workedMinutes: paid.length,
      lines,
      total,
      issues,
    };
  }

  function calcWeek(shifts, person) {
    const results = shifts.map(sh => calcShift(sh, person));
    const ok = results.filter(r => !r.error);
    const total = cents(ok.reduce((t, r) => t + r.total, 0));
    const worked = ok.reduce((t, r) => t + r.workedMinutes, 0);
    const notes = [];
    if (worked > 38 * 60) notes.push("You worked more than 38 hours in total. Hours over 38 in a week can be overtime, which pays more than this check counts.");
    const early = ok.find(r => r.date >= JUNIOR_CHANGE && r.date <= "2026-12-14" && /^a(18|19|20)l$/.test(r.ageKey));
    if (early) notes.push("The December increase starts from your first full pay period on or after 1 December 2026. If your pay period started before 1 December, shifts in that period may still be on the old rate.");
    return { results, total, workedMinutes: worked, notes };
  }

  // Before and after 1 December 2026 for 18 to 20 year olds with more than 6 months' service.
  function decemberRise(award, level, age) {
    if (age < 18 || age > 20) return null;
    const before = rateTable(award, level, "a" + age + "s").ord;
    const after = rateTable(award, level, "a" + age + "l").ord;
    return { before, after, diff: cents(after - before) };
  }

  function compare(owed, paid) {
    const gap = cents(owed - paid);
    if (gap > 0.5) return { status: "short", gap };
    if (gap < -0.5) return { status: "over", gap: -gap };
    return { status: "ok", gap: 0 };
  }

  function fmtMins(m) {
    const h = Math.floor(m / 60), mi = m % 60;
    if (!h) return mi + "m";
    return mi ? `${h}h ${mi}m` : `${h}h`;
  }

  const api = { ageKey, categoryFor, holidayAt, rateTable, calcShift, calcWeek, decemberRise, compare, fmtMins, cents, payFor, DAY_NAMES };
  if (typeof module !== "undefined") module.exports = api;
  else root.PayCalc = api;
})(this);
