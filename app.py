 from flask import Flask, render_template, request, jsonify
import re

app = Flask(__name__)

# Live simulated market rates (INR)
MARKET_RATES = {
    "chilli": {"unit": "quintal", "rate": 18500},
    "paddy": {"unit": "quintal", "rate": 2300},
    "gold": {"unit": "gram", "rate": 7650},
    "clay_cup": {"unit": "piece", "rate": 4},
    "leaf_plate": {"unit": "piece", "rate": 3},
    "sickle": {"unit": "piece", "rate": 240},
    "aloe_cream": {"unit": "jar", "rate": 120},
}

# Persistent in-memory inventory (index-matched cleanly)
INVENTORY = [
    {"id": "clay", "item": "Pottery Clay", "qty": 20, "unit": "bags"},
    {"id": "gold", "item": "22k Gold Wire", "qty": 50, "unit": "grams"},
    {"id": "iron", "item": "Raw Iron Rod", "qty": 100, "unit": "kg"},
    {"id": "aloe", "item": "Organic Aloe Gel", "qty": 5000, "unit": "grams"},
    {"id": "leaf", "item": "Areca Palm Sheaths", "qty": 500, "unit": "sheets"},
]

ECO_LISTINGS = [
    {"maker": "Ramesh Pottery (Local Cluster)", "item": "Terracotta Clay Cups", "replaces": "plastic cups", "price": 4, "unit": "piece", "qty": 500, "phone": "919000000001"},
    {"maker": "Lakshmi SHG Makers", "item": "Areca Leaf Plates", "replaces": "plastic plates", "price": 3, "unit": "piece", "qty": 800, "phone": "919000000002"},
    {"maker": "Venkat Bamboo Craft", "item": "Bamboo Toothbrushes", "replaces": "plastic brush", "price": 25, "unit": "piece", "qty": 200, "phone": "919000000003"},
]

