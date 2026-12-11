import streamlit as st
import pandas as pd
from db import query, execute, scalar

st.set_page_config(page_title="Оқу орталығын басқару", page_icon="🎓", layout="wide")

st.markdown("""
<style>
    .main {background-color: #f7f9fc;}
    div[data-testid="stMetric"] {background: white; padding: 16px; border-radius: 12px; border: 1px solid #e8edf5;}
    .stTabs [data-baseweb="tab"] {font-weight: 600;}
</style>
""", unsafe_allow_html=True)

st.title("🎓 Оқу орталығын басқару жүйесі")
st.caption("Курстарды, тыңдаушыларды, оқу топтарын және төлемдерді бір жерден басқару")

try:
    scalar("SELECT 1")
except Exception as exc:
    st.error("Мәліметтер базасына қосылу мүмкін болмады. .env файлын және PostgreSQL серверін тексеріңіз.")
    st.code(str(exc))
    st.stop()

menu = st.sidebar.radio(
    "Бөлімді таңдаңыз",
    ["Басты бет", "Тыңдаушылар", "Курстар", "Оқытушылар", "Оқу топтары",
     "Тіркеулер", "Төлемдер", "Сабақтар", "Қатысу", "Есептер"]
)

def show_table(sql, params=None):
    df = query(sql, params)
    if df.empty:
        st.info("Әзірге мәлімет жоқ.")
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)

def options(sql, label_col, id_col):
    df = query(sql)
    if df.empty:
        return {}, []
    labels = {str(row[label_col]): int(row[id_col]) for _, row in df.iterrows()}
    return labels, list(labels.keys())

if menu == "Басты бет":
    st.subheader("Жүйе көрсеткіштері")
    metrics = [
        ("Тыңдаушылар", "SELECT COUNT(*) FROM students"),
        ("Курстар", "SELECT COUNT(*) FROM courses"),
        ("Оқытушылар", "SELECT COUNT(*) FROM teachers"),
        ("Оқу топтары", "SELECT COUNT(*) FROM study_groups"),
        ("Тіркеулер", "SELECT COUNT(*) FROM enrollments"),
    ]
    cols = st.columns(len(metrics))
    for col, (label, sql) in zip(cols, metrics):
        col.metric(label, scalar(sql))
    st.divider()
    left, right = st.columns(2)
    with left:
        st.markdown("#### Соңғы тіркеулер")
        show_table("""
            SELECT s.full_name AS "Тыңдаушы", c.title AS "Курс",
                   g.group_name AS "Топ", e.enrollment_date AS "Тіркелген күні"
            FROM enrollments e
            JOIN students s ON s.student_id=e.student_id
            JOIN study_groups g ON g.group_id=e.group_id
            JOIN courses c ON c.course_id=g.course_id
            ORDER BY e.enrollment_date DESC LIMIT 10
        """)
    with right:
        st.markdown("#### Курстар бойынша табыс")
        show_table("""
            SELECT c.title AS "Курс", COALESCE(SUM(p.amount),0) AS "Төленген сома"
            FROM courses c
            LEFT JOIN study_groups g ON g.course_id=c.course_id
            LEFT JOIN enrollments e ON e.group_id=g.group_id
            LEFT JOIN payments p ON p.enrollment_id=e.enrollment_id
            GROUP BY c.course_id, c.title ORDER BY 2 DESC
        """)

elif menu == "Тыңдаушылар":
    st.subheader("Тыңдаушылар")
    with st.expander("➕ Жаңа тыңдаушы қосу", expanded=False):
        with st.form("student_add"):
            name = st.text_input("Аты-жөні*")
            phone = st.text_input("Телефон нөмірі*")
            email = st.text_input("Электрондық пошта")
            submitted = st.form_submit_button("Сақтау")
            if submitted:
                if not name.strip() or not phone.strip():
                    st.warning("Аты-жөні мен телефон нөмірін толтырыңыз.")
                else:
                    try:
                        execute("INSERT INTO students(full_name, phone, email) VALUES (%s,%s,%s)",
                                (name.strip(), phone.strip(), email.strip() or None))
                        st.success("Тыңдаушы сәтті қосылды.")
                    except Exception as e:
                        st.error(f"Қосу қатесі: {e}")
    search = st.text_input("Аты-жөні немесе телефон бойынша іздеу")
    show_table("""
        SELECT student_id AS "ID", full_name AS "Аты-жөні",
               phone AS "Телефон", email AS "Email", created_at AS "Қосылған күні"
        FROM students
        WHERE full_name ILIKE %s OR phone ILIKE %s
        ORDER BY student_id DESC
    """, (f"%{search}%", f"%{search}%"))
    st.markdown("#### Тыңдаушы мәліметін өзгерту")
    sid = st.number_input("Тыңдаушы ID", min_value=1, step=1, key="student_id_edit")
    row = query("SELECT full_name, phone, email FROM students WHERE student_id=%s", (sid,))
    if not row.empty:
        with st.form("student_edit"):
            n = st.text_input("Аты-жөні", value=row.iloc[0]["full_name"])
            p = st.text_input("Телефон", value=row.iloc[0]["phone"])
            em = st.text_input("Email", value=row.iloc[0]["email"] or "")
            if st.form_submit_button("Өзгерістерді сақтау"):
                try:
                    execute("UPDATE students SET full_name=%s, phone=%s, email=%s WHERE student_id=%s",
                            (n, p, em or None, sid))
                    st.success("Мәлімет жаңартылды.")
                except Exception as e: st.error(str(e))

