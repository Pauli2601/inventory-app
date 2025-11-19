import os
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from sqlalchemy import create_engine, Column, Integer, String, text
from sqlalchemy.orm import declarative_base, sessionmaker
from dotenv import load_dotenv
from sqlalchemy.exc import SQLAlchemyError

# Optional: .env nur lokal laden
load_dotenv()

# API-Key aus Environment
API_KEY = os.getenv("API_KEY")

# Flask-App initialisieren (muss vor @app.route stehen)
app = Flask(__name__, static_folder="static")
CORS(app)

# SQLAlchemy lazy init
Base = declarative_base()
SessionLocal = None
_engine = None

def get_engine():
    """Erstellt die Engine beim ersten Bedarf. Wirft klare Fehler, wenn DATABASE_URL fehlt."""
    global _engine, SessionLocal
    if _engine is None:
        database_url = os.getenv("DATABASE_URL")
        if not database_url:
            raise RuntimeError("DATABASE_URL ist nicht gesetzt. Setze die Umgebungsvariable in Render oder lokal.")
        try:
            _engine = create_engine(database_url, echo=False, future=True)
            SessionLocal = sessionmaker(bind=_engine)
        except SQLAlchemyError as e:
            raise RuntimeError(f"Fehler beim Erstellen der DB-Engine: {e}")
    return _engine

# Datenmodell
class Item(Base):
    __tablename__ = "Daten"
    id = Column(Integer, primary_key=True)
    Artikelname = Column(String)
    MHD = Column(String)
    Anzahl = Column(Integer)
    Kategorie = Column(Integer)
    Barcode = Column(String)

# Optional: Tabellen lokal anlegen (nur wenn du das explizit willst)
# Setze CREATE_TABLES_LOCALLY=1 in deiner lokalen .env, um das zu aktivieren.
if os.getenv("CREATE_TABLES_LOCALLY") == "1":
    try:
        local_url = os.getenv("DATABASE_URL") or "sqlite:///local.db"
        engine_tmp = create_engine(local_url, echo=False, future=True)
        Base.metadata.create_all(bind=engine_tmp)
    except Exception:
        pass

# Root-Route → index.html
@app.route("/")
def serve_index():
    return send_from_directory("static", "index.html")

# Testroute: prüft Verbindung ohne Deploy-Abbruch
@app.route("/test-db")
def test_db():
    try:
        engine = get_engine()
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            return {"success": True, "result": int(result.scalar())}
    except Exception as e:
        return {"success": False, "error": str(e)}

# Alle Items abrufen
@app.route("/items", methods=["GET"])
def list_items():
    barcode = request.args.get("barcode")
    try:
        get_engine()
    except Exception as e:
        return jsonify({"error": "DB not configured", "detail": str(e)}), 500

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
    try:
        get_engine()
    except Exception as e:
        return jsonify({"error": "DB not configured", "detail": str(e)}), 500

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
    try:
        get_engine()
    except Exception as e:
        return jsonify({"error": "DB not configured", "detail": str(e)}), 500

    data = request.json
    session = SessionLocal()
    try:
        item = session.get(Item, item_id)
        if not item:
            return jsonify({"error": "Item not found"}), 404
        for key, value in data.items():
            if hasattr(item, key):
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
    try:
        get_engine()
    except Exception as e:
        return jsonify({"error": "DB not configured", "detail": str(e)}), 500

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

# App starten (nur lokal)
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)))