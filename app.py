from flask import Flask, render_template, request, redirect, session
from werkzeug.security import generate_password_hash, check_password_hash
from getpass import getpass
import mysql.connector
import secrets

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)

db_password = getpass("Enter MySQL password: ")

def get_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password=db_password,
        database="smart_inventory"
    )

# Create initial manager account
def setup_manager():
    db = get_db()
    cursor = db.cursor()

    cursor.execute(
        "SELECT user_id FROM users WHERE email = %s",
        ("manager@inventory.local",)
    )

    if not cursor.fetchone():
        password = getpass("Create manager login password: ")

        while len(password) < 8:
            password = getpass("Use at least 8 characters: ")

        cursor.execute(
            """INSERT INTO users
            (full_name, email, password_hash, role)
            VALUES (%s, %s, %s, %s)""",
            ("Fardin", "manager@inventory.local",
             generate_password_hash(password), "Manager")
        )
        db.commit()

    cursor.close()
    db.close()


@app.route("/", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        email = request.form["email"].strip()
        password = request.form["password"]

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM users WHERE email = %s",
            (email,)
        )

        user = cursor.fetchone()
        cursor.close()
        db.close()

        if user and check_password_hash(
            user["password_hash"], password
        ):
            session.clear()
            session["user"] = user["full_name"]
            session["role"] = user["role"]
            return redirect("/dashboard")

        error = "Incorrect email or password."

    return render_template("login.html", error=error)


@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT p.*, c.category_name
        FROM products p
        JOIN categories c
        ON p.category_id = c.category_id
        ORDER BY p.product_id
    """)

    products = cursor.fetchall()

    cursor.execute("SELECT COUNT(*) AS total FROM categories")
    categories = cursor.fetchone()["total"]

    cursor.close()
    db.close()

    low_stock = sum(
        p["quantity"] <= p["minimum_stock"]
        for p in products
    )

    total_value = sum(
        p["quantity"] * p["unit_price"]
        for p in products
    )

    return render_template(
        "dashboard.html",
        products=products,
        total=len(products),
        low_stock=low_stock,
        categories=categories,
        total_value=total_value
    )


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect("/")


if __name__ == "__main__":
    setup_manager()
    app.run(host="127.0.0.1", port=5000)