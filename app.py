from flask import Flask, render_template, request, jsonify
import re
from datetime import datetime

app = Flask(__name__)

# Live simulated market rates (INR)
MARKET_RATES = {
    "chilli": {"unit": "quintal", "rate": 18500},
    "paddy": {"unit": "quintal", "rate": 2300},
    "gold": {"unit": "gram", "rate": 7650},
    "clay cup": {"unit": "piece", "rate": 4},
    "leaf plate": {"unit": "piece", "rate": 3},
    "sickle": {"unit": "piece", "rate": 240},
    "aloe cream": {"unit": "jar", "rate": 120},
}

# Persistent in-memory store pre-loaded with sample local eco-listings
INVENTORY = [
    {"item": "Clay", "qty": 20, "unit": "bags"},
    {"item": "22k Gold Wire", "qty": 50, "unit": "grams"},
    {"item": "Iron Rod", "qty": 100, "unit": "kg"},
    {"item": "Aloe Gel", "qty": 5000, "unit": "grams"},
]

ECO_LISTINGS = [
    {"maker": "Ramesh Pottery (Local Cluster)", "item": "Terracotta Clay Cups", "replaces": "plastic cups", "price": 4, "unit": "piece", "qty": 500, "phone": "919000000001"},
    {"maker": "Lakshmi SHG Makers", "item": "Areca Leaf Plates", "replaces": "plastic plates", "price": 3, "unit": "piece", "qty": 800, "phone": "919000000002"},
    {"maker": "Venkat Bamboo Craft", "item": "Bamboo Toothbrushes", "replaces": "plastic brush", "price": 25, "unit": "piece", "qty": 200, "phone": "919000000003"},
]

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/state", methods=["GET"])
def get_state():
    return jsonify({"inventory": INVENTORY, "listings": ECO_LISTINGS})

@app.route("/api/maker", methods=["POST"])
def process_maker():
    data = request.json
    speech = data.get("speech", "").lower()
    trade = data.get("trade", "Eco-Artisan")
    lang = data.get("lang", "en-IN")

    numbers = [float(n) for n in re.findall(r"\d+\.?\d*", speech)]
    qty = numbers[0] if len(numbers) > 0 else 10
    expense = numbers[1] if len(numbers) > 1 else 0

    item_name = "Custom Batch"
    unit = "pieces"
    fair_unit_price = 50
    total_fair_price = 500

    if "chilli" in speech or "mirchi" in speech:
        item_name = "Red Chilli Harvest"
        unit = "quintals"
        rate = MARKET_RATES["chilli"]["rate"]
        total_fair_price = round((qty * rate) - expense)
        fair_unit_price = rate
    elif "gold" in speech or "ring" in speech:
        item_name = "22k Gold Jewellery"
        unit = "grams"
        rate = MARKET_RATES["gold"]["rate"]
        wastage = 1.10  # 10% standard ghat/wastage
        making_charge = 450 * qty
        total_fair_price = round((qty * rate * wastage) + making_charge)
        fair_unit_price = round(total_fair_price / max(qty, 1))
    elif "clay" in speech or "cup" in speech or "kulhad" in speech:
        item_name = "Terracotta Clay Cups"
        unit = "pieces"
        fair_unit_price = 4
        total_fair_price = round(qty * fair_unit_price)
        INVENTORY[0]["qty"] = max(0, INVENTORY[0]["qty"] - 2)
    elif "plate" in speech or "leaf" in speech:
        item_name = "Areca Leaf Plates"
        unit = "pieces"
        fair_unit_price = 3
        total_fair_price = round(qty * fair_unit_price)
    elif "sickle" in speech or "iron" in speech:
        item_name = "Forged Iron Sickles"
        unit = "pieces"
        fair_unit_price = 240
        total_fair_price = round(qty * fair_unit_price)
        INVENTORY[2]["qty"] = max(0, INVENTORY[2]["qty"] - round(qty * 1.5))
    elif "cream" in speech or "aloe" in speech or "soap" in speech:
        item_name = "Natural Skincare Jars"
        unit = "jars"
        fair_unit_price = 120
        total_fair_price = round(qty * fair_unit_price)
        INVENTORY[3]["qty"] = max(0, INVENTORY[3]["qty"] - round(qty * 40))
    else:
        base_cost = expense if expense > 0 else (qty * 30)
        total_fair_price = round(base_cost * 1.35)
        fair_unit_price = round(total_fair_price / max(qty, 1))

    if lang.startswith("te"):
        spoken_reply = f"మీ కనీస న్యాయమైన అమ్మకపు ధర {total_fair_price} రూపాయలు. ఒక్కో {unit} ధర {fair_unit_price} రూపాయలు."
    elif lang.startswith("hi"):
        spoken_reply = f"आपका न्यूनतम सही बिक्री मूल्य {total_fair_price} रुपये है। प्रति {unit} कीमत {fair_unit_price} रुपये है।"
    else:
        spoken_reply = f"Your minimum fair selling price is {total_fair_price} rupees, which is {fair_unit_price} rupees per {unit}."

    return jsonify({
        "item": item_name,
        "qty": qty,
        "unit": unit,
        "fair_unit_price": fair_unit_price,
        "total_fair_price": total_fair_price,
        "spoken_reply": spoken_reply,
        "inventory": INVENTORY
    })

@app.route("/api/publish", methods=["POST"])
def publish_listing():
    data = request.json
    new_listing = {
        "maker": f"Local {data.get('trade', 'Maker')} (Verified Voice)",
        "item": data.get("item", "Eco Item"),
        "replaces": "plastic items",
        "price": data.get("price", 5),
        "unit": data.get("unit", "piece"),
        "qty": int(data.get("qty", 50)),
        "phone": "919000000099"
    }
    ECO_LISTINGS.insert(0, new_listing)
    return jsonify({"status": "published", "listings": ECO_LISTINGS})

@app.route("/api/eco-search", methods=["POST"])
def eco_search():
    query = request.json.get("query", "").lower()
    matches = []
    for item in ECO_LISTINGS:
        if any(word in query for word in ["cup", "glass", "tea", "clay"]) and "cup" in item["item"].lower():
            matches.append(item)
        elif any(word in query for word in ["plate", "dinner", "leaf", "function"]) and "plate" in item["item"].lower():
            matches.append(item)
        elif any(word in query for word in ["brush", "bamboo", "tooth"]) and "bamboo" in item["item"].lower():
            matches.append(item)
    if not matches:
        matches = ECO_LISTINGS
    return jsonify({"matches": matches})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
