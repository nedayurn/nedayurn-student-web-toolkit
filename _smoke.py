#!/usr/bin/env python3
"""Headless smoke test: runs each page's inline JS against a stub DOM in Duktape.

Catches init-path crashes (undefined functions, bad ordering, null access) that
static checks miss, without a browser or network.
"""
import json, re, os, sys, dukpy

BASE = os.path.dirname(os.path.abspath(__file__))

STUB = r"""
var __els = {};
var __INIT = %(init)s;
var __log = [];
function El(id){
  this.id = id; this.tagName = 'DIV'; this.children = []; this.style = {};
  this._attrs = {}; this._listeners = {}; this.className = '';
  this.textContent = ''; this._innerHTML = ''; this.value = ''; this.checked = false;
  this.classList = { add:function(){}, remove:function(){}, toggle:function(){} };
  if (__INIT[id]) {
    if (__INIT[id].value !== undefined) this.value = __INIT[id].value;
    if (__INIT[id].checked !== undefined) this.checked = __INIT[id].checked;
  }
}
El.prototype.addEventListener = function(t, f){ (this._listeners[t] = this._listeners[t] || []).push(f); };
El.prototype.appendChild = function(c){ this.children.push(c); return c; };
El.prototype.setAttribute = function(k, v){ this._attrs[k] = String(v); };
El.prototype.getAttribute = function(k){ return this._attrs[k] === undefined ? null : this._attrs[k]; };
El.prototype.removeAttribute = function(k){ delete this._attrs[k]; };
El.prototype.querySelectorAll = function(sel){ return []; };
El.prototype.querySelector = function(sel){ return new El('child'); };
El.prototype.focus = function(){};
Object.defineProperty(El.prototype, 'innerHTML', {
  get: function(){ return this._innerHTML; },
  set: function(v){ this._innerHTML = String(v); this.children = []; }
});
function __get(id){ if (!__els[id]) __els[id] = new El(id); return __els[id]; }
var document = {
  documentElement: new El('html'),
  body: new El('body'),
  hidden: false,
  title: '',
  getElementById: __get,
  querySelector: function(s){ return new El('q:' + s); },
  querySelectorAll: function(s){ return []; },
  createElement: function(t){ var e = new El('new:' + t); e.tagName = t.toUpperCase(); return e; },
  addEventListener: function(){}
};
document.documentElement.setAttribute = function(k, v){ this._attrs[k] = v; };
document.documentElement.getAttribute = function(k){ return this._attrs[k] || null; };
var window = { matchMedia: function(){ return { matches: false }; }, addEventListener: function(){} };
var navigator = { vibrate: function(){} };
var __store = {};
var localStorage = {
  getItem: function(k){ return __store[k] === undefined ? null : __store[k]; },
  setItem: function(k, v){ __store[k] = String(v); },
  removeItem: function(k){ delete __store[k]; }
};
function requestAnimationFrame(f){ return 1; }
function cancelAnimationFrame(){}
function __fire(id, type){
  var el = __els[id];
  if (!el || !el._listeners[type]) { __log.push('no handler: ' + id + ' ' + type); return false; }
  for (var i = 0; i < el._listeners[type].length; i++){ el._listeners[type][i].call(el, { target: el, preventDefault: function(){} }); }
  return true;
}
function __set(id, key, val){ var e = __get(id); e[key] = val; return e; }
"""

def init_map(html):
    """id -> {value, checked} from the static HTML."""
    out = {}
    for m in re.finditer(r"<(input|select|button|textarea)\b([^>]*)>", html, re.I):
        attrs = m.group(2)
        idm = re.search(r'\bid="([^"]+)"', attrs)
        if not idm:
            continue
        rec = {}
        vm = re.search(r'\bvalue="([^"]*)"', attrs)
        if vm:
            rec["value"] = vm.group(1)
        if re.search(r"\bchecked\b", attrs):
            rec["checked"] = True
        out[idm.group(1)] = rec
    return out

CASES = {
    "pomodoro.html": """
        __fire('startBtn','click');
        __fire('startBtn','click');
        __fire('resetBtn','click');
        __set('sFocus','value','30'); __fire('sFocus','change');
        __set('sShort','value','abc'); __fire('sShort','change');
        __set('sEvery','value','0'); __fire('sEvery','change');
        __set('sAuto','checked',true); __fire('sAuto','change');
        __set('sChime','checked',false); __fire('sChime','change');
        __set('volRange','value','80'); __fire('volRange','input');
        __set('langBtn','textContent',''); __fire('langBtn','click');
        __fire('themeBtn','click');
        __store['ndy.pomodoro.v1'] = JSON.stringify({settings:{focus:50},sessions:[{t:Date.now(),m:50,mode:'focus'}],doneFocus:1});
    """,
    "gpa-simulator.html": """
        __fire('addBtn','click');
        __fire('sampleBtn','click');
        __set('targetGpa','value','4.3'); __fire('targetGpa','input');
        __set('remainCredits','value','0'); __fire('remainCredits','input');
        __set('remainCredits','value','30'); __fire('remainCredits','input');
        __fire('langBtn','click');
        __set('clearBtn','textContent',''); __fire('clearBtn','click');
    """,
    "wage-tracker.html": """
        __set('hourly','value','12000'); __fire('hourly','input');
        __set('weekly','value','8'); __fire('weekly','input');
        __set('weekly','value','35'); __fire('weekly','input');
        __set('useHoliday','checked',false); __fire('useHoliday','change');
        __set('goal','value','3000000'); __fire('goal','input');
        __set('saved','value','500000'); __fire('saved','input');
        __set('spend','value','2000000'); __fire('spend','input');
        __set('saveRate','value','50'); __fire('saveRate','input');
        __fire('langBtn','click');
    """,
    "index.html": """
        __fire('langBtn','click');
        __fire('themeBtn','click');
    """,
}

