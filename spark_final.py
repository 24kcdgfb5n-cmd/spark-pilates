import streamlit as st
import sqlite3
import os
import time

# --- הגדרות עמוד ועיצוב ---
st.set_page_config(
    page_title="Spark Pilates",
    layout="wide",
    page_icon="✨",
    initial_sidebar_state="collapsed"
)

# ניהול מצב
if 'page' not in st.session_state:
    st.session_state.page = 'home'
if 'logged_in_user' not in st.session_state:
    st.session_state.logged_in_user = None
if 'user_gender' not in st.session_state:
    st.session_state.user_gender = 'נקבה'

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
    p, .stMarkdown, .stRadio, .stSelectbox, .stTextInput, .stDateInput, .stTimeInput, .stTextArea, .stButton { text-align: right; direction: rtl; }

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

    /* עיצוב מיוחד לכפתורי נוכחות קטנים */
    div[data-testid="column"] .stButton>button {
        width: auto; 
        padding: 5px 15px;
        font-size: 14px;
    }

    [data-testid="stSidebar"] { background-color: var(--smoky-blue); border-right: 2px solid var(--beige-card); }
    [data-testid="stSidebar"] * { color: var(--deep-burgundy) !important; text-align: right; }
    
    .stTabs [data-baseweb="tab-list"] { gap: 10px; }
    .stTabs [data-baseweb="tab"] { background-color: white; border-radius: 10px; }
    .stTabs [aria-selected="true"] { background-color: var(--beige-card) !important; color: var(--deep-burgundy) !important; }

    </style>