elif menu == "Курстар":
    st.subheader("Курстар")
    with st.form("course_add"):
        title = st.text_input("Курс атауы*")
        desc = st.text_area("Сипаттамасы")
        duration = st.number_input("Ұзақтығы (сағат)", min_value=1, value=24)
        price = st.number_input("Бағасы (₸)", min_value=0.0, value=25000.0, step=1000.0)
        if st.form_submit_button("Курс қосу"):
            if title.strip():
                try:
                    execute("INSERT INTO courses(title, description, duration_hours, price) VALUES (%s,%s,%s,%s)",
                            (title, desc or None, duration, price))
                    st.success("Курс қосылды.")
                except Exception as e: st.error(str(e))
            else: st.warning("Курс атауын енгізіңіз.")
    show_table('SELECT course_id AS "ID", title AS "Курс", description AS "Сипаттама", duration_hours AS "Сағат", price AS "Бағасы (₸)" FROM courses ORDER BY course_id DESC')

elif menu == "Оқытушылар":
    st.subheader("Оқытушылар")
    with st.form("teacher_add"):
        name = st.text_input("Аты-жөні*")
        phone = st.text_input("Телефон")
        email = st.text_input("Email")
        if st.form_submit_button("Оқытушы қосу"):
            if name.strip():
                try:
                    execute("INSERT INTO teachers(full_name, phone, email) VALUES (%s,%s,%s)",
                            (name, phone or None, email or None))
                    st.success("Оқытушы қосылды.")
                except Exception as e: st.error(str(e))
            else: st.warning("Аты-жөнін енгізіңіз.")
    show_table('SELECT teacher_id AS "ID", full_name AS "Аты-жөні", phone AS "Телефон", email AS "Email" FROM teachers ORDER BY teacher_id DESC')

elif menu == "Оқу топтары":
    st.subheader("Оқу топтары")
    courses, course_labels = options("SELECT course_id, title FROM courses ORDER BY title", "title", "course_id")
    teachers, teacher_labels = options("SELECT teacher_id, full_name FROM teachers ORDER BY full_name", "full_name", "teacher_id")
    if not courses or not teachers:
        st.warning("Алдымен курс пен оқытушы қосыңыз.")
    else:
        with st.form("group_add"):
            group_name = st.text_input("Топ атауы*")
            course_label = st.selectbox("Курс", course_labels)
            teacher_label = st.selectbox("Оқытушы", teacher_labels)
            capacity = st.number_input("Топ сыйымдылығы", min_value=1, value=15)
            start_date = st.date_input("Басталу күні")
            if st.form_submit_button("Топ ашу"):
                try:
                    execute("""INSERT INTO study_groups(group_name, course_id, teacher_id, capacity, start_date)
                               VALUES (%s,%s,%s,%s,%s)""",
                            (group_name, courses[course_label], teachers[teacher_label], capacity, start_date))
                    st.success("Оқу тобы құрылды.")
                except Exception as e: st.error(str(e))
    show_table("""
        SELECT g.group_id AS "ID", g.group_name AS "Топ", c.title AS "Курс",
               t.full_name AS "Оқытушы", g.capacity AS "Сыйымдылық",
               g.start_date AS "Басталу күні",
               COUNT(e.enrollment_id) AS "Тіркелгендер"
        FROM study_groups g JOIN courses c ON c.course_id=g.course_id
        JOIN teachers t ON t.teacher_id=g.teacher_id
        LEFT JOIN enrollments e ON e.group_id=g.group_id
        GROUP BY g.group_id,c.title,t.full_name ORDER BY g.group_id DESC
    """)

