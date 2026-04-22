#!/usr/bin/env python3
"""
Inventario Prensa y Radio — Servidor Flask + SQLite
Ejecutar: python3 server.py
Acceder desde cualquier dispositivo en la red: http://<IP_DE_ESTA_PC>:5000
"""

import sqlite3
import json
import csv
import io
import os
from flask import Flask, jsonify, request, send_file, send_from_directory
from datetime import datetime

app = Flask(__name__, static_folder="static")
DB_PATH = os.path.join(os.path.dirname(__file__), "inventario.db")


# ─────────────────────────────────────────────
# DB SETUP
# ─────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            articulo      TEXT,
            marca_modelo  TEXT,
            num_identif   TEXT,
            estado        TEXT,
            fecha_compra  TEXT,
            lugar_compra  TEXT,
            precio        TEXT,
            num_factura   TEXT,
            ubicacion     TEXT DEFAULT '',
            presente      INTEGER DEFAULT 0,
            deleted       INTEGER DEFAULT 0,
            updated_at    TEXT
        )
    """)
    # Schema migrations
    try:
        c.execute("ALTER TABLE items ADD COLUMN deleted INTEGER DEFAULT 0")
    except:
        pass
    try:
        c.execute("ALTER TABLE items ADD COLUMN anotaciones TEXT DEFAULT ''")
    except:
        pass
    conn.commit()

    # Seed from JSON if table is empty
    c.execute("SELECT COUNT(*) FROM items")
    if c.fetchone()[0] == 0:
        seed_path = os.path.join(os.path.dirname(__file__), "seed_data.json")
        if os.path.exists(seed_path):
            with open(seed_path, encoding="utf-8") as f:
                records = json.load(f)
            for r in records:
                c.execute("""
                    INSERT INTO items
                        (articulo, marca_modelo, num_identif, estado,
                         fecha_compra, lugar_compra, precio, num_factura,
                         ubicacion, presente, anotaciones, updated_at)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                """, (
                    r.get("articulo",""), r.get("marca_modelo",""),
                    r.get("num_identif",""), r.get("estado",""),
                    r.get("fecha_compra",""), r.get("lugar_compra",""),
                    r.get("precio",""), r.get("num_factura",""),
                    r.get("ubicacion",""), 1 if r.get("presente") else 0,
                    r.get("anotaciones",""), datetime.now().isoformat()
                ))
            conn.commit()
            print(f"✅ Base de datos creada con {len(records)} registros.")
        else:
            print("⚠️  seed_data.json no encontrado — base de datos vacía.")
    conn.close()


# ─────────────────────────────────────────────
# ROUTES — STATIC
# ─────────────────────────────────────────────

@app.route("/")
def index():
    return send_from_directory("static", "index.html")


# ─────────────────────────────────────────────
# API — GET ALL
# ─────────────────────────────────────────────

@app.route("/api/items", methods=["GET"])
def get_items():
    conn = get_db()
    rows = conn.execute("SELECT * FROM items WHERE deleted = 0 ORDER BY id").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/items/deleted", methods=["GET"])
def get_deleted_items():
    conn = get_db()
    rows = conn.execute("SELECT * FROM items WHERE deleted = 1 ORDER BY updated_at DESC").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


# ─────────────────────────────────────────────
# API — CREATE ONE
# ─────────────────────────────────────────────

@app.route("/api/items", methods=["POST"])
def create_item():
    data = request.get_json() or {}
    fields = [k for k in data if k in ALLOWED_FIELDS]
    
    # Valores por defecto para un nuevo ítem básico si no envían nada
    if not fields:
        fields = ["articulo", "estado"]
        data = {"articulo": "Nuevo Artículo", "estado": "N/F"}
        
    fields.append("updated_at")
    data["updated_at"] = datetime.now().isoformat()
    
    placeholders = ", ".join(["?"] * len(fields))
    columns = ", ".join(fields)
    values = [data[k] for k in fields]
    
    conn = get_db()
    c = conn.cursor()
    c.execute(f"INSERT INTO items ({columns}) VALUES ({placeholders})", values)
    new_id = c.lastrowid
    conn.commit()
    
    row = conn.execute("SELECT * FROM items WHERE id = ?", (new_id,)).fetchone()
    conn.close()
    return jsonify(dict(row)), 201


# ─────────────────────────────────────────────
# API — UPDATE ONE FIELD (checkbox, ubicacion, celda)
# ─────────────────────────────────────────────

ALLOWED_FIELDS = {
    "articulo", "marca_modelo", "num_identif", "estado",
    "fecha_compra", "lugar_compra", "precio", "num_factura",
    "ubicacion", "presente", "anotaciones"
}

@app.route("/api/items/<int:item_id>", methods=["PATCH"])
def update_item(item_id):
    data = request.get_json()
    updates = {k: v for k, v in data.items() if k in ALLOWED_FIELDS}
    if not updates:
        return jsonify({"error": "No valid fields"}), 400

    updates["updated_at"] = datetime.now().isoformat()
    set_clause = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values()) + [item_id]

    conn = get_db()
    conn.execute(f"UPDATE items SET {set_clause} WHERE id = ?", values)
    conn.commit()
    row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    conn.close()
    return jsonify(dict(row))


# ─────────────────────────────────────────────
# API — BULK PRESENTE UPDATE (for quick toggle all)
# ─────────────────────────────────────────────

@app.route("/api/items/bulk", methods=["PATCH"])
def bulk_update():
    data = request.get_json()  # [{id, presente}, ...]
    conn = get_db()
    for item in data:
        conn.execute(
            "UPDATE items SET presente = ?, updated_at = ? WHERE id = ?",
            (1 if item.get("presente") else 0, datetime.now().isoformat(), item["id"])
        )
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


# ─────────────────────────────────────────────
# API — DELETE ONE
# ─────────────────────────────────────────────

@app.route("/api/items/<int:item_id>", methods=["DELETE"])
def delete_item(item_id):
    # Soft delete
    print(f"🗑️ Moviendo a la papelera ítem ID: {item_id}")
    conn = get_db()
    conn.execute("UPDATE items SET deleted = 1, updated_at = ? WHERE id = ?", (datetime.now().isoformat(), item_id))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/items/<int:item_id>/restore", methods=["PATCH"])
def restore_item(item_id):
    print(f"♻️ Restaurando ítem ID: {item_id}")
    conn = get_db()
    conn.execute("UPDATE items SET deleted = 0, updated_at = ? WHERE id = ?", (datetime.now().isoformat(), item_id))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/items/<int:item_id>/permanent", methods=["DELETE"])
def permanent_delete(item_id):
    print(f"🔥 Eliminación permanente ítem ID: {item_id}")
    conn = get_db()
    conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


# ─────────────────────────────────────────────
# API — EXPORT CSV
# ─────────────────────────────────────────────

@app.route("/api/export", methods=["GET"])
def export_csv():
    conn = get_db()
    rows = conn.execute("SELECT * FROM items WHERE deleted = 0 ORDER BY id").fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow([
        "ID", "Artículo/Descripción", "Marca/Modelo", "Nº Identificación",
        "Estado del Bien", "Fecha de Compra", "Lugar de Compra",
        "Precio", "Nº Factura", "Ubicación", "Presente", "Anotaciones", "Actualizado"
    ])
    for r in rows:
        writer.writerow([
            r["id"], r["articulo"], r["marca_modelo"], r["num_identif"],
            r["estado"], r["fecha_compra"], r["lugar_compra"],
            r["precio"], r["num_factura"], r["ubicacion"],
            "SI" if r["presente"] else "NO", r["anotaciones"] or "", r["updated_at"] or ""
        ])

    output.seek(0)
    filename = f"inventario_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    return send_file(
        io.BytesIO(output.getvalue().encode("utf-8-sig")),
        mimetype="text/csv",
        as_attachment=True,
        download_name=filename
    )


# ─────────────────────────────────────────────
# API — DUPLICATES
# ─────────────────────────────────────────────

@app.route("/api/duplicates", methods=["GET"])
def find_duplicates():
    field = request.args.get("field", "articulo")
    if field not in ALLOWED_FIELDS:
        return jsonify({"error": "Invalid field"}), 400

    conn = get_db()
    rows = conn.execute(f"""
        SELECT {field} as value, COUNT(*) as count, GROUP_CONCAT(id) as ids
        FROM items
        WHERE {field} != '' AND {field} IS NOT NULL
        GROUP BY LOWER(TRIM({field}))
        HAVING count > 1
        ORDER BY count DESC
    """).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

if __name__ == "__main__":
    init_db()
    import socket
    hostname = socket.gethostname()
    try:
        local_ip = socket.gethostbyname(hostname)
    except:
        local_ip = "127.0.0.1"

    print("\n" + "="*55)
    print("  🗂️  INVENTARIO PRENSA Y RADIO")
    print("="*55)
    print(f"  Local:   http://localhost:5000")
    print(f"  Red:     http://{local_ip}:5000")
    print("  Compartí esa dirección con tu celular y otros PCs")
    print("  Presioná Ctrl+C para detener el servidor")
    print("="*55 + "\n")

    app.run(host="0.0.0.0", port=5000, debug=True)
