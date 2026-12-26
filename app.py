"""MPSC Group C study app — Polity & Economics — Streamlit version.

Run:  streamlit run app.py
Data: polity.json (28 Polity chapters) and data.json (13 Economics chapters):
      notes, memory tricks, flashcards, PYQ-style and past-year questions
Progress is saved to progress.json next to this file.
"""
import datetime as dt
import html
import json
import random
import time
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).parent
PROGRESS_FILE = APP_DIR / "progress.json"
INT = [0, 1, 3, 7, 15, 30]          # spaced-repetition gaps in days
LETTERS = "ABCD"

st.set_page_config(page_title="MPSC Polity & Economics study app", page_icon="📘", layout="wide")


# ---------------------------------------------------------------- data & progress
@st.cache_data
def load_data():
    pol = json.loads((APP_DIR / "polity.json").read_text(encoding="utf-8"))
    eco = json.loads((APP_DIR / "data.json").read_text(encoding="utf-8"))
    for c in pol:
        c["sub"] = "Polity"; c.setdefault("n", c["id"] - 100)
    for c in eco:
        c.setdefault("sub", "Economics"); c.setdefault("n", c["id"])
    return pol + eco


SUBS = ["Polity", "Economics"]
ALL = load_data()
BY = {c["id"]: c for c in ALL}
ss = st.session_state


def blank():
    return {"v": 1, "t": 0, "read": {}, "open": {}, "c": {}, "q": {}, "h": [], "last": 0, "sub": "Polity", "lastBy": {}}


if "S" not in ss:
    S0 = blank()
    try:
        x = json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))
        if x.get("v") == 1:
            S0.update(x)
    except Exception:
        pass
    ss.S = S0
for k, v in {"view": "home", "cid": 1, "tab": "Learn", "Z": None, "F": None,
             "qset": {"n": 10, "m": "now", "s": "all"}}.items():
    ss.setdefault(k, v)
S = ss.S
if S.get("sub") not in SUBS:
    S["sub"] = "Polity"
S.setdefault("lastBy", {})
CH = [c for c in ALL if c["sub"] == S["sub"]]   # chapters of the current subject
hsub = lambda h: h.get("sub", "Economics")


def save():
    S["t"] = int(time.time() * 1000)
    try:
        PROGRESS_FILE.write_text(json.dumps(S), encoding="utf-8")
    except Exception:
        pass


esc = lambda s: html.escape(str(s))
today = lambda: dt.date.today().isoformat()
add_days = lambda n: (dt.date.today() + dt.timedelta(days=n)).isoformat()


def q_of(i):
    c, k = i.split("-")
    return BY[int(c)]["quiz"][int(k)]


def c_of(i):
    c, k = i.split("-")
    return BY[int(c)]["cards"][int(k)]


def ch_of(i):
    return BY[int(i.split("-")[0])]


all_q = lambda: [f'{c["id"]}-{i}' for c in CH for i in range(len(c["quiz"]))]
all_c = lambda: [f'{c["id"]}-{i}' for c in CH for i in range(len(c["cards"]))]
is_due = lambda i: i in S["c"] and S["c"][i]["d"] <= today()
is_wrong = lambda i: i in S["q"] and S["q"][i].get("w")


def cst(c):
    """Chapter statistics and automatic status."""
    a = k = w = kn = seen = due = 0
    t = today()
    for i in range(len(c["quiz"])):
        s = S["q"].get(f'{c["id"]}-{i}')
        if s:
            a += s["a"]; k += s["c"]; w += 1 if s.get("w") else 0
    for i in range(len(c["cards"])):
        s = S["c"].get(f'{c["id"]}-{i}')
        if s:
            seen += 1
            kn += s["r"] == "k"
            due += s["d"] <= t
    tests = [h for h in S["h"] if h["ch"] == c["id"] and h["n"] >= 5]
    best = max((round(100 * h["s"] / h["n"]) for h in tests), default=None)
    acc = round(100 * k / a) if a else None
    rd = bool(S["read"].get(str(c["id"])))
    qpart = best if best is not None else (acc if a >= 5 else 0)
    prog = round((20 if rd else 0) + 40 * kn / len(c["cards"]) + 0.4 * qpart)
    if best is not None and best >= 85 and kn >= 0.8 * len(c["cards"]) and rd:
        st_ = "Mastered"
    elif (acc is not None and a >= 5 and acc < 60) or w >= 5:
        st_ = "Needs revision"
    elif rd and best is not None and best >= 60:
        st_ = "Completed"
    elif a or seen:
        st_ = "Practising"
    elif S["open"].get(str(c["id"])) or rd:
        st_ = "Learning"
    else:
        st_ = "Not started"
    return dict(a=a, k=k, w=w, kn=kn, seen=seen, due=due, best=best, acc=acc, prog=prog, st=st_)


def stag(s):
    return f'<span class="tag st-{s.split()[0]}">{s}</span>'


def ptag(p):
    cls = "vh" if p == "Very High" else "hp" if p == "High" else ""
    return f'<span class="tag {cls}">{p} priority</span>'


def bar(pct, color="var(--acc)"):
    return f'<div class="mbar"><i style="width:{max(0, min(100, pct))}%;background:{color}"></i></div>'


def tag_q(q):
    a = f'<b class="accent">Past-year · MPSC {esc(q["src"])}</b>' if q.get("pyq") else "PYQ-style"
    b = f'textbook p. {esc(q["p"])}' if q.get("p") else "not in textbook"
    return f"{a} · {b}"


def md(h):
    st.markdown(h, unsafe_allow_html=True)


# ---------------------------------------------------------------- navigation & actions
def go(view, cid=None, tab=None):
    ss.view = view
    if cid is not None:
        ss.cid = cid
        if BY[cid]["sub"] != S["sub"]:
            S["sub"] = BY[cid]["sub"]; ss.Z = None if ss.Z and ss.Z["ch"] == 0 else ss.Z; save()
    if tab is not None:
        ss.tab = tab


