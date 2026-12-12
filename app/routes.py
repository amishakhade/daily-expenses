from datetime import date

from flask import Blueprint, render_template, request, redirect, url_for

from app.database import get_connection


main = Blueprint("main", __name__)


@main.route("/")
def dashboard():
    connection = get_connection()

    total_result = connection.execute(
        """
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM expenses
        """
    ).fetchone()

    monthly_result = connection.execute(
        """
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM expenses
        WHERE substr(expense_date, 1, 7) = ?
        """,
        (date.today().strftime("%Y-%m"),)
    ).fetchone()

    transaction_result = connection.execute(
        """
        SELECT COUNT(*) AS count
        FROM expenses
        """
    ).fetchone()

    recent_expenses = connection.execute(
        """
        SELECT *
        FROM expenses
        ORDER BY expense_date DESC, id DESC
        LIMIT 5
        """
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
            (title, amount, category, expense_date, description)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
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
def expense_history():
    connection = get_connection()

    expenses = connection.execute(
        """
        SELECT *
        FROM expenses
        ORDER BY expense_date DESC, id DESC
        """
    ).fetchall()

    connection.close()

    return render_template(
        "expense_history.html",
        expenses=expenses
    )


@main.route("/expenses/delete/<int:expense_id>")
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
def reports():
    connection = get_connection()

    total_result = connection.execute(
        """
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM expenses
        """
    ).fetchone()

    category_reports = connection.execute(
        """
        SELECT category, SUM(amount) AS total
        FROM expenses
        GROUP BY category
        ORDER BY total DESC
        """
    ).fetchall()

    connection.close()

    return render_template(
        "reports.html",
        total=total_result["total"],
        category_reports=category_reports
    )