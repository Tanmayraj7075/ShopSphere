import os
import math
import uuid
from functools import wraps

from flask import (
    Blueprint, render_template, request, redirect, url_for,
    session, flash, current_app
)
from werkzeug.utils import secure_filename

from models import Admin, Category, Product, User, Order

admin_bp = Blueprint("admin", __name__, template_folder="templates")


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "admin_id" not in session:
            flash("Please log in as an administrator.", "warning")
            return redirect(url_for("admin.admin_login"))
        return view(*args, **kwargs)
    return wrapped


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in current_app.config["ALLOWED_EXTENSIONS"]
    )


def save_image(file_storage):
    if not file_storage or file_storage.filename == "":
        return None
    if not allowed_file(file_storage.filename):
        flash("Unsupported image type.", "danger")
        return None
    ext = file_storage.filename.rsplit(".", 1)[1].lower()
    filename = secure_filename(file_storage.filename)
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
    file_storage.save(path)
    return filename


# ------------------------------------------------------------
# Admin auth
# ------------------------------------------------------------
@admin_bp.route("/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        admin = Admin.find_by_email(email)
        if admin and Admin.verify_password(admin, password):
            session["admin_id"] = admin["id"]
            session["admin_name"] = admin["full_name"]
            flash(f"Welcome, {admin['full_name']}!", "success")
            return redirect(url_for("admin.dashboard"))
        flash("Invalid admin credentials.", "danger")
    return render_template("admin_login.html")


@admin_bp.route("/logout")
def admin_logout():
    session.pop("admin_id", None)
    session.pop("admin_name", None)
    flash("Admin logged out.", "info")
    return redirect(url_for("admin.admin_login"))


# ------------------------------------------------------------
# Dashboard
# ------------------------------------------------------------
@admin_bp.route("/")
@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    stats = dict(
        total_users=User.count(),
        total_products=Product.count(),
        total_orders=Order.count(),
        total_revenue=Order.total_revenue(),
    )
    recent_orders = Order.recent(10)
    return render_template("admin_dashboard.html", stats=stats, recent_orders=recent_orders)


# ------------------------------------------------------------
# Product management
# ------------------------------------------------------------
@admin_bp.route("/products")
@admin_required
def admin_products():
    page = max(int(request.args.get("page", 1)), 1)
    per_page = 10
    total = Product.count()
    pages = max(math.ceil(total / per_page), 1)
    items = Product.all_paginated(per_page, (page - 1) * per_page)
    categories = Category.all()
    return render_template(
        "admin_products.html", products=items, categories=categories,
        page=page, pages=pages,
    )


@admin_bp.route("/products/add", methods=["POST"])
@admin_required
def admin_add_product():
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    price = request.form.get("price", type=float)
    stock = request.form.get("stock", type=int)
    category_id = request.form.get("category_id", type=int)
    image_file = request.files.get("image")

    if not name or price is None or stock is None or not category_id:
        flash("Please fill all required product fields.", "danger")
        return redirect(url_for("admin.admin_products"))

    image_name = save_image(image_file) or "default.jpg"
    Product.create(name, description, price, stock, image_name, category_id)
    flash("Product added successfully.", "success")
    return redirect(url_for("admin.admin_products"))


@admin_bp.route("/products/edit/<int:product_id>", methods=["POST"])
@admin_required
def admin_edit_product(product_id):
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    price = request.form.get("price", type=float)
    stock = request.form.get("stock", type=int)
    category_id = request.form.get("category_id", type=int)
    image_file = request.files.get("image")
    image_name = save_image(image_file)

    Product.update(product_id, name, description, price, stock, category_id, image_name)
    flash("Product updated successfully.", "success")
    return redirect(url_for("admin.admin_products"))


@admin_bp.route("/products/delete/<int:product_id>", methods=["POST"])
@admin_required
def admin_delete_product(product_id):
    Product.delete(product_id)
    flash("Product deleted.", "info")
    return redirect(url_for("admin.admin_products"))


# ------------------------------------------------------------
# Category management
# ------------------------------------------------------------
@admin_bp.route("/categories/add", methods=["POST"])
@admin_required
def admin_add_category():
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    if name:
        slug = name.lower().replace(" ", "-")
        Category.create(name, slug, description)
        flash("Category added.", "success")
    return redirect(url_for("admin.admin_products"))


# ------------------------------------------------------------
# User management
# ------------------------------------------------------------
@admin_bp.route("/users")
@admin_required
def admin_users():
    page = max(int(request.args.get("page", 1)), 1)
    per_page = 15
    total = User.count()
    pages = max(math.ceil(total / per_page), 1)
    items = User.all_paginated(per_page, (page - 1) * per_page)
    return render_template("admin_users.html", users=items, page=page, pages=pages)


@admin_bp.route("/users/delete/<int:user_id>", methods=["POST"])
@admin_required
def admin_delete_user(user_id):
    User.delete(user_id)
    flash("User removed.", "info")
    return redirect(url_for("admin.admin_users"))


# ------------------------------------------------------------
# Order management
# ------------------------------------------------------------
@admin_bp.route("/orders")
@admin_required
def admin_orders():
    page = max(int(request.args.get("page", 1)), 1)
    per_page = 15
    status = request.args.get("status") or None
    total = Order.count(status)
    pages = max(math.ceil(total / per_page), 1)
    items = Order.all_paginated(per_page, (page - 1) * per_page, status)
    return render_template(
        "admin_orders.html", orders=items, page=page, pages=pages, status=status or "",
    )


@admin_bp.route("/orders/status/<int:order_id>", methods=["POST"])
@admin_required
def admin_update_order_status(order_id):
    status = request.form.get("status")
    valid = {"Pending", "Processing", "Shipped", "Delivered", "Cancelled"}
    if status in valid:
        Order.update_status(order_id, status)
        flash("Order status updated.", "success")
    return redirect(url_for("admin.admin_orders"))