def deduct_stock(item_id, amount):
    for inv in INVENTORY:
        if inv["id"] == item_id:
            inv["qty"] = max(0, round(inv["qty"] - amount, 2))
            break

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

    # Extract numbers safely
    numbers = [float(n) for n in re.findall(r"\d+\.?\d*", speech)]
    qty = numbers[0] if len(numbers) > 0 else 10
    expense = numbers[1] if len(numbers) > 1 else 0

    item_name = "Custom Batch"
    unit = "pieces"
    fair_unit_price = 50
    total_fair_price = 500

    # 1. Chilli / Mirchi (English, Telugu, Hindi)
    if any(k in speech for k in ["chilli", "mirchi", "మిర్చి", "మిరప", "मिर्च", "मिर्ची"]):
        item_name = "Red Chilli Harvest"
        unit = "quintals"
        rate = MARKET_RATES["chilli"]["rate"]
        gross_value = qty * rate
        total_fair_price = round(gross_value - expense) if expense > 0 else round(gross_value)
        fair_unit_price = rate

    # 2. Paddy / Rice (English, Telugu, Hindi)
    elif any(k in speech for k in ["paddy", "rice", "వరి", "ధాన్యం", "धान", "चावल"]):
        item_name = "Paddy Harvest"
        unit = "quintals"
        rate = MARKET_RATES["paddy"]["rate"]
        gross_value = qty * rate
        total_fair_price = round(gross_value - expense) if expense > 0 else round(gross_value)
        fair_unit_price = rate

    # 3. Gold / Ring (English, Telugu, Hindi)
    elif any(k in speech for k in ["gold", "ring", "బంగారం", "ఉంగరం", "सोना", "सोने", "अंगूठी"]):
        item_name = "22k Gold Jewellery"
        unit = "grams"
        rate = MARKET_RATES["gold"]["rate"]
        wastage_multiplier = 1.10  # 10% standard ghat/wastage
        making_charge = 450 * qty
        total_fair_price = round((qty * rate * wastage_multiplier) + making_charge)
        fair_unit_price = round(total_fair_price / max(qty, 1))
        deduct_stock("gold", qty)

    # 4. Clay Cups / Kulhad (English, Telugu, Hindi)
    elif any(k in speech for k in ["clay", "cup", "kulhad", "మట్టి", "కప్పు", "కప్పులు", "मिट्टी", "कप", "कुल्हड़"]):
        item_name = "Terracotta Clay Cups"
        unit = "pieces"
        fair_unit_price = MARKET_RATES["clay_cup"]["rate"]
        total_fair_price = round(qty * fair_unit_price)
        bags_used = expense if expense > 0 else max(1, round(qty / 100, 1))
        deduct_stock("clay", bags_used)

    # 5. Areca Leaf Plates (English, Telugu, Hindi)
    elif any(k in speech for k in ["plate", "leaf", "విస్తరాకులు", "ప్లేట్లు", "पत्तल", "प्लेट"]):
        item_name = "Areca Leaf Plates"
        unit = "pieces"
        fair_unit_price = MARKET_RATES["leaf_plate"]["rate"]
        total_fair_price = round(qty * fair_unit_price)
        deduct_stock("leaf", round(qty / 4))

    # 6. Blacksmith / Sickle / Iron (English, Telugu, Hindi)
    elif any(k in speech for k in ["sickle", "iron", "కొడవలి", "ఇనుము", "लोहा", "दरांती"]):
        item_name = "Forged Iron Tools"
        unit = "pieces"
        fair_unit_price = MARKET_RATES["sickle"]["rate"]
        total_fair_price = round(qty * fair_unit_price)
        deduct_stock("iron", round(qty * 1.5))

    # 7. Home Skincare / Food (English, Telugu, Hindi)
    elif any(k in speech for k in ["cream", "aloe", "soap", "జెల్", "సబ్బు", "క్రీమ్", "क्रीम", "साबुन", "एलोवेरा"]):
        item_name = "Natural Skincare Jars"
        unit = "jars"
        fair_unit_price = MARKET_RATES["aloe_cream"]["rate"]
        total_fair_price = round(qty * fair_unit_price)
        deduct_stock("aloe", round(qty * 40))

    # Fallback for any custom batch
    else:
        base_cost = expense if expense > 0 else (qty * 30)
        total_fair_price = round(base_cost * 1.35)
        fair_unit_price = round(total_fair_price / max(qty, 1))

    # Multilingual spoken response
    if lang.startswith("te"):
        spoken_reply = f"మీ కనీస న్యాయమైన అమ్మకపు ధర {total_fair_price} రూపాయలు. ఒక్కో {unit} ధర {fair_unit_price} రూపాయలు."
    elif lang.startswith("hi"):
        spoken_reply = f"आपका न्यूनतम सही बिक्री मूल्य {total_fair_price} रुपये है। प्रति {unit} कीमत {fair_unit_price} रुपये है।"
    else:
        spoken_reply = f"Your minimum fair selling price is {total_fair_price} rupees, which is {fair_unit_price} rupees per {unit}."

    return jsonify({
        "item": item_name,
        "qty": int(qty) if qty.is_integer() else qty,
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
        if any(w in query for w in ["cup", "glass", "tea", "clay", "కప్పు", "మట్టి", "कप", "मिट्टी"]) and "cup" in item["item"].lower():
            matches.append(item)
        elif any(w in query for w in ["plate", "dinner", "leaf", "function", "ప్లేట్", "విస్తరాకులు", "प्लेट", "पत्तल"]) and "plate" in item["item"].lower():
            matches.append(item)
        elif any(w in query for w in ["brush", "bamboo", "tooth", "బ్రష్", "వెదురు", "ब्रश", "बांस"]) and "bamboo" in item["item"].lower():
            matches.append(item)
    if not matches:
        matches = ECO_LISTINGS
    return jsonify({"matches": matches})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
