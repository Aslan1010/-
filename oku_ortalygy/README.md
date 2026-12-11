# Оқу орталығын басқару жүйесі

PostgreSQL деректер қоры және Python/Streamlit веб-интерфейсі негізінде жасалған оқу орталығын басқару жобасы.

## Мүмкіндіктері

- Тыңдаушыларды қосу, іздеу және өңдеу
- Курстар мен оқытушыларды басқару
- Оқу топтарын ашу және оқытушы бекіту
- Тыңдаушыларды топтарға тіркеу
- Топ сыйымдылығын автоматты тексеру
- Төлемдерді енгізу және берешекті есептеу
- Сабақ кестесін жүргізу және қатысуды белгілеу
- Курс бойынша табыс пен тыңдаушылар санын талдау
- Төлем өзгерістерінің аудит журналы

## Технологиялар

- Python 3.10+
- Streamlit
- PostgreSQL 14+
- Psycopg 3
- Pandas

## 1. Репозиторийді жүктеу

```bash
git clone https://github.com/USERNAME/oku-ortalygy.git
cd oku-ortalygy
```

## 2. Виртуалды орта құру (ұсынылады)

Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

## 3. Кітапханаларды орнату

```bash
pip install -r requirements.txt
```

## 4. PostgreSQL базасын дайындау

PostgreSQL немесе pgAdmin арқылы `training_center` атты база құрыңыз.

Содан кейін `sql/schema.sql` файлын осы базаға орындаңыз. Демонстрациялық деректер керек болса, `sql/seed.sql` файлын орындаңыз.

pgAdmin ішінде:
1. `training_center` базасын таңдаңыз.
2. Query Tool ашыңыз.
3. `sql/schema.sql` ішіндегі SQL кодты орындаңыз.
4. Қажет болса `sql/seed.sql` кодын орындаңыз.

## 5. Қосылу параметрлерін баптау

`.env.example` файлын `.env` деп көшіріңіз және PostgreSQL құпиясөзін енгізіңіз.

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=training_center
DB_USER=postgres
DB_PASSWORD=your_password
```

`.env` файлын GitHub-қа жүктемеңіз. Ол `.gitignore` ішінде қорғалған.

## 6. Қосымшаны іске қосу

```bash
streamlit run app.py
```

Браузерде Streamlit интерфейсі ашылады (әдетте `http://localhost:8501`).

## Жоба құрылымы

```text
oku-ortalygy/
├── app.py
├── db.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
└── sql/
    ├── schema.sql
    └── seed.sql
```

## GitHub-қа жүктеу

GitHub-та жаңа бос repository ашыңыз. Содан кейін жоба бумасында терминал ашып:

```bash
git init
git add .
git commit -m "Initial commit: Oqu ortalygyn basqaru zhuyesi"
git branch -M main
git remote add origin https://github.com/USERNAME/oku-ortalygy.git
git push -u origin main
```

`USERNAME` орнына өз GitHub логиніңізді және repository атауын қойыңыз.

## Ескерту

Бұл оқу жобасы демонстрацияға арналған. Нақты ортада қолданар алдында пайдаланушы аутентификациясын, рөлдер мен құқықтарды, енгізілген деректерді серверлік тексеруді және резервтік көшіру саясатын қосу ұсынылады.