def scripts_of(html):
    return "\n".join(re.findall(r"<script>(.*?)</script>", html, re.S))

def main():
    fails = 0
    for name, actions in CASES.items():
        html = open(os.path.join(BASE, name), encoding="utf-8").read()
        js = scripts_of(html)
        prelude = STUB % {"init": json.dumps(init_map(html))}
        try:
            dukpy.evaljs(prelude + "\n" + js + "\n" + actions + "\n__log.push('OK');")
            print(f"[ok]   {name}: module initialised and {actions.count('__fire')} interactions ran")
        except Exception as e:
            fails += 1
            msg = str(e).strip().splitlines()
            print(f"[FAIL] {name}")
            for line in msg[-6:]:
                print("   ", line)
    # persisted-state path: a second page load with storage already populated
    for name, key in [("pomodoro.html", "ndy.pomodoro.v1"), ("gpa-simulator.html", "ndy.gpa.v1"),
                      ("wage-tracker.html", "ndy.wage.v1")]:
        html = open(os.path.join(BASE, name), encoding="utf-8").read()
        js = scripts_of(html)
        prelude = STUB % {"init": json.dumps(init_map(html))}
        seed = {
            "ndy.pomodoro.v1": '{"settings":{"focus":45,"ambient":"brown"},"sessions":[{"t":%d,"m":45,"mode":"focus"}],"doneFocus":5}' % 1765290000000,
            "ndy.gpa.v1": '{"scale":4.0,"courses":[{"n":"A","c":3,"g":"A-"},{"n":"B","c":2,"g":"P"}]}',
            "ndy.wage.v1": '{"hourly":11500,"weekly":24,"deduction":"freelance","goal":8000000,"saved":1200000,"saveRate":80}',
        }[key]
        boot = "__store['%s'] = %s; __store['ndy.lang']='en'; __store['ndy.theme']='dark';" % (key, json.dumps(seed))
        try:
            dukpy.evaljs(prelude + "\n" + boot + "\n" + js)
            state = dukpy.evaljs(prelude + "\n" + boot + "\n" + js + "\ngpaVal" if False else prelude + "\n" + boot + "\n" + js + "\nJSON.stringify(__els['__never']||'x')")
            print(f"[ok]   {name}: reload with saved data")
        except Exception as e:
            fails += 1
            print(f"[FAIL] {name}: reload with saved data -> {str(e).strip().splitlines()[-1]}")
    # ---- rendered-value checks (DOM text after init) ----
    from_run = {}
    for name in ["pomodoro.html", "gpa-simulator.html", "wage-tracker.html"]:
        html = open(os.path.join(BASE, name), encoding="utf-8").read()
        js = scripts_of(html)
        prelude = STUB % {"init": json.dumps(init_map(html))}
        probe = """
        JSON.stringify({
          time: __get('time').textContent,
          rounds: __get('rounds').textContent,
          streak: __get('stStreak').textContent,
          gpa: __get('gpaVal').textContent,
          cred: __get('credVal').textContent,
          need: __get('needVal').textContent,
          net: __get('netVal').textContent,
          save: __get('monthSave').textContent,
          months: __get('monthsVal').textContent,
          pct: __get('goalPct').textContent
        })
        """
        from_run[name] = json.loads(dukpy.evaljs(prelude + "\n" + js + "\n" + probe))
    checks = [
        ("timer shows 25:00", from_run["pomodoro.html"]["time"], "25:00"),
        ("round label", from_run["pomodoro.html"]["rounds"], "1 / 4 라운드"),
        ("streak starts at 0", from_run["pomodoro.html"]["streak"], "0"),
        ("default GPA (A, 3cr)", from_run["gpa-simulator.html"]["gpa"], "4.00"),
        ("default credits", from_run["gpa-simulator.html"]["cred"], "3"),
        ("target need", from_run["gpa-simulator.html"]["need"], "4.00"),
        ("take-home 10,320 x 20h", from_run["wage-tracker.html"]["net"], "974,966원"),
        ("monthly saving", from_run["wage-tracker.html"]["save"], "674,966원"),
        ("months to 5M", from_run["wage-tracker.html"]["months"], "8개월"),
        ("goal pct", from_run["wage-tracker.html"]["pct"], "0.0%"),
    ]
    for label, got, want in checks:
        if got != want:
            fails += 1
            print(f"[FAIL] {label}: got {got!r} want {want!r}")
        else:
            print(f"[ok]   {label}: {got}")

    if fails:
        print(f"\n{fails} smoke test(s) failed")
        sys.exit(1)
    print("\nSMOKE TESTS PASSED")

if __name__ == "__main__":
    main()
