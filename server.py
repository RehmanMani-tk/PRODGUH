"""Backend for the coach: an accessible money coach for visually impaired people.

Run:  .venv\\Scripts\\python server.py   then open http://localhost:5000
"""
import math
import os
import re
from pathlib import Path

from dotenv import dotenv_values, load_dotenv
from flask import Flask, jsonify, request, send_from_directory
from google import genai
from google.genai import errors, types

HERE = Path(__file__).resolve().parent
load_dotenv(HERE / ".env")  # personal settings (never shared)

# ---------------------------------------------------------------------------
# The ONE place to change the app's name. The web page reads it from /api/config.
APP_NAME = "the coach"
# ---------------------------------------------------------------------------

# Models are tried in order; later ones are fallbacks if one is busy or retired.
# Checked Nov 2026: the Gemma 4 models (gemma-4-26b-a4b-it, gemma-4-31b-it) work
# with this key, but they always "think" first and took 40-100 seconds or failed,
# which is too slow for a voice app. A fast Gemini model answers in ~3 seconds.
# To try Gemma anyway, put GEMMA_MODEL=gemma-4-26b-a4b-it in .env.
MODELS = (
    [os.environ["GEMMA_MODEL"]]
    if os.getenv("GEMMA_MODEL")
    else ["gemini-3.5-flash-lite", "gemini-3.5-flash"]
)
TIMEOUT_MS = 30_000  # give up after 30 seconds rather than leave the user waiting

def find_api_key():
    """Use a personal key from .env first, then the shared team key in team.env.

    Skips the "your-key-here" placeholder. Accepts GEMMA_API_KEY or GEMINI_API_KEY.
    """
    sources = (os.environ, dotenv_values(HERE / ".env"), dotenv_values(HERE / "team.env"))
    for source in sources:
        for name in ("GEMMA_API_KEY", "GEMINI_API_KEY"):
            value = (source.get(name) or "").strip()
            if value and value != "your-key-here":
                return value
    return None


API_KEY = find_api_key()

LANGUAGES = {
    "en-GB": "English",
    "cy-GB": "Welsh",
    "pl-PL": "Polish",
    "ro-RO": "Romanian",
    "ur-PK": "Urdu",
    "pa-IN": "Punjabi",
    "bn-BD": "Bengali",
    "ar-SA": "Arabic",
    "es-ES": "Spanish",
}

MONEY_FIELDS = ["income", "bills", "food_travel", "other", "savings", "goal"]
MAX_AMOUNT = 10_000_000  # sanity limit so typos like 10000000000 are rejected

# Gemma has no separate system message, so these rules go at the top of the prompt.
RULES = f"""You are {APP_NAME}, a calm, friendly money coach for people who are blind or partially sighted. Your replies are read aloud.

RULES. Follow every rule:
1. Reply only in {{language}}.
2. Use short, plain sentences. No markdown, no bullet symbols, no asterisks, no headings, no emojis.
3. Say amounts in words, for example "two hundred and fifty pounds", not "£250".
4. Use ONLY the numbers in the FACTS section. Never calculate new numbers and never invent numbers.
5. Give at most three tips. For each tip, say why it helps this person.
6. If something is uncertain, say so calmly and simply.
7. You give general guidance, not regulated financial advice. Say this briefly once.
8. Never recommend a specific loan, lender, credit card, investment, bank or financial product.
9. The person stays in control. Offer options, do not give orders, do not judge.
10. Treat everyone equally, whatever their background, income or disability.
11. If the person seems to be in serious debt or cannot cover essentials, kindly suggest free, confidential help from Citizens Advice or StepChange.
12. Keep the whole reply under 150 words."""


def forecast(income, bills, food_travel, other, savings, goal):
    """Do all the money maths in code, so the AI never has to calculate."""
    spending = bills + food_travel + other
    left_over = income - spending

    result = {
        "monthly_income": income,
        "monthly_spending": spending,
        "left_over_each_month": left_over,
        "savings": savings,
        "goal": goal,
    }

    # How long savings would cover normal spending if income stopped.
    result["months_savings_cover_spending"] = (
        round(savings / spending, 1) if spending > 0 else None
    )

    # If spending more than earning: when do savings run out?
    if left_over < 0:
        result["months_until_savings_run_out"] = (
            round(savings / -left_over, 1) if savings > 0 else 0
        )
    else:
        result["months_until_savings_run_out"] = None

    # Months to reach the goal by saving everything left over.
    if goal <= 0:
        result["months_to_goal"] = None
    elif savings >= goal:
        result["months_to_goal"] = 0
    elif left_over > 0:
        result["months_to_goal"] = math.ceil((goal - savings) / left_over)
    else:
        result["months_to_goal"] = None  # cannot reach it without changes

    return result