def set_sub(x):
    if S["sub"] != x:
        S["sub"] = x
        if ss.Z and ss.Z["ch"] == 0:
            ss.Z = None
        if ss.F and ss.F["ch"] == 0:
            ss.F = None
        save()
    if ss.view not in ("search",):
        ss.view = "home"


def on_search():
    if len(ss.get("q", "").strip()) >= 2:
        ss.view = "search"


def toggle_read(cid):
    S["read"][str(cid)] = 0 if S["read"].get(str(cid)) else 1
    save()


def start_fc(ch, ids):
    if ids:
        ss.F = {"ch": ch, "ids": random.sample(ids, len(ids)), "i": 0, "flip": False, "rq": {}, "n": {"k": 0, "r": 0, "d": 0}}


def fc_flip():
    ss.F["flip"] = True


def fc_rate(x):
    F = ss.F
    cid = F["ids"][F["i"]]
    s = S["c"].get(cid, {"l": 0, "d": "", "r": ""})
    if x == "k":
        s["l"] = min(s["l"] + 1, 5); s["d"] = add_days(INT[s["l"]])
    elif x == "r":
        s["l"] = 1; s["d"] = add_days(1)
    else:
        s["l"] = 0; s["d"] = today()
        F["rq"][cid] = F["rq"].get(cid, 0) + 1
        if F["rq"][cid] <= 2:
            F["ids"].append(cid)
    s["r"] = x
    S["c"][cid] = s
    F["n"][x] += 1; F["i"] += 1; F["flip"] = False
    save()


def fc_end():
    ss.F = None


def start_qz(ch, ids, mode, title):
    if not ids:
        return
    items = []
    for i in ids:
        q = q_of(i)
        keep = q.get("pyq") or q["q"].startswith("Assertion")
        items.append({"id": i, "o": [0, 1, 2, 3] if keep else random.sample([0, 1, 2, 3], 4)})
    ss.Z = {"ch": ch, "title": title, "mode": mode, "items": items, "i": 0, "ans": {}, "mk": {},
            "chk": {}, "done": False, "warn": False, "t0": time.time()}


def qz_pick(oi):
    Z = ss.Z
    if not Z["chk"].get(Z["i"]):
        Z["ans"][Z["i"]] = oi; Z["warn"] = False


def qz_check():
    Z = ss.Z
    if Z["i"] in Z["ans"]:
        Z["chk"][Z["i"]] = True


def qz_move(d):
    Z = ss.Z
    Z["i"] = max(0, min(len(Z["items"]) - 1, Z["i"] + d)); Z["warn"] = False


def qz_jump(k):
    ss.Z["i"] = k; ss.Z["warn"] = False


def qz_mark():
    Z = ss.Z
    Z["mk"][Z["i"]] = not Z["mk"].get(Z["i"])


def qz_submit(force=False):
    Z = ss.Z
    n = len(Z["items"])
    un = n - len(Z["ans"]); mk = sum(1 for v in Z["mk"].values() if v)
    if (un or mk) and not Z["warn"] and not force:
        Z["warn"] = True
        return
    sc = 0
    for k, it in enumerate(Z["items"]):
        a = Z["ans"].get(k)
        if a is None:
            continue
        q = q_of(it["id"])
        s = S["q"].get(it["id"], {"a": 0, "c": 0, "w": False})
        s["a"] += 1
        if a == q["a"]:
            s["c"] += 1; s["w"] = False; sc += 1
        else:
            s["w"] = True
        S["q"][it["id"]] = s
    Z.update(done=True, score=sc, secs=round(time.time() - Z["t0"]))
    S["h"].insert(0, {"d": today(), "ch": Z["ch"], "sub": S["sub"], "title": Z["title"], "s": sc, "n": n})
    S["h"] = S["h"][:60]
    save()


def qz_retry():
    Z = ss.Z
    ids = [it["id"] for k, it in enumerate(Z["items"]) if Z["ans"].get(k) != q_of(it["id"])["a"]]
    title = Z["title"].removesuffix(" — retry") + " — retry"
    start_qz(Z["ch"], random.sample(ids, len(ids)), Z["mode"], title)


def qz_end():
    ss.Z = None


def rev_due():
    ss.view = "rev"; ss.F = None; ss.Z = None
    start_fc(0, [i for i in all_c() if is_due(i)])


def rev_wrong():
    ss.view = "rev"; ss.F = None
    w = [i for i in all_q() if is_wrong(i)]
    start_qz(0, random.sample(w, min(30, len(w))), "now", f"Wrong questions — all {S['sub']} chapters")


def rapid(n):
    ss.view = "rev"; ss.F = None
    rch = ss.get(f"rch_{S['sub']}", 0) or 0
    pool = [f"{rch}-{i}" for i in range(len(BY[rch]["quiz"]))] if rch else all_q()
    name = BY[rch]["t"] if rch else f"all {S['sub']} chapters"
    start_qz(0, random.sample(pool, min(n, len(pool))), "now", ("Rapid fire" if n == 15 else "Quick quiz") + " — " + name)


def set_qset(k, v):
    ss.qset[k] = v


def start_chapter_quiz(cid):
    c = BY[cid]; qs = ss.qset
    ids = [f"{cid}-{i}" for i in range(len(c["quiz"]))]
    if qs["s"] == "wrong":
        ids = [i for i in ids if is_wrong(i)]
    elif qs["s"] == "pyq":
        ids = [i for i in ids if q_of(i).get("pyq")]
    elif qs["s"] == "style":
        ids = [i for i in ids if not q_of(i).get("pyq")]
    suffix = {"wrong": " — wrong ones", "pyq": " — past-year questions", "style": " — PYQ-style"}.get(qs["s"], "")
    start_qz(cid, random.sample(ids, min(qs["n"], len(ids))), qs["m"], c["t"] + suffix)


