"""
Personal Finance Tracker - AI/ML Microservice
Models implemented:
- TF-IDF + Logistic Regression (transaction categorization)
- RapidFuzz Token Sort Ratio (fuzzy text cleaning before TF-IDF)
- Isolation Forest (anomaly detection primary)
- Z-Score / IQR (anomaly detection fallback)
- Linear Regression (trend analysis)
- ARIMA (monthly forecasting - activates after 6+ months data)
- Linear Extrapolation (goal prediction)
- Rule-based scoring (saving tips)
"""

from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional
import numpy as np
import re
import warnings

warnings.filterwarnings("ignore")

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import IsolationForest
from sklearn.pipeline import Pipeline
from rapidfuzz import process, fuzz
from statsmodels.tsa.arima.model import ARIMA

app = FastAPI(title="Finance Tracker AI Service", version="3.0.0")

# ─── Training Data ────────────────────────────────────────────────────────────

TRAINING_DATA = [
    # Food & Dining
    ("mcdonalds burger king", "Food & Dining"),
    ("kfc chicken restaurant", "Food & Dining"),
    ("pizza hut dominos", "Food & Dining"),
    ("swiggy zomato food delivery", "Food & Dining"),
    ("swiggy order food", "Food & Dining"),
    ("zomato order delivery", "Food & Dining"),
    ("uber eats food order", "Food & Dining"),
    ("grocery store supermarket", "Food & Dining"),
    ("cafe coffee starbucks", "Food & Dining"),
    ("lunch dinner breakfast", "Food & Dining"),
    ("restaurant dining eat", "Food & Dining"),
    ("bakery snacks juice bar", "Food & Dining"),
    ("hotel food meal", "Food & Dining"),
    ("fast food takeaway", "Food & Dining"),
    ("milk bread eggs vegetables", "Food & Dining"),
    ("canteen mess food", "Food & Dining"),
    ("biryani curry noodles", "Food & Dining"),
    ("food order online", "Food & Dining"),
    ("dinner lunch meal", "Food & Dining"),
    ("chai tea snack", "Food & Dining"),
    # Transportation
    ("uber ola cab ride", "Transportation"),
    ("uber ride cab", "Transportation"),
    ("ola cab auto", "Transportation"),
    ("taxi auto rickshaw", "Transportation"),
    ("bus metro train ticket", "Transportation"),
    ("petrol diesel fuel station", "Transportation"),
    ("parking toll highway", "Transportation"),
    ("rapido bike taxi", "Transportation"),
    ("lyft ride share", "Transportation"),
    ("flight airline airfare", "Transportation"),
    ("railway irctc ticket", "Transportation"),
    ("vehicle maintenance service", "Transportation"),
    ("car repair garage", "Transportation"),
    ("bike scooter rental", "Transportation"),
    ("metro card recharge", "Transportation"),
    # Housing
    ("rent apartment flat", "Housing"),
    ("house maintenance repair", "Housing"),
    ("electricity bill power", "Housing"),
    ("water bill utility", "Housing"),
    ("internet broadband wifi", "Housing"),
    ("gas cylinder lpg", "Housing"),
    ("property tax society", "Housing"),
    ("furniture home decor", "Housing"),
    ("plumber electrician repair", "Housing"),
    ("painting renovation construction", "Housing"),
    ("rent payment monthly", "Housing"),
    ("society maintenance charges", "Housing"),
    # Healthcare
    ("doctor hospital clinic", "Healthcare"),
    ("medicine pharmacy tablet", "Healthcare"),
    ("lab test blood report", "Healthcare"),
    ("dental teeth checkup", "Healthcare"),
    ("eye glasses contact lens", "Healthcare"),
    ("health insurance premium", "Healthcare"),
    ("physiotherapy gym fitness", "Healthcare"),
    ("surgery operation medical", "Healthcare"),
    ("vaccination injection health", "Healthcare"),
    ("ayurveda homeopathy medicine", "Healthcare"),
    ("apollo pharmacy medicine", "Healthcare"),
    ("medplus pharmacy drugs", "Healthcare"),
    # Entertainment
    ("netflix amazon prime subscription", "Entertainment"),
    ("netflix subscription monthly", "Entertainment"),
    ("spotify music streaming", "Entertainment"),
    ("movie cinema theatre ticket", "Entertainment"),
    ("gaming playstation xbox", "Entertainment"),
    ("concert event show", "Entertainment"),
    ("disney hotstar zee5", "Entertainment"),
    ("youtube premium subscription", "Entertainment"),
    ("book novel magazine", "Entertainment"),
    ("sports match stadium", "Entertainment"),
    ("amusement park recreation", "Entertainment"),
    ("ott platform subscription", "Entertainment"),
    # Shopping
    ("amazon flipkart online order", "Shopping"),
    ("amazon order purchase", "Shopping"),
    ("flipkart shopping delivery", "Shopping"),
    ("clothes shirt pants dress", "Shopping"),
    ("shoes footwear sandals", "Shopping"),
    ("electronics mobile phone", "Shopping"),
    ("laptop computer gadget", "Shopping"),
    ("mall store retail purchase", "Shopping"),
    ("watch jewelry accessories", "Shopping"),
    ("bag wallet purse", "Shopping"),
    ("cosmetics beauty skincare", "Shopping"),
    ("household items kitchen", "Shopping"),
    ("myntra ajio fashion", "Shopping"),
    # Education
    ("school college university fees", "Education"),
    ("tuition coaching class", "Education"),
    ("udemy coursera online course", "Education"),
    ("books stationery notebook", "Education"),
    ("exam fee certification", "Education"),
    ("library subscription learning", "Education"),
    ("workshop seminar training", "Education"),
    ("student loan fee admission", "Education"),
    ("byju unacademy online learning", "Education"),
    # Travel
    ("hotel resort booking", "Travel"),
    ("airbnb vacation stay", "Travel"),
    ("holiday trip tour package", "Travel"),
    ("visa passport travel", "Travel"),
    ("travel insurance trip", "Travel"),
    ("sightseeing tourism guide", "Travel"),
    ("beach mountain trekking", "Travel"),
    ("makemytrip goibibo booking", "Travel"),
    ("oyo hotel stay", "Travel"),
    # Salary
    ("salary payroll wages", "Salary"),
    ("monthly salary credit", "Salary"),
    ("employer payment wages", "Salary"),
    ("stipend fellowship grant", "Salary"),
    ("bonus incentive reward", "Salary"),
    ("salary credited account", "Salary"),
    ("payroll payment monthly", "Salary"),
    # Freelance
    ("freelance project payment", "Freelance"),
    ("client payment invoice", "Freelance"),
    ("consulting contract work", "Freelance"),
    ("upwork fiverr freelancer", "Freelance"),
    ("design development project", "Freelance"),
    ("project payment received", "Freelance"),
    # Investment
    ("mutual fund sip investment", "Investment"),
    ("stock market shares equity", "Investment"),
    ("fixed deposit fd bank", "Investment"),
    ("gold silver commodity", "Investment"),
    ("crypto bitcoin ethereum", "Investment"),
    ("zerodha groww trading", "Investment"),
    ("sip investment monthly", "Investment"),
    ("stock purchase equity", "Investment"),
    # Personal Care
    ("salon haircut grooming", "Personal Care"),
    ("spa massage beauty parlour", "Personal Care"),
    ("gym membership fitness", "Personal Care"),
    ("personal hygiene soap shampoo", "Personal Care"),
    ("haircut salon visit", "Personal Care"),
    ("beauty parlour makeup", "Personal Care"),
    # Utilities
    ("electricity water gas bill", "Utilities"),
    ("mobile phone recharge", "Utilities"),
    ("broadband internet bill", "Utilities"),
    ("dth cable tv subscription", "Utilities"),
    ("insurance premium payment", "Utilities"),
    ("phone recharge prepaid", "Utilities"),
    ("electricity bill payment", "Utilities"),
    # Other
    ("transfer payment send", "Other"),
    ("atm withdrawal cash", "Other"),
    ("bank charge fee penalty", "Other"),
    ("donation charity ngo", "Other"),
    ("gift present occasion", "Other"),
]

