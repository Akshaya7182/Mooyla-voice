 from flask import Flask, render_template, request, jsonify
import re

app = Flask(__name__)

# Live India Market Rates (INR — Nov 30, 2026)
MARKET_RATES = {
    "chilli": {"unit": "quintal", "rate": 18500},
    "paddy": {"unit": "quintal", "rate": 2300},
    "gold_22k": {"unit": "gram", "rate": 11645},
    "gold_24k": {"unit": "gram", "rate": 12704},
}

STOCK = {
    "clay": {"item": "Clay (మట్టి)", "qty": 20, "unit": "bags"},
    "gold": {"item": "22k Gold Wire", "qty": 50, "unit": "grams"},
    "iron": {"item": "Iron Rod", "qty": 100, "unit": "kg"},
    "aloe": {"item": "Aloe Gel", "qty": 5000, "unit": "grams"},
}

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
    return jsonify({"inventory": list(STOCK.values()), "listings": ECO_LISTINGS})

@app.route("/api/maker", methods=["POST"])
def process_maker():
    data = request.json or {}
    speech = data.get("speech", "").lower().strip()
    lang = data.get("lang", "te-IN")

    weights = [float(n) for n in re.findall(r"(\d+\.?\d*)\s*(?:g|gm|gram|grams|kg|quintal|quintals|cup|cups|plate|plates|piece|pieces|jar|jars|గ్రా|గ్రాము|గ్రాముల|కప్పు|కప్పులు|ప్లేట్|ప్లేట్లు|క్వింటా|ग्राम)", speech)]
    cleaned_speech = re.sub(r"\b(?:22|24)\s*(?:k|kt|karat|carat|క్యారెట్|క్యారెట్ల)\b", "", speech)
    numbers = [float(n) for n in re.findall(r"\d+\.?\d*", cleaned_speech)]

    rate_words = ["rate", "current", "today", "cost", "price", "entha", "dhara", "retu", "ధర", "రేటు", "ఎంత", "ఈరోజు", "भाव", "रेट", "कीमत"]
    is_rate_query = any(w in speech for w in rate_words) and len(weights) == 0 and len(numbers) == 0

    first_weight = next(iter(weights), None)
    first_number = next(iter(numbers), None)
    second_number = next(iter(numbers[1:]), 0)

    if first_weight is not None:
        qty = first_weight
    elif is_rate_query:
        qty = 1
    elif first_number is not None:
        qty = first_number
    else:
        qty = 10

    expense = second_number if (len(numbers) > 1 and len(weights) == 0) else 0

    item_name = "Custom Batch"
    unit = "pieces"
    fair_unit_price = 50
    total_fair_price = 500
    breakdown = ""

    gold_words = ["gold", "ring", "bangle", "chain", "bangaram", "bangaru", "ungaram", "బంగారం", "బంగారు", "గోల్డ్", "ఉంగరం", "सोना", "गोल्ड"]
    sell_words = ["sell", "resale", "old", "ammali", "ammakam", "అమ్మ", "అమ్మాలి", "అమ్మకం", "बेच"]

    if any(w in speech for w in gold_words):
        is_24k = any(w in speech for w in ["24", "pure", "biscuit", "బిస్కెట్", "शुद्ध"])
        rate = MARKET_RATES["gold_24k"]["rate"] if is_24k else MARKET_RATES["gold_22k"]["rate"]
        karat_label = "24K" if is_24k else "22K"
        unit = "gram" if qty == 1 else "grams"

        if is_rate_query or (qty == 1 and not any(w in speech for w in sell_words)):
            item_name = f"Live {karat_label} Gold Rate"
            fair_unit_price = rate
            total_fair_price = rate
            breakdown = f"22K: ₹{MARKET_RATES['gold_22k']['rate']}/g | 24K: ₹{MARKET_RATES['gold_24k']['rate']}/g"
            en_reply = f"Today's {karat_label} gold rate is {rate} rupees per gram."
            te_reply = f"ఈరోజు {karat_label} బంగారం ధర గ్రాముకు {rate} రూపాయలు."
            hi_reply = f"आज {karat_label} सोने का भाव {rate} रुपये प्रति ग्राम है।"

        elif any(w in speech for w in sell_words):
            item_name = f"Fair Resale Value ({qty:g}g {karat_label} Gold)"
            fair_unit_price = round(rate * 0.98)
            total_fair_price = round(qty * fair_unit_price)
            breakdown = f"Live ₹{rate}/g minus 2% fair melting margin"
            en_reply = f"To sell {qty:g} grams of {karat_label} gold fairly, ask for {total_fair_price} rupees, which is {fair_unit_price} rupees per gram."
            te_reply = f"{qty:g} గ్రాముల {karat_label} బంగారాన్ని న్యాయంగా అమ్మాలంటే {total_fair_price} రూపాయలు అడగండి. గ్రాముకు {fair_unit_price} రూపాయలు వస్తుంది."
            hi_reply = f"{qty:g} ग्राम {karat_label} सोना सही दाम पर बेचने के लिए {total_fair_price} रुपये मांगें।"

        else:
            item_name = f"Crafted {karat_label} Gold Jewellery ({qty:g}g)"
            wastage = round(qty * rate * 0.08)
            making = round(550 * qty)
            total_fair_price = round((qty * rate) + wastage + making)
            fair_unit_price = round(total_fair_price / max(qty, 1))
            breakdown = f"Gold ₹{round(qty * rate)} + 8% Wastage ₹{wastage} + Making ₹{making}"
            en_reply = f"Your fair selling price for {qty:g} grams of crafted {karat_label} gold is {total_fair_price} rupees."
            te_reply = f"{qty:g} గ్రాముల {karat_label} బంగారు ఆభరణానికి న్యాయమైన ధర {total_fair_price} రూపాయలు."
            hi_reply = f"{qty:g} ग्राम {karat_label} सोने के गहने की सही कीमत {total_fair_price} रुपये है।"

    elif any(w in speech for w in ["chilli", "mirchi", "panta", "మిర్చి", "పంట", "मिर्च"]):
        item_name = "Red Chilli Harvest"
        unit = "quintals"
        rate = MARKET_RATES["chilli"]["rate"]
        total_fair_price = round((qty * rate) - expense)
        fair_unit_price = rate
        breakdown = f"Mandi rate ₹{rate}/quintal"
        en_reply = f"Your minimum fair price for {qty:g} quintals of chilli is {total_fair_price} rupees."
        te_reply = f"{qty:g} క్వింటాళ్ల మిర్చికి కనీస న్యాయమైన ధర {total_fair_price} రూపాయలు."
        hi_reply = f"{qty:g} क्विंटल मिर्च का न्यूनतम सही दाम {total_fair_price} रुपये है।"

    elif any(w in speech for w in ["clay", "cup", "kulhad", "matti", "kappu", "kappulu", "మట్టి", "కప్పు", "కప్పులు", "मिट्टी", "कुल्हड़"]):
        item_name = "Terracotta Clay Cups"
        unit = "pieces"
        fair_unit_price = 4
        total_fair_price = round(qty * fair_unit_price)
        STOCK["clay"]["qty"] = max(0, STOCK["clay"]["qty"] - 2)
        breakdown = "Clay + kiln firing + artisan labor"
        en_reply = f"Your fair price for {qty:g} clay cups is {total_fair_price} rupees, or 4 rupees per cup."
        te_reply = f"{qty:g} మట్టి కప్పులకు న్యాయమైన ధర {total_fair_price} రూపాయలు. ఒక్కో కప్పు 4 రూపాయలు."
        hi_reply = f"{qty:g} मिट्टी के कुल्हड़ का सही दाम {total_fair_price} रुपये है।"

    elif any(w in speech for w in ["plate", "leaf", "vistaraaku", "platelu", "విస్తరాకు", "విస్తరాకులు", "ప్లేట్", "ప్లేట్లు", "पत्तल", "प्लेट"]):
        item_name = "Areca Leaf Plates"
        unit = "pieces"
        fair_unit_price = 3
        total_fair_price = round(qty * fair_unit_price)
        breakdown = "Eco-certified direct maker rate"
        en_reply = f"Your fair price for {qty:g} leaf plates is {total_fair_price} rupees, or 3 rupees per plate."
        te_reply = f"{qty:g} విస్తరాకు ప్లేట్లకు న్యాయమైన ధర {total_fair_price} రూపాయలు. ఒక్కో ప్లేట్ 3 రూపాయలు."
        hi_reply = f"{qty:g} पत्तल प्लेटों का सही दाम {total_fair_price} रुपये है।"

    else:
        base_cost = expense if expense > 0 else (qty * 30)
        total_fair_price = round(base_cost * 1.35)
        fair_unit_price = round(total_fair_price / max(qty, 1))
        breakdown = "Base cost + 35% fair artisan margin"
        en_reply = f"Your minimum fair selling price is {total_fair_price} rupees."
        te_reply = f"మీ కనీస న్యాయమైన ధర {total_fair_price} రూపాయలు. ఒక్కో వస్తువు ధర {fair_unit_price} రూపాయలు."
        hi_reply = f"आपका न्यूनतम सही मूल्य {total_fair_price} रुपये है।"

    if lang.startswith("te"):
        spoken_reply = te_reply
    elif lang.startswith("hi"):
        spoken_reply = hi_reply
    else:
        spoken_reply = en_reply

    return jsonify({
        "item": item_name,
        "qty": qty,
        "unit": unit,
        "fair_unit_price": fair_unit_price,
        "total_fair_price": total_fair_price,
        "breakdown": breakdown,
        "spoken_reply": spoken_reply,
        "inventory": list(STOCK.values())
    })

@app.route("/api/publish", methods=["POST"])
def publish_listing():
    data = request.json or {}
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
    query = (request.json or {}).get("query", "").lower()
    matches = []
    for item in ECO_LISTINGS:
        if any(word in query for word in ["cup", "glass", "tea", "clay", "matti", "kappu", "కప్పు", "कप"]) and "cup" in item["item"].lower():
            matches.append(item)
        elif any(word in query for word in ["plate", "dinner", "leaf", "vistaraaku", "ప్లేట్", "प्लेट"]) and "plate" in item["item"].lower():
            matches.append(item)
        elif any(word in query for word in ["brush", "bamboo", "tooth"]) and "bamboo" in item["item"].lower():
            matches.append(item)
    if not matches:
        matches = ECO_LISTINGS
    return jsonify({"matches": matches})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
