import csv
import os
from typing import Dict, List, Optional

from flask import Flask, jsonify, render_template_string, request


def normalize_hex(s: str) -> str:

    return "".join(ch for ch in s.upper() if ch in "0123456789ABCDEF")


def detect_columns(fieldnames: List[str]) -> (Optional[str], Optional[str]):

    if not fieldnames:
        return None, None

    candidate_prefix_cols = [
        "OUI",
        "Assignment",
        "Prefix",
        "MACPrefix",
        "MacPrefix",
        "MAC",
        "Hex",
        "RegistryPrefix",
    ]
    candidate_vendor_cols = [
        "Organization Name",
        "OrganizationName",
        "Org Name",
        "OrgName",
        "Organization",
        "Vendor",
        "Company",
        "Company Name",
        "CompanyName",
        "Manufacturer",
        "Name",
    ]

    prefix_col = next((c for c in candidate_prefix_cols if c in fieldnames), None)
    vendor_col = next((c for c in candidate_vendor_cols if c in fieldnames), None)
    return prefix_col, vendor_col


def load_oui_database(csv_path: str) -> (Dict[str, str], List[int]):

    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Fichier introuvable: {csv_path}")

    prefix_to_vendor: Dict[str, str] = {}

    with open(csv_path, "r", encoding="utf-8", errors="ignore") as f:
        # Essai avec DictReader (en supposant un header)
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []

        prefix_col, vendor_col = detect_columns(fieldnames)

        if prefix_col is None or vendor_col is None:
            # Relecture en mode Reader simple (pas de header fiable)
            f.seek(0)
            simple_reader = csv.reader(f)
            for row in simple_reader:
                if not row:
                    continue
                # Heuristique: première colonne = préfixe, dernière colonne = vendor
                raw_prefix = row[0]
                raw_vendor = row[-1]
                prefix = normalize_hex(raw_prefix)
                if 6 <= len(prefix) <= 12:
                    prefix_to_vendor[prefix] = raw_vendor.strip()
        else:
            for record in reader:
                raw_prefix = record.get(prefix_col, "")
                raw_vendor = record.get(vendor_col, "")
                if not raw_prefix:
                    continue
                prefix = normalize_hex(raw_prefix)
                if not prefix:
                    continue
                # Accepte MA-L (24 bits, 6 hex), MA-M (36 bits, 9 hex), MA-S (48 bits, 12 hex)
                if 6 <= len(prefix) <= 12:
                    prefix_to_vendor[prefix] = (raw_vendor or "").strip()

    # Longueurs de préfixe disponibles (triées desc pour longest-prefix match)
    prefix_lengths = sorted({len(k) for k in prefix_to_vendor.keys()}, reverse=True)
    return prefix_to_vendor, prefix_lengths


def lookup_vendor(mac_address: str, mapping: Dict[str, str], prefix_lengths: List[int]) -> Optional[str]:

    mac_hex = normalize_hex(mac_address)
    if len(mac_hex) < 6:
        return None
    for length in prefix_lengths:
        if len(mac_hex) >= length:
            candidate = mac_hex[:length]
            if candidate in mapping:
                return mapping[candidate] or None
    return None


BASE_DIR = os.path.abspath(os.path.dirname(__file__))
CSV_PATH = os.path.join(BASE_DIR, "oui.csv")

PREFIX_TO_VENDOR, PREFIX_LENGTHS = load_oui_database(CSV_PATH)

app = Flask(__name__)


HTML_TEMPLATE = """
<!doctype html>
<html lang="fr">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Lookup MAC → Constructeur</title>
    <style>
      body { font-family: system-ui, -apple-system, Segoe UI, Roboto, Ubuntu, 'Helvetica Neue', Arial, 'Noto Sans', 'Apple Color Emoji', 'Segoe UI Emoji', 'Segoe UI Symbol'; padding: 24px; background: #fafafa; color: #222; }
      .card { max-width: 720px; margin: 0 auto; background: #fff; border: 1px solid #eaeaea; border-radius: 12px; padding: 24px; box-shadow: 0 1px 2px rgba(0,0,0,0.04); }
      h1 { margin-top: 0; font-size: 24px; }
      form { display: flex; gap: 12px; }
      input[type="text"] { flex: 1; padding: 12px 14px; font-size: 16px; border: 1px solid #d0d7de; border-radius: 8px; }
      button { padding: 12px 16px; font-size: 16px; background: #0d6efd; color: white; border: 0; border-radius: 8px; cursor: pointer; }
      button:hover { background: #0b5ed7; }
      .hint { color: #666; font-size: 14px; margin-top: 8px; }
      .result { margin-top: 16px; padding: 14px; border-radius: 8px; border: 1px solid #eaeaea; background: #f6f8fa; }
      .muted { color: #666; }
      .footer { margin-top: 24px; font-size: 12px; color: #666; }
      code { background: #f0f2f4; padding: 2px 6px; border-radius: 4px; }
    </style>
  </head>
  <body>
    <div class="card">
      <h1>Recherche du constructeur d'une adresse MAC</h1>
      <form action="/" method="get">
        <input type="text" name="mac" placeholder="Ex: 44:38:39:FF:EF:57" value="{{ mac|default('') }}" autofocus />
        <button type="submit">Chercher</button>
      </form>
      <div class="hint">Vous pouvez coller une MAC avec n'importe quels séparateurs (":", "-", espaces). Nous gérons les préfixes 24/36/48 bits.</div>
      {% if looked_up %}
        <div class="result">
          {% if vendor %}
            <div><strong>Constructeur:</strong> {{ vendor }}</div>
          {% else %}
            <div class="muted">Constructeur introuvable pour cette MAC.</div>
          {% endif %}
        </div>
      {% endif %}
      <div class="footer">API: <code>/api/lookup?mac=...</code></div>
    </div>
  </body>
  </html>
"""


@app.get("/")
def index():

    mac = (request.args.get("mac") or "").strip()
    vendor = None
    looked_up = False
    if mac:
        vendor = lookup_vendor(mac, PREFIX_TO_VENDOR, PREFIX_LENGTHS)
        looked_up = True
    return render_template_string(HTML_TEMPLATE, mac=mac, vendor=vendor, looked_up=looked_up)


@app.get("/api/lookup")
def api_lookup():

    mac = (request.args.get("mac") or "").strip()
    if not mac:
        return jsonify({"error": "Paramètre 'mac' requis."}), 400
    vendor = lookup_vendor(mac, PREFIX_TO_VENDOR, PREFIX_LENGTHS)
    return jsonify({
        "mac": mac,
        "vendor": vendor,
        "found": vendor is not None,
    })


if __name__ == "__main__":
    # Pour usage local
    app.run(host="127.0.0.1", port=5000, debug=True)


