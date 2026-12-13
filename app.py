import streamlit as st
import pandas as pd
import sqlite3
import hashlib
import secrets
import re
import io
import uuid
import time

from datetime import datetime
from pypdf import PdfReader
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from sklearn.tree import DecisionTreeClassifier
from sklearn.preprocessing import MultiLabelBinarizer


# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="SkillBridge AI",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

DB_NAME = "skillbridge.db"


# =====================================================
# PREMIUM CSS
# =====================================================

st.markdown("""
<style>

.stApp {
    background: linear-gradient(135deg, #071426, #101d38, #171b3b);
    color: white;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #101d38, #251b4b);
}

h1, h2, h3, h4, p, label, span {
    color: white;
}

div.stButton > button {
    background: linear-gradient(90deg, #2563eb, #7c3aed);
    color: white;
    border: none;
    border-radius: 10px;
    padding: 10px 22px;
    font-weight: bold;
    transition: 0.3s;
}

div.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 5px 18px #2563eb66;
}

.card {
    background: linear-gradient(135deg, #172b4d, #25204c);
    border: 1px solid #405780;
    border-radius: 15px;
    padding: 22px;
    margin: 10px 0;
}

.metric-card {
    background: linear-gradient(135deg, #1d3762, #38276c);
    padding: 20px;
    border-radius: 15px;
    text-align: center;
    border: 1px solid #6479b8;
}

.welcome {
    padding: 30px;
    border-radius: 18px;
    text-align: center;
    background: linear-gradient(90deg, #1d4ed8, #7c3aed, #0891b2);
    animation: fadeIn 1.2s ease-in-out;
}

@keyframes fadeIn {
    from {
        opacity: 0;
        transform: translateY(15px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

input, textarea {
    color: #111827 !important;
}

@media(max-width: 700px) {
    .block-container {
        padding: 1rem 0.7rem;
    }

    h1 {
        font-size: 25px !important;
    }

    h2 {
        font-size: 21px !important;
    }

    .card {
        padding: 14px;
    }
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# DATABASE
# =====================================================

def get_connection():

    return sqlite3.connect(
        DB_NAME,
        check_same_thread=False
    )


def create_database():

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT,
        created_at TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS profiles (
        user_id INTEGER PRIMARY KEY,
        college TEXT,
        branch TEXT,
        year TEXT,
        goal TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS skills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        skill TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS activities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        activity TEXT,
        date TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS progress (
        user_id INTEGER,
        roadmap TEXT,
        completed INTEGER DEFAULT 0,
        PRIMARY KEY(user_id, roadmap)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS resumes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        filename TEXT,
        score INTEGER,
        date TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS certificates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER UNIQUE,
        certificate_id TEXT,
        issue_date TEXT
    )
    """)

    conn.commit()
    conn.close()


create_database()


# =====================================================
# PASSWORD SECURITY
# =====================================================

def hash_password(password, salt=None):

    if salt is None:
        salt = secrets.token_hex(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        100000
    ).hex()

    return salt + ":" + hashed


def verify_password(password, stored):

    try:

        salt, old_hash = stored.split(":")

        new_hash = hash_password(
            password,
            salt
        ).split(":")[1]

        return new_hash == old_hash

    except Exception:

        return False


# =====================================================
# DATABASE HELPERS
# =====================================================

def execute_query(query, values=()):

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(query, values)

    conn.commit()
    conn.close()


def fetch_all(query, values=()):

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(query, values)

    data = cur.fetchall()

    conn.close()

    return data


def get_user():

    return st.session_state.get("user_id")


def get_skills():

    rows = fetch_all(
        "SELECT skill FROM skills WHERE user_id=?",
        (get_user(),)
    )

    return [row[0] for row in rows]


# =====================================================
# SESSION STATE
# =====================================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "user_id" not in st.session_state:
    st.session_state.user_id = None

if "user_name" not in st.session_state:
    st.session_state.user_name = ""

if "show_welcome" not in st.session_state:
    st.session_state.show_welcome = False


# =====================================================
# LOGIN / SIGNUP
# =====================================================

