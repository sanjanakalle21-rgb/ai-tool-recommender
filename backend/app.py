from flask import Flask, render_template, request, redirect, session
from recommender import recommend_tools
from db_config import get_connection
from werkzeug.security import generate_password_hash, check_password_hash
import pandas as pd

app = Flask(
    __name__,
    template_folder="../frontend/templates",
    static_folder="../frontend/static"
)

app.secret_key = "super_secret_key"

# ---------------- HOME ----------------
@app.route("/")
def home():
    if "user" not in session:
        return redirect("/login")
    return render_template("index.html")

# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET","POST"])
def register():

    if request.method == "POST":
        user = request.form["username"]
        password = request.form["password"]
        hashed_password = generate_password_hash(password)

        conn = get_connection()
        cur = conn.cursor()

        cur.execute(
            "INSERT INTO users(username,password) VALUES(%s,%s)",
            (user, hashed_password)
        )

        conn.commit()
        conn.close()

        return redirect("/login")

    return render_template("register.html")

# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET","POST"])
def login():

    if request.method == "POST":
        user = request.form["username"]
        pwd = request.form["password"]

        conn = get_connection()
        cur = conn.cursor(dictionary=True)

        cur.execute(
            "SELECT * FROM users WHERE username=%s",
            (user,)
        )

        result = cur.fetchone()
        conn.close()

        if result and check_password_hash(result["password"], pwd):
            session["user"] = result["username"]
            session["role"] = result["role"]
            return redirect("/")
        else:
            return "Invalid Login"

    return render_template("login.html")

# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# ---------------- RECOMMEND ----------------
@app.route("/recommend", methods=["POST"])
def recommend():

    profession = request.form["profession"]
    task = request.form["task"]
    skill = request.form["skill"]
    budget = request.form["budget"]

    results = recommend_tools(profession, task, skill, budget)

    conn = get_connection()
    cur = conn.cursor()

    for _, row in results.iterrows():
        cur.execute("""
            INSERT INTO history
            (username, profession, task, tool_name)
            VALUES (%s,%s,%s,%s)
        """, (
            session["user"],
            profession,
            task,
            row["name"]
        ))

    conn.commit()
    conn.close()

    return render_template("results.html", tools=results.to_dict("records"))

# ---------------- HISTORY ----------------
@app.route("/history")
def history():
    conn = get_connection()
    df = pd.read_sql(
        "SELECT * FROM history WHERE username=%s",
        conn,
        params=[session["user"]]
    )
    conn.close()
    return render_template("history.html", data=df.to_dict("records"))

# ---------------- ADMIN ----------------
@app.route("/admin")
def admin():
    if session.get("role") != "admin":
        return redirect("/")
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM tools", conn)
    conn.close()
    return render_template("admin.html", tools=df.to_dict("records"))

@app.route("/add_tool", methods=["POST"])
def add_tool():
    if session.get("role") != "admin":
        return redirect("/")

    name = request.form["name"]
    profession = request.form["profession"]
    tasks = request.form["tasks"]
    skill = request.form["skill"]
    pricing = request.form["pricing"]
    url = request.form["url"]
    category = request.form["category"]
    rating = request.form["rating"]

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO tools
        (name, profession, tasks, skill, pricing, url, category, rating)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    """,(name,profession,tasks,skill,pricing,url,category,rating))

    conn.commit()
    conn.close()

    return redirect("/admin")

# ---------------- ANALYTICS ----------------
@app.route("/analytics")
def analytics():
    if session.get("role") != "admin":
        return redirect("/")

    conn = get_connection()

    total_users = pd.read_sql("SELECT COUNT(*) as count FROM users", conn)["count"][0]
    total_tools = pd.read_sql("SELECT COUNT(*) as count FROM tools", conn)["count"][0]

    most_used = pd.read_sql("""
        SELECT tool_name, COUNT(*) as count
        FROM history
        GROUP BY tool_name
        ORDER BY count DESC
        LIMIT 5
    """, conn)

    conn.close()

    return render_template(
        "analytics.html",
        users=total_users,
        tools=total_tools,
        most_used=most_used.to_dict("records")
    )

if __name__ == "__main__":
    app.run(debug=True)