import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.environ.get("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL ist nicht gesetzt. Bitte Umgebungsvariable setzen.")

engine = create_engine(DATABASE_URL, echo=False, future=True)
Base = declarative_base()
SessionLocal = sessionmaker(bind=engine)

class Item(Base):
    __tablename__ = "Daten"
    id = Column(Integer, primary_key=True)
    Artikelname = Column(String)
    MHD = Column(String)
    Anzahl = Column(Integer)
    Kategorie = Column(Integer)
    Barcode = Column(String)

app = Flask(__name__)
CORS(app)

@app.route("/items", methods=["GET"])
def list_items():
    session = SessionLocal()
    try:
        items = session.query(Item).all()
        return jsonify([{
            "id": i.id, "Artikelname": i.Artikelname, "MHD": i.MHD,
            "Anzahl": i.Anzahl, "Kategorie": i.Kategorie, "Barcode": i.Barcode
        } for i in items])
    finally:
        session.close()

@app.route("/items", methods=["POST"])
def add_item():
    data = request.json
    session = SessionLocal()
    try:
        item = Item(**data)
        session.add(item)
        session.commit()
        return jsonify({"id": item.id}), 201
    finally:
        session.close()