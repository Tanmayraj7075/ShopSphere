from database import query_all, query_one, execute


# ==========================================================
# USERS
# ==========================================================
class User:
    @staticmethod
    def create(full_name, email, phone, password, address):
        return execute(
            """INSERT INTO users (full_name, email, phone, password, address)
               VALUES (%s, %s, %s, %s, %s)""",
            (full_name, email, phone, password, address),
        )

    @staticmethod
    def find_by_email(email):
        return query_one("SELECT * FROM users WHERE email = %s", (email,))

    @staticmethod
    def find_by_id(user_id):
        return query_one("SELECT * FROM users WHERE id = %s", (user_id,))

    @staticmethod
    def verify_password(user, password):
        return user["password"] == password

    @staticmethod
    def update_profile(user_id, full_name, phone, address):
        execute(
            """UPDATE users SET full_name=%s, phone=%s, address=%s WHERE id=%s""",
            (full_name, phone, address, user_id),
        )

    @staticmethod
    def all_paginated(limit, offset):
        return query_all(
            "SELECT * FROM users ORDER BY created_at DESC LIMIT %s OFFSET %s",
            (limit, offset),
        )

    @staticmethod
    def count():
        row = query_one("SELECT COUNT(*) AS c FROM users")
        return row["c"] if row else 0

    @staticmethod
    def delete(user_id):
        execute("DELETE FROM users WHERE id=%s", (user_id,))


# ==========================================================
# ADMINS
# ==========================================================
class Admin:
    @staticmethod
    def create(full_name, email, password):
        return execute(
            "INSERT INTO admins (full_name, email, password) VALUES (%s, %s, %s)",
            (full_name, email, password),
        )

    @staticmethod
    def find_by_email(email):
        return query_one("SELECT * FROM admins WHERE email = %s", (email,))

    @staticmethod
    def find_by_id(admin_id):
        return query_one("SELECT * FROM admins WHERE id = %s", (admin_id,))

    @staticmethod
    def verify_password(admin, password):
        return admin["password"] == password


# ==========================================================
# CATEGORIES
# ==========================================================
class Category:
    @staticmethod
    def all():
        return query_all("SELECT * FROM categories ORDER BY name ASC")

    @staticmethod
    def find_by_id(category_id):
        return query_one("SELECT * FROM categories WHERE id = %s", (category_id,))

    @staticmethod
    def find_by_slug(slug):
        return query_one("SELECT * FROM categories WHERE slug = %s", (slug,))

    @staticmethod
    def create(name, slug, description):
        return execute(
            "INSERT INTO categories (name, slug, description) VALUES (%s, %s, %s)",
            (name, slug, description),
        )

    @staticmethod
    def delete(category_id):
        execute("DELETE FROM categories WHERE id=%s", (category_id,))


