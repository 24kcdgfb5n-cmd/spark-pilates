import streamlit as st
import sqlite3
import os
import time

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
if 'logged_in_user' not in st.session_state:
    st.session_state.logged_in_user = None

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
        width: 100%;
    }
    .stButton>button:hover { background-color: var(--smoky-blue); color: var(--deep-burgundy); }

    [data-testid="stSidebar"] { background-color: var(--smoky-blue); border-right: 2px solid var(--beige-card); }
    [data-testid="stSidebar"] * { color: var(--deep-burgundy) !important; text-align: right; }
    
    /* התאמות לטאבים */
    .stTabs [data-baseweb="tab-list"] { gap: 10px; }
    .stTabs [data-baseweb="tab"] { background-color: white; border-radius: 10px; }
    .stTabs [aria-selected="true"] { background-color: var(--beige-card) !important; color: var(--deep-burgundy) !important; }

    </style>
""", unsafe_allow_html=True)


# --- דאטה בייס (V3 עם סיסמאות) ---
def init_db():
    # שיניתי את שם הקובץ ל-v3 כדי ליצור טבלאות נקיות עם עמודת סיסמה
    conn = sqlite3.connect('spark_v3.db')
    c = conn.cursor()
    # טבלת מתאמנות מעודכנת עם סיסמה
    c.execute('''CREATE TABLE IF NOT EXISTS trainees (
                 username TEXT PRIMARY KEY, 
                 password TEXT,
                 first_name TEXT, 
                 last_name TEXT,
                 phone TEXT, 
                 pathology TEXT)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS classes (
                 id INTEGER PRIMARY KEY AUTOINCREMENT, date_time TEXT,
                 class_type TEXT, instructor TEXT, max_participants INTEGER)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS registrations (
                 id INTEGER PRIMARY KEY AUTOINCREMENT, class_id INTEGER, trainee_username TEXT,
                 FOREIGN KEY(class_id) REFERENCES classes(id))''')
    conn.commit()
    conn.close()

init_db()


# --- פונקציות עזר (Backend) ---

def register_user(username, password, first, last, phone, pathology):
    conn = sqlite3.connect('spark_v3.db')
    try:
        conn.execute("INSERT INTO trainees (username, password, first_name, last_name, phone, pathology) VALUES (?,?,?,?,?,?)",
                     (username, password, first, last, phone, pathology))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False

def login_user(username, password):
    conn = sqlite3.connect('spark_v3.db')
    user = conn.execute("SELECT * FROM trainees WHERE username=? AND password=?", (username, password)).fetchone()
    conn.close()
    return user

def get_my_classes(username):
    conn = sqlite3.connect('spark_v3.db')
    rows = conn.execute('''SELECT c.id, c.date_time, c.class_type, c.instructor
                           FROM registrations r JOIN classes c ON r.class_id = c.id
                           WHERE r.trainee_username = ? ORDER BY c.date_time''', (username,)).fetchall()
    conn.close()
    return rows

def cancel_booking(class_id, username):
    conn = sqlite3.connect('spark_v3.db')
    conn.execute("DELETE FROM registrations WHERE class_id=? AND trainee_username=?", (class_id, username))
    conn.commit()
    conn.close()

def delete_class_admin(class_id):
    conn = sqlite3.connect('spark_v3.db')
    conn.execute("DELETE FROM classes WHERE id=?", (class_id,))
    conn.execute("DELETE FROM registrations WHERE class_id=?", (class_id,))
    conn.commit()
    conn.close()

def delete_user_admin(username):
    conn = sqlite3.connect('spark_v3.db')
    conn.execute("DELETE FROM trainees WHERE username=?", (username,))
    conn.execute("DELETE FROM registrations WHERE trainee_username=?", (username,))
    conn.commit()
    conn.close()

def get_class_participants(class_id):
    conn = sqlite3.connect('spark_v3.db')
    rows = conn.execute('''SELECT t.first_name, t.last_name, t.phone, t.pathology
                           FROM registrations r JOIN trainees t ON r.trainee_username = t.username
                           WHERE r.class_id = ?''', (class_id,)).fetchall()
    conn.close()
    return rows


# --- מסכים (UI) ---

def show_home_page():
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.markdown('<div class="big-logo">SPARK ✨</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-logo">PILATES & WELLNESS STUDIO</div>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    
    # מרכוז כפתורים
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        if st.button("🧘‍♀️ כניסת מתאמנות / הרשמה", use_container_width=True): 
            navigate_to('trainee')
            st.rerun()
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        if st.button("🔐 כניסת צוות ניהול", use_container_width=True): 
            navigate_to('admin')
            st.rerun()

def main():
    # Sidebar Navigation
    if st.session_state.page != 'home':
        with st.sidebar:
            st.markdown("### תפריט")
            if st.button("🏠 לדף הבית"): 
                st.session_state.logged_in_user = None # התנתקות ביציאה לבית
                navigate_to('home')
                st.rerun()
            
            if st.session_state.logged_in_user:
                st.markdown(f"מחוברת כ: **{st.session_state.logged_in_user}**")
                if st.button("🚪 התנתקי"):
                    st.session_state.logged_in_user = None
                    st.rerun()
            st.markdown("---")

    # Routing
    if st.session_state.page == 'home':
        show_home_page()

    # --- אזור אישי (מתאמנות) ---
    elif st.session_state.page == 'trainee':
        st.header("אזור אישי Spark 🧘‍♀️")
        
        # אם לא מחוברת - הצג מסך כניסה/הרשמה
        if not st.session_state.logged_in_user:
            tab_login, tab_signup = st.tabs(["כניסה למנויות", "הרשמה לחדשות"])
            
            with tab_login:
                st.subheader("היי, טוב שחזרת!")
                with st.form("login_form"):
                    l_user = st.text_input("שם משתמש (באנגלית)")
                    l_pass = st.text_input("סיסמה", type="password")
                    if st.form_submit_button("התחברי"):
                        user = login_user(l_user, l_pass)
                        if user:
                            st.session_state.logged_in_user = l_user
                            st.success(f"ברוכה הבאה {user[2]}!")
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error("שם משתמש או סיסמה שגויים")

            with tab_signup:
                st.subheader("הצטרפי למשפחת ספארק ✨")
                with st.form("signup_form"):
                    col_a, col_b = st.columns(2)
                    new_first = col_a.text_input("שם פרטי")
                    new_last = col_b.text_input("שם משפחה")
                    new_user = st.text_input("בחרי שם משתמש (באנגלית)", placeholder="למשל: mayapilates")
                    new_pass = st.text_input("בחרי סיסמה", type="password")
                    new_phone = st.text_input("מספר נייד")
                    new_pathology = st.text_area("הצהרת בריאות / רגישויות", placeholder="האם יש פציעות או הריון? אם אין, כתבי 'אין'")
                    
                    if st.form_submit_button("הרשמי עכשיו"):
                        if new_user and new_pass and new_first:
                            success = register_user(new_user, new_pass, new_first, new_last, new_phone, new_pathology)
                            if success:
                                st.balloons()
                                st.success("נרשמת בהצלחה! עכשיו את יכולה להתחבר בלשונית 'כניסה'")
                            else:
                                st.error("שם המשתמש הזה תפוס, נסי אחד אחר")
                        else:
                            st.warning("אנא מלאי את כל שדות החובה")

        # אם מחוברת - הצג את המערכת
        else:
            current_user = st.session_state.logged_in_user
            st.success(f"מחוברת: {current_user}")
            
            tab1, tab2 = st.tabs(["לוח שיעורים והרשמה", "השיעורים שלי"])
            
            with tab1:
                st.subheader("השיעורים הקרובים")
                conn = sqlite3.connect('spark_v3.db')
                classes = conn.execute("SELECT * FROM classes ORDER BY date_time").fetchall()
                conn.close()
                
                if not classes:
                    st.info("עדיין לא פורסמו שיעורים לשבוע הקרוב.")
                
                for cl in classes:
                    c_id, c_date, c_type, c_inst, c_max = cl[0], cl[1], cl[2], cl[3], cl[4]
                    my_ids = [r[0] for r in get_my_classes(current_user)]
                    parts_count = len(get_class_participants(c_id))
                    
                    with st.container():
                        # עיצוב כרטיסייה לשיעור
                        c_det, c_btn = st.columns([3, 1])
                        with c_det:
                            st.markdown(f"#### {c_type}")
                            st.markdown(f"🗓️ **{c_date}** | 🧘‍♀️ {c_inst}")
                            
                            # פס התקדמות לתפוסה
                            progress = parts_count / c_max
                            st.progress(progress)
                            st.caption(f"נרשמו: {parts_count} מתוך {c_max}")

                        with c_btn:
                            st.markdown("<br>", unsafe_allow_html=True)
                            if c_id in my_ids:
                                st.button("✅ רשומה", key=f"d_{c_id}", disabled=True)
                            elif parts_count >= c_max:
                                st.button("⛔ מלא", key=f"full_{c_id}", disabled=True)
                            else:
                                if st.button("הירשמי", key=f"r_{c_id}"):
                                    conn = sqlite3.connect('spark_v3.db')
                                    conn.execute("INSERT INTO registrations (class_id, trainee_username) VALUES (?,?)",
                                                 (c_id, current_user))
                                    conn.commit()
                                    conn.close()
                                    st.toast("נרשמת בהצלחה! 🎉")
                                    time.sleep(1)
                                    st.rerun()
                        st.divider()

            with tab2:
                st.subheader("היומן שלי")
                my_rows = get_my_classes(current_user)
                if not my_rows:
                    st.info("עדיין לא נרשמת לשיעורים.")
                
                for row in my_rows:
                    mid, mdate, mtype, minst = row
                    st.markdown(
                        f"""
                        <div class="my-card">
                            <h3 style="margin:0;">{mtype}</h3>
                            <p>עם {minst} | {mdate}</p>
                        </div>
                        """,
                        unsafe_allow_html=True)
                    if st.button("בטלי רישום", key=f"del_{mid}"): 
                        cancel_booking(mid, current_user)
                        st.rerun()

    # --- אזור ניהול (Admin) ---
    elif st.session_state.page == 'admin':
        st.header("ניהול סטודיו 🔒")
        pwd = st.text_input("סיסמת מנהלת:", type="password")
        
        if pwd == "admin123": # סיסמה קבועה לצוות
            t1, t2, t3, t4 = st.tabs(["➕ הוספת שיעור", "📋 יומן ונוכחות", "👤 הוספת משתמשת ידנית", "⚙️ ניהול משתמשים"])
            
            with t1:
                st.subheader("יצירת שיעור חדש")
                with st.form("new_class"):
                    c1, c2, c3 = st.columns(3)
                    d = c1.date_input("תאריך")
                    t = c2.time_input("שעה")
                    typ = c3.selectbox("סוג השיעור", ["פילאטיס מכשירים", "פילאטיס מזרן", "בר", "יוגה", "שיעור פרטי"])
                    inst = st.text_input("שם המדריכה", value="מאיה")
                    cap = st.number_input("מקסימום משתתפות", min_value=1, value=10)
                    
                    if st.form_submit_button("פרסמי שיעור ביומן"):
                        conn = sqlite3.connect('spark_v3.db')
                        conn.execute(
                            "INSERT INTO classes (date_time, class_type, instructor, max_participants) VALUES (?,?,?,?)",
                            (f"{d} {t}", typ, inst, cap))
                        conn.commit()
                        conn.close()
                        st.success("השיעור נוסף בהצלחה!")

            with t2:
                st.subheader("דוח נוכחות")
                conn = sqlite3.connect('spark_v3.db')
                classes = conn.execute("SELECT * FROM classes ORDER BY date_time DESC").fetchall()
                conn.close()
                
                if classes:
                    for cl in classes:
                        cid, cdate, ctype = cl[0], cl[1], cl[2]
                        parts = get_class_participants(cid)
                        
                        with st.expander(f"{ctype} | {cdate} ({len(parts)} רשומות)"):
                            c_info, c_actions = st.columns([3, 1])
                            with c_info:
                                if not parts: st.caption("אין נרשמות עדיין")
                                for p in parts:
                                    full_name = f"{p[0]} {p[1]}"
                                    phone = p[2]
                                    med_note = p[3]
                                    
                                    # הצגת התראות רפואיות
                                    if med_note and med_note not in ['אין', 'לא', '-']:
                                        st.markdown(f"""
                                        <div class="danger-alert">
                                            <b>{full_name}</b> ({phone})<br>
                                            ⚠️ רגישות: {med_note}
                                        </div>
                                        """, unsafe_allow_html=True)
                                    else:
                                        st.markdown(f"""
                                        <div class="safe-alert">
                                            ✅ {full_name} ({phone})
                                        </div>
                                        """, unsafe_allow_html=True)
                                        
                            with c_actions:
                                if st.button("מחק שיעור", key=f"del_class_{cid}"):
                                    delete_class_admin(cid)
                                    st.rerun()
                else:
                    st.info("אין שיעורים ביומן")

            with t3:
                st.subheader("הוספת משתמשת (ידנית)")
                with st.form("admin_add_user"):
                    c_u, c_p = st.columns(2)
                    u = c_u.text_input("שם משתמש (באנגלית)")
                    p = c_p.text_input("סיסמה ראשונית")
                    c_f, c_l = st.columns(2)
                    f = c_f.text_input("שם פרטי")
                    l = c_l.text_input("שם משפחה")
                    ph = st.text_input("טלפון")
                    med = st.text_area("הצהרת בריאות")
                    
                    if st.form_submit_button("צור משתמשת"):
                        if register_user(u, p, f, l, ph, med):
                            st.success("המשתמשת נוצרה!")
                        else:
                            st.error("שם המשתמש תפוס")

            with t4:
                st.subheader("מחיקת משתמשים")
                conn = sqlite3.connect('spark_v3.db')
                all_users = conn.execute("SELECT username, first_name, last_name, phone FROM trainees").fetchall()
                conn.close()
                
                for usr in all_users:
                    c_txt, c_btn = st.columns([4, 1])
                    with c_txt:
                        st.text(f"{usr[1]} {usr[2]} | {usr[3]} ({usr[0]})")
                    with c_btn:
                        if st.button("מחק", key=f"del_u_{usr[0]}"):
                            delete_user_admin(usr[0])
                            st.rerun()

if __name__ == "__main__":
    main()