def login_page():

    st.markdown(
        "<h1 style='text-align:center'>🚀 SKILLBRIDGE AI</h1>",
        unsafe_allow_html=True
    )

    st.markdown(
        "<p style='text-align:center'>Your AI-Powered Career Development Platform</p>",
        unsafe_allow_html=True
    )

    st.divider()

    tab1, tab2 = st.tabs([
        "🔐 Login",
        "📝 Create Account"
    ])

    with tab1:

        st.subheader("Welcome Back")

        email = st.text_input(
            "Email Address",
            key="login_email"
        )

        password = st.text_input(
            "Password",
            type="password",
            key="login_password"
        )

        if st.button(
            "Login",
            use_container_width=True
        ):

            if not email or not password:

                st.warning(
                    "Please enter email and password."
                )

            else:

                with st.spinner(
                    "🔐 Verifying your account..."
                ):

                    time.sleep(1.2)

                    user = fetch_all(
                        """
                        SELECT id, name, password
                        FROM users
                        WHERE email=?
                        """,
                        (email.lower().strip(),)
                    )

                if user and verify_password(
                    password,
                    user[0][2]
                ):

                    st.session_state.logged_in = True
                    st.session_state.user_id = user[0][0]
                    st.session_state.user_name = user[0][1]
                    st.session_state.show_welcome = True

                    st.rerun()

                else:

                    st.error(
                        "Invalid email or password."
                    )

    with tab2:

        st.subheader("Create Your Account")

        name = st.text_input(
            "Full Name",
            key="signup_name"
        )

        email = st.text_input(
            "Email",
            key="signup_email"
        )

        password = st.text_input(
            "Create Password",
            type="password",
            key="signup_password"
        )

        confirm = st.text_input(
            "Confirm Password",
            type="password",
            key="signup_confirm"
        )

        if st.button(
            "Create Account",
            use_container_width=True
        ):

            if not name or not email or not password or not confirm:

                st.warning(
                    "Please fill all fields."
                )

            elif not re.match(
                r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
                email
            ):

                st.warning(
                    "Enter a valid email address."
                )

            elif len(password) < 6:

                st.warning(
                    "Password must contain at least 6 characters."
                )

            elif password != confirm:

                st.error(
                    "Passwords do not match."
                )

            else:

                try:

                    execute_query(
                        """
                        INSERT INTO users
                        (name,email,password,created_at)
                        VALUES(?,?,?,?)
                        """,
                        (
                            name.strip(),
                            email.lower().strip(),
                            hash_password(password),
                            datetime.now().strftime("%d-%m-%Y")
                        )
                    )

                    st.success(
                        "Account created successfully! Please login."
                    )

                except sqlite3.IntegrityError:

                    st.error(
                        "This email is already registered."
                    )


# =====================================================
# WELCOME ANIMATION
# =====================================================

def welcome_screen():

    st.markdown(f"""
    <div class="welcome">

        <h1>
            🎉 WELCOME BACK,
            {st.session_state.user_name.upper()}!
        </h1>

        <h3>Your Career Journey Starts Here 🚀</h3>

        <p>Learn • Analyze • Improve • Achieve</p>

    </div>
    """, unsafe_allow_html=True)

    st.balloons()

    if st.button(
        "Continue to Dashboard",
        use_container_width=True
    ):

        st.session_state.show_welcome = False

        st.rerun()


# =====================================================
# 9 TOPICS LEARNING ROADMAP
# =====================================================