elif menu == "Тіркеулер":
    st.subheader("Тыңдаушыны топқа тіркеу")
    students, student_labels = options("SELECT student_id, full_name || ' — ' || phone AS label FROM students ORDER BY full_name", "label", "student_id")
    groups, group_labels = options("SELECT group_id, group_name FROM study_groups ORDER BY group_name", "group_name", "group_id")
    if not students or not groups:
        st.warning("Тіркеу үшін тыңдаушы мен оқу тобы болуы керек.")
    else:
        with st.form("enroll_add"):
            sl = st.selectbox("Тыңдаушы", student_labels)
            gl = st.selectbox("Оқу тобы", group_labels)
            ed = st.date_input("Тіркелу күні")
            if st.form_submit_button("Тіркеу"):
                try:
                    execute("INSERT INTO enrollments(student_id, group_id, enrollment_date) VALUES (%s,%s,%s)",
                            (students[sl], groups[gl], ed))
                    st.success("Тыңдаушы топқа тіркелді.")
                except Exception as e: st.error(f"Тіркеу орындалмады: {e}")
    show_table("""
        SELECT e.enrollment_id AS "ID", s.full_name AS "Тыңдаушы",
               g.group_name AS "Топ", c.title AS "Курс",
               e.enrollment_date AS "Күні", e.status AS "Статус"
        FROM enrollments e JOIN students s ON s.student_id=e.student_id
        JOIN study_groups g ON g.group_id=e.group_id
        JOIN courses c ON c.course_id=g.course_id
        ORDER BY e.enrollment_id DESC
    """)

elif menu == "Төлемдер":
    st.subheader("Төлемдерді есепке алу")
    enrollments = query("""
        SELECT e.enrollment_id, s.full_name || ' — ' || g.group_name AS label
        FROM enrollments e JOIN students s ON s.student_id=e.student_id
        JOIN study_groups g ON g.group_id=e.group_id ORDER BY e.enrollment_id DESC
    """)
    if enrollments.empty:
        st.warning("Алдымен тыңдаушыны оқу тобына тіркеңіз.")
    else:
        labels = {r["label"]: int(r["enrollment_id"]) for _, r in enrollments.iterrows()}
        with st.form("payment_add"):
            label = st.selectbox("Тіркеу", list(labels.keys()))
            amount = st.number_input("Төлем сомасы (₸)", min_value=0.01, value=5000.0, step=1000.0)
            method = st.selectbox("Төлем әдісі", ["Қолма-қол", "Банк картасы", "Банк аударымы"])
            paid_at = st.date_input("Төлем күні")
            if st.form_submit_button("Төлем енгізу"):
                try:
                    execute("INSERT INTO payments(enrollment_id, amount, payment_method, paid_at) VALUES (%s,%s,%s,%s)",
                            (labels[label], amount, method, paid_at))
                    st.success("Төлем енгізілді.")
                except Exception as e: st.error(str(e))
    st.markdown("#### Төлемдер тізімі")
    show_table("""
        SELECT p.payment_id AS "ID", s.full_name AS "Тыңдаушы",
               p.amount AS "Сома (₸)", p.payment_method AS "Әдіс",
               p.paid_at AS "Күні"
        FROM payments p JOIN enrollments e ON e.enrollment_id=p.enrollment_id
        JOIN students s ON s.student_id=e.student_id ORDER BY p.paid_at DESC
    """)
    st.markdown("#### Берешек есебі")
    show_table("""
        SELECT e.enrollment_id AS "Тіркеу ID", s.full_name AS "Тыңдаушы",
               c.title AS "Курс", c.price AS "Курс бағасы",
               COALESCE(SUM(p.amount),0) AS "Төленгені",
               GREATEST(c.price-COALESCE(SUM(p.amount),0),0) AS "Берешек"
        FROM enrollments e JOIN students s ON s.student_id=e.student_id
        JOIN study_groups g ON g.group_id=e.group_id
        JOIN courses c ON c.course_id=g.course_id
        LEFT JOIN payments p ON p.enrollment_id=e.enrollment_id
        GROUP BY e.enrollment_id,s.full_name,c.title,c.price
        ORDER BY "Берешек" DESC
    """)