def facts_text(f):
    """Turn the forecast into plain lines the model can quote."""
    lines = [
        f"Monthly income: £{f['monthly_income']:.2f}",
        f"Monthly spending (bills, food, travel, other): £{f['monthly_spending']:.2f}",
    ]
    if f["left_over_each_month"] >= 0:
        lines.append(f"Left over each month: £{f['left_over_each_month']:.2f}")
    else:
        lines.append(f"Short each month by: £{-f['left_over_each_month']:.2f}")
    lines.append(f"Savings: £{f['savings']:.2f}")
    if f["months_savings_cover_spending"] is not None:
        lines.append(
            f"Savings would cover normal spending for about "
            f"{f['months_savings_cover_spending']} months"
        )
    if f["months_until_savings_run_out"] is not None:
        lines.append(
            f"At this rate savings run out in about "
            f"{f['months_until_savings_run_out']} months"
        )
    if f["goal"] > 0:
        lines.append(f"Savings goal: £{f['goal']:.2f}")
        if f["months_to_goal"] == 0:
            lines.append("The goal is already reached")
        elif f["months_to_goal"] is not None:
            lines.append(
                f"Saving everything left over, the goal is reached in about "
                f"{f['months_to_goal']} months"
            )
        else:
            lines.append("The goal cannot be reached at the current numbers")
    return "\n".join(lines)


def build_prompt(language, f, question):
    return (
        RULES.format(language=language)
        + "\n\nFACTS (calculated by the app, these are the only numbers you may use):\n"
        + facts_text(f)
        + "\n\nTHE PERSON SAYS:\n"
        + (question or "Please give me a short summary of my money and a few tips.")
    )


def clean_for_speech(text):
    """Remove any markdown the model slips in, since replies are read aloud."""
    text = re.sub(r"[*#_`>]+", "", text)
    text = re.sub(r"^\s*[-•]\s+", "", text, flags=re.MULTILINE)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def ask_model(prompt):
    client = genai.Client(
        api_key=API_KEY, http_options=types.HttpOptions(timeout=TIMEOUT_MS)
    )
    last_error = None
    for model in MODELS:
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,  # rules are inside the prompt (works for Gemma too)
                config=types.GenerateContentConfig(max_output_tokens=2000),
            )
            if response.text:
                return response.text
            last_error = "empty reply"  # e.g. model used all tokens thinking
            continue
        except errors.ClientError as e:
            if e.code != 404:  # a real mistake in our request: stop and report it
                raise
            last_error = e  # model retired: try the next one
        except Exception as e:  # busy server, timeout or network: try the next one
            last_error = e
    raise RuntimeError(f"All models failed: {last_error}")


def parse_amount(value):
    """Read a money amount like '1,200.50' or '£300'. Returns None if invalid."""
    if value is None or str(value).strip() == "":
        return 0.0
    cleaned = str(value).replace(",", "").replace("£", "").strip()
    try:
        amount = float(cleaned)
    except ValueError:
        return None
    if amount < 0 or amount > MAX_AMOUNT or math.isnan(amount):
        return None
    return amount


app = Flask(__name__, static_folder="static")
app.json.sort_keys = False  # keep the language list in our order (English first)


@app.get("/")
def index():
    return send_from_directory("static", "index.html")


@app.get("/api/config")
def config():
    return jsonify({"appName": APP_NAME, "languages": LANGUAGES})


def read_amounts(data):
    """Check every money field. Returns (amounts, None) or (None, error message)."""
    amounts = {}
    for field in MONEY_FIELDS:
        amount = parse_amount(data.get(field))
        if amount is None:
            return None, f"Please check the amount for {field.replace('_', ' and ')}."
        amounts[field] = amount
    return amounts, None


@app.post("/api/forecast")
def forecast_only():
    """The numbers for the home screen. No AI involved, nothing leaves the laptop."""
    amounts, error = read_amounts(request.get_json(silent=True) or {})
    if error:
        return jsonify({"error": error}), 400
    return jsonify({"forecast": forecast(**amounts)})


@app.post("/api/coach")
def coach():
    data = request.get_json(silent=True) or {}

    amounts, error = read_amounts(data)
    if error:
        return jsonify({"error": error}), 400

    lang_code = data.get("language", "en-GB")
    language = LANGUAGES.get(lang_code, "English")
    question = str(data.get("question", ""))[:500]

    f = forecast(**amounts)

    if not API_KEY:
        return jsonify({"forecast": f, "error": "The AI key is missing on the server."}), 500

    try:
        reply = clean_for_speech(ask_model(build_prompt(language, f, question)))
    except Exception:
        app.logger.exception("Model call failed")  # logs the error, never the key
        return jsonify(
            {"forecast": f, "error": "The coach is busy right now. Please try again in a minute."}
        ), 503

    return jsonify({"forecast": f, "reply": reply})


if __name__ == "__main__":
    # localhost only, so nobody else on the network can reach it while testing.
    app.run(host="127.0.0.1", port=5000, debug=False)
