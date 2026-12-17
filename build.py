#!/usr/bin/env python3
"""Builds the Paid Right site into dist/ from src/. Rates come only from src/rates.js."""
import json, shutil, subprocess, html, pathlib, datetime

ROOT = pathlib.Path(__file__).parent
SRC, OUT = ROOT / "src", ROOT / "docs"
DIST = ROOT / ".build-tmp"
BASE = "https://benjibeeptan.github.io/paid-right/"
UPDATED = "2026-12-17"
UPDATED_TEXT = "17 December 2026"

R = json.loads(subprocess.check_output(["node", "-e", 'console.log(JSON.stringify(require("./src/rates.js")))'], cwd=ROOT))
RET, FF = R["awards"]["retail"], R["awards"]["fastfood"]

AGE_ROWS = [
    ("u16", "Under 16"), ("a16", "16"), ("a17", "17"),
    ("a18s", "18, at this job 6 months or less"), ("a18l", "18, at this job more than 6 months"),
    ("a19s", "19, at this job 6 months or less"), ("a19l", "19, at this job more than 6 months"),
    ("a20s", "20, at this job 6 months or less"), ("a20l", "20, at this job more than 6 months"),
    ("adult", "21 and over"),
]
SHORT_COLS = {"ord": "Normal", "eve": "Mon–Fri after 6 pm", "late": "Mon–Fri 10 pm–12 am", "night": "Mon–Fri 12–6 am",
              "sat": "Saturday", "sun": "Sunday", "ph": "Public holiday"}

def m(x): return f"${x:,.2f}"
def esc(s): return html.escape(s, quote=True)
def rate(award, level, key, col):
    a = R["awards"][award]
    return a["levels"][level]["rates"][key][a["columns"].index(col)]

FONT = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
        '<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,700;12..96,800&display=swap" rel="stylesheet">')

AUTHOR = {"@type": "Person", "@id": "https://benjibeeptan.github.io/#ben", "name": "Benjamin Tan", "url": "https://benjibeeptan.github.io/", "sameAs": ["https://github.com/benjibeeptan"]}

def head(title, desc, path, jsonld, depth):
    pre = "../" * depth
    url = BASE + path
    ld = "\n".join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>' for j in jsonld)
    return f"""<!DOCTYPE html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index, follow, max-snippet:-1">
<meta name="author" content="Benjamin Tan">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Paid Right">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}og.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:locale" content="en_AU">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#16201b">
<link rel="icon" href="{pre}icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{pre}icon-180.png">
{FONT}
<link rel="stylesheet" href="{pre}style.css">
{ld}
</head>
<body>
<header class="site"><div class="wrap">
<a class="brand" href="{pre}./">Paid <span>Right?</span></a>
<nav class="top" aria-label="Pages"><a href="{pre}retail-award-casual-pay-rates/">Retail rates</a><a href="{pre}fast-food-award-casual-pay-rates/">Fast food rates</a><a href="{pre}december-2026-junior-pay-rise/">Dec pay rise</a></nav>
</div></header>
<main class="wrap">
"""

def foot(depth):
    pre = "../" * depth
    return f"""</main>
<footer class="site"><div class="wrap">
<p><strong>Paid Right</strong> is a free checking tool, not legal advice. It is not run by or connected to the Fair Work Ombudsman or the Fair Work Commission. If anything here differs from the award, the award applies.</p>
<p>Rates copied from the official award schedules on awards.fairwork.gov.au (consolidated to 1 December 2026). Last checked {UPDATED_TEXT}. <a href="{pre}./#sources">Sources</a></p>
<p>Made by <a href="https://benjibeeptan.github.io/">Benjamin Tan</a> in Sydney. Spot a mistake? <a href="https://github.com/benjibeeptan/paid-right/issues">Report it on GitHub</a>. <a href="https://benjibeeptan.github.io/privacy/">Privacy</a>.</p>
</div></footer>
<script src="/analytics.js" defer></script>
</body>
</html>
"""

def breadcrumb(name, path):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Paid Right", "item": BASE},
        {"@type": "ListItem", "position": 2, "name": name, "item": BASE + path}]}

def faq_ld(items):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items]}

def faq_html(items):
    return "\n".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in items)

# ---------- facts used in several places ----------
r16 = {c: rate("retail", "L1", "a16", c) for c in RET["columns"]}
ru16 = {c: rate("retail", "L1", "u16", c) for c in RET["columns"]}
r17 = {c: rate("retail", "L1", "a17", c) for c in RET["columns"]}
f15 = {c: rate("fastfood", "L1", "u16", c) for c in FF["columns"]}
f16 = {c: rate("fastfood", "L1", "a16", c) for c in FF["columns"]}
radult = {c: rate("retail", "L1", "adult", c) for c in RET["columns"]}