# ─── Known Merchant Names for RapidFuzz Matching ─────────────────────────────

KNOWN_MERCHANTS = [
    "mcdonalds",
    "burger king",
    "kfc",
    "pizza hut",
    "dominos",
    "swiggy",
    "zomato",
    "uber eats",
    "starbucks",
    "cafe coffee day",
    "uber",
    "ola",
    "rapido",
    "lyft",
    "irctc",
    "indigo",
    "air india",
    "amazon",
    "flipkart",
    "myntra",
    "ajio",
    "nykaa",
    "meesho",
    "netflix",
    "spotify",
    "amazon prime",
    "hotstar",
    "zee5",
    "apollo pharmacy",
    "medplus",
    "1mg",
    "practo",
    "udemy",
    "coursera",
    "byju",
    "unacademy",
    "zerodha",
    "groww",
    "paytm money",
    "coinswitch",
    "hdfc bank",
    "sbi",
    "icici bank",
    "axis bank",
    "airtel",
    "jio",
    "vodafone",
    "bsnl",
    "upwork",
    "fiverr",
    "freelancer",
    "makemytrip",
    "goibibo",
    "oyo",
    "airbnb",
]

# ─── Train TF-IDF + Logistic Regression ──────────────────────────────────────

print("Training TF-IDF + Logistic Regression model...")

