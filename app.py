from flask import Flask, request, jsonify, render_template
from database import get_connection, init_db
from google import genai
import os

app = Flask(__name__)

# ===============================
# Gemini API Setup
# ===============================
# Replace with your new API key
client = genai.Client(api_key="AIzaSyBj8_GAV5_zMnmtsLohf7t19thoItOHngw")


# ===============================
# Home Page
# ===============================
@app.route("/")
def index():
    return render_template("index.html")


# ===============================
# Get All Expenses
# ===============================
@app.route("/expenses", methods=["GET"])
def get_expenses():
    conn = get_connection()

    expenses = conn.execute(
        "SELECT * FROM expenses ORDER BY date DESC"
    ).fetchall()

    conn.close()

    return jsonify([dict(expense) for expense in expenses])


# ===============================
# Add Expense
# ===============================
@app.route("/expenses", methods=["POST"])
def add_expense():
    data = request.json

    conn = get_connection()

    conn.execute(
        "INSERT INTO expenses (amount, category, description) VALUES (?, ?, ?)",
        (
            data["amount"],
            data["category"],
            data["description"]
        )
    )

    conn.commit()
    conn.close()

    return jsonify({"message": "Expense added successfully!"})


# ===============================
# Delete Expense
# ===============================
@app.route("/expenses/<int:expense_id>", methods=["DELETE"])
def delete_expense(expense_id):
    conn = get_connection()

    conn.execute(
        "DELETE FROM expenses WHERE id = ?",
        (expense_id,)
    )

    conn.commit()
    conn.close()

    return jsonify({"message": "Expense deleted successfully!"})


# ===============================
# AI Insights
# ===============================
@app.route("/insights", methods=["GET"])
def get_insights():
    conn = get_connection()

    expenses = conn.execute(
        "SELECT * FROM expenses"
    ).fetchall()

    conn.close()

    if not expenses:
        return jsonify({
            "insight": "No expenses recorded yet. Add expenses to receive AI insights."
        })

    # Prepare summary
    summary = "\n".join([
        f"- {expense['date']}: {expense['category']} - ₹{expense['amount']} ({expense['description']})"
        for expense in expenses
    ])

    total = sum(expense["amount"] for expense in expenses)

    prompt = f"""
Here are my recent expenses.

Total Spending: ₹{total:.2f}

Expenses:
{summary}

Analyze and give:
1. Highest spending category
2. Any unhealthy spending habits
3. One practical saving tip

Keep response friendly and under 100 words.
"""

    try:
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt
        )

        insight = response.text

    except Exception as e:
        insight = f"AI service unavailable right now. Error: {str(e)}"

    return jsonify({"insight": insight})


# ===============================
# Main
# ===============================
if __name__ == "__main__":
    init_db()
    app.run(debug=True)