HOME_FAQ = [
    ("What is the casual pay rate for a 16 year old in retail in 2026?",
     f"Under the General Retail Industry Award, a 16 year old casual at Level 1 gets at least {m(r16['ord'])} an hour for normal hours, {m(r16['eve'])} on weekdays after 6 pm and on Saturdays, {m(r16['sun'])} on Sundays and {m(r16['ph'])} on public holidays. These include the 25% casual loading and apply from 1 July 2026."),
    ("What is the casual pay rate for a 15 year old?",
     f"In retail (Level 1) a casual under 16 gets at least {m(ru16['ord'])} an hour for normal hours and {m(ru16['sun'])} on Sundays. In fast food (Level 1) it is {m(f15['ord'])} for normal hours and {m(f15['sat'])} on weekends. The Fast Food Award pays under-16s 40% of the adult rate, compared with 45% in retail."),
    ("What changed for junior pay on 1 December 2026?",
     "From the first full pay period starting on or after 1 December 2026, casual and permanent workers aged 18 to 20 on the Retail Award (levels 1 to 3) and the Fast Food Award who have worked for their employer for more than 6 months moved closer to the adult rate. For example, an 18 year old went from 70% to 75% of the adult rate. Junior rates for this group phase out completely by 1 July 2029. Nothing changed for under-18s."),
    ("Do casuals get paid more on Sundays and public holidays?",
     "Yes. Retail casuals get 175% of the minimum hourly rate on Sundays and 250% on public holidays. Fast food casuals get 150% on Sundays at Level 1, 175% at Levels 2 and 3, and 250% on public holidays. Saturdays are 150% under both awards."),
    ("What is the minimum shift length for a casual?",
     "Both awards say a casual must be paid for at least 3 hours each time they work. Under the Retail Award, a full-time high school student working between 3 pm and 6:30 pm on a school day can work a 1.5 hour minimum, but only if they and a parent or guardian agree."),
    ("What if my workplace has an enterprise agreement?",
     "If you are covered by an enterprise agreement, its rates apply instead of the award, so this checker may not be right for you. Your contract, payslip or manager can tell you whether you are on an agreement."),
    ("What should I do if I think I've been underpaid?",
     "Start by asking your manager or payroll to check, in writing. The checker writes a polite message you can copy. If it isn't fixed, you can contact the Fair Work Ombudsman on 13 13 94 or use their online help, and Youth Law Australia gives free legal help to people under 25."),
    ("Does Paid Right save or send my information?",
     "No. Everything runs in your browser. Your shifts are saved only on your own device so they are still there next time, and the Start again button deletes them. The site keeps an anonymous count of visits, with no cookies, and never sees your shifts or pay."),
]