elif menu == "Сабақтар":
    st.subheader("Сабақтар")
    groups, group_labels = options("SELECT group_id, group_name FROM study_groups ORDER BY group_name", "group_name", "group_id")
    if not groups:
        st.warning("Алдымен оқу тобын құрыңыз.")
    else:
        with st.form("lesson_add"):
            gl = st.selectbox("Оқу тобы", group_labels)
            topic = st.text_input("Сабақ тақырыбы")
            lesson_date = st.date_input("Сабақ күні")
            start_time = st.time_input("Басталу уақыты")
            if st.form_submit_button("Сабақ қосу"):
                try:
                    execute("INSERT INTO lessons(group_id, topic, lesson_date, start_time) VALUES (%s,%s,%s,%s)",
                            (groups[gl], topic or None, lesson_date, start_time))
                    st.success("Сабақ қосылды.")
                except Exception as e: st.error(str(e))
    show_table('SELECT lesson_id AS "ID", group_id AS "Топ ID", topic AS "Тақырып", lesson_date AS "Күні", start_time AS "Уақыты" FROM lessons ORDER BY lesson_date DESC')

elif menu == "Қатысу":
    st.subheader("Сабаққа қатысуды белгілеу")
    lessons = query("""
        SELECT l.lesson_id, COALESCE(l.topic,'Сабақ') || ' — ' || l.lesson_date::text || ' (топ: ' || g.group_name || ')' AS label
        FROM lessons l JOIN study_groups g ON g.group_id=l.group_id ORDER BY l.lesson_date DESC
    """)
    if lessons.empty:
        st.warning("Алдымен сабақ қосыңыз.")
    else:
        lesson_map = {r["label"]: int(r["lesson_id"]) for _, r in lessons.iterrows()}
        selected = st.selectbox("Сабақ", list(lesson_map.keys()))
        lesson_id = lesson_map[selected]
        students = query("""
            SELECT s.student_id, s.full_name
            FROM enrollments e JOIN students s ON s.student_id=e.student_id
            JOIN lessons l ON l.group_id=e.group_id
            WHERE l.lesson_id=%s ORDER BY s.full_name
        """, (lesson_id,))
        if students.empty:
            st.info("Бұл сабақтың тобына тіркелген тыңдаушы жоқ.")
        else:
            for _, student in students.iterrows():
                key = f"att_{lesson_id}_{int(student.student_id)}"
                status = st.selectbox(student.full_name, ["Қатысты", "Қатыспады", "Кешікті"], key=key)
                if st.button("Сақтау", key=f"save_{key}"):
                    try:
                        execute("""
                            INSERT INTO attendance(lesson_id, student_id, status)
                            VALUES (%s,%s,%s)
                            ON CONFLICT (lesson_id, student_id)
                            DO UPDATE SET status=EXCLUDED.status
                        """, (lesson_id, int(student.student_id), status))
                        st.success(f"{student.full_name}: сақталды")
                    except Exception as e: st.error(str(e))
    st.markdown("#### Қатысу журналы")
    show_table("""
        SELECT a.attendance_id AS "ID", l.lesson_date AS "Сабақ күні",
               s.full_name AS "Тыңдаушы", a.status AS "Қатысу статусы"
        FROM attendance a JOIN lessons l ON l.lesson_id=a.lesson_id
        JOIN students s ON s.student_id=a.student_id
        ORDER BY l.lesson_date DESC
    """)

elif menu == "Есептер":
    st.subheader("Аналитикалық есептер")
    st.markdown("#### Курстар бойынша тыңдаушылар саны және табыс")
    show_table("""
        SELECT c.title AS "Курс", COUNT(DISTINCT e.student_id) AS "Тыңдаушылар саны",
               COALESCE(SUM(p.amount),0) AS "Табыс (₸)"
        FROM courses c LEFT JOIN study_groups g ON g.course_id=c.course_id
        LEFT JOIN enrollments e ON e.group_id=g.group_id
        LEFT JOIN payments p ON p.enrollment_id=e.enrollment_id
        GROUP BY c.course_id,c.title ORDER BY "Табыс (₸)" DESC
    """)
    st.markdown("#### Ең көп төлем жасаған тыңдаушылар")
    show_table("""
        SELECT s.full_name AS "Тыңдаушы", SUM(p.amount) AS "Жалпы төлем (₸)"
        FROM students s JOIN enrollments e ON e.student_id=s.student_id
        JOIN payments p ON p.enrollment_id=e.enrollment_id
        GROUP BY s.student_id,s.full_name ORDER BY 2 DESC LIMIT 10
    """)
    st.markdown("#### Төлем өзгерістерінің аудит журналы")
    show_table("""
        SELECT audit_id AS "ID", payment_id AS "Төлем ID",
               operation AS "Операция", old_amount AS "Ескі сома",
               new_amount AS "Жаңа сома", changed_at AS "Өзгерген уақыт"
        FROM payment_audit ORDER BY changed_at DESC LIMIT 100
    """)

st.sidebar.divider()
st.sidebar.caption("Оқу орталығын басқару жүйесі · PostgreSQL + Streamlit")