ROADMAP = {

    "1. Python Programming": [

        {
            "title": "Python Introduction and Basics",

            "content": """
Python is a popular programming language.

It is used in:

- Artificial Intelligence
- Machine Learning
- Data Science
- Web Development
- Automation

Python is beginner-friendly and easy to understand.

A Python program is written using simple instructions.
""",

            "code": """
print("Hello World")

name = "Student"

print("Welcome", name)
""",

            "output": """
Hello World
Welcome Student
""",

            "practice": "Write a Python program to print your name."
        },

        {
            "title": "Variables and Data Types",

            "content": """
A variable stores information.

Main Python data types:

- int: Whole numbers
- float: Decimal numbers
- str: Text
- bool: True or False

Example:

age = 20

name = "Student"
""",

            "code": """
name = "Lingaraj"

age = 20

percentage = 85.5

is_student = True

print(name)
print(age)
print(percentage)
print(is_student)
""",

            "output": """
Lingaraj
20
85.5
True
""",

            "practice": "Create variables for your name, age and college."
        }

    ],

    "2. Mathematics for AI": [

        {
            "title": "Basic Mathematics",

            "content": """
Mathematics is important for Artificial Intelligence.

Important concepts:

- Addition
- Subtraction
- Multiplication
- Division
- Powers
- Algebra

AI systems use mathematical calculations to process information.
""",

            "code": """
a = 10
b = 5

print(a + b)
print(a - b)
print(a * b)
print(a / b)
""",

            "output": """
15
5
50
2.0
""",

            "practice": "Create two numbers and perform four mathematical operations."
        },

        {
            "title": "Linear Algebra Basics",

            "content": """
Linear Algebra is used in Machine Learning.

Important concepts:

- Scalars
- Vectors
- Matrices

A vector is a collection of numbers.

A matrix contains rows and columns of numbers.
""",

            "code": """
import numpy as np

vector = np.array([1, 2, 3])

matrix = np.array([
    [1, 2],
    [3, 4]
])

print(vector)
print(matrix)
""",

            "output": """
[1 2 3]

[[1 2]
 [3 4]]
""",

            "practice": "Create a NumPy vector containing five numbers."
        }

    ],

    "3. Statistics": [

        {
            "title": "Mean, Median and Mode",

            "content": """
Statistics helps us understand data.

Mean:
Average of all values.

Median:
Middle value after sorting.

Mode:
Most frequently occurring value.
""",

            "code": """
import statistics

data = [10, 20, 20, 30, 40]

print(statistics.mean(data))
print(statistics.median(data))
print(statistics.mode(data))
""",

            "output": """
24
20
20
""",

            "practice": "Find mean and median for five numbers."
        },

        {
            "title": "Probability Basics",

            "content": """
Probability measures how likely an event is.

Probability values range from 0 to 1.

0 means impossible.

1 means certain.

Probability is useful in AI predictions and decision-making.
""",

            "code": """
total_outcomes = 6

favourable_outcomes = 2

probability = favourable_outcomes / total_outcomes

print(probability)
""",

            "output": """
0.3333333333333333
""",

            "practice": "Calculate the probability of getting an even number on a dice."
        }

    ],

    "4. NumPy": [

        {
            "title": "Introduction to NumPy",

            "content": """
NumPy is a Python library.

It is used for numerical calculations.

Features:

- Arrays
- Mathematical operations
- Matrix operations
- Fast calculations

NumPy is widely used in Data Science and Machine Learning.
""",

            "code": """
import numpy as np

numbers = np.array([10, 20, 30, 40])

print(numbers)

print(numbers + 10)
""",

            "output": """
[10 20 30 40]

[20 30 40 50]
""",

            "practice": "Create a NumPy array containing your five favourite numbers."
        },

        {
            "title": "NumPy Array Operations",

            "content": """
NumPy supports many array operations.

Examples:

- Sum
- Mean
- Maximum
- Minimum
- Shape

These operations help analyze numerical data.
""",

            "code": """
import numpy as np

data = np.array([10, 20, 30, 40])

print(np.sum(data))
print(np.mean(data))
print(np.max(data))
print(np.min(data))
""",

            "output": """
100
25.0
40
10
""",

            "practice": "Find the sum, average and maximum of an array."
        }

    ],

    "5. Pandas": [

        {
            "title": "Introduction to Pandas",

            "content": """
Pandas is a Python library used for data analysis.

Main structures:

1. Series
2. DataFrame

A DataFrame is similar to an Excel table.

It contains rows and columns.
""",

            "code": """
import pandas as pd

data = {
    "Name": ["A", "B", "C"],
    "Marks": [80, 90, 85]
}

df = pd.DataFrame(data)

print(df)
""",

            "output": """
  Name  Marks
0    A     80
1    B     90
2    C     85
""",

            "practice": "Create a DataFrame with student names and marks."
        },

        {
            "title": "Data Cleaning with Pandas",

            "content": """
Real-world datasets may contain missing values.

Data cleaning helps improve data quality.

Important functions:

- isnull()
- dropna()
- fillna()
- head()
- info()
""",

            "code": """
import pandas as pd

data = {
    "Name": ["A", "B", "C"],
    "Marks": [80, None, 90]
}

df = pd.DataFrame(data)

df["Marks"] = df["Marks"].fillna(0)

print(df)
""",

            "output": """
  Name  Marks
0    A   80.0
1    B    0.0
2    C   90.0
""",

            "practice": "Create a dataset containing one missing value and fill it."
        }

    ],

    "6. Data Visualization": [

        {
            "title": "Introduction to Data Visualization",

            "content": """
Data Visualization represents information using charts.

Common chart types:

- Bar Chart
- Line Chart
- Pie Chart
- Histogram

Charts help us understand patterns in data.
""",

            "code": """
import matplotlib.pyplot as plt

subjects = ["Python", "Maths", "AI"]

marks = [85, 75, 90]

plt.bar(subjects, marks)

plt.title("Student Marks")

plt.xlabel("Subjects")

plt.ylabel("Marks")

plt.show()
""",

            "output": """
A bar chart showing marks in Python,
Maths and AI.
""",

            "practice": "Create a bar chart showing marks in three subjects."
        },

        {
            "title": "Data Visualization using Charts",

            "content": """
Different charts are useful for different purposes.

Bar chart:
Compare categories.

Line chart:
Show changes over time.

Pie chart:
Show proportions.

Histogram:
Show data distribution.
""",

            "code": """
import matplotlib.pyplot as plt

days = [1, 2, 3, 4, 5]

study_hours = [1, 2, 3, 2, 4]

plt.plot(days, study_hours)

plt.title("Study Progress")

plt.xlabel("Days")

plt.ylabel("Study Hours")

plt.show()
""",

            "output": """
A line chart showing study hours
over five days.
""",

            "practice": "Create a line chart showing your weekly study hours."
        }

    ],

    "7. Machine Learning": [

        {
            "title": "Introduction to Machine Learning",

            "content": """
Machine Learning is a part of Artificial Intelligence.

It allows computers to learn patterns from data.

Main types:

1. Supervised Learning
2. Unsupervised Learning
3. Reinforcement Learning

Machine Learning is used in recommendations,
prediction and classification.
""",

            "code": """
from sklearn.tree import DecisionTreeClassifier

X = [[1], [2], [3], [4]]

y = ["Low", "Low", "High", "High"]

model = DecisionTreeClassifier()

model.fit(X, y)

prediction = model.predict([[4]])

print(prediction)
""",

            "output": """
['High']
""",

            "practice": "Understand the difference between supervised and unsupervised learning."
        },

        {
            "title": "Classification and Regression",

            "content": """
Classification predicts categories.

Examples:

- Spam or Not Spam
- Pass or Fail
- Positive or Negative

Regression predicts numerical values.

Examples:

- House Price
- Temperature
- Sales Prediction
""",

            "code": """
from sklearn.tree import DecisionTreeRegressor

X = [[1], [2], [3], [4]]

y = [100, 200, 300, 400]

model = DecisionTreeRegressor()

model.fit(X, y)

print(model.predict([[5]]))
""",

            "output": """
[400.]
""",

            "practice": "Write one real-world example of classification and regression."
        }

    ],

    "8. Deep Learning": [

        {
            "title": "Introduction to Neural Networks",

            "content": """
Deep Learning is a part of Machine Learning.

It uses neural networks inspired by the human brain.

Main components:

- Input Layer
- Hidden Layer
- Output Layer

Neural networks learn patterns from training data.
""",

            "code": """
inputs = [1, 2, 3]

weights = [0.5, 0.4, 0.3]

result = sum(
    x * w for x, w in zip(inputs, weights)
)

print(result)
""",

            "output": """
2.2
""",

            "practice": "Draw a simple neural network with input, hidden and output layers."
        },

        {
            "title": "Applications of Deep Learning",

            "content": """
Deep Learning is used in many applications.

Examples:

- Image Recognition
- Speech Recognition
- Natural Language Processing
- Self-driving Technology
- Medical Image Analysis

It can learn complex patterns from large datasets.
""",

            "code": """
applications = [
    "Image Recognition",
    "Speech Recognition",
    "Chatbots",
    "Object Detection"
]

for item in applications:
    print(item)
""",

            "output": """
Image Recognition
Speech Recognition
Chatbots
Object Detection
""",

            "practice": "Find and write three real-world applications of Deep Learning."
        }

    ],

    "9. AI Projects and Career Preparation": [

        {
            "title": "Build Your First AI Project",

            "content": """
Projects help you apply your knowledge.

Example AI projects:

- Resume Analyzer
- Student Performance Prediction
- Spam Detection
- Career Recommendation System
- Image Classification

A good project includes:

1. Problem Statement
2. Dataset
3. Model
4. Testing
5. Results
""",

            "code": """
project_name = "SkillBridge AI"

technology = [
    "Python",
    "Streamlit",
    "Machine Learning",
    "SQLite"
]

print(project_name)

for tool in technology:
    print(tool)
""",

            "output": """
SkillBridge AI
Python
Streamlit
Machine Learning
SQLite
""",

            "practice": "Write a problem statement for your own AI project."
        },

        {
            "title": "Resume, GitHub and Interview Preparation",

            "content": """
Career preparation is important for placements.

Important activities:

- Prepare a professional resume.
- Upload projects to GitHub.
- Learn Python fundamentals.
- Practice coding questions.
- Understand Machine Learning.
- Prepare technical interview questions.
- Improve communication skills.

A strong portfolio helps demonstrate your skills.
""",

            "code": """
career_skills = [
    "Python",
    "Machine Learning",
    "SQL",
    "Communication",
    "Problem Solving"
]

for skill in career_skills:
    print("Learning:", skill)
""",

            "output": """
Learning: Python
Learning: Machine Learning
Learning: SQL
Learning: Communication
Learning: Problem Solving
""",

            "practice": "Prepare a list of five technical skills for your resume."
        }

    ]

}