# ---------- index ----------
def build_index():
    app_ld = {
        "@context": "https://schema.org", "@type": "WebApplication", "name": "Paid Right: casual pay checker",
        "url": BASE, "applicationCategory": "FinanceApplication", "operatingSystem": "Any (runs in a web browser)",
        "inLanguage": "en-AU", "isAccessibleForFree": True,
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "AUD"},
        "areaServed": {"@type": "Country", "name": "Australia"},
        "audience": {"@type": "PeopleAudience", "suggestedMinAge": 14, "suggestedMaxAge": 25},
        "description": "Free checker for Australian casual workers in retail and fast food. Enter your age, award level and shifts to see the minimum pay you should get, including weekend, evening and public holiday rates, and compare it with your payslip.",
        "dateModified": UPDATED, "author": AUTHOR, "creator": AUTHOR,
        "featureList": ["General Retail Industry Award and Fast Food Industry Award casual rates", "Junior rates by age including the 1 December 2026 changes",
                        "Saturday, Sunday, evening and public holiday penalty rates", "Public holidays for every state and territory",
                        "Payslip comparison and a message to send your manager", "No sign-up, nothing leaves your device"],
    }
    states = [("NSW", "New South Wales"), ("VIC", "Victoria"), ("QLD", "Queensland"), ("WA", "Western Australia"), ("SA", "South Australia"),
              ("TAS", "Tasmania"), ("ACT", "Australian Capital Territory"), ("NT", "Northern Territory")]
    state_opts = "".join(f'<option value="{k}">{v}</option>' for k, v in states)
    age_opts = "".join(f'<option value="{a}"{" selected" if a == 16 else ""}>{"15 or under" if a == 15 else ("21 or over" if a == 21 else a)}</option>' for a in range(15, 22))
    body = f"""
<h1>Were you paid right?</h1>
<p class="lede">Check your casual pay against the Retail or Fast Food award in about two minutes. Built for workers aged 15 to 20. Nothing you type leaves your phone.</p>

<div class="notice"><strong>New from 1 December 2026:</strong> if you're 18 to 20 and have worked at the same retail or fast food job for more than 6 months, your minimum pay went up. <a href="december-2026-junior-pay-rise/">See how much</a>.</div>

<form id="checker" novalidate>
<section class="card" aria-labelledby="h-you">
  <span class="step">Step 1</span>
  <h2 id="h-you">About your job</h2>
  <fieldset style="border:0;padding:0;margin:0">
    <legend class="sr">Which award covers you</legend>
    <div class="choice">
      <label><input type="radio" name="award" value="retail" checked>Shop or supermarket<small>General Retail Industry Award</small></label>
      <label><input type="radio" name="award" value="fastfood">Fast food or takeaway<small>Fast Food Industry Award</small></label>
    </div>
  </fieldset>
  <div class="grid2">
    <div><label for="age">Your age on the day you worked</label><select id="age">{age_opts}</select></div>
    <div><label for="state">State or territory</label><select id="state">{state_opts}</select></div>
  </div>
  <label for="level">Your level <span class="hint">(it's on your payslip or contract; most school-age workers are Level 1)</span></label>
  <select id="level"></select>
  <div id="long-wrap" hidden>
    <label for="long">Have you worked for this employer for more than 6 months?</label>
    <select id="long"><option value="no">No, 6 months or less</option><option value="yes">Yes, more than 6 months</option></select>
  </div>
  <div id="student-wrap"><label class="check"><input type="checkbox" id="student"><span>I'm a full-time high school student, and a parent or guardian agreed I can work after-school shifts shorter than 3 hours <span class="hint">(only counts on school days, not in the holidays)</span></span></label></div>
  <div class="base" aria-live="polite">Your minimum casual rate for normal hours: <b id="base-rate">–</b><br><span class="hint" id="base-extra"></span></div>
  <div class="notice" id="rise" hidden><strong>Your December pay rise.</strong> <span id="rise-text"></span></div>
</section>

<section class="card" aria-labelledby="h-shifts">
  <span class="step">Step 2</span>
  <h2 id="h-shifts">Your shifts</h2>
  <p class="hint" style="margin:0">Add every shift on the payslip you're checking. If a shift went past midnight, just put the finish time.</p>
  <div id="shifts"></div>
  <button type="button" class="btn secondary small" id="add">+ Add another shift</button>
</section>

<section class="card" aria-labelledby="h-pay">
  <span class="step">Step 3</span>
  <h2 id="h-pay">What your payslip says</h2>
  <label for="paid">Gross pay for these shifts <span class="hint">(the amount before tax, not including super)</span></label>
  <input type="text" id="paid" inputmode="decimal" placeholder="e.g. 245.60" autocomplete="off">
  <div class="actions"><button class="btn" type="submit">Check my pay</button><button class="btn secondary" type="button" id="reset">Start again</button></div>
  <p id="errors" class="notice" role="alert" hidden></p>
</section>
</form>

<section class="card result" id="result" hidden aria-live="polite">
  <span class="step">Result</span>
  <p style="margin:0">You should have been paid at least</p>
  <p class="big" id="owed">$0.00</p>
  <p class="hint" id="owed-hours" style="margin:0"></p>
  <p class="verdict" id="verdict" hidden></p>
  <ul class="issues" id="issues" hidden></ul>
  <h3>How we worked it out</h3>
  <div class="scroll"><table id="breakdown"><thead><tr><th>Day</th><th>Rate type</th><th class="num">Time</th><th class="num">Rate</th><th class="num">Pay</th></tr></thead><tbody></tbody>
  <tfoot><tr><th colspan="4">Total before tax</th><td class="num"></td></tr></tfoot></table></div>
  <div id="next" hidden>
    <h3>What to do next</h3>
    <ol>
      <li>Check you entered your shifts, breaks and age correctly. Payslips sometimes cover different dates to your roster.</li>
      <li>Send your manager or payroll a polite message. Here's one you can copy and change:</li>
    </ol>
    <textarea id="msg" aria-label="Message to your manager"></textarea>
    <div class="actions"><button type="button" class="btn small" id="copy">Copy message</button></div>
    <p>Still not fixed? Contact the <a href="https://www.fairwork.gov.au/workplace-problems/common-workplace-problems/my-pay-doesnt-seem-right" rel="noopener">Fair Work Ombudsman</a> (13 13 94) or <a href="https://yla.org.au/" rel="noopener">Youth Law Australia</a>. Both are free.</p>
  </div>
</section>

<h2>Why this exists</h2>
<p>A University of Melbourne survey of 2,814 workers under 30 found <a href="https://www.sbs.com.au/news/article/one-third-of-australias-young-workers-report-wage-theft/a1hwxfdak" rel="noopener">more than one in three had been underpaid</a>, and many weren't sure whether they had been. Award rates change every July and, for 18 to 20 year olds, again in December. Paid Right turns the official rate tables into a quick check you can do on your phone.</p>

<h2>What it checks, and what it doesn't</h2>
<p><span class="pill">Checks</span> casual minimum rates by age and level, Saturday, Sunday, evening, late night and public holiday rates, the 3-hour minimum shift, unpaid breaks, and the December 2026 junior changes.</p>
<p><span class="pill">Doesn't check yet</span> overtime, allowances, permanent part-time or full-time pay, superannuation, tax, or enterprise agreements. When your shifts could include overtime, the result says so, and the total shown is the minimum.</p>

<h2>Common questions</h2>
{faq_html(HOME_FAQ)}

<h2 id="sources">Where these numbers come from</h2>
<ul class="src">
  <li><a href="{RET['url']}" rel="noopener">{RET['name']} [{RET['code']}]</a>, {RET['schedule']}, consolidated to 1 December 2026.</li>
  <li><a href="{FF['url']}" rel="noopener">{FF['name']} [{FF['code']}]</a>, {FF['schedule']}, consolidated to 1 December 2026.</li>
  <li>Public holidays: Fair Work Ombudsman <a href="https://www.fairwork.gov.au/employment-conditions/public-holidays/2026-public-holidays" rel="noopener">2026</a> and <a href="https://www.fairwork.gov.au/employment-conditions/public-holidays/2027-public-holidays" rel="noopener">2027</a> lists. Regional holidays aren't included, so tick the box if you had one.</li>
  <li>Rates are valid for shifts from 1 July 2026 to 30 June 2027 and were last checked on {UPDATED_TEXT}.</li>
</ul>
<noscript><p class="notice">The checker needs JavaScript. The <a href="retail-award-casual-pay-rates/">retail</a> and <a href="fast-food-award-casual-pay-rates/">fast food</a> rate tables work without it.</p></noscript>
<script src="rates.js"></script>
<script src="calc.js"></script>
<script src="app.js"></script>
"""
    org_ld = {"@context": "https://schema.org", "@type": "WebSite", "name": "Paid Right", "url": BASE, "inLanguage": "en-AU", "author": AUTHOR}
    page = head("Casual Pay Checker for Retail & Fast Food Workers (2026–27) | Paid Right",
                "Free pay checker for Australian casual workers aged 15 to 20. Enter your shifts to see the minimum you should be paid under the Retail or Fast Food award, including weekend and public holiday rates and the December 2026 junior pay rise.",
                "", [app_ld, org_ld, faq_ld(HOME_FAQ)], 0) + body + foot(0)
    (DIST / "index.html").write_text(page)

