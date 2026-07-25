import os
import math
from functools import wraps
from werkzeug.utils import secure_filename

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, g
)

import database
from config import Config
from models import User, Category, Product, Cart, Order
from admin_routes import admin_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    database.init_app(app)
    app.register_blueprint(admin_bp, url_prefix="/admin")

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # ------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------
    def allowed_file(filename):
        return (
            "." in filename
            and filename.rsplit(".", 1)[1].lower() in app.config["ALLOWED_EXTENSIONS"]
        )

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("login", next=request.path))
            return view(*args, **kwargs)
        return wrapped

    @app.context_processor
    def inject_globals():
        cart_count = 0
        if "user_id" in session:
            cart_count = Cart.count_for_user(session["user_id"])
        return dict(categories=Category.all(), cart_count=cart_count)

    # ------------------------------------------------------------
    # Home
    # ------------------------------------------------------------
    @app.route("/")
    def home():
        featured = Product.featured(8)
        categories = Category.all()
        return render_template("home.html", featured=featured, categories=categories)

    # ------------------------------------------------------------
    # Auth
    # ------------------------------------------------------------
    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            full_name = request.form.get("full_name", "").strip()
            email = request.form.get("email", "").strip().lower()
            phone = request.form.get("phone", "").strip()
            password = request.form.get("password", "")
            confirm = request.form.get("confirm_password", "")
            address = request.form.get("address", "").strip()

            errors = []
            if not full_name or len(full_name) < 2:
                errors.append("Please enter your full name.")
            if "@" not in email or "." not in email:
                errors.append("Please enter a valid email address.")
            if len(password) < 6:
                errors.append("Password must be at least 6 characters.")
            if password != confirm:
                errors.append("Passwords do not match.")
            if User.find_by_email(email):
                errors.append("An account with this email already exists.")

            if errors:
                for e in errors:
                    flash(e, "danger")
                return render_template("register.html", form=request.form)

            User.create(full_name, email, phone, password, address)
            flash("Account created successfully! Please log in.", "success")
            return redirect(url_for("login"))

        return render_template("register.html", form={})

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            remember = request.form.get("remember")

            user = User.find_by_email(email)
            if user and User.verify_password(user, password):
                session["user_id"] = user["id"]
                session["user_name"] = user["full_name"]
                session.permanent = bool(remember)
                flash(f"Welcome back, {user['full_name']}!", "success")
                next_url = request.args.get("next")
                return redirect(next_url or url_for("home"))
            flash("Invalid email or password.", "danger")

        return render_template("login.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("You have been logged out.", "info")
        return redirect(url_for("home"))

    # ------------------------------------------------------------
    # Products
    # ------------------------------------------------------------
    @app.route("/products")
    def products():
        page = max(int(request.args.get("page", 1)), 1)
        category_id = request.args.get("category", type=int)
        search = request.args.get("q", "").strip() or None
        per_page = app.config["PRODUCTS_PER_PAGE"]

        total = Product.count(category_id, search)
        pages = max(math.ceil(total / per_page), 1)
        page = min(page, pages)
        items = Product.all_paginated(per_page, (page - 1) * per_page, category_id, search)

        return render_template(
            "products.html", products=items, page=page, pages=pages,
            category_id=category_id, search=search or "",
        )

    @app.route("/product/<int:product_id>")
    def product_detail(product_id):
        product = Product.find_by_id(product_id)
        if not product:
            flash("Product not found.", "warning")
            return redirect(url_for("products"))
        related = Product.all_paginated(4, 0, category_id=product["category_id"])
        return render_template("product_detail.html", product=product, related=related)

    # ------------------------------------------------------------
    # Cart
    # ------------------------------------------------------------
    @app.route("/cart")
    @login_required
    def cart():
        items = Cart.items_for_user(session["user_id"])
        total = sum(float(i["price"]) * i["quantity"] for i in items)
        return render_template("cart.html", items=items, total=total)

    @app.route("/cart/add/<int:product_id>", methods=["POST"])
    @login_required
    def cart_add(product_id):
        quantity = max(int(request.form.get("quantity", 1)), 1)
        product = Product.find_by_id(product_id)
        if not product:
            flash("Product not found.", "warning")
        elif product["stock"] < quantity:
            flash("Not enough stock available.", "warning")
        else:
            Cart.add(session["user_id"], product_id, quantity)
            flash(f"{product['name']} added to cart.", "success")
        return redirect(request.referrer or url_for("products"))

    @app.route("/cart/update/<int:cart_id>", methods=["POST"])
    @login_required
    def cart_update(cart_id):
        quantity = max(int(request.form.get("quantity", 1)), 1)
        Cart.update_quantity(cart_id, session["user_id"], quantity)
        return redirect(url_for("cart"))

    @app.route("/cart/remove/<int:cart_id>", methods=["POST"])
    @login_required
    def cart_remove(cart_id):
        Cart.remove(cart_id, session["user_id"])
        flash("Item removed from cart.", "info")
        return redirect(url_for("cart"))

    # ------------------------------------------------------------
    # Orders / Checkout
    # ------------------------------------------------------------
    @app.route("/checkout", methods=["GET", "POST"])
    @login_required
    def checkout():
        items = Cart.items_for_user(session["user_id"])
        if not items:
            flash("Your cart is empty.", "warning")
            return redirect(url_for("products"))
        total = sum(float(i["price"]) * i["quantity"] for i in items)

        if request.method == "POST":
            address = request.form.get("address", "").strip()
            if not address:
                flash("Please provide a shipping address.", "danger")
                return render_template("cart.html", items=items, total=total, checkout=True)

            order_items = [
                {
                    "product_id": i["id"],
                    "product_name": i["name"],
                    "price": i["price"],
                    "quantity": i["quantity"],
                }
                for i in items
            ]
            order_id = Order.create(session["user_id"], total, address, order_items)
            Cart.clear(session["user_id"])
            flash("Order placed successfully!", "success")
            return redirect(url_for("order_detail", order_id=order_id))

        return render_template("cart.html", items=items, total=total, checkout=True)

    @app.route("/orders")
    @login_required
    def orders():
        user_orders = Order.for_user(session["user_id"])
        return render_template("orders.html", orders=user_orders)

    @app.route("/orders/<int:order_id>")
    @login_required
    def order_detail(order_id):
        order = Order.find_by_id(order_id)
        if not order or order["user_id"] != session["user_id"]:
            flash("Order not found.", "warning")
            return redirect(url_for("orders"))
        items = Order.items_for_order(order_id)
        return render_template("order_detail.html", order=order, items=items)

    # ------------------------------------------------------------
    # Profile
    # ------------------------------------------------------------
    @app.route("/profile", methods=["GET", "POST"])
    @login_required
    def profile():
        user = User.find_by_id(session["user_id"])
        if request.method == "POST":
            full_name = request.form.get("full_name", "").strip()
            phone = request.form.get("phone", "").strip()
            address = request.form.get("address", "").strip()
            if len(full_name) < 2:
                flash("Please enter a valid name.", "danger")
            else:
                User.update_profile(session["user_id"], full_name, phone, address)
                flash("Profile updated.", "success")
                return redirect(url_for("profile"))
        return render_template("profile.html", user=user)

    # ------------------------------------------------------------
    # Error handlers
    # ------------------------------------------------------------
    @app.errorhandler(404)
    def not_found(e):
        return render_template("404.html"), 404

    @app.errorhandler(413)
    def too_large(e):
        flash("Uploaded file is too large (max 5MB).", "danger")
        return redirect(request.referrer or url_for("home"))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)