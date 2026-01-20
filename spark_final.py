import streamlit as st
import sqlite3
import os

# --- הגדרות עמוד ועיצוב ---
st.set_page_config(
    page_title="Spark Pilates",
    layout="wide",
    page_icon="🧘‍♀️",
    initial_sidebar_state="collapsed"
)

# ניהול מצב (State)
if 'page' not in st.session_state:
    st.session_state.page = 'home'


def navigate_to(page):
    st.session_state.page = page


# --- עיצוב CSS ---
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;700&family=Assistant:wght@300;400;700&display=swap');

    :root {
        --creamy-bg: #F8F6F0;
        --beige-card: #E3DFCE;
        --smoky-blue: #94B1C8;
        --deep-burgundy: #4C050C;
        --dark-brown: #1A0905;
    }

    .stApp { background-color: var(--creamy-bg); }
    html, body, [class*="css"] { font-family: 'Assistant', sans-serif; color: var(--dark-brown); }
    h1, h2, h3, h4, h5 { font-family: 'Playfair Display', serif !important; color: var(--deep-burgundy) !important; font-weight: 700; text-align: right; }

    .rtl { direction: rtl; text-align: right; }
    p, .stMarkdown, .stRadio, .stSelectbox, .stTextInput, .stDateInput, .stTimeInput, .stTextArea { text-align: right; direction: rtl; }

    .big-logo { font-family: 'Playfair Display', serif; font-size: 90px; font-weight: bold; color: var(--deep-burgundy); text-align: center; margin-bottom: -10px; }
    .sub-logo { font-family: 'Assistant', sans-serif; font-size: 24px; color: var(--smoky-blue); text-align: center; margin-bottom: 50px; }

    .my-card {
        background-color: var(--beige-card); padding: 20px; border-radius: 15px;
        border-right: 5px solid var(--deep-burgundy); box-shadow: 0 4px 10px rgba(76, 5, 12, 0.1);
        margin-bottom: 15px; text-align: right; direction: rtl;
    }

    .stButton>button {
        border-radius: 30px; border: none; background-color: var(--deep-burgundy); color: var(--beige-card);
        font-family: 'Assistant', sans-serif; font-weight: 700; font-size: 16px; padding: 10px 25px;
    }
    .stButton>button:hover { background-color: var(--smoky-blue); color: var(--deep-burgundy); }

    [data-testid="stSidebar"] { background-color: var(--smoky-blue); border-right: 2px solid var(--beige-card); }
    [data-testid="stSidebar"] * { color: var(--deep-burgundy) !important; text-align: right; }

    .danger-alert { background-color: #FCE4EC; color: var(--deep-burgundy); padding: 15px; border-radius: 12px; border-right: 5px solid var(--deep-burgundy); margin-bottom: 10px; text-align: right; direction: rtl; }
    .safe-alert { background-color: #E0F2F1; color: #00695C; padding: 15px; border-radius: 12px; border-right: 5px solid #4DB6AC; margin-bottom: 10px; text-align: right; direction: rtl; }
    </style>
""", unsafe_allow_html=True)


# --- דאטה בייס ---
def init_db():
    if not os.path.exists('medical_docs'): os.makedirs('medical_docs')
    conn = sqlite3.connect('spark_v2.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS trainees (
                 username TEXT PRIMARY KEY, first_name TEXT, last_name TEXT,
                 phone TEXT, pathology TEXT, file_path TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS classes (
                 id INTEGER PRIMARY KEY AUTOINCREMENT, date_time TEXT,
                 class_type TEXT, instructor TEXT, max_participants INTEGER)''')
    c.execute('''CREATE TABLE IF NOT EXISTS registrations (
                 id INTEGER PRIMARY KEY AUTOINCREMENT, class_id INTEGER, trainee_username TEXT,
                 FOREIGN KEY(class_id) REFERENCES classes(id))''')
    conn.commit()
    conn.close()


init_db()


# --- לוגיקה ---
def get_my_classes(username):
    conn = sqlite3.connect('spark_v2.db')
    rows = conn.execute('''SELECT c.id, c.date_time, c.class_type, c.instructor
                           FROM registrations r JOIN classes c ON r.class_id = c.id
                           WHERE r.trainee_username = ? ORDER BY c.date_time''', (username,)).fetchall()
    conn.close()
    return rows


def cancel_booking(class_id, username):
    conn = sqlite3.connect('spark_v2.db')
    conn.execute("DELETE FROM registrations WHERE class_id=? AND trainee_username=?", (class_id, username))
    conn.commit()
    conn.close()


def delete_class_admin(class_id):
    conn = sqlite3.connect('spark_v2.db')
    conn.execute("DELETE FROM classes WHERE id=?", (class_id,))
    conn.execute("DELETE FROM registrations WHERE class_id=?", (class_id,))  # מחיקת הרישומים לאותו שיעור
    conn.commit()
    conn.close()


def delete_user_admin(username):
    conn = sqlite3.connect('spark_v2.db')
    conn.execute("DELETE FROM trainees WHERE username=?", (username,))
    conn.execute("DELETE FROM registrations WHERE trainee_username=?", (username,))
    conn.commit()
    conn.close()


def get_class_participants(class_id):
    conn = sqlite3.connect('spark_v2.db')
    rows = conn.execute('''SELECT t.first_name, t.last_name, t.phone, t.pathology
                           FROM registrations r JOIN trainees t ON r.trainee_username = t.username
                           WHERE r.class_id = ?''', (class_id,)).fetchall()
    conn.close()
    return rows


# --- מסכים ---
def show_home_page():
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.markdown('<div class="big-logo">SPARK ✨</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-logo">PILATES & WELLNESS STUDIO</div>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        if st.button("👩‍🦰 כניסת מתאמנת", use_container_width=True): navigate_to('trainee'); st.rerun()
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("👩‍🏫 כניסת צוות (Admin)", use_container_width=True): navigate_to('admin'); st.rerun()


def main():
    if st.session_state.page == 'home':
        show_home_page()
    else:
        with st.sidebar:
            st.markdown("# תפריט")
            if st.button("🏠 לראשי"): navigate_to('home'); st.rerun()
            st.markdown("---")

        if st.session_state.page == 'trainee':
            st.header("אזור אישי 🧘‍♀️")
            conn = sqlite3.connect('spark_v2.db')
            users = {r[0]: r[0] for r in conn.execute("SELECT username FROM trainees").fetchall()}
            conn.close()
            if not users:
                st.warning("אין משתמשים. פני לצוות.");
                return

            col_login, _ = st.columns([2, 1])
            with col_login:
                current_user = st.selectbox("מי את?", list(users.keys()))

            tab1, tab2 = st.tabs(["הרשמה", "השיעורים שלי"])
            with tab1:
                st.subheader("לוח שיעורים")
                conn = sqlite3.connect('spark_v2.db')
                classes = conn.execute("SELECT * FROM classes ORDER BY date_time").fetchall()
                conn.close()
                for cl in classes:
                    c_id, c_date, c_type, c_inst, c_max = cl[0], cl[1], cl[2], cl[3], cl[4]
                    my_ids = [r[0] for r in get_my_classes(current_user)]
                    # חישוב תפוסה
                    parts_count = len(get_class_participants(c_id))

                    with st.container():
                        c_det, c_btn = st.columns([3, 1])
                        with c_det:
                            st.markdown(f"**{c_type}** | {c_date}")
                            st.caption(f"מדריכה: {c_inst} | תפוסה: {parts_count}/{c_max}")
                        with c_btn:
                            if c_id in my_ids:
                                st.button("רשומה ✓", key=f"d_{c_id}", disabled=True)
                            elif parts_count >= c_max:
                                st.button("מלא ❌", key=f"full_{c_id}", disabled=True)
                            else:
                                if st.button("הירשמי", key=f"r_{c_id}"):
                                    conn = sqlite3.connect('spark_v2.db')
                                    conn.execute("INSERT INTO registrations (class_id, trainee_username) VALUES (?,?)",
                                                 (c_id, current_user))
                                    conn.commit();
                                    conn.close();
                                    st.balloons();
                                    st.rerun()
                        st.divider()

            with tab2:
                my_rows = get_my_classes(current_user)
                if not my_rows: st.info("ריק כאן")
                for row in my_rows:
                    mid, mdate, mtype, minst = row
                    st.markdown(
                        f"""<div class="my-card"><b>{mtype}</b><br>עם {minst}<br><small>{mdate}</small></div>""",
                        unsafe_allow_html=True)
                    if st.button("בטלי", key=f"del_{mid}"): cancel_booking(mid, current_user); st.rerun()

        elif st.session_state.page == 'admin':
            st.header("ניהול סטודיו 🔒")
            pwd = st.text_input("סיסמה:", type="password")
            if pwd == "admin123":
                t1, t2, t3, t4 = st.tabs(["➕ שיעור חדש", "📋 יומן ונוכחות", "👤 משתמשת חדשה", "⚙️ ניהול משתמשים"])

                with t1:
                    c1, c2, c3 = st.columns(3)
                    d = c1.date_input("תאריך");
                    t = c2.time_input("שעה")
                    typ = c3.selectbox("סוג", ["פילאטיס מכשירים", "פילאטיס מזרן", "בר", "יוגה"])
                    if st.button("שבצי ביומן"):
                        conn = sqlite3.connect('spark_v2.db')
                        conn.execute(
                            "INSERT INTO classes (date_time, class_type, instructor, max_participants) VALUES (?,?,?,?)",
                            (f"{d} {t}", typ, "מאיה", 10))
                        conn.commit();
                        conn.close();
                        st.toast("נוצר!")

                with t2:
                    st.subheader("ניהול שיעורים קיימים")
                    conn = sqlite3.connect('spark_v2.db')
                    classes = conn.execute("SELECT * FROM classes ORDER BY date_time DESC").fetchall()
                    conn.close()
                    if classes:
                        for cl in classes:
                            cid, cdate, ctype = cl[0], cl[1], cl[2]
                            parts = get_class_participants(cid)

                            with st.expander(f"{ctype} | {cdate} ({len(parts)} רשומות)"):
                                c_info, c_actions = st.columns([3, 1])
                                with c_info:
                                    for p in parts:
                                        full = f"{p[0]} {p[1]}"
                                        if p[3] and len(p[3]) > 1:
                                            st.error(f"⚠️ {full} - {p[3]}")
                                        else:
                                            st.success(f"✅ {full}")
                                with c_actions:
                                    if st.button("🗑️ מחק שיעור", key=f"del_class_{cid}"):
                                        delete_class_admin(cid);
                                        st.rerun()
                    else:
                        st.info("היומן ריק")

                with t3:
                    with st.form("new"):
                        c_u, c_f, c_l = st.columns(3)
                        u = c_u.text_input("User");
                        f = c_f.text_input("First");
                        l = c_l.text_input("Last")
                        med = st.text_area("Medical")
                        if st.form_submit_button("שמרי"):
                            conn = sqlite3.connect('spark_v2.db')
                            try:
                                conn.execute(
                                    "INSERT INTO trainees (username, first_name, last_name, phone, pathology) VALUES (?,?,?,?,?)",
                                    (u, f, l, "050", med))
                                conn.commit();
                                st.success("נוצרה!")
                            except:
                                st.error("קיים")
                            conn.close()

                with t4:
                    st.subheader("מחיקת משתמשים")
                    conn = sqlite3.connect('spark_v2.db')
                    users = conn.execute("SELECT username, first_name, last_name FROM trainees").fetchall()
                    conn.close()
                    for usr in users:
                        c_u, c_btn = st.columns([4, 1])
                        c_u.text(f"{usr[1]} {usr[2]} ({usr[0]})")
                        if c_btn.button("מחק", key=f"del_u_{usr[0]}"):
                            delete_user_admin(usr[0]);
                            st.rerun()


if __name__ == "__main__":
    main()