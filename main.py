import flask
import sqlite3
from pathlib import Path
app = flask.Flask(__name__)
app.secret_key = "replace-this-with-a-random-secret"
DB_PATH = Path(__file__).with_name("students.db")
def get_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection
def initialise_database():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                course TEXT NOT NULL,
                year TEXT NOT NULL
            )
        """)
@app.route("/")
def index():
    search = flask.request.args.get("search", "").strip()
    with get_db() as db:
        if search:
            pattern = f"%{search}%"
            students = db.execute("""
                SELECT * FROM students
                WHERE name LIKE ? OR email LIKE ? OR course LIKE ?
                ORDER BY id DESC
            """, (pattern, pattern, pattern)).fetchall()
        else:
            students = db.execute(
                "SELECT * FROM students ORDER BY id DESC"
            ).fetchall()
    return flask.render_template("index.html", students=students, search=search)
@app.route("/add", methods=["GET", "POST"])
def add_student():
    if flask.request.method == "POST":
        name = flask.request.form["name"].strip()
        email = flask.request.form["email"].strip()
        course = flask.request.form["course"].strip()
        year = flask.request.form["year"].strip()
        if not all([name, email, course, year]):
            flask.flash("Please fill in every field.")
            return flask.redirect(flask.url_for("add_student"))
        try:
            with get_db() as db:
                db.execute("""
                    INSERT INTO students (name, email, course, year)
                    VALUES (?, ?, ?, ?)
                """, (name, email, course, year))
            flask.flash("Student added successfully.")
            return flask.redirect(flask.url_for("index"))
        except sqlite3.IntegrityError:
            flask.flash("That email address is already registered.")
            return flask.redirect(flask.url_for("add_student"))
    return flask.render_template("form.html", student=None)
@app.route("/edit/<int:student_id>", methods=["GET", "POST"])
def edit_student(student_id):
    with get_db() as db:
        student = db.execute(
            "SELECT * FROM students WHERE id = ?", (student_id,)
        ).fetchone()
    if student is None:
        flask.flash("Student not found.")
        return flask.redirect(flask.url_for("index"))
    if flask.request.method == "POST":
        values = (
            flask.request.form["name"].strip(),
            flask.request.form["email"].strip(),
            flask.request.form["course"].strip(),
            flask.request.form["year"].strip(),
            student_id
        )
        try:
            with get_db() as db:
                db.execute("""
                    UPDATE students
                    SET name = ?, email = ?, course = ?, year = ?
                    WHERE id = ?
                """, values)
            flask.flash("Student updated successfully.")
            return flask.redirect(flask.url_for("index"))
        except sqlite3.IntegrityError:
            flask.flash("That email address is already used by another student.")
    return flask.render_template("form.html", student=student)
@app.route("/delete/<int:student_id>", methods=["POST"])
def delete_student(student_id):
    with get_db() as db:
        db.execute("DELETE FROM students WHERE id = ?", (student_id,))
    flask.flash("Student deleted.")
    return flask.redirect(flask.url_for("index"))
if __name__ == "__main__":
    initialise_database()
    app.run(debug=True)