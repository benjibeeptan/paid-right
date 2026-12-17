// Page code for the checker. All maths lives in calc.js; nothing is sent anywhere.
(function () {
  const R = window.RATES, C = window.PayCalc;
  const $ = (s, el = document) => el.querySelector(s);
  const money = (n) => "$" + n.toLocaleString("en-AU", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const STORE = "paid-right-v1";

  const LEVELS = {
    retail: [["L1", "Level 1: most shop jobs (sales, checkout, shelves)"], ["L2", "Level 2"], ["L3", "Level 3"]],
    fastfood: [["L1", "Level 1: most crew (orders, cooking, cleaning)"], ["L2", "Level 2"], ["L3a", "Level 3, in charge of 1 or no person"], ["L3b", "Level 3, in charge of 2 or more people"]],
  };
  const CAT_LABEL = {
    ord: "Normal hours", eve: "Weekday after 6 pm", late: "Weekday 10 pm to midnight", night: "Weekday midnight to 6 am",
    sat: "Saturday", sun: "Sunday", ph: "Public holiday",
  };

  const form = $("#checker");
  const shiftsEl = $("#shifts");
  let shiftCount = 0;

  function todayIso() {
    const d = new Date();
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }

  function fillLevels(award, keep) {
    const sel = $("#level");
    sel.textContent = "";
    for (const [v, t] of LEVELS[award]) {
      const o = document.createElement("option");
      o.value = v; o.textContent = t;
      sel.appendChild(o);
    }
    if (keep && LEVELS[award].some(l => l[0] === keep)) sel.value = keep;
  }

  function person() {
    const award = form.award.value;
    const age = +$("#age").value;
    return {
      award, level: $("#level").value, age,
      moreThan6Months: age >= 18 && age <= 20 && $("#long").value === "yes",
      state: $("#state").value,
      schoolStudent: award === "retail" && $("#student").checked,
    };
  }

  function addShift(data) {
    shiftCount++;
    const id = "s" + Date.now().toString(36) + shiftCount;
    const box = document.createElement("div");
    box.className = "shift";
    box.dataset.id = id;
    box.innerHTML = `
      <div class="shift-top"><strong>Shift</strong><button type="button" class="link" data-remove>Remove</button></div>
      <div class="row">
        <div class="date"><label for="${id}-d">Date</label><input type="date" id="${id}-d" name="date" min="2026-07-01" max="${R.meta.validTo}" required></div>
        <div><label for="${id}-s">Start</label><input type="time" id="${id}-s" name="start" step="300" required></div>
        <div><label for="${id}-e">Finish</label><input type="time" id="${id}-e" name="end" step="300" required></div>
      </div>
      <div class="row2">
        <div><label for="${id}-b">Unpaid break <span class="hint">(minutes)</span></label><input type="number" id="${id}-b" name="break" min="0" max="600" step="5" inputmode="numeric" value="0"></div>
        <label class="check"><input type="checkbox" name="ph"><span>This day was a public holiday <span class="hint">(we tick the ones we know)</span></span></label>
      </div>`;
    const d = data || {};
    $("[name=date]", box).value = d.date || todayIso();
    $("[name=start]", box).value = d.start || "";
    $("[name=end]", box).value = d.end || "";
    $("[name=break]", box).value = d.breakMins != null ? d.breakMins : 0;
    $("[name=ph]", box).checked = !!d.publicHoliday;
    if (d.manual === "on" || d.manual === "off") $("[name=ph]", box).dataset.manual = d.manual;
    $("[data-remove]", box).addEventListener("click", () => {
      box.remove();
      if (!shiftsEl.children.length) addShift();
      renumber(); update();
    });
    shiftsEl.appendChild(box);
    renumber();
    return box;
  }

  function renumber() {
    [...shiftsEl.children].forEach((b, i) => { $(".shift-top strong", b).textContent = "Shift " + (i + 1); });
  }

  function readShifts() {
    return [...shiftsEl.children].map(b => ({
      date: $("[name=date]", b).value,
      start: $("[name=start]", b).value,
      end: $("[name=end]", b).value,
      breakMins: +$("[name=break]", b).value || 0,
      publicHoliday: $("[name=ph]", b).checked,
      manual: $("[name=ph]", b).dataset.manual || "",
    }));
  }

  function save() {
    try {
      localStorage.setItem(STORE, JSON.stringify({
        award: form.award.value, level: $("#level").value, age: $("#age").value, long: $("#long").value,
        state: $("#state").value, student: $("#student").checked, paid: $("#paid").value, shifts: readShifts(),
      }));
    } catch (e) { /* private mode: fine */ }
  }

  function load() {
    let s = null;
    try { s = JSON.parse(localStorage.getItem(STORE)); } catch (e) { s = null; }
    if (!s) { fillLevels("retail"); addShift(); return; }
    const radio = form.querySelector(`input[name=award][value="${s.award === "fastfood" ? "fastfood" : "retail"}"]`);
    radio.checked = true;
    fillLevels(radio.value, s.level);
    if (s.age) $("#age").value = s.age;
    if (s.long) $("#long").value = s.long;
    if (s.state) $("#state").value = s.state;
    $("#student").checked = !!s.student;
    if (s.paid) $("#paid").value = s.paid;
    (s.shifts && s.shifts.length ? s.shifts : [null]).forEach(addShift);
  }

  // Tick the public holiday box automatically when the date is a known full-day holiday in the chosen state.
  function autoHoliday(box, state) {
    const date = $("[name=date]", box).value;
    const known = (R.holidays[state] || []).find(h => h[0] === date && !h[1]);
    const ph = $("[name=ph]", box);
    if (known && !ph.checked && !ph.dataset.manual) { ph.checked = true; ph.dataset.auto = "1"; }
  }

  function update() {
    const p = person();
    $("#long-wrap").hidden = !(p.age >= 18 && p.age <= 20);
    $("#student-wrap").hidden = p.award !== "retail";

    // Base rate for today, or for 1 Dec 2026 if today is earlier.
    const refDate = todayIso() < "2026-12-01" ? "2026-12-01" : (todayIso() > R.meta.validTo ? R.meta.validTo : todayIso());
    const rates = C.rateTable(p.award, p.level, C.ageKey(p.age, p.moreThan6Months, refDate));
    const cols = R.awards[p.award].columns;
    $("#base-rate").textContent = money(rates.ord);
    const extra = cols.filter(c => c !== "ord").map(c => `${CAT_LABEL[c]} ${money(rates[c])}`).join(" · ");
    $("#base-extra").textContent = extra;

    const rise = p.moreThan6Months ? C.decemberRise(p.award, p.level, p.age) : null;
    const riseEl = $("#rise");
    riseEl.hidden = !rise || rise.diff <= 0;
    if (rise && rise.diff > 0) {
      $("#rise-text").textContent = `Because you're ${p.age} and have been there more than 6 months, your normal casual rate went from ${money(rise.before)} to ${money(rise.after)} an hour from your first full pay period starting on or after 1 December 2026. That's ${money(rise.diff)} more for every normal hour.`;
    }

    [...shiftsEl.children].forEach(b => autoHoliday(b, p.state));
    const shifts = readShifts();
    const week = C.calcWeek(shifts, p);
    renderResult(week, p, shifts);
    save();
  }

  function renderResult(week, p, shifts) {
    const out = $("#result");
    // A shift with no times yet is just unfinished, not an error.
    const errors = week.results.map((r, i) => r.error && shifts[i].start && shifts[i].end ? `Shift ${i + 1}: ${r.error}` : null).filter(Boolean);
    const ok = week.results.filter(r => !r.error);
    $("#errors").textContent = errors.join(" ");
    $("#errors").hidden = !errors.length;
    if (!ok.length) { out.hidden = true; return; }
    out.hidden = false;

    $("#owed").textContent = money(week.total);
    $("#owed-hours").textContent = `for ${C.fmtMins(ok.reduce((t, r) => t + r.paidMinutes, 0))} of paid time across ${ok.length} shift${ok.length > 1 ? "s" : ""}, before tax`;

    const paidVal = parseFloat(($("#paid").value || "").replace(/[$,\s]/g, ""));
    const card = $("#result");
    card.classList.remove("ok", "short");
    const verdict = $("#verdict");
    const next = $("#next");
    if (!isNaN(paidVal) && paidVal >= 0) {
      const cmp = C.compare(week.total, paidVal);
      if (cmp.status === "short") {
        card.classList.add("short");
        verdict.textContent = `Your payslip looks ${money(cmp.gap)} short.`;
        next.hidden = false;
        $("#msg").value = message(week, paidVal, cmp.gap, p);
      } else {
        card.classList.add("ok");
        verdict.textContent = cmp.status === "ok" ? "Your payslip matches. Nice." : `Your payslip is ${money(cmp.gap)} more than the minimum. That's allowed.`;
        next.hidden = true;
      }
      verdict.hidden = false;
    } else {
      verdict.hidden = true;
      next.hidden = true;
    }

    // Breakdown table
    const tbody = $("#breakdown tbody");
    tbody.textContent = "";
    for (const r of ok) {
      r.lines.forEach((l, i) => {
        const tr = document.createElement("tr");
        const when = i === 0 ? `${r.day.slice(0, 3)} ${r.date.slice(8)}/${r.date.slice(5, 7)}` : "";
        const label = l.topUp ? "Minimum shift top-up" : CAT_LABEL[l.cat];
        [when, label, C.fmtMins(l.minutes), money(l.rate), money(l.amount)].forEach((v, j) => {
          const td = document.createElement("td");
          td.textContent = v;
          if (j >= 2) td.className = "num";
          tr.appendChild(td);
        });
        tbody.appendChild(tr);
      });
    }
    $("#breakdown tfoot .num").textContent = money(week.total);

    const issues = $("#issues");
    issues.textContent = "";
    const seen = new Set();
    const label = (r) => `${r.day.slice(0, 3)} ${r.date.slice(8)}/${r.date.slice(5, 7)}: `;
    const all = [...ok.flatMap(r => r.issues.map(x => ({ ...x, text: label(r) + x.text }))), ...week.notes.map(t => ({ type: "warn", text: t }))];
    for (const x of all) {
      if (seen.has(x.text)) continue;
      seen.add(x.text);
      const li = document.createElement("li");
      li.className = x.type;
      li.textContent = x.text;
      issues.appendChild(li);
    }
    issues.hidden = !issues.children.length;
  }

  function message(week, paid, gap, p) {
    const a = R.awards[p.award];
    const ok = week.results.filter(r => !r.error);
    const dates = ok.map(r => `${r.day} ${r.date.split("-").reverse().join("/")}`).join(", ");
    return `Hi,

I've been checking my pay for my shifts on ${dates}. Going by the ${a.name} pay rates for ${a.levels[p.level].label}, age ${p.age >= 21 ? "21 or over" : p.age}, I think I should have been paid at least ${money(week.total)} before tax. My payslip shows ${money(paid)}, so it looks about ${money(gap)} short.

I might have missed something, so could you please check it and let me know? If it is short, could the difference be added to my next pay?

Thanks!`;
  }

  // Events
  form.addEventListener("input", (e) => {
    // The user's own tick or untick wins over the automatic holiday list.
    if (e.target.name === "ph") { delete e.target.dataset.auto; e.target.dataset.manual = e.target.checked ? "on" : "off"; }
    if (e.target.name === "date" || e.target.id === "state") {
      // a new date or state can change which days are holidays: clear auto ticks first
      const clearAuto = (b) => { const ph = $("[name=ph]", b); if (ph.dataset.auto) { ph.checked = false; delete ph.dataset.auto; } };
      if (e.target.name === "date") { const b = e.target.closest(".shift"); delete $("[name=ph]", b).dataset.manual; clearAuto(b); }
      if (e.target.id === "state") [...shiftsEl.children].forEach(clearAuto);
    }
    update();
  });
  form.addEventListener("change", (e) => {
    if (e.target.name === "award") fillLevels(e.target.value);
    update();
  });
  form.addEventListener("submit", (e) => { e.preventDefault(); update(); $("#result").scrollIntoView({ behavior: "smooth", block: "start" }); });
  $("#add").addEventListener("click", () => {
    const last = readShifts().pop();
    const b = addShift(last ? { date: nextDay(last.date), start: last.start, end: last.end, breakMins: last.breakMins } : null);
    $("[name=date]", b).focus();
    update();
  });
  $("#copy").addEventListener("click", async () => {
    const t = $("#msg");
    try { await navigator.clipboard.writeText(t.value); $("#copy").textContent = "Copied"; }
    catch (e) { t.select(); document.execCommand("copy"); $("#copy").textContent = "Copied"; }
    setTimeout(() => { $("#copy").textContent = "Copy message"; }, 2000);
  });
  $("#reset").addEventListener("click", () => {
    try { localStorage.removeItem(STORE); } catch (e) { /* ignore */ }
    shiftsEl.textContent = "";
    form.reset();
    fillLevels("retail");
    addShift();
    update();
  });

  function nextDay(iso) {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || "");
    if (!m) return todayIso();
    const d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3] + 1));
    return d.toISOString().slice(0, 10);
  }

  load();
  update();
})();
