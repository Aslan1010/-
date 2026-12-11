-- Демонстрациялық деректер. Қажет болса осы файлды schema.sql кейін орындаңыз.
INSERT INTO courses(title, description, duration_hours, price) VALUES
('Python бағдарламалау', 'Python тілінің негіздері', 48, 60000),
('Web-дизайн', 'HTML, CSS және интерфейс негіздері', 36, 45000),
('Мәліметтер базасы', 'SQL және PostgreSQL', 40, 50000)
ON CONFLICT (title) DO NOTHING;

INSERT INTO teachers(full_name, phone, email)
SELECT 'Айдос Нұрланов', '+77010000001', 'aidos@example.kz'
WHERE NOT EXISTS (SELECT 1 FROM teachers WHERE email='aidos@example.kz');

INSERT INTO students(full_name, phone, email) VALUES
('Айдана Серікқызы', '+77010000011', 'aidana@example.kz'),
('Нұрлан Әлиев', '+77010000012', 'nurlan@example.kz')
ON CONFLICT (phone) DO NOTHING;

INSERT INTO study_groups(group_name, course_id, teacher_id, capacity, start_date)
SELECT 'Python-01', c.course_id, t.teacher_id, 15, CURRENT_DATE
FROM courses c CROSS JOIN teachers t
WHERE c.title='Python бағдарламалау' AND t.email='aidos@example.kz'
AND NOT EXISTS (SELECT 1 FROM study_groups WHERE group_name='Python-01');
