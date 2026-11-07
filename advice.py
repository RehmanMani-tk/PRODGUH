"""Personalised advice generator using the Gemini API.

Usage:
    python advice.py
Reads GEMINI_API_KEY (and optionally GEMINI_MODEL) from .env.
"""
import os
import sys

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

load_dotenv()

# Windows terminals often default to a legacy encoding; force UTF-8 output.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

API_KEY = os.getenv("GEMINI_API_KEY")
# Tried in order; later ones are fallbacks if a model is busy or unavailable.
# Set GEMINI_MODEL in .env to force a specific model.
MODELS = (
    [os.environ["GEMINI_MODEL"]]
    if os.getenv("GEMINI_MODEL")
    else ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.5-flash"]
)

SYSTEM_PROMPT = (
    "You are a thoughtful, practical advisor. Using the person's profile, give "
    "advice tailored to their specific situation, not generic tips. Be concrete: "
    "suggest clear next steps, explain briefly why each fits them, and keep it "
    "under 300 words. If something important is missing, mention what would "
    "help you give better advice."
)

QUESTIONS = [
    ("name", "What's your name? "),
    ("about", "Tell me a bit about yourself (age, job/studies, situation): "),
    ("goal", "What do you want advice on? "),
    ("constraints", "Any constraints or preferences (time, budget, etc.)? "),
]


def collect_profile() -> dict:
    profile = {}
    for key, prompt in QUESTIONS:
        try:
            profile[key] = input(prompt).strip()
        except EOFError:
            profile[key] = ""
    return profile


def build_prompt(profile: dict) -> str:
    return "\n".join(
        [
            f"Name: {profile.get('name') or 'Not given'}",
            f"About them: {profile.get('about') or 'Not given'}",
            f"What they want advice on: {profile.get('goal') or 'Not given'}",
            f"Constraints/preferences: {profile.get('constraints') or 'None given'}",
        ]
    )


def get_advice(profile: dict) -> str:
    client = genai.Client(api_key=API_KEY)
    last_error = None
    for model in MODELS:
        try:
            response = client.models.generate_content(
                model=model,
                contents=build_prompt(profile),
                config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
            )
            return response.text
        except errors.ServerError as e:  # busy/overloaded: try the next model
            last_error = e
        except errors.ClientError as e:
            if e.code == 404:  # model retired/unavailable: try the next model
                last_error = e
                continue
            raise
    raise RuntimeError(f"All models failed. Last error: {last_error}")


def main() -> None:
    if not API_KEY:
        sys.exit("GEMINI_API_KEY is missing. Add it to your .env file.")
    profile = collect_profile()
    if not profile.get("goal"):
        sys.exit("Please say what you want advice on.")
    print("\nThinking...\n")
    try:
        print(get_advice(profile))
    except (errors.APIError, RuntimeError) as e:
        sys.exit(f"Couldn't get advice right now: {e}")


if __name__ == "__main__":
    main()
