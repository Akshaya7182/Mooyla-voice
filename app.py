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
    lang = data.get("lang", "en-IN")

    # Extract explicit quantities with units (e.g., "8g", "1g", "200 cups")
    weights = [float(n) for n in re.findall(r"(\d+\.?\d*)\s*(?:g|gm|gram|grams|kg|quintal|quintals|cup|cups|plate|plates|piece|pieces|jar|jars|గ్రా|ग्राम)", speech)]
    # Extract standalone numbers while ignoring "22" or "24" when followed by k/carat
    cleaned_speech = re.sub(r"\b(?:22|24)\s*(?:k|kt|karat|carat)\b", "", speech)
    numbers = [float(n) for n in re.findall(r"\d+\.?\d*", cleaned_speech)]

    is_rate_query = any(w in speech for w in ["rate", "current", "today", "cost", "price", "ధర", "రేటు", "भाव", "रेट", "कीमत"]) and len(weights) == 0 and len(numbers) == 0
    qty = weights if len(weights) > 0 else (1 if is_rate_query else (numbers if len(numbers) > 0 else 10))
    expense = numbers if len(numbers) > 1 and len(weights) == 0 else 0

    item_name = "Custom Batch"
    unit = "pieces"
    fair_unit_price = 50
    total_fair_price = 500
    breakdown = ""

    # 1. GOLD LOGIC (Supports English, Telugu బంగారం, Hindi सोना)
    if any(w in speech for w in ["gold", "ring", "bangle", "chain", "బంగారం", "గోల్డ్", "सोना", "गोल्ड"]):
        is_24k = any(w in speech for w in ["24", "pure", "బిస్కెట్", "शुद्ध"])
        rate = MARKET_RATES["gold_24k"]["rate"] if is_24k else MARKET_RATES["gold_22k"]["rate"]
        karat_label = "24K" if is_24k else "22K"
        unit = "gram" if qty == 1 else "grams"

        if is_rate_query or (qty == 1 and not any(w in speech for w in ["sell", "resale", "old", "make", "అమ్మ", "बेच"])):
            item_name = f"Live {karat_label} Gold Rate"
            fair_unit_price = rate
            total_fair_price = rate
            breakdown = f"22K: ₹{MARKET_RATES['gold_22k']['rate']}/g | 24K: ₹{MARKET_RATES['gold_24k']['rate']}/g"
            en_reply = f"Today's {karat_label} gold rate is {rate} rupees per gram."
            te_reply = f"ఈరోజు {karat_label} బంగారం ధర గ్రాముకు {rate} రూపాయలు."
            hi_reply = f"आज {karat_label} सोने का भाव {rate} रुपये प्रति ग्राम है।"

        elif any(w in speech for w in ["sell", "resale", "old", "అమ్మ", "बेच"]):
            item_name = f"Fair Resale Value ({qty:g}g {karat_label} Gold)"
            # Standard fair resale deducts only 2% melting margin instead of 10-15% middleman cut
            fair_unit_price = round(rate * 0.98)
            total_fair_price = round(qty * fair_unit_price)
            breakdown = f"Live ₹{rate}/g minus 2% fair melting margin (Reject >3% deductions)"
            en_reply = f"To sell {qty:g} grams of {karat_label} gold fairly, ask for {total_fair_price} rupees, which is {fair_unit_price} rupees per gram after a 2 percent melting margin."
            te_reply = f"{qty:g} గ్రాముల {karat_label} బంగారాన్ని న్యాయంగా అమ్మాలంటే {total_fair_price} రూపాయలు అడగండి. గ్రాముకు {fair_unit_price} రూపాయలు వస్తుంది."
            hi_reply = f"{qty:g} ग्राम {karat_label} सोना सही दाम पर बेचने के लिए {total_fair_price} रुपये मांगें, जो {fair_unit_price} रुपये प्रति ग्राम है।"

        else:
            item_name = f"Crafted {karat_label} Gold Jewellery ({qty:g}g)"
            wastage = round(qty * rate * 0.08)
            making = round(550 * qty)
            total_fair_price = round((qty * rate) + wastage + making)
            fair_unit_price = round(total_fair_price / max(qty, 1))
            breakdown = f"Gold ₹{round(qty*rate)} + 8% Wastage ₹{wastage} + Making ₹{making}"
            en_reply = f"Your fair selling price for {qty:g} grams of crafted {karat_label} gold is {total_fair_price} rupees."
            te_reply = f"{qty:g} గ్రాముల {karat_label} బంగారు ఆభరణానికి న్యాయమైన అమ్మకపు ధర {total_fair_price} రూపాయలు."
            hi_reply = f"{qty:g} ग्राम {karat_label} सोने के गहने की सही बिक्री कीमत {total_fair_price} रुपये है।"

    # 2. CHILLI / CROP LOGIC
    elif any(w in speech for w in ["chilli", "mirchi", "మిర్చి", "मिर्च"]):
        item_name = "Red Chilli Harvest"
        unit = "quintals"
        rate = MARKET_RATES["chilli"]["rate"]
        total_fair_price = round((qty * rate) - expense)
        fair_unit_price = rate
        breakdown = f"Mandi rate ₹{rate}/quintal"
        en_reply = f"Your minimum fair price for {qty:g} quintals of chilli is {total_fair_price} rupees."
        te_reply = f"{qty:g} క్వింటాళ్ల మిర్చికి కనీస న్యాయమైన ధర {total_fair_price} రూపాయలు."
        hi_reply = f"{qty:g} क्विंटल मिर्च का न्यूनतम सही दाम {total_fair_price} रुपये है।"

    # 3. CLAY CUPS LOGIC
    elif any(w in speech for w in ["clay", "cup", "kulhad", "మట్టి", "కప్పు", "मिट्टी", "कुल्हड़"]):
        item_name = "Terracotta Clay Cups"
        unit = "pieces"
        fair_unit_price = 4
        total_fair_price = round(qty * fair_unit_price)
        INVENTORY["qty"] = max(0, INVENTORY["qty"] - 2)
        breakdown = "Includes clay + kiln firing + artisan labor"
        en_reply = f"Your fair price for {qty:g} clay cups is {total_fair_price} rupees, or 4 rupees per cup."
        te_reply = f"{qty:g} మట్టి కప్పులకు న్యాయమైన ధర {total_fair_price} రూపాయలు. ఒక్కో కప్పు 4 రూపాయలు."
        hi_reply = f"{qty:g} मिट्टी के कुल्हड़ का सही दाम {total_fair_price} रुपये है, यानी 4 रुपये प्रति कप।"

    # 4. LEAF PLATES LOGIC
    elif any(w in speech for w in ["plate", "leaf", "విస్తరాకులు", "ప్లేట్లు", "पत्तल", "प्लेट"]):
        item_name = "Areca Leaf Plates"
        unit = "pieces"
        fair_unit_price = 3
        total_fair_price = round(qty * fair_unit_price)
        breakdown = "Eco-certified direct maker rate"
        en_reply = f"Your fair price for {qty:g} leaf plates is {total_fair_price} rupees, or 3 rupees per plate."
        te_reply = f"{qty:g} విస్తరాకు ప్లేట్లకు న్యాయమైన ధర {total_fair_price} రూపాయలు. ఒక్కో ప్లేట్ 3 రూపాయలు."
        hi_reply = f"{qty:g} पत्तल प्लेटों का सही दाम {total_fair_price} रुपये है, यानी 3 रुपये प्रति प्लेट।"

    # 5. BLACKSMITH / SICKLE LOGIC
    elif any(w in speech for w in ["sickle", "iron", "కొడవలి", "ఇనుము", "दरांती", "लोहा"]):
        item_name = "Forged Iron Sickles"
        unit = "pieces"
        fair_unit_price = 240
        total_fair_price = round(qty * fair_unit_price)
        INVENTORY["qty"] = max(0, INVENTORY["qty"] - round(qty * 1.5))
        breakdown = "Includes raw iron + coal + forging labor"
        en_reply = f"Your minimum fair selling price for {qty:g} iron sickles is {total_fair_price} rupees, or 240 rupees per sickle."
        te_reply = f"{qty:g} ఇనుప కొడవళ్లకు కనీస న్యాయమైన ధర {total_fair_price} రూపాయలు."
        hi_reply = f"{qty:g} लोहे की दरांती का न्यूनतम सही दाम {total_fair_price} रुपये है।"

    # 6. HOME SKINCARE / ALOE LOGIC
    elif any(w in speech for w in ["cream", "aloe", "soap", "క్రీమ్", "సబ్బు", "क्रीम", "साबुन"]):
        item_name = "Natural Skincare Jars"
        unit = "jars"
        fair_unit_price = 120
        total_fair_price = round(qty * fair_unit_price)
        INVENTORY["qty"] = max(0, INVENTORY["qty"] - round(qty * 40))
        breakdown = "Includes organic ingredients + packaging + margin"
        en_reply = f"Your minimum fair selling price for {qty:g} skincare jars is {total_fair_price} rupees, or 120 rupees per jar."
        te_reply = f"{qty:g} నేచురల్ స్కిన్‌కేర్ జార్లకు కనీస న్యాయమైన ధర {total_fair_price} రూపాయలు."
        hi_reply = f"{qty:g} नेचुरल स्किनकेयर जार का न्यूनतम सही दाम {total_fair_price} रुपये है।"

    # 7. GENERIC FALLBACK
    else:
        base_cost = expense if expense > 0 else (qty * 30)
        total_fair_price = round(base_cost * 1.35)
        fair_unit_price = round(total_fair_price / max(qty, 1))
        breakdown = "Base cost + 35% fair artisan margin"
        en_reply = f"Your minimum fair selling price is {total_fair_price} rupees, which is {fair_unit_price} rupees per {unit}."
        te_reply = f"మీ కనీస న్యాయమైన ధర {total_fair_price} రూపాయలు."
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
        "inventory": INVENTORY
    })

@app.route("/api/publish", methods=["POST"])
def publish_listing():
    data = request.json
    new_listing = {
        "maker": f"Local {data.get('trade', 'Maker')} (Verified Voice)",
