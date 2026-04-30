import os
from dotenv import load_dotenv
load_dotenv()
from flask import Flask, render_template, request, redirect, url_for, flash
from db import get_db, release_db



app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key")



def query(sql, params=(), fetchone=False, fetchall=False, commit=False):
    conn, is_pool = get_db()
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        result = None
        if fetchone:
            result = cur.fetchone()
        elif fetchall:
            result = cur.fetchall()
        if commit:
            conn.commit()
        return result
    finally:
        release_db(conn, is_pool)


@app.route("/")
def index():
    return redirect(url_for("books"))


# Books



@app.route("/books")
def books():

    rows = query(
        "SELECT book_id, title, author, genre, year, copies FROM books ORDER BY title",
        fetchall=True,
    )
    edit_id = request.args.get("edit")
    edit_book = None
    if edit_id:

        edit_book = query(
            "SELECT book_id, title, author, genre, year, copies FROM books WHERE book_id = %s",
            (edit_id,),
            fetchone=True,
        )
    return render_template("books.html", books=rows, edit_book=edit_book)




@app.route("/books/add", methods=["POST"])
def add_book():
    title  = request.form["title"].strip()
    author = request.form["author"].strip()
    genre  = request.form.get("genre", "").strip() or None
    year   = request.form.get("year", "").strip() or None
    copies = request.form.get("copies", "1").strip() or 1

    query(
        "INSERT INTO books (title, author, genre, year, copies) VALUES (%s, %s, %s, %s, %s)",
        (title, author, genre, year, copies),
        commit=True,
    )
    flash("Book added successfully.", "success")
    return redirect(url_for("books"))




@app.route("/books/edit/<int:book_id>", methods=["POST"])
def edit_book(book_id):
    title  = request.form["title"].strip()
    author = request.form["author"].strip()
    genre  = request.form.get("genre", "").strip() or None
    year   = request.form.get("year", "").strip() or None
    copies = request.form.get("copies", "1").strip() or 1

    query(
        "UPDATE books SET title=%s, author=%s, genre=%s, year=%s, copies=%s WHERE book_id=%s",
        (title, author, genre, year, copies, book_id),
        commit=True,
    )
    flash("Book updated successfully.", "success")
    return redirect(url_for("books"))




@app.route("/books/delete/<int:book_id>", methods=["POST"])
def delete_book(book_id):

    query(
        "DELETE FROM books WHERE book_id = %s",
        (book_id,),
        commit=True,
    )
    flash("Book deleted.", "info")
    return redirect(url_for("books"))





# Checkout Report

@app.route("/report")
def report():

    genre_rows = query(
        "SELECT DISTINCT genre FROM books WHERE genre IS NOT NULL ORDER BY genre",
        fetchall=True,
    )
    genres = [r[0] for r in genre_rows]

    selected_genre = request.args.get("genre", "")
    min_year = request.args.get("min_year", "")
    max_year = request.args.get("max_year", "")
    status = request.args.get("status", "all")

    conditions = []
    params = []

    if selected_genre:
        conditions.append("b.genre = %s")
        params.append(selected_genre)
    if min_year:
        conditions.append("b.year >= %s")
        params.append(int(min_year))
    if max_year:
        conditions.append("b.year <= %s")
        params.append(int(max_year))
    if status == "checked_out":
        conditions.append("c.return_date IS NULL")
    elif status == "returned":
        conditions.append("c.return_date IS NOT NULL")

    where_clause = ("WHERE " + " AND ".join(conditions)) if conditions else ""

    sql = f"""
        SELECT b.title, b.author, m.name, c.checkout_date, c.return_date
        FROM checkouts c
        JOIN books b ON c.book_id = b.book_id
        JOIN members m ON c.member_id = m.member_id
        {where_clause}
        ORDER BY c.checkout_date DESC
    """

    results = query(sql, tuple(params), fetchall=True)

    return render_template(
        "report.html",
        genres=genres,
        results=results,
        selected_genre=selected_genre,
        min_year=min_year,
        max_year=max_year,
        status=status,
    )

if __name__ == "__main__":
    app.run(debug=True)