train_descriptions = [item[0] for item in TRAINING_DATA]
train_labels = [item[1] for item in TRAINING_DATA]

tfidf_pipeline = Pipeline(
    [
        (
            "tfidf",
            TfidfVectorizer(
                ngram_range=(1, 2),
                max_features=1000,
                sublinear_tf=True,
                strip_accents="unicode",
                analyzer="word",
                token_pattern=r"\w{2,}",
                min_df=1,
            ),
        ),
        (
            "clf",
            LogisticRegression(
                max_iter=1000,
                random_state=42,
                C=5.0,
                solver="lbfgs",
                multi_class="multinomial",
            ),
        ),
    ]
)

tfidf_pipeline.fit(train_descriptions, train_labels)
print(
    f"Model trained on {len(train_descriptions)} examples across {len(set(train_labels))} categories"
)


# ─── Text Preprocessing with RapidFuzz ───────────────────────────────────────


def preprocess_text(text: str) -> str:
    if not text:
        return ""

    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    noise = [
        "pos",
        "upi",
        "neft",
        "imps",
        "ref",
        "txn",
        "id",
        "no",
        "dr",
        "cr",
        "debit",
        "credit",
        "payment",
        "purchase",
    ]
    words = [w for w in text.split() if w not in noise and len(w) > 1]
    cleaned = " ".join(words)

    if not cleaned:
        return ""

    enhanced_words = []
    for word in cleaned.split():
        match = process.extractOne(
            word,
            KNOWN_MERCHANTS,
            scorer=fuzz.token_sort_ratio,
            score_cutoff=75,
        )
        if match:
            enhanced_words.append(match[0].replace(" ", "_"))
        else:
            enhanced_words.append(word)

    return " ".join(enhanced_words)


# ─── Pydantic Models ──────────────────────────────────────────────────────────


class Transaction(BaseModel):
    description: str
    amount: float
    category: Optional[str] = None


class TransactionList(BaseModel):
    transactions: List[Transaction]


class AnomalyRequest(BaseModel):
    amounts: List[float]
    category: str


class TrendRequest(BaseModel):
    monthly_data: List[dict]


class GoalRequest(BaseModel):
    target_amount: float
    current_amount: float
    monthly_savings: float


# ─── Routes ───────────────────────────────────────────────────────────────────


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "finance-ai",
        "version": "3.0.0",
        "models": [
            "TF-IDF + Logistic Regression",
            "RapidFuzz Token Sort Ratio",
            "Isolation Forest",
            "Z-Score",
            "ARIMA",
            "Linear Regression",
        ],
    }