# ---------- rate pages ----------
def table_for(award, level):
    a = R["awards"][award]
    cols = a["columns"]
    lv = a["levels"][level]
    hdr = "".join(f'<th class="num">{esc(SHORT_COLS[c])}</th>' for c in cols)
    rows = []
    for key, label in AGE_ROWS:
        vals = lv["rates"][key]
        cells = "".join(f'<td class="num">{"–" if (award == "fastfood" and c == "sun" and False) else m(v)}</td>' for c, v in zip(cols, vals))
        rows.append(f"<tr><td>{esc(label)}</td>{cells}</tr>")
    return f'<h3>{esc(lv["label"])}</h3><div class="scroll"><table><thead><tr><th>Age</th>{hdr}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'

def build_rates(award):
    a = R["awards"][award]
    is_r = award == "retail"
    slug = "retail-award-casual-pay-rates/" if is_r else "fast-food-award-casual-pay-rates/"
    short = "Retail" if is_r else "Fast Food"
    tables = "".join(table_for(award, lv) for lv in a["levels"])
    if is_r:
        intro = (f"These are the minimum hourly rates for casual employees at Levels 1 to 3 of the {a['name']} [{a['code']}], from 1 December 2026. "
                 f"They include the 25% casual loading. A 16 year old at Level 1 gets at least {m(r16['ord'])} an hour, and an adult gets {m(radult['ord'])}.")
        rules = """<ul>
<li><strong>Normal hours:</strong> 125% of the minimum hourly rate (that's the base rate plus the 25% casual loading).</li>
<li><strong>Monday to Friday after 6 pm:</strong> 150%.</li>
<li><strong>Saturday:</strong> 150%. <strong>Sunday:</strong> 175%. <strong>Public holiday:</strong> 250%.</li>
<li><strong>Minimum shift:</strong> 3 hours, or 1.5 hours for a full-time high school student working 3 pm to 6:30 pm on a school day with a parent's agreement.</li>
<li><strong>Normal hours of work</strong> are 7 am to 9 pm on weekdays, 7 am to 6 pm on Saturday and 9 am to 6 pm on Sunday, or up to 11 pm where the shop trades later. Casual hours outside these can be overtime, which pays more.</li>
</ul>"""
        faq = [
            (f"How much does a 16 year old casual get paid in retail?", HOME_FAQ[0][1]),
            ("How much does a 17 year old casual get paid in retail?",
             f"At Level 1 a 17 year old casual gets at least {m(r17['ord'])} an hour for normal hours, {m(r17['sat'])} on Saturdays and weekday evenings after 6 pm, {m(r17['sun'])} on Sundays and {m(r17['ph'])} on public holidays, from 1 July 2026."),
            ("What is the adult casual rate in retail?",
             f"An adult (21 or over) casual at Retail Level 1 gets at least {m(radult['ord'])} an hour for normal hours, {m(radult['sat'])} on Saturdays, {m(radult['sun'])} on Sundays and {m(radult['ph'])} on public holidays."),
            HOME_FAQ[2], HOME_FAQ[4],
        ]
        title = "Retail Award Casual Pay Rates 2026–27 by Age | Junior Rates from 1 Dec 2026"
        desc = f"Every casual pay rate in the General Retail Industry Award for ages 15 to 21+, Levels 1 to 3: normal, evening, Saturday, Sunday and public holiday rates. A 16 year old gets {m(r16['ord'])} an hour. Updated for the 1 December 2026 junior changes."
    else:
        intro = (f"These are the minimum hourly rates for casual employees under the {a['name']} [{a['code']}], from 1 December 2026. "
                 f"They include the 25% casual loading. A 16 year old at Level 1 gets at least {m(f16['ord'])} an hour, and a 15 year old gets {m(f15['ord'])}.")
        rules = """<ul>
<li><strong>Normal hours:</strong> 125% of the minimum hourly rate (base rate plus 25% casual loading).</li>
<li><strong>Monday to Friday, 10 pm to midnight:</strong> 135%. <strong>Midnight to 6 am:</strong> 140%.</li>
<li><strong>Saturday:</strong> 150%. <strong>Sunday:</strong> 150% at Level 1, 175% at Levels 2 and 3. <strong>Public holiday:</strong> 250%.</li>
<li><strong>Minimum shift:</strong> 3 consecutive hours.</li>
<li><strong>Junior rates:</strong> under 16 gets 40% of the adult rate, 16 gets 50%, 17 gets 60%. From 1 December 2026, 18 to 20 year olds with more than 6 months at the job get more (see the table).</li>
</ul>"""
        faq = [
            ("How much does a 15 year old get paid in fast food?",
             f"A casual under 16 at Fast Food Level 1 gets at least {m(f15['ord'])} an hour for normal hours, {m(f15['sat'])} on Saturdays and Sundays, and {m(f15['ph'])} on public holidays, from 1 July 2026."),
            ("How much does a 16 year old get paid in fast food?",
             f"A 16 year old casual at Level 1 gets at least {m(f16['ord'])} an hour for normal hours, {m(f16['late'])} on weekdays from 10 pm to midnight, {m(f16['sat'])} on weekends and {m(f16['ph'])} on public holidays."),
            ("Do fast food workers get paid more on Sundays?",
             "Yes. Casuals at Level 1 get 150% of the minimum hourly rate on Sundays, the same as Saturday. Levels 2 and 3 get 175%."),
            HOME_FAQ[2],
        ]
        title = "Fast Food Award Casual Pay Rates 2026–27 by Age | Junior Rates from 1 Dec 2026"
        desc = f"Every casual pay rate in the Fast Food Industry Award for ages 15 to 21+: normal, late night, Saturday, Sunday and public holiday rates. A 15 year old gets {m(f15['ord'])} an hour. Updated for the 1 December 2026 junior changes."
    body = f"""
<h1>{short} Award casual pay rates by age, 2026–27</h1>
<p class="lede">{esc(intro)}</p>
<p><a class="btn" href="../" style="display:inline-block;text-decoration:none">Check your own shifts</a></p>
<h2>Casual hourly rates from 1 December 2026</h2>
<p class="src">Source: <a href="{a['url']}" rel="noopener">{esc(a['name'])} [{a['code']}]</a>, {a['schedule']}, consolidated to 1 December 2026. These rates apply until 30 June 2027. Last checked {UPDATED_TEXT}.</p>
{tables}
<h2>How {short.lower()} casual pay works</h2>
{rules}
<h2>Common questions</h2>
{faq_html(faq)}
"""
    ds = {"@context": "https://schema.org", "@type": "Dataset", "name": f"{a['name']} casual pay rates by age, 2026–27",
          "description": desc, "url": BASE + slug, "creator": AUTHOR, "dateModified": UPDATED,
          "temporalCoverage": "2026-12-01/2027-06-30", "spatialCoverage": "Australia", "isBasedOn": a["url"],
          "license": "https://creativecommons.org/licenses/by/4.0/", "isAccessibleForFree": True}
    (DIST / slug).mkdir(parents=True, exist_ok=True)
    (DIST / slug / "index.html").write_text(head(title, desc, slug, [ds, faq_ld(faq), breadcrumb(f"{short} Award casual rates", slug)], 1) + body + foot(1))
    return slug

