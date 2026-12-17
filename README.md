# Paid Right

A free pay checker for Australian casual workers aged 15 to 20 in retail and fast food.
Enter your age, award level and shifts, and it shows the minimum you should have been paid under the
General Retail Industry Award [MA000004] or the Fast Food Industry Award [MA000003], then compares it with your payslip.

Live: https://benjibeeptan.github.io/paid-right/

## What it covers
- Casual rates for Retail Levels 1 to 3 and Fast Food Levels 1 to 3, every junior age band
- The junior pay changes from 1 December 2026 (18 to 20 year olds with more than 6 months at their job)
- Weekday evening, late night, Saturday, Sunday and public holiday rates, with public holidays for every state
- The 3-hour minimum shift (1.5 hours for retail school students in the allowed cases) and unpaid breaks
- Flags hours that might be overtime instead of guessing

Nothing is sent anywhere. Inputs are kept in the browser's local storage only.

## Where the numbers come from
Every rate in `src/rates.js` is copied from the award schedules on awards.fairwork.gov.au, consolidated to 1 December 2026
(Retail Schedule B.2.1 and B.3.4, Fast Food Schedule A.2.1 and A.3.4). A test checks every copied figure against
the adult rate times the junior and penalty percentages, to catch copying mistakes.

## Develop
```
node --test test/calc.test.js   # pay maths tests
python3 build.py                # builds the site into dist/
```

Not legal advice, and not connected to the Fair Work Ombudsman. If anything differs from the award, the award applies.
Found a mistake? Open an issue.