@app.post("/categorize")
def categorize(req: TransactionList):
    results = []
    for tx in req.transactions:
        if tx.category and tx.category not in ["Other", "other", ""]:
            results.append(
                {
                    "description": tx.description,
                    "category": tx.category,
                    "auto": False,
                    "confidence": 1.0,
                    "model": "manual",
                }
            )
            continue

        clean_desc = preprocess_text(tx.description)

        if not clean_desc:
            results.append(
                {
                    "description": tx.description,
                    "category": "Other",
                    "auto": True,
                    "confidence": 0.0,
                    "model": "fallback",
                }
            )
            continue

        predicted_category = tfidf_pipeline.predict([clean_desc])[0]
        probabilities = tfidf_pipeline.predict_proba([clean_desc])[0]
        confidence = float(max(probabilities))

        # Lowered threshold to 0.15 for better categorization
        final_category = predicted_category if confidence > 0.15 else "Other"

        results.append(
            {
                "description": tx.description,
                "cleaned": clean_desc,
                "category": final_category,
                "auto": True,
                "confidence": round(confidence, 3),
                "model": "rapidfuzz + tfidf_logistic_regression",
            }
        )

    return {"results": results, "total": len(results)}


@app.post("/categorize/single")
def categorize_single(data: dict):
    description = data.get("description", "")
    clean_desc = preprocess_text(description)

    if not clean_desc:
        return {"category": "Other", "confidence": 0.0}

    predicted = tfidf_pipeline.predict([clean_desc])[0]
    probs = tfidf_pipeline.predict_proba([clean_desc])[0]
    confidence = float(max(probs))

    classes = tfidf_pipeline.classes_
    top_indices = np.argsort(probs)[::-1][:3]
    top_predictions = [
        {"category": classes[i], "confidence": round(float(probs[i]), 3)}
        for i in top_indices
    ]

    return {
        "description": description,
        "cleaned": clean_desc,
        # Lowered threshold to 0.15 for better categorization
        "category": predicted if confidence > 0.15 else "Other",
        "confidence": round(confidence, 3),
        "top_predictions": top_predictions,
        "model": "rapidfuzz + tfidf_logistic_regression",
    }


@app.post("/anomalies")
def detect_anomalies(req: AnomalyRequest):
    if len(req.amounts) < 5:
        return {
            "anomalies": [],
            "message": "Need at least 5 transactions for anomaly detection",
        }

    amounts = np.array(req.amounts).reshape(-1, 1)
    mean = float(np.mean(amounts))
    std = float(np.std(amounts))
    z_scores = np.abs((amounts - mean) / std) if std > 0 else np.zeros_like(amounts)

    iso = IsolationForest(contamination=0.1, random_state=42)
    iso.fit(amounts)
    iso_labels = iso.predict(amounts)

    anomaly_flags = []
    for i, amount in enumerate(req.amounts):
        z = float(z_scores[i][0])
        iso_anomaly = bool(iso_labels[i] == -1)
        z_anomaly = z > 2.5
        is_anomaly = z_anomaly or iso_anomaly

        anomaly_flags.append(
            {
                "amount": amount,
                "z_score": round(z, 3),
                "is_anomaly": is_anomaly,
                "iso_flag": iso_anomaly,
                "z_flag": z_anomaly,
                "category": req.category,
                "mean": round(mean, 2),
                "std": round(std, 2),
            }
        )

    return {
        "anomalies": anomaly_flags,
        "category": req.category,
        "total_anomalies": sum(1 for a in anomaly_flags if a["is_anomaly"]),
        "model": "isolation_forest + z_score",
    }


