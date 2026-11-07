# The coach (working name)

An AI money coach for people who are blind or partially sighted. It helps with
budgeting, saving, surprise bills and understanding instalments, by voice or by
typing. Built for a hackathon on financial inclusion and resilience.

The app has no name yet. The name lives in one place: `APP_NAME` at the top of
[server.py](server.py). The web page reads it from there.

## Run it

**Easy way:** double-click `start.bat` in File Explorer. It sets everything up
the first time, starts the app and opens it in your browser. Keep the black
window open while you use the app; close it to stop.

**API key:** nothing to set up. A shared team key lives in `team.env`, which is
committed to this **private** repo, so the app works straight after `git pull`.
If you put your own key in `.env` (never shared), yours is used instead.

> **Before this repo is ever made public** (for example for hackathon judging):
> delete `team.env`, delete that key in Google AI Studio, and make a new one.
> Deleting the file is not enough on its own, because old commits still contain it.

**By hand:** you need Python 3.11 or newer.

```
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env        (then put your own Google AI Studio key in .env)
.venv\Scripts\python server.py
```

Open http://localhost:5000 in Chrome or Edge. Voice input needs Chrome or Edge.

**Testing rule:** we use Google's free tier, where Google may use what we send
to improve its products. Only ever type made-up numbers, never real finances.

## How it works

| Part | File | What it does |
|---|---|---|
| Money maths | `forecast()` in server.py | Works out what is left each month, how long savings last, and months to the goal. Done in code so the AI never does sums. |
| Coach rules | `RULES` in server.py | Plain spoken sentences, amounts in words, only our numbers, a reason for each tip, no specific loans or investments, guidance not regulated advice, points to Citizens Advice or StepChange when someone is struggling. Rules sit at the top of the prompt so they also work with Gemma, which has no system message. |
| AI call | `ask_model()` in server.py | Sends the rules, the calculated facts and the question to Google. Tries a backup model if the first is busy. Gives up after 30 seconds. |
| Home forecast | `/api/forecast` in server.py | Returns just the maths for the home screen. No AI, nothing leaves the laptop. |
| App screens | static/index.html | A phone-style banking app (see below). |

### The screens

- **Home:** greeting, a big money card ("left over each month", turns red-brown when short), an eye button to hide amounts, four quick help buttons (budget, save for a goal, surprise bill, instalments) and a forecast list.
- **My money:** one question per screen with a big amount box, a progress bar, "Say the amount" (reads the number back to confirm), then a review list with "Change" buttons.
- **Coach:** chat bubbles, typing dots while it thinks, topic chips, a text box, a microphone and a "Read aloud" button on each reply.
- **Settings** (top-right button on Home): language, read replies aloud, hide amounts, larger text, clear my numbers.
- **Feel:** screens slide and fade in, buttons shrink slightly when pressed, short vibration on Android, the balance counts up, small pop-up messages. All movement turns off if the phone's "reduce motion" setting is on.
- **Accessibility:** big text (18px base, 21px with "Larger text"), strong contrast in light and dark mode, every button labelled, focus moves to each new screen's heading for screen readers, Escape stops reading.
- **Privacy:** money numbers live only in the page's memory, so closing the tab clears them. Only settings (language, text size) are remembered.

### Which AI model

The original plan used Gemma. In November 2026 the key can reach
`gemma-4-26b-a4b-it` and `gemma-4-31b-it`, but they always "think" before
answering. In testing they took 40 to 100 seconds, or failed, which is far too
slow for a voice app. So the default is `gemini-3.5-flash-lite` (about 3
seconds), with `gemini-3.5-flash` as backup. To use Gemma, add
`GEMMA_MODEL=gemma-4-26b-a4b-it` to `.env`.

## Progress

**Done**
- Goal 1 (first version): the app runs end to end with setup, maths, coach, voice question and read-aloud.
- Banking-app style design with smooth screen changes (see "The screens").

**Partly done**
- Accessibility: see "The screens". Not yet checked against all of WCAG 2.2 AA or with NVDA.
- Voice: browser speech for the question and for each setup amount (with read-back). No ElevenLabs yet, and bills with due dates are not asked yet.
- Privacy: "Hide amounts" and "Clear my numbers" exist. No lock, consent screen or private-or-headphones check yet.

**Not started yet (in order)**
1. Secure login: passkeys (WebAuthn) plus a hashed PIN backup.
2. Privacy protection: confirm private or headphones before reading balances, a "hide everything" command, auto-lock, rate limits, re-check before sensitive actions.
3. ElevenLabs voice through the server, with the browser voice as fallback.
4. Voice setup, one question at a time, reading each number back to confirm, plus the help menu (budget, goal, surprise bill, instalments).
5. Better forecast: irregular income, bills with due dates, shortfall warnings, confidence level.
6. Consent screen, delete my data, encrypted minimal storage (UK GDPR).
7. Tests for the ethics rules.
8. Full WCAG 2.2 AA check and an NVDA or Narrator guide.
9. If time allows: view-only trusted helper and recovery through a trusted contact.

**Privacy note for later:** in Chrome, the browser's voice input sends audio to
Google to turn it into text. The consent screen (step 6) must say this.

## Other files

- `advice.py` is an earlier command-line test of the Gemini key. The web app does not use it.
- `file` and `randomTestfile` are team test files and are not part of the app.
