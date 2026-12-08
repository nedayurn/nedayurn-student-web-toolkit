# Nedayurn Toolkit — 3 single-file web tools for students

**Live demo → https://nedayurn.github.io/nedayurn-student-web-toolkit/**
**Also on itch.io → https://nedayurnstudio.itch.io/nedayurn-toolkit** (playable in the page, pay-what-you-want)

Three small tools that are meant to be *used*, not starred. Each one is a single HTML file with
its CSS and JavaScript inlined — no build step, no npm, no CDN, no account. Double-click the file
and it runs; put it on a USB stick and it still runs with the Wi-Fi off.

| # | Tool | What it answers |
|---|------|-----------------|
| 01 | [Focus Pomodoro & Ambient Timer](pomodoro.html) | *Did I actually study today?* — 25/5 timer with a session log, day streak and offline noise. |
| 02 | [College GPA & Grade Simulator](gpa-simulator.html) | *What do I need on the credits I have left?* — 4.5 / 4.0 GPA calculator plus a target simulator. |
| 03 | [Part-Time Wage & Savings Tracker](wage-tracker.html) | *How much do I really take home, and when do I hit my savings goal?* — weekly holiday pay, insurance, tax, months-to-goal. |

Built for a Korean student context (주휴수당, 4대보험, 4.5 만점) but every tool runs bilingually —
한국어 / English, toggled in the top bar.

![The hub page](screenshots/01-hub.png)

| Focus Pomodoro | GPA Simulator | Wage & Savings |
|---|---|---|
| ![Pomodoro](screenshots/02-pomodoro.png) | ![GPA](screenshots/03-gpa.png) | ![Wage](screenshots/04-wage.png) |

---

## What's inside

### 01 · Focus Pomodoro & Ambient Timer
- 25 / 5 / 15 minute modes, long break every 4 rounds, all lengths editable
- Session log kept per day, daily streak, all-time focus hours
- Ambient sound generated with the Web Audio API in the browser — rain, brown noise, pink noise.
  No audio files, so the folder stays tiny and works offline
- Start/pause with `Space`, reset with `R`, live countdown in the tab title
- Light / dark theme

### 02 · College GPA & Grade Simulator
- 4.5 scale (A+ 4.5 … F 0) and 4.0 scale (A 4.0, A- 3.7, B+ 3.3 …) — switch with one click
- Add courses with name / credit / grade; the average and credit total update as you type
- `P / NP` rows are excluded from the average
- **Target simulator**: enter what's left to take and it returns the average you need on those
  credits — and tells you plainly when the target is mathematically out of reach
- Grade distribution bars so you can see where the damage is

### 03 · Part-Time Wage & Savings Tracker
- Hourly wage → monthly base pay → **주휴수당 (weekly holiday pay)** → insurance/tax → take-home
- Weekly holiday pay: `min(8, weekly hours ÷ 40 × 8)` hours at your hourly rate, only when weekly
  hours ≥ 15
- Deduction modes: 4 major insurances (9.4041 % employee side), 3.3 % freelance withholding, or none
- Real hourly rate, yearly total, and take-home per week
- Savings goal: already saved, monthly spending, saved share → progress %, remaining amount,
  months to go and the projected month, with a 12-month projection chart

---

## Screenshots

Real captures of the deployed pages (`screenshots/`, 1824 × 1000):

| File | Page |
|---|---|
| `01-hub.png` | `index.html` — hub |
| `02-pomodoro.png` | `pomodoro.html` — timer, light theme |
| `03-gpa.png` | `gpa-simulator.html` — courses + target simulator |
| `04-wage.png` | `wage-tracker.html` — take-home and savings goal |
| `05-pomodoro-dark.png` | `pomodoro.html` — dark theme, timer running |

## How to use

```bash
git clone https://github.com/nedayurn/nedayurn-student-web-toolkit.git
cd nedayurn-student-web-toolkit
open index.html        # or: just double-click it
```

Or skip the clone: [open the live demo](https://nedayurn.github.io/nedayurn-student-web-toolkit/)
and use `File → Save Page As…` to keep a copy offline.

## Privacy & data

Everything you type stays in your own browser's `localStorage` under the keys

- `ndy.pomodoro.v1` — timer settings and the session log
- `ndy.gpa.v1` — courses and the chosen scale
- `ndy.wage.v1` — wage and savings inputs
- `ndy.theme`, `ndy.lang` — your theme and language choice

There is no backend, no analytics, no font or script request to a third party. Clear your browser
data for the page and the records are gone.

## Making it yours

- Colours live in one `:root` block at the top of each file (`--accent`, `--accent-2`, …), plus a
  `html[data-theme="dark"]` block for the dark palette. Change two variables, get your own look.
- All three pages share the same header, top bar and footer markup, so a restyle moves across them.
- The calculation cores are marked with `/* CORE-START */ … /* CORE-END */` and are plain ES5 with no
  DOM access, so they can be unit-tested or lifted into another project.
- MIT licensed: copy, rename, resell, ship it in a portfolio. A link back is appreciated, not required.

## Tested

Two scripts run without a browser or network, using [Duktape](https://dukpy.readthedocs.io) as the
JS engine:

- `_check.py` — HTML nesting, duplicate ids, absence of external assets, JS syntax, and 45 unit
  checks over the calculation cores: GPA averages, the 4.5 vs 4.0 grade tables, 주휴수당 hours,
  insurance rates, months-to-goal rounding, the streak walker.
- `_smoke.py` — boots each page against a stub DOM, fires 30 real interactions (start/pause, add a
  course, change the deduction mode, switch language and theme), reloads with saved storage, and
  asserts the rendered values (`₩974,966` take-home for ₩10,320 × 20 h, 8 months to ₩5,000,000…).

```bash
pip install dukpy
python3 _check.py && python3 _smoke.py
```

## Support

These are free and stay free.

- ☕ [Ko-fi](https://ko-fi.com/nedayurnstudio) — name your own price, no account needed
- 🎮 [itch.io](https://nedayurnstudio.itch.io) — same tools, pay-what-you-want
- 🛒 [Gumroad](https://nightcore74.gumroad.com) — source pack with the editable files

---

## 한국어 요약

대학 입학 전까지 돈을 모으는 학생이 직접 만들어 쓴 툴 3종입니다. 전부 **HTML 파일 하나**로
동작하고, 설치·로그인·인터넷 없이 그대로 열립니다.

1. **포모도로 집중 타이머** — 25/5 타이머에 세션 기록·연속 달성일, 빗소리·브라운 노이즈까지
2. **학점 계산기** — 4.5 / 4.0 만점 계산 + "남은 학점으로 목표 학점 맞추려면 몇 점 필요하지?"
3. **알바 시급·저축 계산기** — 주휴수당·4대보험 반영한 실수령액, 목표 시드머니까지 남은 개월 수

입력한 값은 내 브라우저에만 저장되고 어디로도 전송되지 않습니다. 색만 바꿔 내 것으로 써도 됩니다
(MIT 라이선스). 도움이 됐다면 [Ko-fi](https://ko-fi.com/nedayurnstudio)에서 커피 한 잔 부탁드려요.

---

MIT © 2027 Nedayurn