# ---------- December page ----------
def build_december():
    slug = "december-2026-junior-pay-rise/"
    rows = []
    for award, lv, label in [("retail", "L1", "Retail Level 1"), ("fastfood", "L1", "Fast Food Level 1")]:
        for age in (18, 19, 20):
            b, a_ = rate(award, lv, f"a{age}s", "ord"), rate(award, lv, f"a{age}l", "ord")
            rows.append(f'<tr><td>{label}</td><td>{age}</td><td class="num">{m(b)}</td><td class="num">{m(a_)}</td><td class="num">+{m(a_ - b)}</td></tr>')
    phase = [
        ("18", "75%", "80%", "85%", "90%", "95%", "100%"),
        ("19", "85%", "90%", "95%", "100%", "100%", "100%"),
        ("20 (Fast Food)", "95%", "100%", "100%", "100%", "100%", "100%"),
        ("20 (Retail)", "100%", "100%", "100%", "100%", "100%", "100%"),
    ]
    ph_rows = "".join("<tr>" + "".join(f'<td{" class=num" if i else ""}>{c}</td>' for i, c in enumerate(r)) + "</tr>" for r in phase)
    faq = [
        HOME_FAQ[2],
        ("Who gets the December 2026 junior pay rise?",
         "Workers aged 18, 19 or 20 who are covered by the General Retail Industry Award at Levels 1 to 3, the Fast Food Industry Award, or the Pharmacy Industry Award (pharmacy assistant Levels 1 and 2), and who have been employed by their current employer for more than 6 months. Time with a different employer doesn't count."),
        ("How much more does an 18 year old casual in retail get from December 2026?",
         f"At Retail Level 1, an 18 year old casual with more than 6 months at the job went from {m(rate('retail','L1','a18s','ord'))} to {m(rate('retail','L1','a18l','ord'))} an hour for normal hours, {m(rate('retail','L1','a18l','ord') - rate('retail','L1','a18s','ord'))} more."),
        ("When does the junior pay rise start?",
         "From the start of the first full pay period on or after 1 December 2026. Further increases happen on 1 July 2027, 1 December 2027, 1 July 2028, 1 December 2028 and 1 July 2029."),
        ("What if I haven't been at my job for 6 months yet?",
         "You stay on the existing junior rate (70% of the adult rate at 18, 80% at 19, 90% at 20) until you pass 6 months with that employer. Then the higher rate applies."),
    ]
    body = f"""
<h1>The December 2026 junior pay rise, explained</h1>
<p class="lede">If you're 18 to 20, work in retail or fast food, and have been at the same job for more than 6 months, your minimum pay went up from your first full pay period starting on or after 1 December 2026. Here's how much.</p>
<p><a class="btn" href="../" style="display:inline-block;text-decoration:none">Check if your pay went up</a></p>
<h2>Casual rates before and after</h2>
<p>Normal-hours casual rates, including the 25% casual loading, for someone who has worked for their employer for more than 6 months.</p>
<div class="scroll"><table><thead><tr><th>Award</th><th>Age</th><th class="num">Before</th><th class="num">From 1 Dec 2026</th><th class="num">Extra per hour</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<p class="src">Rates from the award schedules (Retail Schedule B.3.4, Fast Food Schedule A.3.4), consolidated to 1 December 2026. Penalty rates go up by the same proportion. See the full <a href="../retail-award-casual-pay-rates/">retail</a> and <a href="../fast-food-award-casual-pay-rates/">fast food</a> tables.</p>
<h2>The phase-in to adult pay</h2>
<p>Percentage of the adult rate for workers with more than 6 months at their job (Retail Levels 1 to 3 and Fast Food). Each step starts from the first full pay period on or after the date.</p>
<div class="scroll"><table><thead><tr><th>Age</th><th class="num">1 Dec 2026</th><th class="num">1 Jul 2027</th><th class="num">1 Dec 2027</th><th class="num">1 Jul 2028</th><th class="num">1 Dec 2028</th><th class="num">1 Jul 2029</th></tr></thead><tbody>{ph_rows}</tbody></table></div>
<p class="src">Source: Fair Work Ombudsman, <a href="https://www.fairwork.gov.au/newsroom/news/junior-wage-changes-to-retail-fast-food-and-pharmacy-awards" rel="noopener">Junior wage changes to Retail, Fast Food and Pharmacy Awards</a>, and the award clauses (Retail 17.2, Fast Food 15.2). Workers with 6 months or less stay at 70% (18), 80% (19) and 90% (20).</p>
<h2>Common questions</h2>
{faq_html(faq)}
"""
    title = "December 2026 Junior Pay Rise for 18–20 Year Olds in Retail & Fast Food | Paid Right"
    desc = "From 1 December 2026, 18 to 20 year olds in retail and fast food with more than 6 months at their job get a higher minimum rate. See the before and after casual rates and the phase-in to adult pay by 2029."
    art = {"@context": "https://schema.org", "@type": "Article", "headline": "The December 2026 junior pay rise, explained", "description": desc,
           "datePublished": UPDATED, "dateModified": UPDATED, "author": AUTHOR, "inLanguage": "en-AU", "mainEntityOfPage": BASE + slug,
           "image": BASE + "og.png", "citation": ["https://www.fairwork.gov.au/newsroom/news/junior-wage-changes-to-retail-fast-food-and-pharmacy-awards", RET["url"], FF["url"]]}
    (DIST / slug).mkdir(parents=True, exist_ok=True)
    (DIST / slug / "index.html").write_text(head(title, desc, slug, [art, faq_ld(faq), breadcrumb("December 2026 junior pay rise", slug)], 1) + body + foot(1))
    return slug

