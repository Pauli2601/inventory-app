import os
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker
from dotenv import load_dotenv

# .env laden (nur lokal nötig)
load_dotenv()

# Konfiguration
DATABASE_URL = os.getenv("DATABASE_URL")
API_KEY = os.environ.get("API_KEY")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL ist nicht gesetzt.")
@app.route("/test-db")
def test_db():
    try:
        with engine.connect() as conn:
            result = conn.execute("SELECT 1")
            return {"success": True, "result": result.scalar()}
    except Exception as e:
        return {"success": False, "error": str(e)}
engine = create_engine(DATABASE_URL, echo=False, future=True)
Base = declarative_base()
SessionLocal = sessionmaker(bind=engine)

# Datenmodell
class Item(Base):
    __tablename__ = "Daten"
    id = Column(Integer, primary_key=True)
    Artikelname = Column(String)
    MHD = Column(String)
    Anzahl = Column(Integer)
    Kategorie = Column(Integer)
    Barcode = Column(String)

# Tabellen anlegen (nur lokal nötig)
Base.metadata.create_all(bind=engine)

# Flask-App
app = Flask(__name__)
CORS(app)

# Root-Route → index.html
@app.route("/")
def serve_index():
    return send_from_directory("static", "index.html")

# Alle Items abrufen
@app.route("/items", methods=["GET"])
def list_items():
    barcode = request.args.get("barcode")
    session = SessionLocal()
    try:
        query = session.query(Item)
        if barcode:
            query = query.filter(Item.Barcode == barcode)
        items = query.all()
        return jsonify([{
            "id": i.id,
            "Artikelname": i.Artikelname,
            "MHD": i.MHD,
            "Anzahl": i.Anzahl,
            "Kategorie": i.Kategorie,
            "Barcode": i.Barcode
        } for i in items])
    finally:
        session.close()

# Neuen Item hinzufügen
@app.route("/items", methods=["POST"])
def add_item():
    if request.headers.get("X-API-KEY") != API_KEY:
        return jsonify({"error": "Unauthorized"}), 401
    data = request.json
    session = SessionLocal()
    try:
        item = Item(**data)
        session.add(item)
        session.commit()
        return jsonify({"id": item.id}), 201
    finally:
        session.close()

# Item aktualisieren
@app.route("/items/<int:item_id>", methods=["PUT"])
def update_item(item_id):
    if request.headers.get("X-API-KEY") != API_KEY:
        return jsonify({"error": "Unauthorized"}), 401
    data = request.json
    session = SessionLocal()
    try:
        item = session.get(Item, item_id)
        if not item:
            return jsonify({"error": "Item not found"}), 404
        for key, value in data.items():
            setattr(item, key, value)
        session.commit()
        return jsonify({"success": True})
    finally:
        session.close()

# Item löschen
@app.route("/items/<int:item_id>", methods=["DELETE"])
def delete_item(item_id):
    if request.headers.get("X-API-KEY") != API_KEY:
        return jsonify({"error": "Unauthorized"}), 401
    session = SessionLocal()
    try:
        item = session.get(Item, item_id)
        if not item:
            return jsonify({"error": "Item not found"}), 404
        session.delete(item)
        session.commit()
        return jsonify({"success": True})
    finally:
        session.close()