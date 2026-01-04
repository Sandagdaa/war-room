import streamlit as st
import sqlite3
import pandas as pd
from datetime import date, timedelta
import hashlib

# ================= SECURITY =================
# CHANGE THIS PASSWORD HASH
# default password = "password"
APP_PASSWORD_HASH = "e86a668d6290ae1f55b32cf86f4091c5dcf47c4d1101b0ab77d75ddf460b7b6c"

def check_password():
    if "auth" not in st.session_state:
        st.session_state.auth = False

    if st.session_state.auth:
        return True

    st.markdown("## 🔐 Command Authentication")
    pwd = st.text_input("Password", type="password")

    if st.button("Authenticate"):
        if hashlib.sha256(pwd.encode()).hexdigest() == APP_PASSWORD_HASH:
            st.session_state.auth = True
            st.rerun()
        else:
            st.error("Access denied")

    return False

# ================= CONFIG =================
st.set_page_config(page_title="WAR ROOM", layout="centered")

st.markdown("""
<style>
html, body {
    background-color: #0b0e14;
    color: #e6e6e6;
    font-family: -apple-system, BlinkMacSystemFont, sans-serif;
}
h1 { color: #ff4d4d; letter-spacing: 1px; }
button {
    background: linear-gradient(135deg, #ff4d4d, #b31217);
    color: white;
    border-radius: 12px;
    height: 3.2em;
    font-weight: 700;
    border: none;
}
button:hover { filter: brightness(1.1); transform: scale(1.02); }
[data-testid="stMetricValue"] { font-size: 22px; font-weight: 700; }
.main { max-width: 420px; margin: auto; }
* { transition: all 0.25s ease-in-out; }
</style>
""", unsafe_allow_html=True)

if not check_password():
    st.stop()

# ================= DB =================
conn = sqlite3.connect("war_room.db", check_same_thread=False)
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS daily_log (
    day TEXT PRIMARY KEY,
    sleep REAL DEFAULT 0,
    mood INTEGER DEFAULT 3,
    trained INTEGER DEFAULT 0,
    deep_work REAL DEFAULT 0,

    meditation INTEGER DEFAULT 0,
    reading INTEGER DEFAULT 0,
    walking INTEGER DEFAULT 0,
    stretching INTEGER DEFAULT 0,
    no_dopamine INTEGER DEFAULT 0,
    fixed_sleep INTEGER DEFAULT 0,

    income REAL DEFAULT 0,
    needs REAL DEFAULT 0,
    wants REAL DEFAULT 0,
    savings REAL DEFAULT 0
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS stats (
    id INTEGER PRIMARY KEY,
    xp INTEGER,
    streak INTEGER,
    last_log_date TEXT
)
""")

if c.execute("SELECT COUNT(*) FROM stats").fetchone()[0] == 0:
    c.execute("INSERT INTO stats VALUES (1, 0, 0, NULL)")
conn.commit()

# ================= LOAD =================
today = date.today()
today_str = today.isoformat()

if not c.execute("SELECT 1 FROM daily_log WHERE day=?", (today_str,)).fetchone():
    c.execute("INSERT INTO daily_log(day) VALUES (?)", (today_str,))
    conn.commit()

df = pd.read_sql("SELECT * FROM daily_log ORDER BY day", conn).fillna(0)
row = df[df.day == today_str].iloc[0]

xp, streak, last = c.execute(
    "SELECT xp, streak, last_log_date FROM stats WHERE id=1"
).fetchone()

if last and today - date.fromisoformat(last) > timedelta(days=1):
    streak = 0

# ================= GAME LOGIC =================
def get_rank(xp):
    if xp < 100: return "Recruit"
    if xp < 300: return "Soldier"
    if xp < 700: return "Operator"
    if xp < 1500: return "Commander"
    return "Warlord"

rank = get_rank(xp)

# ================= HEADER =================
st.markdown("""
# 🖤 WAR ROOM  
<span style="color:#9aa4bf; font-size:13px;">
Discipline · Control · Momentum
</span>
""", unsafe_allow_html=True)

red_alert = sum([
    row.sleep < 6,
    not row.trained,
    row.deep_work < 1,
    row.mood <= 2
]) >= 2

m1, m2, m3 = st.columns(3)
m1.metric("XP", xp)
m2.metric("STREAK", streak)
m3.metric("STATE", "ALERT" if red_alert else "OK")

st.markdown(f"### 🎖 Rank: **{rank}**")
st.progress(min((xp % 300) / 300, 1.0))
st.caption("Progress to next rank")

# ================= INPUT =================
st.divider()
st.subheader("🧠 LIFE CORE")

sleep = st.slider("Sleep (hrs)", 0.0, 10.0, float(row.sleep))
mood = st.slider("Mood", 1, 5, int(row.mood))
trained = st.checkbox("Training", bool(row.trained))
deep_work = st.slider("Deep Work (hrs)", 0.0, 12.0, float(row.deep_work))

st.subheader("🧘 HABITS")
c1, c2 = st.columns(2)
with c1:
    meditation = st.checkbox("🧘 Meditation", bool(row.meditation))
    reading = st.checkbox("📘 Reading", bool(row.reading))
    walking = st.checkbox("🚶 Walking", bool(row.walking))
with c2:
    stretching = st.checkbox("🤸 Mobility", bool(row.stretching))
    no_dopamine = st.checkbox("📵 No Dopamine AM", bool(row.no_dopamine))
    fixed_sleep = st.checkbox("⏰ Fixed Sleep", bool(row.fixed_sleep))

st.subheader("💰 ECONOMY")
income = st.number_input("Income", 0.0, value=row.income)
needs = st.number_input("Needs", 0.0, value=row.needs)
wants = st.number_input("Wants", 0.0, value=row.wants)
savings = st.number_input("Savings", 0.0, value=row.savings)

net = income - needs - wants + savings
st.metric("Net Position", round(net, 2))
if wants > needs:
    st.warning("⚠️ Wants > Needs")

# ================= AUTO-GENERAL =================
st.divider()
st.subheader("⚔️ AUTO-GENERAL ORDERS")

if red_alert:
    st.error("RECOVERY MODE")
    st.markdown("- Sleep ≥ 8h\n- Light walk\n- No pressure")
elif streak >= 5:
    st.success("OFFENSIVE MODE")
    st.markdown("- Hard training\n- 4–6h deep work\n- Push hardest task")
else:
    st.info("STANDARD OPERATIONS")
    st.markdown("- Train\n- 2–3h focus\n- Read + meditate")

# ================= COMMIT =================
st.divider()
if st.button("⚔️ COMMIT DAY"):
    c.execute("""
    UPDATE daily_log SET
    sleep=?, mood=?, trained=?, deep_work=?,
    meditation=?, reading=?, walking=?, stretching=?,
    no_dopamine=?, fixed_sleep=?,
    income=?, needs=?, wants=?, savings=?
    WHERE day=?
    """, (
        sleep, mood, trained, deep_work,
        meditation, reading, walking, stretching,
        no_dopamine, fixed_sleep,
        income, needs, wants, savings,
        today_str
    ))

    gained = 10 + trained*10 + meditation*5 + reading*5 + walking*5
    penalty = 20 if red_alert else 0
    if wants > needs:
        penalty += 10

    xp = max(0, xp + gained - penalty)
    streak += 1

    c.execute(
        "UPDATE stats SET xp=?, streak=?, last_log_date=? WHERE id=1",
        (xp, streak, today_str)
    )
    conn.commit()

    st.success(f"XP +{gained} / −{penalty}")