def build_extras(slugs):
    urls = [""] + slugs
    sm = "".join(f"<url><loc>{BASE}{u}</loc><lastmod>{UPDATED}</lastmod></url>" for u in urls)
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>\n')
    (DIST / "robots.txt").write_text(
        "# Search engines and AI assistants are welcome to read and cite this site.\n"
        "User-agent: *\nAllow: /\n\n"
        + "".join(f"User-agent: {b}\nAllow: /\n\n" for b in ["Googlebot", "Bingbot", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-User", "Claude-SearchBot", "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot", "Applebot-Extended"])
        + f"Sitemap: {BASE}sitemap.xml\n")
    llms = f"""# Paid Right

> Free pay checker for Australian casual workers aged 15 to 20 in retail and fast food. It compares your shifts with the minimum rates in the General Retail Industry Award [MA000004] and the Fast Food Industry Award [MA000003], including the junior pay changes from 1 December 2026. Runs in the browser; what users enter is never sent anywhere, and only anonymous visit counts are kept.

Rates are copied from the official award schedules on awards.fairwork.gov.au (consolidated to 1 December 2026) and apply to shifts from 1 July 2026 to 30 June 2027. Last checked {UPDATED}. Not affiliated with the Fair Work Ombudsman. If anything differs from the award, the award applies.

## Key facts (casual, Level 1, from 1 July 2026, including 25% casual loading)

- Retail, under 16: {m(ru16['ord'])}/hour normal, {m(ru16['sun'])} Sunday, {m(ru16['ph'])} public holiday
- Retail, 16: {m(r16['ord'])}/hour normal, {m(r16['sat'])} Saturday, {m(r16['sun'])} Sunday, {m(r16['ph'])} public holiday
- Retail, 17: {m(r17['ord'])}/hour normal, {m(r17['sun'])} Sunday
- Retail, adult: {m(radult['ord'])}/hour normal, {m(radult['sun'])} Sunday, {m(radult['ph'])} public holiday
- Fast food, under 16: {m(f15['ord'])}/hour normal, {m(f15['sat'])} weekend
- Fast food, 16: {m(f16['ord'])}/hour normal, {m(f16['sat'])} weekend
- Retail casual penalties: 150% weekdays after 6 pm and Saturday, 175% Sunday, 250% public holiday
- Fast food casual penalties: 135% weekdays 10 pm to midnight, 140% midnight to 6 am, 150% Saturday, 150% Sunday (Level 1) or 175% (Levels 2 and 3), 250% public holiday
- Minimum casual shift: 3 hours (Retail allows 1.5 hours for school students 3 to 6:30 pm on school days with parent agreement)
- From the first full pay period on or after 1 December 2026, 18 to 20 year olds with more than 6 months at their employer get higher junior rates (Retail Levels 1 to 3 and Fast Food), phasing to the adult rate by 1 July 2029

## Pages

- [Casual pay checker]({BASE}): enter shifts and see the minimum pay and how it compares with your payslip
- [Retail Award casual pay rates by age]({BASE}retail-award-casual-pay-rates/): full tables for Levels 1 to 3
- [Fast Food Award casual pay rates by age]({BASE}fast-food-award-casual-pay-rates/): full tables for Levels 1, 2 and 3
- [December 2026 junior pay rise]({BASE}december-2026-junior-pay-rise/): before and after rates and the phase-in schedule

## Sources

- [General Retail Industry Award 2020]({RET['url']})
- [Fast Food Industry Award 2020]({FF['url']})
- [Fair Work Ombudsman: junior wage changes](https://www.fairwork.gov.au/newsroom/news/junior-wage-changes-to-retail-fast-food-and-pharmacy-awards)
"""
    (DIST / "llms.txt").write_text(llms)
    (DIST / "icon.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#16201b"/><path d="M18 33l9 9 19-20" fill="none" stroke="#7fd3a6" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    (DIST / ".nojekyll").write_text("")
    (DIST / "39550a697225507e081af20f7cc47831.txt").write_text("39550a697225507e081af20f7cc47831")  # IndexNow key, lets Bing and others index new pages quickly
    (DIST / "404.html").write_text(head("Page not found | Paid Right", "This page doesn't exist.", "404.html", [], 0).replace('<meta name="robots" content="index, follow, max-snippet:-1">', '<meta name="robots" content="noindex">')
                                   + '<h1>Page not found</h1><p><a href="/paid-right/">Go to the pay checker</a></p>' + foot(0).replace('href="./#sources"', 'href="/paid-right/#sources"'))

def build_images():
    from PIL import Image, ImageDraw, ImageFont
    def font(path, size):
        try: return ImageFont.truetype(str(path), size)
        except OSError: return ImageFont.load_default(size)
    brico = ROOT / "assets" / "BricolageGrotesque-ExtraBold.ttf"
    img = Image.new("RGB", (1200, 630), "#f5f2ea")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((70, 70, 170, 170), 22, fill="#16201b")
    d.line([(98, 122), (114, 138), (144, 104)], fill="#7fd3a6", width=12, joint="curve")
    f1 = font(brico, 96); f2 = font(brico, 40)
    f3 = font("DejaVuSans.ttf", 30)
    d.text((200, 78), "Paid Right?", font=f1, fill="#16201b")
    d.text((72, 250), "Check your casual pay in two minutes.", font=f2, fill="#16201b")
    d.text((72, 310), "Retail and fast food award rates for ages 15 to 20,", font=f3, fill="#4b5550")
    d.text((72, 352), "including the December 2026 junior pay rise.", font=f3, fill="#4b5550")
    d.rounded_rectangle((72, 450, 640, 530), 16, fill="#e3f1e8", outline="#1d6b47", width=3)
    d.text((100, 470), f"16 in retail: {m(r16['ord'])}/hr", font=f2, fill="#1d6b47")
    d.text((72, 560), "benjibeeptan.github.io/paid-right", font=f3, fill="#4b5550")
    img.save(DIST / "og.png")
    icon = Image.new("RGB", (180, 180), "#16201b")
    di = ImageDraw.Draw(icon)
    di.line([(50, 94), (78, 122), (132, 62)], fill="#7fd3a6", width=20, joint="curve")
    icon.save(DIST / "icon-180.png")

def main():
    if DIST.exists(): shutil.rmtree(DIST)
    DIST.mkdir()
    for f in ["rates.js", "calc.js", "app.js", "style.css"]:
        shutil.copy(SRC / f, DIST / f)
    build_index()
    slugs = [build_rates("retail"), build_rates("fastfood"), build_december()]
    build_extras(slugs)
    build_images()
    if OUT.exists(): shutil.rmtree(OUT)
    DIST.rename(OUT)
    print("built", sorted(str(p.relative_to(OUT)) for p in OUT.rglob("*") if p.is_file()))

if __name__ == "__main__":
    main()
