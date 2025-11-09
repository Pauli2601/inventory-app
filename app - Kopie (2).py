from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
import os

DB_PATH = os.environ.get("DB_PATH", "./database/meinedb.db")
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# Wenn DB nicht existiert, anlegen
if not os.path.exists(DB_PATH):
    conn = get_conn()
    conn.execute("""
    CREATE TABLE IF NOT EXISTS Daten (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      Artikelname TEXT,
      MHD DATE,
      Anzahl INTEGER,
      Kategorie INTEGER
    )
    """)
    conn.commit()
    conn.close()

app = Flask(__name__)
CORS(app)

@app.route("/items", methods=["GET"])
def list_items():
    conn = get_conn()
    cur = conn.execute("SELECT * FROM Daten")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(rows)

@app.route("/items", methods=["POST"])
def add_item():
    data = request.json
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO Daten (Artikelname, MHD, Anzahl, Kategorie) VALUES (?, ?, ?, ?)",
        (data.get("Artikelname"), data.get("MHD"), data.get("Anzahl"), data.get("Kategorie"))
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return jsonify({"id": new_id}), 201

@app.route("/items/<int:item_id>", methods=["PUT"])
def update_item(item_id):
    data = request.json
    conn = get_conn()
    conn.execute(
        "UPDATE Daten SET Artikelname=?, MHD=?, Anzahl=?, Kategorie=? WHERE id=?",
        (data.get("Artikelname"), data.get("MHD"), data.get("Anzahl"), data.get("Kategorie"), item_id)
    )
    conn.commit()
    conn.close()
    return jsonify({"ok": True})

@app.route("/items/<int:item_id>", methods=["DELETE"])
def delete_item(item_id):
    conn = get_conn()
    conn.execute("DELETE FROM Daten WHERE id=?", (item_id,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})
    
    const apiBase = window.location.origin; // passt, wenn API und Frontend zusammen laufen
const codeReader = new ZXing.BrowserMultiFormatReader();

async function loadItems() {
  try {
    const res = await fetch(apiBase + "/items");
    const items = await res.json();
    const ul = document.getElementById("items");
    ul.innerHTML = "";
    items.forEach(i => {
      const li = document.createElement("li");
      li.textContent = `${i.id} | ${i.Artikelname} | ${i.MHD} | ${i.Anzahl}`;
      ul.appendChild(li);
    });
  } catch (e) {
    console.error("Fehler beim Laden der Items:", e);
  }
}

document.getElementById("scanBtn").addEventListener("click", async () => {
  const wrap = document.getElementById("videoWrap");
  wrap.innerHTML = "";
  const video = document.createElement("video");
  video.width = 320;
  video.autoplay = true;
  wrap.appendChild(video);

  try {
    const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
    video.srcObject = stream;

    codeReader.decodeFromVideoElementContinuously(video, (result, err) => {
      if (result) {
        console.log("Barcode:", result.getText());
        // Beispiel: Suche per API nach Barcode (erweitere API, wenn nötig)
        fetch(apiBase + "/items?barcode=" + encodeURIComponent(result.getText()))
          .then(r => r.json()).then(data => {
            console.log("API result:", data);
            // Optional: zeige gefundenen Artikel direkt an
            if (data && data.length) alert("Gefunden: " + data[0].Artikelname);
          }).catch(e => console.error(e));
        // Stream stoppen, wenn du möchtest:
        // stream.getTracks().forEach(t => t.stop());
      }
      if (err && !(err instanceof ZXing.NotFoundException)) {
        console.error(err);
      }
    });

  } catch (e) {
    alert("Kamera-Zugriff fehlgeschlagen: " + e);
  }
});

loadItems();