def restore_progress():
    f = ss.get("restore_file")
    if f is None:
        return
    try:
        x = json.loads(f.getvalue().decode("utf-8"))
        if x.get("v") == 1:
            S.clear(); S.update(blank()); S.update(x); save()
            ss.restore_msg = "Progress restored."
        else:
            ss.restore_msg = "That file is not a progress backup from this app."
    except Exception:
        ss.restore_msg = "Could not read that file."


# ---------------------------------------------------------------- styles
md("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=Space+Grotesk:wght@500&family=Noto+Sans+Devanagari:wght@400;600&display=swap');
:root{--bg:#dff1f7;--ink:#06222e;--card:#fff;--line:#b5d7e4;--mut:#3e5f6e;--acc:#ff2e7e;--acc2:#c4004f;--ok:#08754b;--okbg:#e3f6ec;--bad:#c01d3b;--badbg:#fde6ea;--hi:#ffe3ee;--deep:#06222e}
.stApp{background:var(--bg);color:var(--ink)}
html,body,.stApp,.stMarkdown,button,input{font-family:Inter,"Noto Sans Devanagari",system-ui,sans-serif}
header[data-testid="stHeader"]{background:transparent}
.block-container{max-width:1240px;padding-top:2.2rem;padding-bottom:3rem}
h1,h2,h3,.big,.score,.fig b,.chn{font-family:"Space Grotesk","Noto Sans Devanagari",system-ui,sans-serif!important;font-weight:500!important;color:var(--ink)}
h1{font-size:clamp(30px,5vw,46px)!important;line-height:1.05!important}
.mut{color:var(--mut)} .accent{color:var(--acc2)} .ok{color:var(--ok)} .bad{color:var(--bad)}
.stButton button{min-height:44px;border-radius:10px;border:1.5px solid var(--line);background:#fff;color:var(--ink)}
.stButton button[kind="primary"]{background:var(--acc);border-color:var(--acc);color:#fff;font-weight:600}
.stButton button:disabled{opacity:.55}
.st-key-top{background:var(--deep);border-radius:14px;padding:6px 16px}
.st-key-top .brand{font:500 20px "Space Grotesk",sans-serif;color:#fff;padding-top:8px}
.st-key-top .stButton button{background:transparent;border-color:transparent;color:#cfe8f1}
.st-key-top .stButton button[kind="primary"]{background:#16465b;border-color:#16465b;color:#fff}
.st-key-top input{background:#0d3446!important;color:#fff!important}
.st-key-plan{background:var(--deep);border-radius:18px;padding:24px}
.st-key-plan,.st-key-plan p,.st-key-plan h2{color:#e3f2f8!important}
.st-key-plan .stButton button{background:#123d50;border-color:#2d5d70;color:#fff;justify-content:flex-start}
.st-key-plan .stButton button[kind="primary"]{background:var(--acc);border-color:var(--acc)}
.big{font-size:clamp(52px,8vw,76px);line-height:1;color:#fff!important}
.meter{height:12px;background:#1d4a5c;border-radius:6px;overflow:hidden;margin:6px 0 4px}.meter i{display:block;height:100%;background:var(--acc)}
.figs{display:grid;grid-template-columns:repeat(auto-fit,minmax(125px,1fr));gap:12px;margin-top:18px}
.fig{background:#fff;border-radius:14px;padding:14px 16px}.fig b{display:block;font-size:30px;line-height:1.15}
[class*="st-key-chr"],.st-key-box1,.st-key-box2,.st-key-box3,.st-key-box4,.st-key-box5,.st-key-setup,.st-key-qcard,.st-key-fcard{background:#fff;border-radius:14px;padding:14px 18px}
.chn{font-size:28px;color:var(--acc2)!important;padding-top:6px}
.tag{display:inline-block;font-size:13px;line-height:1.4;padding:2px 9px;border-radius:999px;border:1px solid var(--line);margin:4px 6px 0 0;white-space:nowrap}
.tag.vh{background:var(--acc);color:#fff;border-color:var(--acc)}.tag.hp{border-color:var(--acc2);color:var(--acc2)}
.st-Mastered,.st-Completed{color:var(--ok);border-color:var(--ok)!important}.st-Needs{color:var(--bad);border-color:var(--bad)!important}.st-Practising,.st-Learning{border-color:var(--ink)!important}.st-Not{color:var(--mut)}
.mbar{height:8px;background:var(--line);border-radius:4px;overflow:hidden;margin:6px 0}.mbar i{display:block;height:100%}
.hbar{display:grid;grid-template-columns:minmax(0,11em) minmax(0,1fr) 3.5em;gap:10px;align-items:center;font-size:14px;margin:4px 0}
.notes{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,460px),1fr));gap:16px;align-items:start}
.note{background:#fff;border-radius:14px;padding:18px 20px}.note ul{margin:8px 0 0;padding-left:20px}.note li{margin:6px 0}.note li.must{font-weight:600}
.star{color:var(--acc2)}
.note table{border-collapse:collapse;width:100%;font-size:15px;margin:6px 0}.note th,.note td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}.note th{color:var(--mut)}
.scroll{overflow-x:auto}
.mem{background:var(--hi);border-radius:14px;padding:18px 20px}.mem ul{margin:8px 0 0;padding-left:20px}
.qtop{display:flex;flex-wrap:wrap;gap:6px 14px;justify-content:space-between;font-size:14px;color:var(--mut)}
.qq{font-size:18px;white-space:pre-line;font-weight:600;margin:12px 0}
.st-key-opts .stButton button,.st-key-plan .stButton button{justify-content:flex-start;text-align:left}
.st-key-opts .stButton button>div,.st-key-plan .stButton button>div{justify-content:flex-start;width:100%}
.st-key-opts .stButton button p,.st-key-plan .stButton button p{text-align:left;font-size:16px}
.st-key-opts .stButton button{background:var(--bg);padding:12px 16px;min-height:50px}
.stButton button[kind="tertiary"]{border:0;background:transparent;color:var(--acc2);min-height:36px;padding:4px 0}
.st-key-top input::placeholder{color:#9cc2d0!important;opacity:1}
.st-key-top .brand{padding:0!important}
.why{border-left:4px solid var(--ok);padding:10px 14px;background:var(--bg);border-radius:0 10px 10px 0;margin:8px 0}.why.no{border-color:var(--bad)}
.st-key-dots .stButton button{min-height:38px;padding:0 4px;font-size:14px}
.score{font-size:clamp(48px,8vw,72px);line-height:1}
.face{background:#fff;border-radius:18px;padding:clamp(20px,4vw,32px);min-height:220px;display:flex;flex-direction:column;justify-content:center;gap:14px;border:2px solid var(--line)}
.front{font:500 clamp(20px,3vw,24px)/1.3 "Space Grotesk","Noto Sans Devanagari",sans-serif;margin:0}
.backt{font-size:18px;border-top:1px dashed var(--line);padding-top:14px;margin:0}
.pyqnote{font-size:14px;border-left:4px solid var(--acc);padding:6px 12px;background:var(--bg);border-radius:0 10px 10px 0}
.hit{background:var(--hi);border-radius:3px}
.sbadge{display:inline-block;font-size:12px;letter-spacing:.06em;text-transform:uppercase;font-weight:600;color:var(--acc2)}
.st-key-subj{background:#0d3446;border-radius:10px;padding:3px 4px}
.st-key-subj .stButton button{text-transform:uppercase;letter-spacing:.06em;font-weight:600;font-size:14px;min-height:40px}
.st-key-subj .stButton button[kind="primary"]{background:var(--acc)!important;border-color:var(--acc)!important;color:#fff}
</style>
""")


# ---------------------------------------------------------------- header
def header():
    with st.container(key="top"):
        c1, c0, c2, c3, c4 = st.columns([2.1, 2.5, 1.1, 1.1, 3], vertical_alignment="center")
        c1.markdown('<div class="brand">MPSC Group C</div>', unsafe_allow_html=True)
        with c0, st.container(key="subj"):
            p, e = st.columns(2, gap="small")
            for col, x in ((p, "Polity"), (e, "Economics")):
                col.button(x, key=f"sub_{x}", width="stretch", type="primary" if S["sub"] == x else "secondary",
                           on_click=set_sub, args=(x,))
        c2.button("Dashboard", key="nav_home", on_click=go, args=("home",), width="stretch",
                  type="primary" if ss.view == "home" else "secondary")
        c3.button("Revision", key="nav_rev", on_click=go, args=("rev",), width="stretch",
                  type="primary" if ss.view == "rev" else "secondary")
        c4.text_input("Search", key="q", placeholder="Search notes, cards, questions",
                      label_visibility="collapsed", on_change=on_search)


# ---------------------------------------------------------------- dashboard
def v_home():
    stats = [(c, cst(c)) for c in CH]
    prog = round(sum(s["prog"] for _, s in stats) / len(CH))
    att = sum(s["a"] for _, s in stats); cor = sum(s["k"] for _, s in stats)
    kn = sum(s["kn"] for _, s in stats); nc = len(all_c()); nq = len(all_q())
    due = sum(1 for i in all_c() if is_due(i)); wr = sum(1 for i in all_q() if is_wrong(i))
    done = sum(1 for _, s in stats if s["st"] in ("Completed", "Mastered"))
    npyq = sum(1 for c in CH for q in c["quiz"] if q.get("pyq"))
    sub = S["sub"]
    lb = S["lastBy"].get(sub) or (S["last"] if S["last"] in BY and BY[S["last"]]["sub"] == sub else None)
    last = BY.get(lb) or next((c for c, s in stats if s["st"] != "Mastered"), CH[0])
    hs = [h for h in S["h"] if hsub(h) == sub]

    left, right = st.columns([1.25, 1], gap="large")
    with left:
        md(f'<span class="sbadge">{sub} · switch subject at the top</span>')
        st.markdown(f"# {sub} for MPSC Group C")
        md(f'<p style="font-size:18px;max-width:60ch">All {len(CH)} chapters of your {sub} textbook as exam notes, flashcards and chapter quizzes, with {npyq} past MPSC Group B &amp; C questions (2015–2026) placed chapter-wise. Read, drill, test; your progress and weak spots update as you go.</p>'
           f'<div class="figs"><div class="fig"><b>{done}/{len(CH)}</b><span class="mut">chapters completed</span></div>'
           f'<div class="fig"><b>{att}</b><span class="mut">questions attempted (of {nq})</span></div>'
           f'<div class="fig"><b>{str(round(100 * cor / att)) + "%" if att else "—"}</b><span class="mut">overall accuracy</span></div>'
           f'<div class="fig"><b>{kn}/{nc}</b><span class="mut">flashcards known</span></div></div>')
    with right:
        with st.container(key="plan"):
            md(f'<p style="margin:0">Overall preparation</p><div class="big">{prog}%</div><div class="meter"><i style="width:{prog}%"></i></div><h2 style="margin:10px 0 0">Today</h2>')
            st.button(f"Continue: {last['t']}  →", key="cont", type="primary", width="stretch",
                      on_click=go, args=("ch", last["id"], "Learn"))
            st.button(f"Revise flashcards due today · {due}", key="h_due", width="stretch", disabled=not due, on_click=rev_due)
            st.button(f"Retry questions you got wrong · {wr}", key="h_wr", width="stretch", disabled=not wr, on_click=rev_wrong)
            st.button(f"Quick 10-question quiz, all {sub} chapters  →", key="h_quick", width="stretch", on_click=rapid, args=(10,))

    st.markdown("## Chapters")
    for c, s in stats:
        with st.container(key=f"chr{c['id']}"):
            a, b, d, e = st.columns([0.5, 5, 2.2, 1], vertical_alignment="center")
            a.markdown(f'<div class="chn">{c["n"]}</div>', unsafe_allow_html=True)
            b.markdown(f'<h3 style="margin:0;padding:0">{esc(c["t"])}</h3><div class="mut" style="font-size:14px">{esc(c["mr"])} · textbook p. {esc(c["pg"])}</div>{ptag(c["pr"])}{stag(s["st"])}', unsafe_allow_html=True)
            d.markdown(f'{bar(s["prog"])}<span class="mut" style="font-size:14px">{s["prog"]}% · best quiz {"—" if s["best"] is None else str(s["best"]) + "%"}</span>', unsafe_allow_html=True)
            e.button("Open", key=f"open{c['id']}", width="stretch", on_click=go, args=("ch", c["id"], "Learn"))

    l2, r2 = st.columns(2, gap="medium")
    with l2, st.container(key="box1"):
        st.markdown("## Chapter accuracy")
        rows = [(c, s) for c, s in stats if s["a"]]
        if rows:
            md("".join(f'<div class="hbar"><span>{esc(c["t"])}</span>{bar(s["acc"], "var(--bad)" if s["acc"] < 60 else "var(--ok)")}<b>{s["acc"]}%</b></div>' for c, s in rows))
        else:
            md('<p class="mut">Take a quiz and your accuracy for each chapter appears here.</p>')
    with r2, st.container(key="box2"):
        st.markdown("## Weak areas")
        weak = sorted([(c, s) for c, s in stats if s["st"] == "Needs revision"], key=lambda x: x[1]["acc"] or 0)
        if weak:
            for c, s in weak:
                x, y = st.columns([3, 2], vertical_alignment="center")
                x.button(c["t"], key=f"weak{c['id']}", type="tertiary", on_click=go, args=("ch", c["id"], "Quiz"))
                y.markdown(f'<span class="mut">{s["acc"] if s["acc"] is not None else "—"}% · {s["w"]} wrong</span>', unsafe_allow_html=True)
        else:
            md('<p class="mut">No weak chapters yet. A chapter lands here when accuracy falls below 60% or 5+ questions stay wrong.</p>')
        st.markdown("## Recent tests")
        if hs:
            md("".join(f'<div style="display:flex;justify-content:space-between;border-bottom:1px solid var(--line);padding:8px 0"><span>{esc(h["title"])}<br><span class="mut">{esc(h["d"])}</span></span><b>{h["s"]}/{h["n"]}</b></div>' for h in hs[:8]))
        else:
            md('<p class="mut">No tests taken yet.</p>')


# ---------------------------------------------------------------- chapter
def star(t):
    return (True, t[2:]) if t.startswith("★ ") else (False, t)


def fmt(t):
    return esc(t).replace("★", '<span class="star">★</span>')


def tbl(rows):
    head = "".join(f"<th>{esc(h)}</th>" for h in rows[0])
    body = "".join("<tr>" + "".join(f"<td>{fmt(x)}</td>" for x in r) + "</tr>" for r in rows[1:])
    return f'<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def learn(c):
    md('<p class="mut"><span class="star">★</span> marks a must-memorise fact. Page numbers refer to your textbook.</p>')
    parts = []
    for n in c["notes"]:
        lis = ""
        for b in n.get("b", []):
            m, t = star(b)
            cls = ' class="must"' if m else ""
            mark = '<span class="star">★</span> ' if m else ""
            lis += f"<li{cls}>{mark}{fmt(t)}</li>"
        parts.append(f'<div class="note"><h3>{esc(n["h"])}</h3>{tbl(n["tbl"]) if n.get("tbl") else ""}{f"<ul>{lis}</ul>" if lis else ""}</div>')
    parts.append('<div class="mem"><h3>Memory tricks</h3><ul>' + "".join(f"<li>{esc(m)}</li>" for m in c["mem"]) + "</ul></div>")
    md('<div class="notes">' + "".join(parts) + "</div>")
    st.write("")
    rd = S["read"].get(str(c["id"]))
    a, b = st.columns([2, 3], vertical_alignment="center")
    a.button("Notes marked as read ✓ (tap to undo)" if rd else "Mark these notes as read", key="readbtn",
             type="secondary" if rd else "primary", on_click=toggle_read, args=(c["id"],))
    b.button("Next: flashcards →", key="tocards", type="tertiary", on_click=go, args=("ch", c["id"], "Flashcards"))


def fc_setup(c):
    ids = [f'{c["id"]}-{i}' for i in range(len(c["cards"]))]
    nw = sum(1 for i in ids if i not in S["c"]); du = sum(1 for i in ids if is_due(i))
    kn = sum(1 for i in ids if S["c"].get(i, {}).get("r") == "k")
    with st.container(key="setup"):
        st.markdown(f"## {len(ids)} flashcards")
        md(f"<p>{nw} new · {du} due for revision today · {kn} known</p><p class='mut'>Rate each card honestly. “Know it” pushes it further away (1 → 3 → 7 → 15 → 30 days); “Need revision” brings it back tomorrow; “Don't know” repeats it in this session and today.</p>")
        a, b, d = st.columns(3)
        a.button(f"Study new + due ({nw + du})", key="fc_due", type="primary", width="stretch", disabled=not (nw + du),
                 on_click=start_fc, args=(c["id"], [i for i in ids if i not in S["c"] or is_due(i)]))
        b.button("All cards", key="fc_all", width="stretch", on_click=start_fc, args=(c["id"], ids))
        d.button(f"Not yet known ({len(ids) - kn})", key="fc_weak", width="stretch", disabled=len(ids) == kn,
                 on_click=start_fc, args=(c["id"], [i for i in ids if S["c"].get(i, {}).get("r") != "k"]))


def fc_view():
    F = ss.F
    if F["i"] >= len(F["ids"]):
        with st.container(key="fcard"):
            st.markdown("## Session finished")
            md(f'<p><b class="ok">{F["n"]["k"]}</b> known · <b>{F["n"]["r"]}</b> need revision · <b class="bad">{F["n"]["d"]}</b> didn\'t know</p>')
            st.button("Done", key="fc_done", type="primary", on_click=fc_end)
        return
    cid = F["ids"][F["i"]]; card = c_of(cid)
    a, b = st.columns([4, 1], vertical_alignment="center")
    a.markdown(f'<span class="mut">Card {F["i"] + 1} of {len(F["ids"])}{"" if F["ch"] else " · " + esc(ch_of(cid)["t"])}</span>', unsafe_allow_html=True)
    b.button("End session", key="fc_endb", width="stretch", on_click=fc_end)
    md(bar(round(100 * F["i"] / len(F["ids"]))))
    md(f'<div class="face"><p class="front">{esc(card[0])}</p>{f"<p class=backt>{esc(card[1])}</p>" if F["flip"] else ""}</div>')
    st.write("")
    if F["flip"]:
        x, y, z = st.columns(3)
        x.button("Know it", key="r_k", type="primary", width="stretch", on_click=fc_rate, args=("k",))
        y.button("Need revision", key="r_r", width="stretch", on_click=fc_rate, args=("r",))
        z.button("Don't know", key="r_d", width="stretch", on_click=fc_rate, args=("d",))
    else:
        st.button("Show answer", key="flip", type="primary", on_click=fc_flip)


def seg(label, k, opts):
    st.markdown(f"**{label}**")
    cols = st.columns(len(opts))
    for col, (v, name, *dis) in zip(cols, opts):
        col.button(name, key=f"qs_{k}_{v}", width="stretch", disabled=bool(dis and dis[0]),
                   type="primary" if ss.qset[k] == v else "secondary", on_click=set_qset, args=(k, v))


def qz_setup(c):
    ids = [f'{c["id"]}-{i}' for i in range(len(c["quiz"]))]
    wr = sum(1 for i in ids if is_wrong(i)); npq = sum(1 for q in c["quiz"] if q.get("pyq"))
    with st.container(key="setup"):
        st.markdown(f"## {len(ids)} questions on {c['t']}")
        md(f'<p class="pyqnote"><b>{npq} past-year questions</b> from MPSC Group B &amp; C prelims (exam and date shown on each, reworded from PYQ Vault) and <b>{len(ids) - npq} PYQ-style</b> practice questions written from your textbook. Every answer is explained.</p>')
        seg("How many questions?", "n", [(10, "10"), (20, "20"), (999, f"All {len(ids)}")])
        seg("When to see answers?", "m", [("now", "After each question"), ("end", "At the end (exam mode)")])
        seg("Which questions?", "s", [("all", "All"), ("pyq", f"Past-year only ({npq})", not npq),
                                      ("style", f"PYQ-style only ({len(ids) - npq})"), ("wrong", f"Only my wrong ones ({wr})", not wr)])
        st.button("Start quiz", key="qstart", type="primary", on_click=start_chapter_quiz, args=(c["id"],))
        past = [h for h in S["h"] if h["ch"] == c["id"]][:5]
        if past:
            st.markdown("### Your past attempts")
            md("".join(f'<div style="display:flex;justify-content:space-between;border-bottom:1px solid var(--line);padding:6px 0"><span>{esc(h["d"])}</span><b>{h["s"]}/{h["n"]} ({round(100 * h["s"] / h["n"])}%)</b></div>' for h in past))


def qz_view():
    Z = ss.Z
    if Z["done"]:
        return res_view()
    it = Z["items"][Z["i"]]; q = q_of(it["id"]); ch = ch_of(it["id"])
    sel = Z["ans"].get(Z["i"]); chk = Z["chk"].get(Z["i"])
    n = len(Z["items"]); ans_n = len(Z["ans"]); unans = n - ans_n
    mk_n = sum(1 for v in Z["mk"].values() if v)
    # colour the option buttons for the current state
    css = []
    for j, oi in enumerate(it["o"]):
        if chk and oi == q["a"]:
            css.append(f'.st-key-opt_{j} button{{border-color:var(--ok)!important;background:var(--okbg)!important;color:var(--ok)!important}}')
        elif chk and oi == sel:
            css.append(f'.st-key-opt_{j} button{{border-color:var(--bad)!important;background:var(--badbg)!important;color:var(--bad)!important}}')
        elif not chk and oi == sel:
            css.append(f'.st-key-opt_{j} button{{border-color:var(--acc)!important;box-shadow:inset 0 0 0 1.5px var(--acc)}}')
    css.append(".st-key-opts .stButton button:disabled{opacity:1}")
    md("<style>" + "".join(css) + "</style>")
    with st.container(key="qcard"):
        md(f'<div class="qtop"><span>Question {Z["i"] + 1} of {n}{"" if Z["ch"] else " · " + esc(ch["t"])}</span><span>{tag_q(q)}</span></div>'
           f'{bar(round(100 * ans_n / n))}<div class="qq">{esc(q["q"])}</div>')
        with st.container(key="opts"):
            for j, oi in enumerate(it["o"]):
                mark = " ✓" if chk and oi == q["a"] else " ✗" if chk and oi == sel else ""
                st.button(f"{LETTERS[j]}.  {q['o'][oi]}{mark}", key=f"opt_{j}", width="stretch",
                          disabled=bool(chk), on_click=qz_pick, args=(oi,))
        if chk:
            right = sel == q["a"]
            corr = LETTERS[it["o"].index(q["a"])]
            md(f'<div class="why{"" if right else " no"}"><b class="{"ok" if right else "bad"}">{"Correct." if right else f"Not quite — the answer is {corr}."}</b> {esc(q["e"])}</div>')
        last = Z["i"] == n - 1
        b1, b2, b3, b4 = st.columns(4)
        b1.button("← Previous", key="qprev", width="stretch", disabled=Z["i"] == 0, on_click=qz_move, args=(-1,))
        b2.button("Marked for review ✓" if Z["mk"].get(Z["i"]) else "Mark for review", key="qmark", width="stretch", on_click=qz_mark)
        if Z["mode"] == "now" and not chk and sel is not None:
            b3.button("Check answer", key="qcheck", type="primary", width="stretch", on_click=qz_check)
        hot = "primary" if (Z["mode"] == "end" or chk) else "secondary"
        if last:
            b4.button("Submit test", key="qsubmit", type=hot, width="stretch", on_click=qz_submit)
        else:
            b4.button(("Skip" if sel is None else "Next") + " →", key="qnext", type=hot, width="stretch", on_click=qz_move, args=(1,))
        if Z["warn"]:
            md(f'<p class="bad" style="margin-top:10px">{unans} unanswered{f" and {mk_n} marked for review" if mk_n else ""}. Unanswered questions count as skipped.</p>')
            st.button("Submit anyway", key="qforce", type="primary", on_click=qz_submit, args=(True,))
        md(f'<style>.st-key-dot{Z["i"]} button{{outline:3px solid var(--ink);outline-offset:1px}}</style>'
           '<p class="mut" style="font-size:14px;margin:10px 0 4px">Question navigator — pink = answered, ringed = current, ★ = marked for review</p>')
        with st.container(key="dots"):
            per = 10
            for r0 in range(0, n, per):
                cols = st.columns(per)
                for k in range(r0, min(n, r0 + per)):
                    lab = f"{k + 1}{'★' if Z['mk'].get(k) else ''}"
                    cols[k - r0].button(lab, key=f"dot{k}", width="stretch",
                                        type="primary" if k in Z["ans"] else "secondary",
                                        on_click=qz_jump, args=(k,))
        st.button("Quit without saving", key="qquit", type="tertiary", on_click=qz_end)


def res_view():
    Z = ss.Z
    n = len(Z["items"]); ans = len(Z["ans"])
    miss = [(k, it, q_of(it["id"]), Z["ans"].get(k)) for k, it in enumerate(Z["items"]) if Z["ans"].get(k) != q_of(it["id"])["a"]]
    wrong = sum(1 for m in miss if m[3] is not None); skip = len(miss) - wrong
    with st.container(key="qcard"):
        md(f'<p class="mut">{esc(Z["title"])}</p><div class="score">{Z["score"]}/{n}</div>'
           f'<p><b>{round(100 * Z["score"] / n)}%</b> score · accuracy {round(100 * Z["score"] / ans) if ans else 0}% of attempted · '
           f'<span class="ok">{Z["score"]} correct</span> · <span class="bad">{wrong} wrong</span> · {skip} skipped · {Z["secs"] // 60} min {Z["secs"] % 60} s</p>')
        a, b = st.columns(2)
        if miss:
            a.button(f"Retry the {len(miss)} wrong & skipped", key="qretry", type="primary", width="stretch", on_click=qz_retry)
        b.button("New quiz" if Z["ch"] else "Back to revision", key="qnew", width="stretch", on_click=qz_end)
        if miss:
            st.markdown("### Review")
            for k, it, q, a_ in miss:
                yours = '<span class="mut">Skipped</span>' if a_ is None else f'Your answer: <span class="bad">{esc(q["o"][a_])}</span>'
                md(f'<div style="border-top:1px solid var(--line);padding:12px 0"><p class="mut" style="margin:0">Q{k + 1} · {tag_q(q)}</p>'
                   f'<div class="qq" style="margin:6px 0">{esc(q["q"])}</div><p style="margin:4px 0">{yours}<br>Correct: <b class="ok">{esc(q["o"][q["a"]])}</b></p>'
                   f'<div class="why">{esc(q["e"])}</div></div>')
        else:
            md('<p class="ok"><b>Every question right.</b></p>')


def v_chapter():
    c = BY[ss.cid]
    if not S["open"].get(str(c["id"])) or S["last"] != c["id"] or S["lastBy"].get(c["sub"]) != c["id"]:
        S["open"][str(c["id"])] = 1; S["last"] = c["id"]; S["lastBy"][c["sub"]] = c["id"]; save()
    s = cst(c)
    st.button(f"← All {c['sub']} chapters", key="back", type="tertiary", on_click=go, args=("home",))
    md(f'<span class="sbadge">{c["sub"]}</span>')
    st.markdown(f"# {c['n']}. {c['t']}")
    md(f'<span class="mut">{esc(c["mr"])} · textbook p. {esc(c["pg"])}</span><br>{ptag(c["pr"])}{stag(s["st"])}')
    st.write("")
    t1, t2, t3, _ = st.columns([1, 1.3, 1, 4])
    for col, name in ((t1, "Learn"), (t2, "Flashcards"), (t3, "Quiz")):
        col.button(name, key=f"tab_{name}", width="stretch", type="primary" if ss.tab == name else "secondary",
                   on_click=go, args=("ch", c["id"], name))
    st.write("")
    if ss.tab == "Learn":
        learn(c)
    elif ss.tab == "Flashcards":
        if ss.F and ss.F["ch"] == c["id"]:
            fc_view()
        else:
            fc_setup(c)
    elif ss.Z and ss.Z["ch"] == c["id"]:
        qz_view()
    else:
        qz_setup(c)


# ---------------------------------------------------------------- revision
def v_revise():
    due = [i for i in all_c() if is_due(i)]; wr = [i for i in all_q() if is_wrong(i)]
    md(f'<span class="sbadge">{S["sub"]}</span>')
    st.markdown(f"# {S['sub']} revision")
    md('<p style="font-size:18px">Spaced repetition brings each card back on day 0, 1, 3, 7, 15 and 30. Wrong answers stay on your list until you get them right.</p>')
    if ss.Z and ss.Z["ch"] == 0:
        qz_view()
    elif ss.F and ss.F["ch"] == 0:
        fc_view()
    else:
        a, b, d = st.columns(3, gap="medium")
        with a, st.container(key="box3"):
            st.markdown(f"## {len(due)} flashcards due")
            md(f'<p class="mut">Cards from every {S["sub"]} chapter whose revision date has arrived.</p>')
            st.button("Revise due cards", key="rv_due", type="primary", disabled=not due, on_click=rev_due)
        with b, st.container(key="box4"):
            st.markdown(f"## {len(wr)} questions to retry")
            md(f'<p class="mut">{S["sub"]} questions you answered wrong last time, across all chapters.</p>')
            st.button("Practise wrong questions", key="rv_wr", type="primary", disabled=not wr, on_click=rev_wrong)
        with d, st.container(key="box5"):
            st.markdown("## Rapid-fire round")
            md('<p class="mut">15 quick questions with instant answers.</p>')
            st.selectbox("Chapter", [0] + [c["id"] for c in CH], key=f"rch_{S['sub']}",
                         format_func=lambda v: f"All {S['sub']} chapters" if v == 0 else f'{BY[v]["n"]}. {BY[v]["t"]}')
            st.button("Start rapid fire", key="rv_rapid", type="primary", on_click=rapid, args=(15,))
    st.write("")
    l2, r2 = st.columns(2, gap="medium")
    with l2, st.container(key="box1"):
        st.markdown("## Cards due this week")
        week = []
        for k in range(7):
            d = add_days(k)
            week.append((d, sum(1 for i in all_c() if i in S["c"] and (S["c"][i]["d"] == d if k else S["c"][i]["d"] <= d))))
        mx = max([1] + [w[1] for w in week])
        md("".join(f'<div class="hbar"><span>{"Today" if k == 0 else w[0][5:]}</span>{bar(round(100 * w[1] / mx))}<b>{w[1]}</b></div>' for k, w in enumerate(week)))
    with r2, st.container(key="box2"):
        st.markdown("## Weak chapters")
        weak = [(c, s) for c in CH for s in [cst(c)] if s["st"] == "Needs revision"]
        if weak:
            for c, s in weak:
                x, y = st.columns([3, 2], vertical_alignment="center")
                x.button(c["t"], key=f"rweak{c['id']}", type="tertiary", on_click=go, args=("ch", c["id"], "Quiz"))
                y.markdown(f'<span class="mut">{s["acc"] if s["acc"] is not None else "—"}% · {s["w"]} wrong · {s["due"]} due</span>', unsafe_allow_html=True)
        else:
            md('<p class="mut">None right now. Chapters appear here when accuracy is under 60% or 5+ questions stay wrong.</p>')


# ---------------------------------------------------------------- search
def hl(t, q):
    i = t.lower().find(q)
    if i < 0:
        return esc(t)
    a = max(0, i - 60)
    return ("…" if a else "") + esc(t[a:i]) + '<mark class="hit">' + esc(t[i:i + len(q)]) + "</mark>" + esc(t[i + len(q):i + len(q) + 140]) + ("…" if i + len(q) + 140 < len(t) else "")


def v_search():
    q = ss.get("q", "").strip().lower()
    res = []
    if len(q) > 1:
        for c in CH + [c for c in ALL if c["sub"] != S["sub"]]:
            for n in c["notes"]:
                for t in n.get("b", []) + [" — ".join(r) for r in n.get("tbl", [])[1:]]:
                    t = t.replace("★ ", "")
                    if q in t.lower():
                        res.append((c, "Notes · " + n["h"], t, "Learn"))
            for k in c["cards"]:
                t = k[0] + " — " + k[1]
                if q in t.lower():
                    res.append((c, "Flashcard", t, "Flashcards"))
            for k in c["quiz"]:
                if q in k["q"].lower():
                    res.append((c, "Past-year question · " + k["src"] if k.get("pyq") else "Quiz question", k["q"], "Quiz"))
    st.markdown("# Search")
    if len(q) < 2:
        msg = f"Type at least two letters in the search box above. Search covers both subjects; {S['sub']} results come first."
    else:
        msg = f"{len(res)} result" + ("" if len(res) == 1 else "s") + (" — showing the first 60" if len(res) > 60 else "")
    md(f'<p class="mut">{msg}</p>')
    for k, (c, kind, t, tab) in enumerate(res[:60]):
        with st.container(key=f"chr_s{k}"):
            a, b = st.columns([6, 1], vertical_alignment="center")
            a.markdown(f'<span class="mut" style="font-size:14px">{c["sub"]} · {c["n"]}. {esc(c["t"])} · {esc(kind)}</span><br>{hl(t, q)}', unsafe_allow_html=True)
            b.button("Open", key=f"sres{k}", width="stretch", on_click=go, args=("ch", c["id"], tab))


# ---------------------------------------------------------------- page
header()
st.write("")
{"home": v_home, "ch": v_chapter, "rev": v_revise, "search": v_search}.get(ss.view, v_home)()

st.divider()
md('<p class="mut" style="font-size:14px">Progress is saved to <code>progress.json</code> next to the app. '
   'Questions marked “Past-year” come from MPSC Group B &amp; C prelims papers (2015–2026) as listed on PYQ Vault; they are reworded, and the answers and explanations were worked out from your textbooks rather than copied. '
   'Questions marked “PYQ-style” are practice written from the textbooks.</p>')
with st.expander("Back up or restore progress"):
    st.download_button("Download progress backup", data=json.dumps(S), file_name="mpsc-progress.json", mime="application/json")
    st.file_uploader("Restore from a backup file", type=["json"], key="restore_file", on_change=restore_progress)
    if ss.get("restore_msg"):
        st.info(ss.restore_msg)