# =====================================================
# ROADMAP HELPERS
# =====================================================

def roadmap_tasks():

    tasks = []

    for topic, lessons in ROADMAP.items():

        for lesson in lessons:

            tasks.append(lesson["title"])

    return tasks


def get_roadmap_progress():

    user_id = get_user()

    tasks = roadmap_tasks()

    rows = fetch_all(
        """
        SELECT roadmap, completed
        FROM progress
        WHERE user_id=?
        """,
        (user_id,)
    )

    completed_names = {
        row[0]
        for row in rows
        if row[1] == 1
    }

    completed = sum(
        1 for task in tasks
        if task in completed_names
    )

    total = len(tasks)

    percentage = int(
        completed / total * 100
    ) if total else 0

    return completed, total, percentage


# =====================================================
# DASHBOARD
# =====================================================

def dashboard():

    user_id = get_user()

    skills = get_skills()

    total_skills = len(skills)

    completed_tasks, total_tasks, progress_percent = (
        get_roadmap_progress()
    )

    resume_count = fetch_all(
        """
        SELECT COUNT(*)
        FROM resumes
        WHERE user_id=?
        """,
        (user_id,)
    )[0][0]

    st.title("🏠 Student Dashboard")

    st.markdown(f"""
    <div class="welcome">

        <h2>Hello, {st.session_state.user_name} 👋</h2>

        <p>Welcome to your SkillBridge AI career dashboard.</p>

    </div>
    """, unsafe_allow_html=True)

    a, b, c, d = st.columns(4)

    with a:

        st.markdown(
            f"""
            <div class="metric-card">
                <h2>{total_skills}</h2>
                <p>Total Skills</p>
            </div>
            """,
            unsafe_allow_html=True
        )

    with b:

        st.markdown(
            f"""
            <div class="metric-card">
                <h2>{progress_percent}%</h2>
                <p>Roadmap Progress</p>
            </div>
            """,
            unsafe_allow_html=True
        )

    with c:

        st.markdown(
            f"""
            <div class="metric-card">
                <h2>{resume_count}</h2>
                <p>Resumes Analyzed</p>
            </div>
            """,
            unsafe_allow_html=True
        )

    with d:

        st.markdown(
            f"""
            <div class="metric-card">
                <h2>{completed_tasks}</h2>
                <p>Lessons Completed</p>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.subheader("Your Career Journey")

    st.progress(progress_percent / 100)

    st.info(
        "Use the sidebar to explore all SkillBridge AI modules."
    )


# =====================================================
# MY PROFILE
# =====================================================

def profile_page():

    st.title("👤 My Profile")

    user_id = get_user()

    profile = fetch_all(
        """
        SELECT college, branch, year, goal
        FROM profiles
        WHERE user_id=?
        """,
        (user_id,)
    )

    old = profile[0] if profile else ("", "", "", "")

    name = st.text_input(
        "Student Name",
        value=st.session_state.user_name
    )

    college = st.text_input(
        "College Name",
        value=old[0] or ""
    )

    branches = [
        "AIML",
        "CSE",
        "ISE",
        "ECE",
        "EEE",
        "Mechanical",
        "Civil",
        "Other"
    ]

    branch = st.selectbox(
        "Branch",
        branches,
        index=branches.index(old[1])
        if old[1] in branches else 0
    )

    years = [
        "1st Year",
        "2nd Year",
        "3rd Year",
        "4th Year"
    ]

    year = st.selectbox(
        "Academic Year",
        years,
        index=years.index(old[2])
        if old[2] in years else 0
    )

    goal = st.text_input(
        "Career Goal",
        value=old[3] or "",
        placeholder="Example: AI/ML Engineer"
    )

    if st.button("Save Profile"):

        execute_query(
            "UPDATE users SET name=? WHERE id=?",
            (name.strip(), user_id)
        )

        execute_query("""
        INSERT INTO profiles(
            user_id, college, branch, year, goal
        )
        VALUES(?,?,?,?,?)

        ON CONFLICT(user_id)
        DO UPDATE SET
            college=excluded.college,
            branch=excluded.branch,
            year=excluded.year,
            goal=excluded.goal
        """, (
            user_id,
            college,
            branch,
            year,
            goal
        ))

        st.session_state.user_name = name.strip()

        st.success(
            "Profile saved successfully!"
        )

        st.rerun()


# =====================================================
# SKILL ANALYZER
# =====================================================

def skill_analyzer():

    st.title("🧠 Skill Analyzer")

    user_id = get_user()

    skill_options = [
        "Python",
        "Java",
        "C",
        "C++",
        "SQL",
        "Machine Learning",
        "Deep Learning",
        "Data Science",
        "Artificial Intelligence",
        "HTML",
        "CSS",
        "JavaScript",
        "React",
        "Streamlit",
        "Pandas",
        "NumPy",
        "Scikit-learn",
        "Communication",
        "Problem Solving",
        "Excel",
        "Power BI",
        "Git",
        "Linux"
    ]

    selected = st.selectbox(
        "Select a Skill",
        skill_options
    )

    if st.button("Add Skill"):

        existing = fetch_all(
            """
            SELECT id
            FROM skills
            WHERE user_id=? AND skill=?
            """,
            (user_id, selected)
        )

        if existing:

            st.warning(
                "Skill already exists."
            )

        else:

            execute_query(
                """
                INSERT INTO skills(user_id,skill)
                VALUES(?,?)
                """,
                (user_id, selected)
            )

            st.success(
                "Skill added successfully!"
            )

            st.rerun()

    skills = get_skills()

    st.subheader("My Skills")

    if skills:

        for skill in skills:

            col1, col2 = st.columns([4, 1])

            with col1:

                st.write("✅", skill)

            with col2:

                if st.button(
                    "Remove",
                    key="remove_" + skill
                ):

                    execute_query(
                        """
                        DELETE FROM skills
                        WHERE user_id=? AND skill=?
                        """,
                        (user_id, skill)
                    )

                    st.rerun()

    else:

        st.info(
            "No skills added yet."
        )


# =====================================================
# MACHINE LEARNING CAREER PREDICTOR
# =====================================================

def career_predictor():

    st.title("🤖 AI Career Predictor")

    st.write(
        "Select your skills. The ML model will suggest a suitable career path."
    )

    skill_list = [
        "Python",
        "Java",
        "C++",
        "SQL",
        "Machine Learning",
        "Deep Learning",
        "Data Science",
        "Artificial Intelligence",
        "HTML",
        "CSS",
        "JavaScript",
        "React",
        "Communication",
        "Problem Solving",
        "Excel",
        "Power BI",
        "Statistics",
        "Pandas"
    ]

    selected_skills = st.multiselect(
        "Choose Your Skills",
        skill_list,
        default=[
            s for s in get_skills()
            if s in skill_list
        ]
    )

    if st.button("Predict My Career"):

        if not selected_skills:

            st.warning(
                "Select at least one skill."
            )

            return

        training_data = [

            ["Python", "Machine Learning", "Deep Learning", "Statistics"],

            ["Python", "Data Science", "SQL", "Pandas"],

            ["HTML", "CSS", "JavaScript", "React"],

            ["Java", "SQL", "Problem Solving"],

            ["Python", "Artificial Intelligence", "C++"],

            ["Excel", "Power BI", "SQL", "Statistics"],

            ["Python", "Machine Learning", "SQL"],

            ["HTML", "CSS", "JavaScript"],

            ["Java", "Problem Solving", "SQL"],

            ["Python", "Pandas", "Statistics", "Data Science"]

        ]

        labels = [

            "Machine Learning Engineer",

            "Data Scientist",

            "Web Developer",

            "Software Engineer",

            "AI Engineer",

            "Data Analyst",

            "Machine Learning Engineer",

            "Web Developer",

            "Software Engineer",

            "Data Scientist"

        ]

        mlb = MultiLabelBinarizer(
            classes=skill_list
        )

        X = mlb.fit_transform(
            training_data
        )

        y = labels

        model = DecisionTreeClassifier(
            random_state=42
        )

        model.fit(X, y)

        user_input = mlb.transform(
            [selected_skills]
        )

        prediction = model.predict(
            user_input
        )[0]

        st.success(
            "Career Prediction Completed!"
        )

        st.markdown(f"""
        <div class="welcome">

            <h2>🎯 Recommended Career</h2>

            <h1>{prediction}</h1>

            <p>Your selected skills were analyzed by a Decision Tree ML model.</p>

        </div>
        """, unsafe_allow_html=True)

        career_skills = {

            "Machine Learning Engineer": [
                "Python",
                "Machine Learning",
                "Deep Learning",
                "Statistics",
                "SQL"
            ],

            "Data Scientist": [
                "Python",
                "Data Science",
                "Pandas",
                "Statistics",
                "SQL"
            ],

            "Web Developer": [
                "HTML",
                "CSS",
                "JavaScript",
                "React"
            ],

            "Software Engineer": [
                "Java",
                "SQL",
                "Problem Solving"
            ],

            "AI Engineer": [
                "Python",
                "Artificial Intelligence",
                "Machine Learning",
                "Deep Learning"
            ],

            "Data Analyst": [
                "Excel",
                "Power BI",
                "SQL",
                "Statistics"
            ]

        }

        required = career_skills.get(
            prediction,
            []
        )

        missing = [
            s for s in required
            if s not in selected_skills
        ]

        st.subheader("Skill Gap Analysis")

        if missing:

            st.warning(
                "Skills to improve:"
            )

            for skill in missing:

                st.write("📌", skill)

        else:

            st.success(
                "You have all listed skills for this sample career profile!"
            )

        st.caption(
            "Note: This is an educational ML prototype trained on a small sample dataset. "
            "It is not a validated career assessment."
        )


# =====================================================
# RESUME ANALYZER
# =====================================================

def resume_analyzer():

    st.title("📄 AI Resume Analyzer")

    uploaded_file = st.file_uploader(
        "Upload Your Resume (PDF)",
        type=["pdf"]
    )

    keywords = [
        "python",
        "machine learning",
        "deep learning",
        "artificial intelligence",
        "data science",
        "sql",
        "communication",
        "project",
        "teamwork",
        "problem solving",
        "pandas",
        "numpy",
        "scikit-learn",
        "education",
        "experience",
        "skills"
    ]

    if uploaded_file:

        try:

            reader = PdfReader(
                uploaded_file
            )

            text_content = ""

            for page in reader.pages:

                text_content += (
                    page.extract_text() or ""
                )

            text_lower = text_content.lower()

            matched = [
                word for word in keywords
                if word in text_lower
            ]

            missing = [
                word for word in keywords
                if word not in text_lower
            ]

            score = int(
                (len(matched) / len(keywords)) * 100
            )

            st.success(
                "Resume analyzed successfully!"
            )

            a, b = st.columns(2)

            with a:

                st.metric(
                    "Keyword Coverage",
                    f"{score}%"
                )

            with b:

                st.metric(
                    "Matched Keywords",
                    f"{len(matched)}/{len(keywords)}"
                )

            st.progress(
                score / 100
            )

            st.subheader("✅ Found Keywords")

            st.write(
                ", ".join(matched)
                if matched
                else "No matching keywords found."
            )

            st.subheader(
                "📌 Suggested Keywords to Review"
            )

            st.write(
                ", ".join(missing)
                if missing
                else "All sample keywords found."
            )

            execute_query(
                """
                INSERT INTO resumes(
                    user_id, filename, score, date
                )
                VALUES(?,?,?,?)
                """,
                (
                    get_user(),
                    uploaded_file.name,
                    score,
                    datetime.now().strftime("%d-%m-%Y")
                )
            )

            st.caption(
                "This score measures keyword coverage only. "
                "It is not a professional ATS score or a guarantee of selection."
            )

        except Exception as e:

            st.error(
                f"Unable to read this PDF: {e}"
            )


# =====================================================
# INTERACTIVE LEARNING ROADMAP
# =====================================================

def learning_roadmap():

    st.title("🗺️ SkillBridge AI Learning Roadmap")

    st.write(
        "Learn step by step, practice Python and complete all nine topics."
    )

    user_id = get_user()

    completed, total, percentage = (
        get_roadmap_progress()
    )

    st.subheader("Your Overall Learning Progress")

    st.progress(
        percentage / 100
    )

    a, b, c = st.columns(3)

    a.metric(
        "Completed Lessons",
        completed
    )

    b.metric(
        "Total Lessons",
        total
    )

    c.metric(
        "Progress",
        f"{percentage}%"
    )

    st.divider()

    for topic, lessons in ROADMAP.items():

        with st.expander(
            f"📚 {topic}",
            expanded=(topic == "1. Python Programming")
        ):

            for index, lesson in enumerate(
                lessons,
                start=1
            ):

                st.markdown(
                    f"### Lesson {index}: {lesson['title']}"
                )

                st.write(
                    lesson["content"]
                )

                st.markdown("#### 💻 Python Code")

                st.code(
                    lesson["code"],
                    language="python"
                )

                st.markdown("#### 📌 Expected Output")

                st.code(
                    lesson["output"]
                )

                st.markdown("#### ✍️ Practice Task")

                st.info(
                    lesson["practice"]
                )

                task = lesson["title"]

                old = fetch_all(
                    """
                    SELECT completed
                    FROM progress
                    WHERE user_id=? AND roadmap=?
                    """,
                    (user_id, task)
                )

                checked = (
                    bool(old[0][0])
                    if old else False
                )

                new_value = st.checkbox(
                    "Mark this lesson as completed",
                    value=checked,
                    key="lesson_" + task
                )

                if new_value != checked:

                    execute_query(
                        """
                        INSERT INTO progress(
                            user_id, roadmap, completed
                        )
                        VALUES(?,?,?)

                        ON CONFLICT(user_id, roadmap)
                        DO UPDATE SET
                            completed=excluded.completed
                        """,
                        (
                            user_id,
                            task,
                            int(new_value)
                        )
                    )

                    st.rerun()

                st.divider()

    completed, total, percentage = (
        get_roadmap_progress()
    )

    st.subheader("Final Learning Progress")

    st.progress(
        percentage / 100
    )

    st.metric(
        "Completed Lessons",
        f"{completed}/{total}"
    )

    if percentage == 100:

        st.success(
            "🎉 Congratulations! You completed all nine learning topics."
        )

        st.info(
            "Your certificate is unlocked in My Certificate."
        )


# =====================================================
# MY PROGRESS
# =====================================================

def my_progress():

    st.title("📊 My Progress")

    user_id = get_user()

    skills = get_skills()

    tasks = roadmap_tasks()

    roadmap = fetch_all(
        """
        SELECT roadmap, completed
        FROM progress
        WHERE user_id=?
        """,
        (user_id,)
    )

    roadmap = [
        row for row in roadmap
        if row[0] in tasks
    ]

    resume_data = fetch_all(
        """
        SELECT filename, score, date
        FROM resumes
        WHERE user_id=?
        ORDER BY id DESC
        """,
        (user_id,)
    )

    st.subheader("My Skills")

    if skills:

        st.write(
            ", ".join(skills)
        )

    else:

        st.info(
            "No skills added."
        )

    st.subheader("Learning Roadmap Activity")

    if roadmap:

        df = pd.DataFrame(
            roadmap,
            columns=[
                "Learning Task",
                "Completed"
            ]
        )

        df["Status"] = df["Completed"].map({
            1: "Completed",
            0: "Pending"
        })

        st.dataframe(
            df[["Learning Task", "Status"]],
            use_container_width=True
        )

    else:

        st.info(
            "No roadmap activity yet."
        )

    completed, total, percentage = (
        get_roadmap_progress()
    )

    st.subheader("Overall Learning Progress")

    st.progress(
        percentage / 100
    )

    st.metric(
        "Completion",
        f"{completed}/{total} ({percentage}%)"
    )

    st.subheader("Resume History")

    if resume_data:

        df = pd.DataFrame(
            resume_data,
            columns=[
                "Resume",
                "Keyword Coverage",
                "Date"
            ]
        )

        st.dataframe(
            df,
            use_container_width=True
        )

    else:

        st.info(
            "No resumes analyzed yet."
        )


# =====================================================
# CERTIFICATE DATABASE
# =====================================================

def roadmap_is_complete():

    completed, total, percentage = (
        get_roadmap_progress()
    )

    return completed == total


def get_certificate():

    user_id = get_user()

    existing = fetch_all(
        """
        SELECT certificate_id, issue_date
        FROM certificates
        WHERE user_id=?
        """,
        (user_id,)
    )

    if existing:

        return existing[0]

    certificate_id = (
        "SBAI-" +
        uuid.uuid4().hex[:10].upper()
    )

    issue_date = datetime.now().strftime(
        "%d %B %Y"
    )

    execute_query(
        """
        INSERT INTO certificates(
            user_id,
            certificate_id,
            issue_date
        )
        VALUES(?,?,?)
        """,
        (
            user_id,
            certificate_id,
            issue_date
        )
    )

    return certificate_id, issue_date


# =====================================================
# PROFESSIONAL PDF CERTIFICATE
# =====================================================

def create_certificate_pdf(
    name,
    goal,
    college,
    certificate_id,
    issue_date
):

    buffer = io.BytesIO()

    page = landscape(A4)

    width, height = page

    pdf = canvas.Canvas(
        buffer,
        pagesize=page
    )

    navy = HexColor("#10264A")

    purple = HexColor("#563A9C")

    gold = HexColor("#C69B43")

    # Background

    pdf.setFillColor(
        HexColor("#F7F8FC")
    )

    pdf.rect(
        0,
        0,
        width,
        height,
        fill=1,
        stroke=0
    )

    # Outer border

    pdf.setStrokeColor(navy)

    pdf.setLineWidth(8)

    pdf.rect(
        20,
        20,
        width - 40,
        height - 40
    )

    # Inner border

    pdf.setStrokeColor(gold)

    pdf.setLineWidth(2)

    pdf.rect(
        32,
        32,
        width - 64,
        height - 64
    )

    # Header

    pdf.setFillColor(navy)

    pdf.setFont(
        "Helvetica-Bold",
        16
    )

    pdf.drawCentredString(
        width / 2,
        height - 85,
        "SKILLBRIDGE AI"
    )

    # Certificate title

    pdf.setFillColor(purple)

    pdf.setFont(
        "Helvetica-Bold",
        30
    )

    pdf.drawCentredString(
        width / 2,
        height - 135,
        "CERTIFICATE OF COMPLETION"
    )

    # Presented to

    pdf.setFillColor(
        HexColor("#333333")
    )

    pdf.setFont(
        "Helvetica",
        15
    )

    pdf.drawCentredString(
        width / 2,
        height - 185,
        "This certificate is proudly presented to"
    )

    # Student name

    pdf.setFillColor(navy)

    pdf.setFont(
        "Helvetica-Bold",
        30
    )

    pdf.drawCentredString(
        width / 2,
        height - 235,
        name
    )

    # Divider

    pdf.setStrokeColor(gold)

    pdf.setLineWidth(1.5)

    pdf.line(
        150,
        height - 250,
        width - 150,
        height - 250
    )

    # Completion text

    pdf.setFillColor(
        HexColor("#333333")
    )

    pdf.setFont(
        "Helvetica",
        14
    )

    pdf.drawCentredString(
        width / 2,
        height - 290,
        "For successfully completing the SkillBridge AI learning roadmap."
    )

    # Career goal

    pdf.setFillColor(purple)

    pdf.setFont(
        "Helvetica-Bold",
        18
    )

    pdf.drawCentredString(
        width / 2,
        height - 330,
        "Career Goal: " + (goal if goal else "Career Development")
    )

    # College

    pdf.setFillColor(
        HexColor("#333333")
    )

    pdf.setFont(
        "Helvetica",
        12
    )

    pdf.drawCentredString(
        width / 2,
        height - 365,
        "College: " + (college if college else "Not Provided")
    )

    # Certificate ID

    pdf.setFont(
        "Helvetica",
        11
    )

    pdf.drawString(
        75,
        85,
        "Certificate ID: " + certificate_id
    )

    pdf.drawString(
        75,
        65,
        "Issue Date: " + issue_date
    )

    # Signature

    pdf.setFont(
        "Helvetica-Bold",
        12
    )

    pdf.drawRightString(
        width - 75,
        85,
        "SKILLBRIDGE AI"
    )

    # Disclaimer

    pdf.setFont(
        "Helvetica",
        8
    )

    pdf.drawCentredString(
        width / 2,
        45,
        "Platform-issued learning completion certificate. Not an accredited degree or university qualification."
    )

    pdf.save()

    buffer.seek(0)

    return buffer


# =====================================================
# MY CERTIFICATE
# =====================================================

def certificate_page():

    st.title("🏆 My Certificate")

    completed, total, percentage = (
        get_roadmap_progress()
    )

    st.subheader(
        "Learning Roadmap Completion"
    )

    st.progress(
        percentage / 100
    )

    st.metric(
        "Completion",
        f"{percentage}%"
    )

    if completed < total:

        st.warning(
            "Certificate is locked. Complete all 18 learning lessons to unlock it."
        )

        st.info(
            f"You have completed {completed} out of {total} lessons."
        )

        return

    st.success(
        "🎉 Certificate Unlocked!"
    )

    profile = fetch_all(
        """
        SELECT college, goal
        FROM profiles
        WHERE user_id=?
        """,
        (get_user(),)
    )

    college = (
        profile[0][0]
        if profile else ""
    )

    goal = (
        profile[0][1]
        if profile else ""
    )

    certificate_id, issue_date = get_certificate()

    st.markdown("""
    <div class="welcome">

        <h2>🏆 Congratulations!</h2>

        <h3>Your SkillBridge AI Certificate is Ready</h3>

    </div>
    """, unsafe_allow_html=True)

    st.write(
        "Student:",
        st.session_state.user_name
    )

    st.write(
        "Career Goal:",
        goal or "Career Development"
    )

    st.write(
        "Certificate ID:",
        certificate_id
    )

    st.write(
        "Issue Date:",
        issue_date
    )

    pdf_file = create_certificate_pdf(
        st.session_state.user_name,
        goal,
        college,
        certificate_id,
        issue_date
    )

    st.download_button(
        label="📥 Download Certificate PDF",
        data=pdf_file,
        file_name="SkillBridge_AI_Certificate.pdf",
        mime="application/pdf",
        use_container_width=True
    )


# =====================================================
# MAIN APPLICATION / NAVIGATION
# =====================================================

if not st.session_state.logged_in:

    login_page()

else:

    if st.session_state.show_welcome:

        welcome_screen()

    else:

        with st.sidebar:

            st.markdown(
                "# 🚀 SkillBridge AI"
            )

            st.write(
                "Welcome,",
                st.session_state.user_name
            )

            st.divider()

            menu = st.radio(
                "Navigation",
                [
                    "Dashboard",
                    "My Profile",
                    "Skill Analyzer",
                    "Career Predictor",
                    "Resume Analyzer",
                    "Learning Roadmap",
                    "My Progress",
                    "My Certificate"
                ],
                key="main_menu_navigation"
            )

            st.divider()

            if st.button(
                "🚪 Logout",
                use_container_width=True
            ):

                st.session_state.logged_in = False

                st.session_state.user_id = None

                st.session_state.user_name = ""

                st.session_state.show_welcome = False

                st.rerun()

        if menu == "Dashboard":

            dashboard()

        elif menu == "My Profile":

            profile_page()

        elif menu == "Skill Analyzer":

            skill_analyzer()

        elif menu == "Career Predictor":

            career_predictor()

        elif menu == "Resume Analyzer":

            resume_analyzer()

        elif menu == "Learning Roadmap":

            learning_roadmap()

        elif menu == "My Progress":

            my_progress()

        elif menu == "My Certificate":

            certificate_page()