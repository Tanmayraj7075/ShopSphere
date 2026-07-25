import pymysql
import pymysql.cursors
from flask import g, current_app


def get_db():
    """Return a request-scoped database connection, creating one if needed."""
    if "db" not in g:
        cfg = current_app.config
        connect_kwargs = dict(
            host=cfg["DB_HOST"],
            port=cfg["DB_PORT"],
            user=cfg["DB_USER"],
            password=cfg["DB_PASSWORD"],
            database=cfg["DB_NAME"],
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=False,
            charset="utf8mb4",
        )
        # TiDB Cloud requires TLS; only attach ssl config if a CA path is given
        if cfg.get("DB_SSL_CA"):
            connect_kwargs["ssl"] = {"ca": cfg["DB_SSL_CA"]}

        g.db = pymysql.connect(**connect_kwargs)
    return g.db


def close_db(e=None):
    """Close the connection at the end of the request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_app(app):
    """Register close_db to run automatically after every request."""
    app.teardown_appcontext(close_db)


def query_all(sql, params=None):
    """SELECT helper returning a list of dict rows."""
    db = get_db()
    with db.cursor() as cur:
        cur.execute(sql, params or ())
        return cur.fetchall()


def query_one(sql, params=None):
    """SELECT helper returning a single dict row (or None)."""
    db = get_db()
    with db.cursor() as cur:
        cur.execute(sql, params or ())
        return cur.fetchone()


def execute(sql, params=None):
    """INSERT/UPDATE/DELETE helper. Commits and returns lastrowid."""
    db = get_db()
    with db.cursor() as cur:
        cur.execute(sql, params or ())
        db.commit()
        return cur.lastrowid
