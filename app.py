from flask import Flask, render_template, request, jsonify
import re

app = Flask(__name__)

RATES = {"chilli": 18500, "gold_22k": 11645, "gold_24k": 12704}

STOCK = {
    "clay": {"item": "Clay (మట్టి)", "qty": 20, "unit": "bags"},
    "gold": {"item": "22k Gold Wire", "qty": 50, "unit": "grams"},
    "iron": {"item": "Iron Rod", "qty": 100, "unit": "kg"},
    "aloe": {"item": "Aloe Gel", "qty": 5000, "unit": "grams"},
}

ECO_LISTINGS = [
    {"maker": "Ramesh Pottery", "item": "Terracotta Clay Cups", "price": 4, "unit": "piece", "qty": 500, "phone": "919000000001"},
    {"maker": "Lakshmi SHG", "item": "Areca Leaf Plates", "price": 3, "unit": "piece", "qty": 800, "phone": "919000000002"},
    {"maker": "Venkat Bamboo", "item": "Bamboo Toothbrushes", "price": 25, "unit": "piece", "qty": 200, "phone": "919000000003"},
]

EN_1 = ["", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
EN_10 = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]

TE_1 = ["", "ఒకటి", "రెండు", "మూడు", "నాలుగు", "ఐదు", "ఆరు", "ఏడు", "ఎనిమిది", "తొమ్మిది", "పది", "పదకొండు", "పన్నెండు", "పదమూడు", "పద్నాలుగు", "పదిహేను", "పదహారు", "పదిహేడు", "పద్దెనిమిది", "పందొమ్మిది"]
TE_10 = ["", "", "ఇరవై", "ముప్పై", "నలభై", "యాభై", "అరవై", "డెబ్బై", "ఎనభై", "తొంభై"]

HI_1 = ["", "एक", "दो", "तीन", "चार", "पाँच", "छह", "सात", "आठ", "नौ", "दस", "ग्यारह", "बारह", "तेरह", "चौदह", "पंद्रह", "सोलह", "सत्रह", "अठारह", "उन्नीस"]
HI_10 = ["", "", "बीस", "तीस", "चालीस", "पचास", "साठ", "सत्तर", "अस्सी", "नब्बे"]