@app.post("/trend")
def analyze_trend(req: TrendRequest):
    if len(req.monthly_data) < 2:
        return {"trend": "insufficient_data"}

    expenses = [float(d.get("expense", 0)) for d in req.monthly_data]
    x = np.arange(len(expenses))
    y = np.array(expenses)

    coeffs = np.polyfit(x, y, 1)
    slope = float(coeffs[0])
    intercept = float(coeffs[1])
    linear_pred = max(slope * len(expenses) + intercept, 0)
    trend_label = (
        "increasing" if slope > 50 else "decreasing" if slope < -50 else "stable"
    )

    arima_pred = None
    if len(expenses) >= 6:
        try:
            model = ARIMA(expenses, order=(1, 1, 1))
            fitted = model.fit()
            forecast = fitted.forecast(steps=1)
            arima_pred = round(float(max(forecast[0], 0)), 2)
        except Exception:
            arima_pred = None

    return {
        "slope": round(slope, 2),
        "trend": trend_label,
        "predicted_next_month_linear": round(linear_pred, 2),
        "predicted_next_month_arima": arima_pred,
        "predicted_next_month": (
            arima_pred if arima_pred is not None else round(linear_pred, 2)
        ),
        "data_points": len(expenses),
        "model": "arima" if arima_pred is not None else "linear_regression",
    }


@app.post("/goal-prediction")
def predict_goal(req: GoalRequest):
    remaining = req.target_amount - req.current_amount
    if req.monthly_savings <= 0:
        return {"months_needed": None, "message": "No monthly savings data available"}

    months_needed = remaining / req.monthly_savings
    return {
        "months_needed": round(months_needed, 1),
        "suggested_contribution": round(req.monthly_savings, 2),
        "remaining": round(remaining, 2),
        "model": "linear_extrapolation",
    }


@app.post("/saving-tips")
def generate_tips(data: dict):
    categories = data.get("top_categories", [])
    tips = []
    rules = {
        "Food & Dining": (
            "Try meal prepping at home to reduce dining out costs.",
            0.20,
        ),
        "Entertainment": ("Review subscriptions and cancel unused ones.", 0.30),
        "Shopping": ("Apply the 24-hour rule before non-essential purchases.", 0.15),
        "Transportation": ("Consider carpooling or public transit to cut costs.", 0.15),
        "Personal Care": ("Look for combo deals at salons and buy in bulk.", 0.10),
        "Utilities": ("Switch to energy-efficient appliances to reduce bills.", 0.10),
    }
    for cat in categories:
        name = cat.get("category", "")
        amount = cat.get("total", 0)
        if name in rules:
            tip, rate = rules[name]
            tips.append(
                {
                    "category": name,
                    "suggestion": tip,
                    "potential_saving": round(amount * rate, 2),
                }
            )
        else:
            tips.append(
                {
                    "category": name,
                    "suggestion": f"Track your {name} spending more carefully.",
                    "potential_saving": round(amount * 0.10, 2),
                }
            )
    return {"tips": tips, "model": "rule_based_scoring"}


@app.get("/model-info")
def model_info():
    return {
        "models": [
            {
                "name": "TF-IDF + Logistic Regression",
                "task": "Transaction categorization",
                "training_samples": len(TRAINING_DATA),
                "categories": list(set(train_labels)),
                "library": "scikit-learn",
            },
            {
                "name": "RapidFuzz Token Sort Ratio",
                "task": "Fuzzy text cleaning before categorization",
                "known_merchants": len(KNOWN_MERCHANTS),
                "library": "rapidfuzz",
            },
            {
                "name": "Isolation Forest",
                "task": "Anomaly detection primary",
                "library": "scikit-learn",
            },
            {
                "name": "Z-Score",
                "task": "Anomaly detection fallback",
                "library": "numpy",
            },
            {
                "name": "ARIMA",
                "task": "Monthly forecasting (6+ months data)",
                "library": "statsmodels",
            },
            {
                "name": "Linear Regression",
                "task": "Trend analysis (less than 6 months)",
                "library": "numpy",
            },
            {
                "name": "Linear Extrapolation",
                "task": "Goal completion prediction",
                "library": "numpy",
            },
            {
                "name": "Rule-based Scoring",
                "task": "Saving recommendations",
                "library": "custom python",
            },
        ]
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
