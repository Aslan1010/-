-- Оқу орталығын басқару жүйесінің деректер қоры
CREATE TABLE IF NOT EXISTS students (
    student_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    phone VARCHAR(20) NOT NULL UNIQUE,
    email VARCHAR(150),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS courses (
    course_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title VARCHAR(150) NOT NULL UNIQUE,
    description TEXT,
    duration_hours INTEGER NOT NULL CHECK (duration_hours > 0),
    price NUMERIC(12,2) NOT NULL CHECK (price >= 0),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS teachers (
    teacher_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    phone VARCHAR(20),
    email VARCHAR(150)
);

CREATE TABLE IF NOT EXISTS study_groups (
    group_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    group_name VARCHAR(100) NOT NULL,
    course_id BIGINT NOT NULL REFERENCES courses(course_id),
    teacher_id BIGINT NOT NULL REFERENCES teachers(teacher_id),
    capacity INTEGER NOT NULL CHECK (capacity > 0),
    start_date DATE NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS enrollments (
    enrollment_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    student_id BIGINT NOT NULL REFERENCES students(student_id),
    group_id BIGINT NOT NULL REFERENCES study_groups(group_id),
    enrollment_date DATE NOT NULL DEFAULT CURRENT_DATE,
    status VARCHAR(20) NOT NULL DEFAULT 'Белсенді'
        CHECK (status IN ('Белсенді','Аяқтады','Бас тартты')),
    UNIQUE(student_id, group_id)
);

CREATE TABLE IF NOT EXISTS payments (
    payment_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    enrollment_id BIGINT NOT NULL REFERENCES enrollments(enrollment_id),
    amount NUMERIC(12,2) NOT NULL CHECK (amount > 0),
    payment_method VARCHAR(40) NOT NULL DEFAULT 'Қолма-қол',
    paid_at DATE NOT NULL DEFAULT CURRENT_DATE
);

CREATE TABLE IF NOT EXISTS lessons (
    lesson_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    group_id BIGINT NOT NULL REFERENCES study_groups(group_id),
    topic VARCHAR(200),
    lesson_date DATE NOT NULL,
    start_time TIME
);

CREATE TABLE IF NOT EXISTS attendance (
    attendance_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    lesson_id BIGINT NOT NULL REFERENCES lessons(lesson_id),
    student_id BIGINT NOT NULL REFERENCES students(student_id),
    status VARCHAR(20) NOT NULL CHECK (status IN ('Қатысты','Қатыспады','Кешікті')),
    UNIQUE(lesson_id, student_id)
);

CREATE TABLE IF NOT EXISTS payment_audit (
    audit_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    payment_id BIGINT NOT NULL,
    operation VARCHAR(10) NOT NULL,
    old_amount NUMERIC(12,2),
    new_amount NUMERIC(12,2),
    changed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Тіркеу кезіндегі топ сыйымдылығын бақылау
CREATE OR REPLACE FUNCTION check_group_capacity()
RETURNS TRIGGER AS $$
DECLARE current_count INTEGER;
DECLARE group_capacity INTEGER;
BEGIN
    SELECT capacity INTO group_capacity
    FROM study_groups WHERE group_id = NEW.group_id FOR UPDATE;

    SELECT COUNT(*) INTO current_count
    FROM enrollments WHERE group_id = NEW.group_id;

    IF current_count >= group_capacity THEN
        RAISE EXCEPTION 'Бұл топта бос орын жоқ (сыйымдылық: %)', group_capacity;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_group_capacity ON enrollments;
CREATE TRIGGER trg_group_capacity
BEFORE INSERT ON enrollments
FOR EACH ROW EXECUTE FUNCTION check_group_capacity();

-- Төлемдердің өзгеру тарихын сақтау
CREATE OR REPLACE FUNCTION audit_payment()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO payment_audit(payment_id, operation, new_amount)
        VALUES (NEW.payment_id, 'INSERT', NEW.amount);
        RETURN NEW;
    ELSIF TG_OP = 'UPDATE' THEN
        INSERT INTO payment_audit(payment_id, operation, old_amount, new_amount)
        VALUES (NEW.payment_id, 'UPDATE', OLD.amount, NEW.amount);
        RETURN NEW;
    ELSE
        INSERT INTO payment_audit(payment_id, operation, old_amount)
        VALUES (OLD.payment_id, 'DELETE', OLD.amount);
        RETURN OLD;
    END IF;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_payment_audit ON payments;
CREATE TRIGGER trg_payment_audit
AFTER INSERT OR UPDATE OR DELETE ON payments
FOR EACH ROW EXECUTE FUNCTION audit_payment();

-- Тіркеу бойынша берешек
CREATE OR REPLACE FUNCTION enrollment_balance(p_enrollment_id BIGINT)
RETURNS NUMERIC(12,2) AS $$
DECLARE balance NUMERIC(12,2);
BEGIN
    SELECT GREATEST(c.price - COALESCE(SUM(p.amount),0), 0)
    INTO balance
    FROM enrollments e
    JOIN study_groups g ON g.group_id=e.group_id
    JOIN courses c ON c.course_id=g.course_id
    LEFT JOIN payments p ON p.enrollment_id=e.enrollment_id
    WHERE e.enrollment_id=p_enrollment_id
    GROUP BY c.price;
    RETURN COALESCE(balance,0);
END;
$$ LANGUAGE plpgsql;

CREATE INDEX IF NOT EXISTS idx_students_full_name ON students(full_name);
CREATE INDEX IF NOT EXISTS idx_enrollments_group_id ON enrollments(group_id);
CREATE INDEX IF NOT EXISTS idx_payments_enrollment_id ON payments(enrollment_id);
CREATE INDEX IF NOT EXISTS idx_lessons_group_date ON lessons(group_id, lesson_date);

CREATE OR REPLACE VIEW v_active_enrollments AS
SELECT e.enrollment_id, s.full_name, s.phone, g.group_name, c.title AS course_title,
       e.enrollment_date, e.status
FROM enrollments e
JOIN students s ON s.student_id=e.student_id
JOIN study_groups g ON g.group_id=e.group_id
JOIN courses c ON c.course_id=g.course_id
WHERE e.status='Белсенді';

CREATE MATERIALIZED VIEW IF NOT EXISTS mv_course_revenue AS
SELECT c.course_id, c.title,
       COUNT(DISTINCT e.student_id) AS students_count,
       COALESCE(SUM(p.amount),0) AS revenue
FROM courses c
LEFT JOIN study_groups g ON g.course_id=c.course_id
LEFT JOIN enrollments e ON e.group_id=g.group_id
LEFT JOIN payments p ON p.enrollment_id=e.enrollment_id
GROUP BY c.course_id,c.title;
