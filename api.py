import math
from datetime import date
from flask import Flask, jsonify, request
from database import connect, init_db

def validate(data):
    """Return (clean_values, error_message)."""
    if not isinstance(data, dict):
        return None, "A JSON object is required"
    text = {}
    for field in ("donor_name", "cause"):
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            return None, f"{field} is required"
        if len(value.strip()) > 100:
            return None, f"{field} must be at most 100 characters"
        text[field] = value.strip()
    try:
        day = date.fromisoformat(data.get("donation_date"))
    except (TypeError, ValueError):
        return None, "donation_date must be a valid date (YYYY-MM-DD)"
    if day > date.today():
        return None, "donation_date cannot be in the future"
    amount = data.get("amount")
    if isinstance(amount, bool) or not isinstance(amount, (int, float)):
        return None, "amount must be a number"
    if not math.isfinite(amount) or not 0.01 <= amount <= 1e9:
        return None, "amount must be between 0.01 and 1,000,000,000"
    return (text["donor_name"], text["cause"], day.isoformat(), round(amount, 2)), None

def create_app(db_path="charity.db"):
    app = Flask(__name__)
    init_db(db_path)

    def query(sql, args=()):
        conn = connect(db_path)
        try:
            with conn:
                cur = conn.execute(sql, args)
                return [dict(r) for r in cur.fetchall()], cur.lastrowid, cur.rowcount
        finally:
            conn.close()

    def fetch(i):
        rows = query("SELECT * FROM donations WHERE donation_id=?", (i,))[0]
        return rows[0] if rows else None

    def not_found():
        return jsonify(error="Donation not found"), 404

    @app.post("/donations")
    def add():
        values, error = validate(request.get_json(silent=True))
        if error:
            return jsonify(error=error), 400
        new_id = query("INSERT INTO donations (donor_name,cause,donation_date,amount) VALUES (?,?,?,?)", values)[1]
        return jsonify(fetch(new_id)), 201

    @app.get("/donations")
    def view_all():
        return jsonify(query("SELECT * FROM donations ORDER BY donation_id")[0])

    @app.get("/donations/<int:i>")
    def view_one(i):
        row = fetch(i)
        return jsonify(row) if row else not_found()

    @app.put("/donations/<int:i>")
    def update(i):
        values, error = validate(request.get_json(silent=True))
        if error:
            return jsonify(error=error), 400
        changed = query("UPDATE donations SET donor_name=?,cause=?,donation_date=?,amount=? WHERE donation_id=?", (*values, i))[2]
        return jsonify(fetch(i)) if changed else not_found()

    @app.delete("/donations/<int:i>")
    def delete(i):
        changed = query("DELETE FROM donations WHERE donation_id=?", (i,))[2]
        return ("", 204) if changed else not_found()

    cause_sql = """SELECT MIN(cause) AS cause, ROUND(SUM(amount),2) AS total, COUNT(*) AS donations
                   FROM donations GROUP BY LOWER(cause) ORDER BY total DESC, cause"""

    @app.get("/stats/total")
    def total():
        return jsonify(query("SELECT ROUND(COALESCE(SUM(amount),0),2) AS total FROM donations")[0][0])

    @app.get("/stats/causes")
    def causes():
        return jsonify(query(cause_sql)[0])

    @app.get("/stats/top-cause")
    def top_cause():
        # Most supported = highest number of donations; ties broken by amount
        rows = query(cause_sql)[0]
        best = max(rows, key=lambda r: (r["donations"], r["total"]), default=None)
        return jsonify(top=best)

    return app

if __name__ == "__main__":
    create_app().run(port=5000)
