import base64
from io import BytesIO
from pathlib import Path

from PIL import Image

import app

# サイズ列を追加する前（2026-12-03 以前）の台帳。移行の検証に使う。
LEGACY_SCHEMA = """
CREATE TABLE IF NOT EXISTS photos (
 digest TEXT PRIMARY KEY, jpeg BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS products (
 code TEXT PRIMARY KEY, sleeve TEXT NOT NULL, number INTEGER NOT NULL,
 name TEXT NOT NULL, image TEXT NOT NULL REFERENCES photos(digest),
 UNIQUE(sleeve,number)
);
CREATE TABLE IF NOT EXISTS draft (
 code TEXT PRIMARY KEY REFERENCES products(code), qty INTEGER NOT NULL CHECK (qty>0)
);
CREATE TABLE IF NOT EXISTS state (
 singleton INTEGER PRIMARY KEY CHECK(singleton=1), revision INTEGER NOT NULL
);
INSERT OR IGNORE INTO state VALUES(1,0);
CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS order_quote_pdfs (
 order_id INTEGER PRIMARY KEY REFERENCES orders(id), pdf BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS items (
 order_id INTEGER REFERENCES orders(id), code TEXT NOT NULL, name TEXT NOT NULL,
 image TEXT NOT NULL REFERENCES photos(digest), qty INTEGER NOT NULL CHECK(qty>0),
 PRIMARY KEY(order_id,code)
);
"""


def tiny_jpeg() -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (16, 16), "white").save(buffer, "JPEG")
    return buffer.getvalue()


def png_data_url() -> str:
    buffer = BytesIO()
    Image.new("RGB", (16, 16), "white").save(buffer, "PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def make_store(tmp: Path, codes: list[str]) -> app.Store:
    """一時フォルダに台帳を作り、各品番に白JPEGと名前を登録する（seedは呼ばない）。"""
    store = app.Store(Path(tmp))
    with store.transaction(True) as con:
        digest = store.save_photo(con, tiny_jpeg())
        for code in codes:
            con.execute("INSERT INTO products (code,sleeve,number,name,image) VALUES (?,?,?,?,?)",
                        (code, code[:2], int(code[2:]), f"商品 {code}", digest))
    return store