# ==========================================================
# PRODUCTS
# ==========================================================
class Product:
    @staticmethod
    def all_paginated(limit, offset, category_id=None, search=None):
        sql = """SELECT p.*, c.name AS category_name
                 FROM products p JOIN categories c ON p.category_id = c.id
                 WHERE 1=1"""
        params = []
        if category_id:
            sql += " AND p.category_id = %s"
            params.append(category_id)
        if search:
            sql += " AND (p.name LIKE %s OR p.description LIKE %s)"
            like = f"%{search}%"
            params.extend([like, like])
        sql += " ORDER BY p.created_at DESC LIMIT %s OFFSET %s"
        params.extend([limit, offset])
        return query_all(sql, tuple(params))

    @staticmethod
    def count(category_id=None, search=None):
        sql = "SELECT COUNT(*) AS c FROM products WHERE 1=1"
        params = []
        if category_id:
            sql += " AND category_id = %s"
            params.append(category_id)
        if search:
            sql += " AND (name LIKE %s OR description LIKE %s)"
            like = f"%{search}%"
            params.extend([like, like])
        row = query_one(sql, tuple(params))
        return row["c"] if row else 0

    @staticmethod
    def featured(limit=8):
        return query_all(
            """SELECT p.*, c.name AS category_name FROM products p
               JOIN categories c ON p.category_id = c.id
               ORDER BY p.rating DESC LIMIT %s""",
            (limit,),
        )

    @staticmethod
    def find_by_id(product_id):
        return query_one(
            """SELECT p.*, c.name AS category_name FROM products p
               JOIN categories c ON p.category_id = c.id
               WHERE p.id = %s""",
            (product_id,),
        )

    @staticmethod
    def create(name, description, price, stock, image, category_id):
        return execute(
            """INSERT INTO products (name, description, price, stock, image, category_id)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (name, description, price, stock, image, category_id),
        )

    @staticmethod
    def update(product_id, name, description, price, stock, category_id, image=None):
        if image:
            execute(
                """UPDATE products SET name=%s, description=%s, price=%s, stock=%s,
                   category_id=%s, image=%s WHERE id=%s""",
                (name, description, price, stock, category_id, image, product_id),
            )
        else:
            execute(
                """UPDATE products SET name=%s, description=%s, price=%s, stock=%s,
                   category_id=%s WHERE id=%s""",
                (name, description, price, stock, category_id, product_id),
            )

    @staticmethod
    def delete(product_id):
        execute("DELETE FROM products WHERE id=%s", (product_id,))

    @staticmethod
    def decrement_stock(product_id, quantity):
        execute(
            "UPDATE products SET stock = stock - %s WHERE id = %s AND stock >= %s",
            (quantity, product_id, quantity),
        )


# ==========================================================
# CART
# ==========================================================
class Cart:
    @staticmethod
    def items_for_user(user_id):
        return query_all(
            """SELECT cart.id AS cart_id, cart.quantity, products.*
               FROM cart JOIN products ON cart.product_id = products.id
               WHERE cart.user_id = %s ORDER BY cart.created_at DESC""",
            (user_id,),
        )

    @staticmethod
    def add(user_id, product_id, quantity=1):
        existing = query_one(
            "SELECT * FROM cart WHERE user_id=%s AND product_id=%s",
            (user_id, product_id),
        )
        if existing:
            execute(
                "UPDATE cart SET quantity = quantity + %s WHERE id = %s",
                (quantity, existing["id"]),
            )
        else:
            execute(
                "INSERT INTO cart (user_id, product_id, quantity) VALUES (%s, %s, %s)",
                (user_id, product_id, quantity),
            )

    @staticmethod
    def update_quantity(cart_id, user_id, quantity):
        execute(
            "UPDATE cart SET quantity=%s WHERE id=%s AND user_id=%s",
            (quantity, cart_id, user_id),
        )

    @staticmethod
    def remove(cart_id, user_id):
        execute("DELETE FROM cart WHERE id=%s AND user_id=%s", (cart_id, user_id))

    @staticmethod
    def clear(user_id):
        execute("DELETE FROM cart WHERE user_id=%s", (user_id,))

    @staticmethod
    def count_for_user(user_id):
        row = query_one(
            "SELECT COALESCE(SUM(quantity),0) AS c FROM cart WHERE user_id=%s",
            (user_id,),
        )
        return row["c"] if row else 0


# ==========================================================
# ORDERS
# ==========================================================
class Order:
    @staticmethod
    def create(user_id, total_amount, shipping_address, items):
        """items: list of dicts {product_id, product_name, price, quantity}"""
        order_id = execute(
            """INSERT INTO orders (user_id, total_amount, shipping_address, status)
               VALUES (%s, %s, %s, 'Pending')""",
            (user_id, total_amount, shipping_address),
        )
        for item in items:
            execute(
                """INSERT INTO order_items (order_id, product_id, product_name, price, quantity)
                   VALUES (%s, %s, %s, %s, %s)""",
                (order_id, item["product_id"], item["product_name"], item["price"], item["quantity"]),
            )
            Product.decrement_stock(item["product_id"], item["quantity"])
        return order_id

    @staticmethod
    def for_user(user_id):
        return query_all(
            "SELECT * FROM orders WHERE user_id=%s ORDER BY created_at DESC",
            (user_id,),
        )

    @staticmethod
    def find_by_id(order_id):
        return query_one("SELECT * FROM orders WHERE id=%s", (order_id,))

    @staticmethod
    def items_for_order(order_id):
        return query_all("SELECT * FROM order_items WHERE order_id=%s", (order_id,))

    @staticmethod
    def all_paginated(limit, offset, status=None):
        sql = """SELECT o.*, u.full_name, u.email FROM orders o
                  JOIN users u ON o.user_id = u.id WHERE 1=1"""
        params = []
        if status:
            sql += " AND o.status = %s"
            params.append(status)
        sql += " ORDER BY o.created_at DESC LIMIT %s OFFSET %s"
        params.extend([limit, offset])
        return query_all(sql, tuple(params))

    @staticmethod
    def count(status=None):
        sql = "SELECT COUNT(*) AS c FROM orders WHERE 1=1"
        params = []
        if status:
            sql += " AND status=%s"
            params.append(status)
        row = query_one(sql, tuple(params))
        return row["c"] if row else 0

    @staticmethod
    def update_status(order_id, status):
        execute("UPDATE orders SET status=%s WHERE id=%s", (status, order_id))

    @staticmethod
    def total_revenue():
        row = query_one(
            "SELECT COALESCE(SUM(total_amount),0) AS r FROM orders WHERE status != 'Cancelled'"
        )
        return row["r"] if row else 0

    @staticmethod
    def recent(limit=10):
        return query_all(
            """SELECT o.*, u.full_name, u.email FROM orders o
               JOIN users u ON o.user_id = u.id
               ORDER BY o.created_at DESC LIMIT %s""",
            (limit,),
        )
