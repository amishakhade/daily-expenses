from datetime import date
from functools import wraps

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash
)

from werkzeug.security import generate_password_hash,check_password_hash
from app.database import get_connection


main = Blueprint("main", __name__)

def login_required(view_function):
    @wraps(view_function)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "error")
            return redirect(url_for("main.login"))

        return view_function(*args, **kwargs)

    return wrapped_view
@main.route("/")
@login_required
def dashboard():
    user_id = session["user_id"]

    connection = get_connection()

    total_result = connection.execute(
        """
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM expenses
        WHERE user_id = ?
        """,
        (user_id,)
    ).fetchone()

    monthly_result = connection.execute(
        """
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM expenses
        WHERE user_id = ?
        AND substr(expense_date, 1, 7) = strftime('%Y-%m', 'now')
        """,
        (user_id,)
    ).fetchone()

    transaction_result = connection.execute(
        """
        SELECT COUNT(*) AS count
        FROM expenses
        WHERE user_id = ?
        """,
        (user_id,)
    ).fetchone()

    recent_expenses = connection.execute(
        """
        SELECT *
        FROM expenses
        WHERE user_id = ?
        ORDER BY expense_date DESC, id DESC
        LIMIT 5
        """,
        (user_id,)
    ).fetchall()

    connection.close()

    return render_template(
        "dashboard.html",
        total=total_result["total"],
        monthly_total=monthly_result["total"],
        transaction_count=transaction_result["count"],
        recent_expenses=recent_expenses
    )
@main.route("/expenses/add", methods=["GET", "POST"])
@login_required
def add_expense():
    if request.method == "POST":
        title = request.form["title"]
        amount = request.form["amount"]
        category = request.form["category"]
        expense_date = request.form["expense_date"]
        description = request.form.get("description", "")

        connection = get_connection()

        connection.execute(
            """
            INSERT INTO expenses
            (user_id, title, amount, category, expense_date, description)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                session["user_id"],
                title,
                amount,
                category,
                expense_date,
                description
            )
        )
        connection.commit()
        connection.close()

        return redirect(url_for("main.dashboard"))

    return render_template("add_expense.html")


@main.route("/expenses")
@login_required
def expense_history():
    user_id = session["user_id"]

    connection = get_connection()

    expenses = connection.execute(
        """
        SELECT *
        FROM expenses
        WHERE user_id = ?
        ORDER BY expense_date DESC, id DESC
        """,
        (user_id,)
    ).fetchall()

    connection.close()

    return render_template(
        "expense_history.html",
        expenses=expenses
    )
@main.route("/expenses/delete/<int:expense_id>")
@login_required
def delete_expense(expense_id):
    connection = get_connection()

    connection.execute(
        "DELETE FROM expenses WHERE id = ?",
        (expense_id,)
    )

    connection.commit()
    connection.close()

    return redirect(url_for("main.expense_history"))


@main.route("/reports")
@login_required
def reports():
    user_id = session["user_id"]

    connection = get_connection()

    total_result = connection.execute(
        """
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM expenses
        WHERE user_id = ?
        """,
        (user_id,)
    ).fetchone()

    category_reports = connection.execute(
        """
        SELECT category, SUM(amount) AS total
        FROM expenses
        WHERE user_id = ?
        GROUP BY category
        ORDER BY total DESC
        """,
        (user_id,)
    ).fetchall()

    connection.close()

    return render_template(
        "reports.html",
        total=total_result["total"],
        category_reports=category_reports
    )
@main.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        connection = get_connection()

        user = connection.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        connection.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            return redirect(url_for("main.dashboard"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


@main.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("main.register"))

        connection = get_connection()

        existing_user = connection.execute(
            "SELECT id FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        if existing_user:
            connection.close()
            flash("Email is already registered.", "error")
            return redirect(url_for("main.register"))

        hashed_password = generate_password_hash(password)

        connection.execute(
            """
            INSERT INTO users (name, email, password)
            VALUES (?, ?, ?)
            """,
            (name, email, hashed_password)
        )

        connection.commit()
        connection.close()

        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("main.login"))

    return render_template("register.html")
@main.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("main.login"))