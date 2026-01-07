import sqlite3
from typing import List

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

DB_PATH = "quotes.db"

app = FastAPI(title="Quotes API")


class PostCreate(BaseModel):
    text: str
    author: str
    tags: str = ""


class PostResponse(PostCreate):
    id: int


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS quotes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            author TEXT NOT NULL,
            tags TEXT
        );
        """
    )
    conn.commit()
    conn.close()


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/quotes", response_model=List[PostResponse])
def get_quotes():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, text, author, tags FROM quotes ORDER BY id ASC;")
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.post("/quotes", response_model=PostResponse)
def create_quote(payload: PostCreate):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO quotes (text, author, tags) VALUES (?, ?, ?);",
        (payload.text, payload.author, payload.tags),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return {"id": new_id, **payload.model_dump()}


@app.put("/quotes/{quote_id}", response_model=PostResponse)
def update_quote(quote_id: int, payload: PostCreate):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id FROM quotes WHERE id = ?;", (quote_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Quote not found")

    cur.execute(
        "UPDATE quotes SET text = ?, author = ?, tags = ? WHERE id = ?;",
        (payload.text, payload.author, payload.tags, quote_id),
    )
    conn.commit()
    conn.close()
    return {"id": quote_id, **payload.model_dump()}


@app.delete("/quotes/{quote_id}")
def delete_quote(quote_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id FROM quotes WHERE id = ?;", (quote_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Quote not found")

    cur.execute("DELETE FROM quotes WHERE id = ?;", (quote_id,))
    conn.commit()
    conn.close()
    return {"message": "Quote deleted successfully"}