def num_words(n, lang):
    n = int(round(float(n)))
    if n == 0:
        return "సున్నా" if lang.startswith("te") else ("शून्य" if lang.startswith("hi") else "zero")
    if lang.startswith("te"):
        p = []
        if n >= 100000:
            p.append("ఒక లక్ష" if n // 100000 == 1 else num_words(n // 100000, lang) + " లక్షల")
            n %= 100000
        if n >= 1000:
            p.append("ఒక వెయ్యి" if n // 1000 == 1 else num_words(n // 1000, lang) + " వేల")
            n %= 1000
        if n >= 100:
            p.append("వంద" if n // 100 == 1 else TE_1[n // 100] + " వందల")
            n %= 100
        if n >= 20:
            p.append((TE_10[n // 10] + " " + TE_1[n % 10]).strip())
        elif n > 0:
            p.append(TE_1[n])
        return " ".join(p).strip()
    if lang.startswith("hi"):
        p = []
        if n >= 100000:
            p.append(num_words(n // 100000, lang) + " लाख")
            n %= 100000
        if n >= 1000:
            p.append(num_words(n // 1000, lang) + " हजार")
            n %= 1000
        if n >= 100:
            p.append(HI_1[n // 100] + " सौ")
            n %= 100
        if n >= 20:
            p.append((HI_10[n // 10] + " " + HI_1[n % 10]).strip())
        elif n > 0:
            p.append(HI_1[n])
        return " ".join(p).strip()
    p = []
    if n >= 100000:
        p.append(num_words(n // 100000, lang) + " lakh")
        n %= 100000
    if n >= 1000:
        p.append(num_words(n // 1000, lang) + " thousand")
        n %= 1000
    if n >= 100:
        p.append(EN_1[n // 100] + " hundred")
        n %= 100
    if n >= 20:
        p.append((EN_10[n // 10] + " " + EN_1[n % 10]).strip())
    elif n > 0:
        p.append(EN_1[n])
    return " ".join(p).strip()

def localize_speech(text, lang):
    if lang.startswith("te"):
        text = text.replace("22K", "ఇరవై రెండు క్యారెట్ల").replace("24K", "ఇరవై నాలుగు క్యారెట్ల")
    elif lang.startswith("hi"):
        text = text.replace("22K", "बाईस कैरेट").replace("24K", "चौबीस कैरेट")
    else:
        text = text.replace("22K", "twenty two karat").replace("24K", "twenty four karat")
    return re.sub(r"\d+\.?\d*", lambda m: num_words(m.group(0), lang), text)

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

    weights = [float(n) for n in re.findall(r"(\d+\.?\d*)\s*(?:g|gm|gram|grams|kg|quintal|cup|cups|plate|plates|piece|pieces|గ్రా|గ్రాము|గ్రాముల|కప్పు|కప్పులు|ప్లేట్|ప్లేట్లు|క్వింటా|ग्राम)", speech)]
    cleaned = re.sub(r"\b(?:22|24)\s*(?:k|kt|karat|carat|క్యారెట్|క్యారెట్ల)\b", "", speech)
    nums = [float(n) for n in re.findall(r"\d+\.?\d*", cleaned)]

    rate_words = ["rate", "current", "today", "cost", "price", "entha", "dhara", "ధర", "రేటు", "ఎంత", "ఈరోజు", "भाव", "रेट", "कीमत"]
    is_rate = any(w in speech for w in rate_words) and not weights and not nums
    qty = next(iter(weights), 1 if is_rate else next(iter(nums), 10))
    expense = next(iter(nums[1:]), 0) if (len(nums) > 1 and not weights) else 0

    if any(w in speech for w in ["gold", "ring", "bangaram", "bangaru", "బంగారం", "బంగారు", "గోల్డ్", "सोना", "गोल्ड"]):
        is_24k = any(w in speech for w in ["24", "pure", "బిస్కెట్", "शुद्ध"])
        rate = RATES["gold_24k"] if is_24k else RATES["gold_22k"]
        k = "24K" if is_24k else "22K"
        unit = "gram" if qty == 1 else "grams"
        if is_rate or (qty == 1 and not any(w in speech for w in ["sell", "old", "ammali", "అమ్మ", "అమ్మాలి", "बेच"])):
            item, u_price, total = f"Live {k} Gold Rate", rate, rate
            bd = f"22K: ₹{RATES['gold_22k']}/g | 24K: ₹{RATES['gold_24k']}/g"
            replies = {"en": f"Today's {k} gold rate is {rate} rupees per gram.", "te": f"ఈరోజు {k} బంగారం ధర గ్రాముకు {rate} రూపాయలు.", "hi": f"आज {k} सोने का भाव {rate} रुपये प्रति ग्राम है।"}
        elif any(w in speech for w in ["sell", "old", "ammali", "అమ్మ", "అమ్మాలి", "बेच"]):
            item, u_price, total = f"Fair Resale ({qty:g}g {k} Gold)", round(rate * 0.98), round(qty * rate * 0.98)
            bd = f"Live ₹{rate}/g minus 2% fair melting margin"
            replies = {"en": f"To sell {qty:g} grams of {k} gold fairly, ask for {total} rupees, which is {u_price} rupees per gram.", "te": f"{qty:g} గ్రాముల {k} బంగారాన్ని న్యాయంగా అమ్మాలంటే {total} రూపాయలు అడగండి. గ్రాముకు {u_price} రూపాయలు వస్తుంది.", "hi": f"{qty:g} ग्राम {k} सोना सही दाम पर बेचने के लिए {total} रुपये मांगें।"}
        else:
            total = round((qty * rate * 1.08) + (550 * qty))
            item, u_price, bd = f"Crafted {k} Gold ({qty:g}g)", round(total / max(qty, 1)), "Includes 8% wastage + artisan making"
            replies = {"en": f"Your fair price for {qty:g} grams of crafted {k} gold is {total} rupees.", "te": f"{qty:g} గ్రాముల {k} బంగారు ఆభరణానికి న్యాయమైన ధర {total} రూపాయలు.", "hi": f"{qty:g} ग्राम {k} सोने के गहने की सही कीमत {total} रुपये है।"}
    elif any(w in speech for w in ["chilli", "mirchi", "మిర్చి", "मिर्च"]):
        item, unit, u_price, total, bd = "Red Chilli Harvest", "quintals", RATES["chilli"], round((qty * RATES["chilli"]) - expense), f"Mandi rate ₹{RATES['chilli']}/quintal"
        replies = {"en": f"Your minimum fair price for {qty:g} quintals of chilli is {total} rupees.", "te": f"{qty:g} క్వింటాళ్ల మిర్చికి కనీస న్యాయమైన ధర {total} రూపాయలు.", "hi": f"{qty:g} क्विंटल मिर्च का न्यूनतम सही दाम {total} रुपये है।"}
    elif any(w in speech for w in ["clay", "cup", "matti", "kappu", "మట్టి", "కప్పు", "కప్పులు", "मिट्टी", "कुल्हड़"]):
        item, unit, u_price, total, bd = "Terracotta Clay Cups", "pieces", 4, round(qty * 4), "Clay + kiln firing + artisan labor"
        STOCK["clay"]["qty"] = max(0, STOCK["clay"]["qty"] - 2)
        replies = {"en": f"Your fair price for {qty:g} clay cups is {total} rupees, or 4 rupees per cup.", "te": f"{qty:g} మట్టి కప్పులకు న్యాయమైన ధర {total} రూపాయలు. ఒక్కో కప్పు 4 రూపాయలు.", "hi": f"{qty:g} मिट्टी के कुल्हड़ का सही दाम {total} रुपये है।"}
    elif any(w in speech for w in ["plate", "leaf", "vistaraaku", "విస్తరాకు", "ప్లేట్", "ప్లేట్లు", "पत्तल", "प्लेट"]):
        item, unit, u_price, total, bd = "Areca Leaf Plates", "pieces", 3, round(qty * 3), "Eco-certified direct maker rate"
        replies = {"en": f"Your fair price for {qty:g} leaf plates is {total} rupees, or 3 rupees per plate.", "te": f"{qty:g} విస్తరాకు ప్లేట్లకు న్యాయమైన ధర {total} రూపాయలు. ఒక్కో ప్లేట్ 3 రూపాయలు.", "hi": f"{qty:g} पत्तल प्लेटों का सही दाम {total} रुपये है।"}
    else:
        base = expense if expense > 0 else (qty * 30)
        total = round(base * 1.35)
        item, unit, u_price, bd = "Custom Batch", "pieces", round(total / max(qty, 1)), "Base cost + 35% fair artisan margin"
        replies = {"en": f"Your minimum fair selling price is {total} rupees.", "te": f"మీ కనీస న్యాయమైన ధర {total} రూపాయలు. ఒక్కో వస్తువు ధర {u_price} రూపాయలు.", "hi": f"आपका न्यूनतम सही मूल्य {total} रुपये है।"}

    key = "te" if lang.startswith("te") else ("hi" if lang.startswith("hi") else "en")
    return jsonify({"item": item, "qty": qty, "unit": unit, "fair_unit_price": u_price, "total_fair_price": total, "breakdown": bd, "spoken_reply": localize_speech(replies[key], lang), "inventory": list(STOCK.values())})

@app.route("/api/publish", methods=["POST"])
def publish_listing():
    d = request.json or {}
    ECO_LISTINGS.insert(0, {"maker": f"Local {d.get('trade', 'Maker')} (Verified)", "item": d.get("item", "Eco Item"), "price": d.get("price", 5), "unit": d.get("unit", "piece"), "qty": int(d.get("qty", 50)), "phone": "919000000099"})
    return jsonify({"status": "published", "listings": ECO_LISTINGS})

@app.route("/api/eco-search", methods=["POST"])
def eco_search():
    q = (request.json or {}).get("query", "").lower()
    matches = [i for i in ECO_LISTINGS if (any(w in q for w in ["cup", "clay", "matti", "కప్పు", "कप"]) and "cup" in i["item"].lower()) or (any(w in q for w in ["plate", "leaf", "ప్లేట్", "प्लेट"]) and "plate" in i["item"].lower())]
    return jsonify({"matches": matches or ECO_LISTINGS})

