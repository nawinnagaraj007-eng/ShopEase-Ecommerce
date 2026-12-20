
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db_connection, initialize_database

app = Flask(__name__)
app.secret_key = "change-this-to-a-random-secret-key"

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO users (name,email,password) VALUES (%s,%s,%s)",
                (name, email, password)
            )
            conn.commit()
            flash("Registration successful. Please login.")
            return redirect(url_for("login"))
        except Exception:
            conn.rollback()
            flash("Email already exists or registration failed.")
        finally:
            cursor.close()
            conn.close()

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]
            return redirect(url_for("admin") if user["role"] == "admin" else url_for("products"))

        flash("Invalid email or password.")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/products")
def products():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM products ORDER BY id DESC")
    items = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template("products.html", products=items)

@app.route("/add_to_cart/<int:product_id>")
def add_to_cart(product_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    cart = session.get("cart", {})
    key = str(product_id)
    cart[key] = cart.get(key, 0) + 1
    session["cart"] = cart
    flash("Product added to cart.")
    return redirect(url_for("products"))

@app.route("/cart")
def cart():
    if "user_id" not in session:
        return redirect(url_for("login"))

    cart_data = []
    total = 0

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    for product_id, quantity in session.get("cart", {}).items():
        cursor.execute("SELECT * FROM products WHERE id=%s", (int(product_id),))
        product = cursor.fetchone()

        if product:
            product["quantity"] = quantity
            product["subtotal"] = float(product["price"]) * quantity
            total += product["subtotal"]
            cart_data.append(product)

    cursor.close()
    conn.close()

    return render_template("cart.html", cart=cart_data, total=total)

@app.route("/remove/<int:product_id>")
def remove(product_id):
    cart = session.get("cart", {})
    cart.pop(str(product_id), None)
    session["cart"] = cart
    return redirect(url_for("cart"))

@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    if "user_id" not in session:
        return redirect(url_for("login"))

    cart_data = []
    total = 0

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    for pid, qty in session.get("cart", {}).items():
        cursor.execute("SELECT * FROM products WHERE id=%s", (int(pid),))
        product = cursor.fetchone()
        if product:
            product["quantity"] = qty
            total += float(product["price"]) * qty
            cart_data.append(product)

    if request.method == "POST" and cart_data:
        try:
            cursor.execute(
                "INSERT INTO orders (user_id,total) VALUES (%s,%s)",
                (session["user_id"], total)
            )
            order_id = cursor.lastrowid

            for product in cart_data:
                cursor.execute(
                    """INSERT INTO order_items
                    (order_id,product_id,quantity,price)
                    VALUES (%s,%s,%s,%s)""",
                    (order_id, product["id"], product["quantity"], product["price"])
                )

            conn.commit()
            session["cart"] = {}
            flash("Your order has been placed successfully!")
            return redirect(url_for("orders"))

        except Exception:
            conn.rollback()
            flash("Unable to place order. Please try again.")

    cursor.close()
    conn.close()

    return render_template("checkout.html", cart=cart_data, total=total)

@app.route("/orders")
def orders():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT * FROM orders WHERE user_id=%s ORDER BY created_at DESC",
        (session["user_id"],)
    )
    user_orders = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template("orders.html", orders=user_orders)

@app.route("/admin")
def admin():
    if session.get("role") != "admin":
        return redirect(url_for("home"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM products ORDER BY id DESC")
    items = cursor.fetchall()

    cursor.execute("SELECT * FROM orders ORDER BY created_at DESC")
    all_orders = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("admin.html", products=items, orders=all_orders)

@app.route("/admin/add", methods=["POST"])
def admin_add():
    if session.get("role") != "admin":
        return redirect(url_for("home"))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO products (name,description,price,image) VALUES (%s,%s,%s,%s)",
        (
            request.form["name"],
            request.form["description"],
            request.form["price"],
            request.form["image"]
        )
    )
    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for("admin"))

@app.route("/admin/delete/<int:product_id>")
def admin_delete(product_id):
    if session.get("role") != "admin":
        return redirect(url_for("home"))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM products WHERE id=%s", (product_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for("admin"))

@app.route("/admin/status/<int:order_id>", methods=["POST"])
def update_status(order_id):
    if session.get("role") != "admin":
        return redirect(url_for("home"))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE orders SET status=%s WHERE id=%s",
        (request.form["status"], order_id)
    )
    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for("admin"))

if __name__ == "__main__":
    initialize_database()
    app.run(debug=True)