""", unsafe_allow_html=True)


# --- דאטה בייס (V8 - תמיכה בסטטוס נוכחות) ---
def init_db():
    conn = sqlite3.connect('spark_v8.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS trainees (
                 username TEXT PRIMARY KEY, 
                 password TEXT,
                 first_name TEXT, 
                 last_name TEXT,
                 phone TEXT, 
                 gender TEXT,
                 pathology TEXT)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS classes (
                 id INTEGER PRIMARY KEY AUTOINCREMENT, date_time TEXT,
                 class_type TEXT, instructor TEXT, max_participants INTEGER)''')
    
    # הוספנו עמודת status לרישום
    c.execute('''CREATE TABLE IF NOT EXISTS registrations (
                 id INTEGER PRIMARY KEY AUTOINCREMENT, 
                 class_id INTEGER, 
                 trainee_username TEXT,
                 status TEXT DEFAULT 'רשום',
                 FOREIGN KEY(class_id) REFERENCES classes(id))''')
    conn.commit()
    conn.close()

init_db()


# --- פונקציות עזר ---

def register_user(username, password, first, last, phone, gender, pathology):
    conn = sqlite3.connect('spark_v8.db')
    try:
        conn.execute("INSERT INTO trainees (username, password, first_name, last_name, phone, gender, pathology) VALUES (?,?,?,?,?,?,?)",
                     (username, password, first, last, phone, gender, pathology))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False

def login_user(username, password):
    conn = sqlite3.connect('spark_v8.db')
    user = conn.execute("SELECT * FROM trainees WHERE username=? AND password=?", (username, password)).fetchone()
    conn.close()
    return user

def reset_password(username, phone, new_password):
    conn = sqlite3.connect('spark_v8.db')
    user = conn.execute("SELECT * FROM trainees WHERE username=? AND phone=?", (username, phone)).fetchone()
    if user:
        conn.execute("UPDATE trainees SET password=? WHERE username=?", (new_password, username))
        conn.commit()
        conn.close()
        return True
    conn.close()
    return False

def get_my_classes(username):
    conn = sqlite3.connect('spark_v8.db')
    rows = conn.execute('''SELECT c.id, c.date_time, c.class_type, c.instructor
                           FROM registrations r JOIN classes c ON r.class_id = c.id
                           WHERE r.trainee_username = ? ORDER BY c.date_time''', (username,)).fetchall()
    conn.close()
    return rows

def cancel_booking(class_id, username):
    conn = sqlite3.connect('spark_v8.db')
    conn.execute("DELETE FROM registrations WHERE class_id=? AND trainee_username=?", (class_id, username))
    conn.commit()
    conn.close()

def delete_class_admin(class_id):
    conn = sqlite3.connect('spark_v8.db')
    conn.execute("DELETE FROM classes WHERE id=?", (class_id,))
    conn.execute("DELETE FROM registrations WHERE class_id=?", (class_id,))
    conn.commit()
    conn.close()

def update_instructor(class_id, new_instructor):
    conn = sqlite3.connect('spark_v8.db')
    conn.execute("UPDATE classes SET instructor=? WHERE id=?", (new_instructor, class_id))
    conn.commit()
    conn.close()

def update_attendance_status(registration_id, new_status):
    conn = sqlite3.connect('spark_v8.db')
    conn.execute("UPDATE registrations SET status=? WHERE id=?", (new_status, registration_id))
    conn.commit()
    conn.close()

def delete_user_admin(username):
    conn = sqlite3.connect('spark_v8.db')
    conn.execute("DELETE FROM trainees WHERE username=?", (username,))
    conn.execute("DELETE FROM registrations WHERE trainee_username=?", (username,))
    conn.commit()
    conn.close()

def get_class_participants(class_id):
    conn = sqlite3.connect('spark_v8.db')
    # שולפים גם את מזהה הרישום (r.id) ואת הסטטוס (r.status)
    rows = conn.execute('''SELECT t.first_name, t.last_name, t.phone, t.pathology, t.gender, r.id, r.status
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
    
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        if st.button("💪 כניסת מתאמנים/ות", use_container_width=True): 
            navigate_to('trainee')
            st.rerun()
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        if st.button("🔐 כניסת צוות ניהול", use_container_width=True): 
            navigate_to('admin')
            st.rerun()

def main():
    if st.session_state.page != 'home':
        with st.sidebar:
            st.markdown("### תפריט")
            if st.button("🏠 לדף הבית"): 
                st.session_state.logged_in_user = None 
                navigate_to('home')
                st.rerun()
            
            if st.session_state.logged_in_user:
                logout_txt = "התנתק" if st.session_state.user_gender == 'זכר' else "התנתקי"
                st.markdown(f"מחובר/ת כ: **{st.session_state.logged_in_user}**")
                if st.button(f"🚪 {logout_txt}"):
                    st.session_state.logged_in_user = None
                    st.rerun()
            st.markdown("---")

    if st.session_state.page == 'home':
        show_home_page()

    elif st.session_state.page == 'trainee':
        st.header("אזור אישי Spark ✨")
        
        if not st.session_state.logged_in_user:
            tab_login, tab_signup, tab_forgot = st.tabs(["כניסה", "הרשמה", "שחזור סיסמה"])
            
            with tab_login:
                st.subheader("כניסה למערכת")
                with st.form("login_form"):
                    l_user = st.text_input("שם משתמש")
                    l_pass = st.text_input("סיסמה", type="password")
                    if st.form_submit_button("כניסה"):
                        user = login_user(l_user, l_pass)
                        if user:
                            st.session_state.logged_in_user = l_user
                            st.session_state.user_gender = user[5]
                            welcome = "ברוך הבא" if user[5] == 'זכר' else "ברוכה הבאה"
                            st.success(f"{welcome} {user[2]}!")
                            time.sleep(0.5)
                            st.rerun()
                        else:
                            st.error("פרטים שגויים")

            with tab_signup:
                st.subheader("הרשמה חדשה")
                with st.form("signup_form"):
                    col_a, col_b = st.columns(2)
                    new_first = col_a.text_input("שם פרטי")
                    new_last = col_b.text_input("שם משפחה")
                    new_gender = st.radio("מין:", ["נקבה", "זכר"], horizontal=True)
                    new_user = st.text_input("שם משתמש (באנגלית)")
                    new_pass = st.text_input("סיסמה", type="password")
                    new_phone = st.text_input("טלפון נייד")
                    new_pathology = st.text_area("הצהרת בריאות (חשוב לפרט פציעות/רגישויות)")
                    
                    submit_txt = "צור חשבון" if new_gender == "זכר" else "צרי חשבון"
                    
                    if st.form_submit_button(submit_txt):
                        if new_user and new_pass and new_first:
                            if register_user(new_user, new_pass, new_first, new_last, new_phone, new_gender, new_pathology):
                                st.balloons()
                                st.success("נרשמת בהצלחה! עבור/י ללשונית כניסה.")
                            else:
                                st.error("שם המשתמש תפוס")
                        else:
                            st.warning("נא למלא שדות חובה")
            
            with tab_forgot:
                st.subheader("איפוס סיסמה")
                with st.form("forgot_pass"):
                    f_user = st.text_input("שם משתמש")
                    f_phone = st.text_input("טלפון לאימות")
                    f_new_pass = st.text_input("סיסמה חדשה", type="password")
                    if st.form_submit_button("עדכן"):
                        if reset_password(f_user, f_phone, f_new_pass):
                            st.success("עודכן בהצלחה.")
                        else:
                            st.error("פרטים לא תואמים.")

        else:
            current_user = st.session_state.logged_in_user
            is_male = st.session_state.user_gender == 'זכר'
            st.success(f"שלום, {current_user}")
            
            tab1, tab2, tab3 = st.tabs(["לוח שיעורים", "השיעורים שלי", "הגדרות"])
            
            with tab1:
                st.subheader("הרשמה לשיעורים")
                conn = sqlite3.connect('spark_v8.db')
                classes = conn.execute("SELECT * FROM classes ORDER BY date_time").fetchall()
                conn.close()
                
                if not classes: st.info("אין שיעורים קרובים.")
                
                for cl in classes:
                    c_id, c_date, c_type, c_inst, c_max = cl[0], cl[1], cl[2], cl[3], cl[4]
                    my_ids = [r[0] for r in get_my_classes(current_user)]
                    parts_count = len(get_class_participants(c_id))
                    
                    with st.container():
                        c_det, c_btn = st.columns([3, 1])
                        with c_det:
                            st.markdown(f"**{c_type}** | {c_date}")
                            st.caption(f"מדריכה: {c_inst} | {parts_count}/{c_max}")
                            st.progress(parts_count / c_max)

                        with c_btn:
                            if c_id in my_ids:
                                btn_txt = "✅ רשום" if is_male else "✅ רשומה"
                                st.button(btn_txt, key=f"d_{c_id}", disabled=True)
                            elif parts_count >= c_max:
                                st.button("⛔ מלא", key=f"full_{c_id}", disabled=True)
                            else:
                                btn_reg = "הירשם" if is_male else "הירשמי"
                                if st.button(btn_reg, key=f"r_{c_id}"):
                                    conn = sqlite3.connect('spark_v8.db')
                                    conn.execute("INSERT INTO registrations (class_id, trainee_username) VALUES (?,?)",
                                                 (c_id, current_user))
                                    conn.commit()
                                    conn.close()
                                    st.toast("נרשמת בהצלחה!")
                                    time.sleep(0.5)
                                    st.rerun()
                        st.divider()

            with tab2:
                st.subheader("היומן שלי")
                my_rows = get_my_classes(current_user)
                if not my_rows: st.info("ריק כאן.")
                for row in my_rows:
                    mid, mdate, mtype, minst = row
                    st.markdown(f"""<div class="my-card"><b>{mtype}</b><br>{mdate}</div>""", unsafe_allow_html=True)
                    cancel_txt = "בטל רישום" if is_male else "בטלי רישום"
                    if st.button(cancel_txt, key=f"del_{mid}"): 
                        cancel_booking(mid, current_user)
                        st.rerun()
            
            with tab3:
                st.subheader("עדכון פרטים")
                with st.form("change_pass_inner"):
                    new_p = st.text_input("סיסמה חדשה", type="password")
                    save_txt = "שמור" if is_male else "שמרי"
                    if st.form_submit_button(save_txt):
                        conn = sqlite3.connect('spark_v8.db')
                        conn.execute("UPDATE trainees SET password=? WHERE username=?", (new_p, current_user))
                        conn.commit()
                        conn.close()
                        st.success("עודכן!")

    elif st.session_state.page == 'admin':
        st.header("ניהול הסטודיו 🔒")
        pwd = st.text_input("סיסמת מנהלת:", type="password")
        if pwd == "admin123":
            t1, t2, t3, t4 = st.tabs(["➕ שיעור", "📋 נוכחות", "👤 משתמש/ת", "⚙️ ניהול משתמשים"])
            
            with t1:
                with st.form("new_class"):
                    c1, c2, c3 = st.columns(3)
                    d = c1.date_input("תאריך")
                    t = c2.time_input("שעה")
                    typ = c3.selectbox("סוג", ["מכשירים", "מזרן", "בר", "יוגה", "גברים"])
                    if st.form_submit_button("צור"):
                        conn = sqlite3.connect('spark_v8.db')
                        conn.execute("INSERT INTO classes (date_time, class_type, instructor, max_participants) VALUES (?,?,?,?)",
                                     (f"{d} {t}", typ, "מאיה", 10))
                        conn.commit()
                        conn.close()
                        st.success("נוצר!")

            with t2:
                st.subheader("יומן ונוכחות")
                conn = sqlite3.connect('spark_v8.db')
                classes = conn.execute("SELECT * FROM classes ORDER BY date_time DESC").fetchall()
                conn.close()
                for cl in classes:
                    cid, cdate, ctype, cinst = cl[0], cl[1], cl[2], cl[3]
                    parts = get_class_participants(cid)
                    # כותרת האקספנדר
                    with st.expander(f"{ctype} | {cdate} | {cinst} ({len(parts)})"):
                        
                        # --- אזור עריכת מדריכה ---
                        col_edit_inst, col_save_inst = st.columns([3, 1])
                        with col_edit_inst:
                            new_inst_name = st.text_input("שם המדריכה", value=cinst, key=f"inst_input_{cid}")
                        with col_save_inst:
                            st.text("") # רווח
                            st.text("") 
                            if st.button("עדכן מדריכה", key=f"save_inst_{cid}"):
                                update_instructor(cid, new_inst_name)
                                st.rerun()
                        
                        st.markdown("---")
                        
                        # --- אזור רשימת משתתפים ונוכחות ---
                        if not parts:
                            st.caption("אין נרשמים.")
                        else:
                            st.markdown("##### רשימת משתתפים (סימון נוכחות)")
                            for p in parts:
                                # p = [First, Last, Phone, Pathology, Gender, RegID, Status]
                                full_name = f"{p[0]} {p[1]}"
                                phone = p[2]
                                path = p[3]
                                gender_icon = "👨" if p[4] == "זכר" else "👩"
                                reg_id = p[5]
                                status = p[6]
                                
                                has_issue = path and len(path) > 2 and path != "אין"
                                
                                # שורה לכל מתאמן: פרטים + כפתורי נוכחות
                                c_det, c_status = st.columns([3, 2])
                                
                                with c_det:
                                    # תצוגת שם עם אייקונים
                                    issue_icon = "⚠️" if has_issue else ""
                                    st.markdown(f"**{gender_icon} {full_name}** {issue_icon}")
                                    st.caption(f"{phone} | {path if has_issue else 'בריא/ה'}")
                                
                                with c_status:
                                    if status == "נוכח":
                                        st.success("נוכח/ת ✅")
                                        if st.button("בטל הגעה", key=f"unattend_{reg_id}"):
                                            update_attendance_status(reg_id, "רשום")
                                            st.rerun()
                                    else:
                                        st.write("רשום/ה ⚪")
                                        if st.button("סמן הגעה", key=f"attend_{reg_id}"):
                                            update_attendance_status(reg_id, "נוכח")
                                            st.rerun()
                                st.divider()
                                        
                        # --- מחיקת שיעור ---
                        if st.button("🗑️ מחק את כל השיעור", key=f"del_c_{cid}"):
                            delete_class_admin(cid)
                            st.rerun()

            with t3:
                st.subheader("יצירה ידנית")
                with st.form("adm_new_u"):
                    u = st.text_input("User")
                    p = st.text_input("Pass")
                    f = st.text_input("First")
                    l = st.text_input("Last")
                    g = st.selectbox("Gender", ["נקבה", "זכר"])
                    ph = st.text_input("Phone")
                    med = st.text_area("Medical")
                    if st.form_submit_button("צור"):
                        register_user(u, p, f, l, ph, g, med)
                        st.success("נוצר!")

            with t4:
                st.subheader("רשימת מתאמנים מלאה")
                conn = sqlite3.connect('spark_v8.db')
                users = conn.execute("SELECT * FROM trainees").fetchall()
                conn.close()
                for usr in users:
                    icon = "👨" if usr[5] == "זכר" else "👩"
                    full_name = f"{usr[2]} {usr[3]}"
                    with st.expander(f"{icon} {full_name} ({usr[0]})"):
                        c_det, c_act = st.columns([3,1])
                        with c_det:
                            st.markdown(f"**טלפון:** {usr[4]}")
                            st.markdown(f"**סיסמה:** `{usr[1]}`")
                            if usr[6] and len(usr[6]) > 1:
                                st.error(f"**הצהרת בריאות:** {usr[6]}")
                        with c_act:
                            if st.button("מחק משתמש", key=f"del_u_{usr[0]}"):
                                delete_user_admin(usr[0])
                                st.rerun()

if __name__ == "__main__":
    main()
