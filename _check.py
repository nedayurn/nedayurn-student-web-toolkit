#!/usr/bin/env python3
"""Static + logic checks for the web toolkit. No browser needed."""
import json, re, sys, os
from html.parser import HTMLParser
import dukpy

BASE = os.path.dirname(os.path.abspath(__file__))
FILES = ["index.html", "pomodoro.html", "gpa-simulator.html", "wage-tracker.html"]

VOID = {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}
SELF_OK = VOID

class Checker(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []
        self.scripts = []
        self._in_script = False
    def handle_starttag(self, tag, attrs):
        if tag in SELF_OK:
            return
        self.stack.append((tag, self.getpos()))
        if tag == "script":
            self._in_script = True
    def handle_startendtag(self, tag, attrs):
        pass
    def handle_endtag(self, tag):
        if tag in SELF_OK:
            return
        if tag == "script":
            self._in_script = False
        if not self.stack:
            self.errors.append(f"stray </{tag}> at {self.getpos()}")
            return
        if self.stack[-1][0] != tag:
            # try to find it deeper (mismatch)
            names = [t for t, _ in self.stack]
            if tag in names:
                while self.stack and self.stack[-1][0] != tag:
                    t, pos = self.stack.pop()
                    self.errors.append(f"unclosed <{t}> opened at {pos}, closed by </{tag}> at {self.getpos()}")
                self.stack.pop()
            else:
                self.errors.append(f"unmatched </{tag}> at {self.getpos()}")
        else:
            self.stack.pop()
    def handle_data(self, data):
        if self._in_script:
            self.scripts.append(data)

def check_file(name):
    path = os.path.join(BASE, name)
    src = open(path, encoding="utf-8").read()
    c = Checker()
    c.feed(src)
    problems = list(c.errors)
    for tag, pos in c.stack:
        problems.append(f"unclosed <{tag}> at {pos}")
    # duplicate ids
    ids = re.findall(r'\sid="([^"]+)"', src)
    dups = {i for i in ids if ids.count(i) > 1}
    if dups:
        problems.append(f"duplicate ids: {sorted(dups)}")
    # external assets (anything the page must fetch)
    ext = re.findall(r'(?:src|href)="(https?://[^"]+)"', src)
    ext = [u for u in ext if not re.search(r'(ko-fi\.com|github\.com|itch\.io)', u)]
    if ext:
        problems.append(f"external resources: {ext}")
    # JS syntax via Function constructor in duktape
    for i, js in enumerate(c.scripts):
        if not js.strip():
            continue
        try:
            dukpy.evaljs("(function(){ new Function(%s); return 1; })()" % json.dumps(js))
        except Exception as e:
            problems.append(f"script[{i}] syntax: {e}")
    return problems, c.scripts, src

def core_of(scripts):
    for js in scripts:
        m = re.search(r"/\* CORE-START \*/(.*?)/\* CORE-END \*/", js, re.S)
        if m:
            return m.group(1)
    return None

def main():
    ok = True
    js_by_file = {}
    for f in FILES:
        problems, scripts, src = check_file(f)
        if problems:
            ok = False
            print(f"[FAIL] {f}")
            for p in problems:
                print("   -", p)
        else:
            print(f"[ok]   {f}  ({len(src)} bytes, {len(scripts)} script block)")
        js_by_file[f] = core_of(scripts)

    # ---- logic tests ----
    def run(file, expr):
        core = js_by_file[file]
        assert core, f"no CORE block in {file}"
        return dukpy.evaljs(core + "\n" + expr)

    tests = []
    def eq(label, got, want):
        tests.append((label, got, want, got == want))

    eq("fmtTime(1500)", run("pomodoro.html", "fmtTime(1500)"), "25:00")
    eq("fmtTime(61)", run("pomodoro.html", "fmtTime(61)"), "01:01")
    eq("fmtTime(-5)", run("pomodoro.html", "fmtTime(-5)"), "00:00")
    eq("nextMode after 4 focus", run("pomodoro.html", "nextMode('focus',4,4)"), "long")
    eq("nextMode after 3 focus", run("pomodoro.html", "nextMode('focus',3,4)"), "short")
    eq("nextMode from break", run("pomodoro.html", "nextMode('short',4,4)"), "focus")
    eq("streak 3 days",
       run("pomodoro.html",
           "var base=new Date(2026,11,9,12,0,0).getTime();"
           "var L=[{t:base,m:25,mode:'focus'},{t:base-86400000,m:25,mode:'focus'},"
           "{t:base-172800000,m:25,mode:'focus'},{t:base-172800000,m:5,mode:'short'}];"
           "streakDays(L,base)"), 3)
    eq("streak breaks on gap",
       run("pomodoro.html",
           "var base=new Date(2026,11,9,12,0,0).getTime();"
           "var L=[{t:base,m:25,mode:'focus'},{t:base-172800000,m:25,mode:'focus'}];"
           "streakDays(L,base)"), 1)
    eq("minutesOn today",
       run("pomodoro.html",
           "var base=new Date(2026,11,9,9,0,0).getTime();"
           "var L=[{t:base,m:25,mode:'focus'},{t:base+1000,m:25,mode:'focus'},{t:base,m:5,mode:'short'}];"
           "minutesOn(L,dayKey(base))"), 50)
    eq("clampInt overflow", run("pomodoro.html", "clampInt('500',1,120,25)"), 120)
    eq("clampInt junk", run("pomodoro.html", "clampInt('abc',1,120,25)"), 25)

    eq("GPA 4.5 (A+3, B+2)",
       run("gpa-simulator.html", "calcStats([{g:'A+',c:3},{g:'B+',c:2}],4.5).gpa").__round__(4), 4.1)
    eq("GPA credits", run("gpa-simulator.html", "calcStats([{g:'A+',c:3},{g:'B+',c:2}],4.5).credits"), 5)
    eq("GPA skips P", run("gpa-simulator.html", "calcStats([{g:'A',c:3},{g:'P',c:2}],4.5).credits"), 3)
    eq("GPA skips 0 credit", run("gpa-simulator.html", "calcStats([{g:'A',c:0}],4.5).credits"), 0)
    eq("GPA empty", run("gpa-simulator.html", "calcStats([],4.5).gpa"), 0)
    eq("requiredGpa sane",
       round(run("gpa-simulator.html", "requiredGpa(4.1,5,4.2,10)"), 6), 4.25)
    eq("requiredGpa null when no credits",
       run("gpa-simulator.html", "requiredGpa(4.1,5,4.2,0)"), None)
    eq("requiredGpa impossible",
       run("gpa-simulator.html", "requiredGpa(2.0,10,4.5,2)") > 4.5, True)
    eq("maxGpa 4.0", run("gpa-simulator.html", "maxGpa(4.0)"), 4.0)
    eq("4.0 scale A- point", run("gpa-simulator.html", "gradePoint('A-',4.0)"), 3.7)
    eq("4.5 scale has no A-", run("gpa-simulator.html", "gradePoint('A-',4.5)"), None)
    eq("distribution A+ count",
       run("gpa-simulator.html", "distribution([{g:'A+',c:3},{g:'A+',c:2},{g:'B',c:3}],4.5)[0].n"), 2)

    eq("holiday hours 20h", run("wage-tracker.html", "holidayHours(20)"), 4.0)
    eq("holiday hours 40h", run("wage-tracker.html", "holidayHours(40)"), 8.0)
    eq("holiday hours 10h -> none", run("wage-tracker.html", "holidayHours(10)"), 0)
    eq("holiday hours 15h", run("wage-tracker.html", "holidayHours(15)"), 3.0)
    pay = run("wage-tracker.html",
              "calcPay({hourly:10320,weekly:20,weeks:4.345,useHoliday:true,deduction:'insurance',taxRate:0})")
    eq("base pay", round(pay["base"], 1), 896808.0)
    eq("holiday pay", round(pay["holiday"], 1), 179361.6)
    eq("gross", round(pay["gross"], 1), 1076169.6)
    eq("insurance rate", round(pay["rate"], 4), 9.4041)
    eq("net < gross", pay["net"] < pay["gross"], True)
    eq("real hourly ~ 974k/86.9h", round(pay["realHourly"]), 11219)
    pay_noh = run("wage-tracker.html",
                  "calcPay({hourly:10320,weekly:8,weeks:4.345,useHoliday:true,deduction:'none',taxRate:0})")
    eq("under 15h gets no holiday", pay_noh["holiday"], 0)
    eq("no deduction net == gross", round(pay_noh["net"] - pay_noh["gross"], 6), 0)
    eq("freelance 3.3 empty gross", round(run("wage-tracker.html",
       "calcPay({hourly:10000,weekly:10,weeks:4,useHoliday:false,deduction:'freelance',taxRate:0}).deduction"), 1), 13200)
    eq("monthsToGoal 7", run("wage-tracker.html", "monthsToGoal(700000,100000)"), 7)
    eq("monthsToGoal partial rounds up", run("wage-tracker.html", "monthsToGoal(700001,100000)"), 8)
    eq("monthsToGoal zero", run("wage-tracker.html", "monthsToGoal(0,100000)"), 0)
    eq("monthsToGoal no saving", run("wage-tracker.html", "monthsToGoal(500000,0)"), None)
    eq("addMonths wraps", run("wage-tracker.html", "JSON.stringify(addMonths(2026,11,3))"), '{"y":2027,"m":2}')
    eq("addMonths 12", run("wage-tracker.html", "JSON.stringify(addMonths(2026,12,12))"), '{"y":2027,"m":12}')
    eq("won formatting", run("wage-tracker.html", "won(1234567)"), "\u20a91,234,567")
    eq("group3 negative", run("wage-tracker.html", "group3(-4500)"), "-4，500".replace("\uff0c", ","))
    eq("project reaches goal",
       run("wage-tracker.html", "project(0,300000,600000,12).filter(function(x){return x.reached}).length"), 11)

    print()
    fails = 0
    for label, got, want, good in tests:
        if not good:
            fails += 1
            print(f"[FAIL] {label}: got {got!r} want {want!r}")
    print(f"{len(tests) - fails}/{len(tests)} logic checks passed")
    if fails or not ok:
        sys.exit(1)
    print("ALL CHECKS PASSED")

if __name__ == "__main__":
    main()
