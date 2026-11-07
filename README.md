# The coach (working name)

An AI money coach in a banking-style app for people who are blind or partially
sighted. It gets to know your money through a short spoken or typed setup,
checks it against guidelines used in real money coaching, looks ahead 3, 6 and
12 months, and answers any money question out loud in a natural voice.
Built for a hackathon on financial inclusion and resilience.

The app has no name yet. The name lives in one place: `APP_NAME` at the top of
[server.py](server.py). The web page reads it from there.

## Run it

**Easy way:** double-click `start.bat` in File Explorer. It sets everything up
the first time, starts the app and opens it in its own window (see
`open-app.ps1`). The coach greets you out loud and starts listening straight
away: nothing to find or press. Keep the black window open while you use the
app; close it to stop.

`open-app.ps1` opens Edge (or Chrome) in app mode with its own separate profile
(`%LOCALAPPDATA%\TheCoachApp`), allowed to play sound and use the microphone
without a pop-up. Those settings only apply to that window, never to normal
browsing. If the app is opened in a normal browser tab instead, sound is
blocked until the first key press, so it shows one full-screen button: "Press
any key, or tap anywhere, to start" (a screen reader announces it).

**Keys:** nothing to set up. Shared team keys for Google AI (`GEMINI_API_KEY`)
and ElevenLabs (`ELEVENLABS_API_KEY`) live in `team.env`, which is committed to
this **private** repo, so the app works straight after `git pull`. A key in your
own `.env` (never shared) is used instead if you have one.

> **Before this repo is ever made public** (for example for hackathon judging):
> delete `team.env`, delete both keys (Google AI Studio and ElevenLabs), and make
> new ones. Deleting the file is not enough, because old commits still contain it.

**By hand:** you need Python 3.11 or newer.

```
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python server.py
```

Open http://localhost:5000 in Chrome or Edge (voice also works in other browsers
through the backup listener, see below).

**Testing rule:** we use Google's free tier, where Google may use what we send
to improve its products. Only ever use made-up numbers, never real finances.

## What happens when the app opens

1. **Face check (demo).** The camera turns on inside a scanning circle and the coach says
   "look at your camera". As soon as a face is seen in a few frames in a row, the app
   unlocks. If the camera or face check can't be used, or no face is seen in 20 seconds,
   an **Unlock** button appears; any key, a click or saying "unlock" opens the app.
   - It uses Google's MediaPipe face detector (`@mediapipe/tasks-vision` 0.10.14, loaded
     from jsDelivr, model from Google's storage), running in the browser. The camera
     picture never leaves the computer and nothing is saved; the camera turns off as soon
     as the check ends.
   - **This is face detection, not recognition: ANY face (or a photo of one) unlocks it.**
     It is for the look and feel of the demo, not real security. Do not present it to
     judges as security.
   - **The secure option is still in the code:** passkeys with Windows Hello
     (`/api/auth/register/*` and `/api/auth/login/*` in server.py, `passkeyRegister()` and
     `passkeyUnlock()` in the page). Windows checks it is really you and the app only gets
     a signed "yes"; it never sees a face. Tested end to end with Chrome's virtual
     authenticator. To switch back, make `unlockFlow()` call those instead of `faceScan()`.
2. **Privacy and consent (first time).** Read aloud and shown on screen: we never sell
   your data; answers and questions go to Google's AI (Gemini and Gemma) and spoken words
   go to ElevenLabs; while testing on Google's free service Google may use them to improve
   its services; money answers are kept only while the app is open; the camera face check
   stays on the computer and nothing is saved or sent; guidance, not regulated advice. Nothing is sent until you
   say yes. The agreement is recorded in `data/consent.json`.
3. **Five quick questions**, each read back to check: your name, money in each month
   after tax, rent or mortgage, everything else you spend in a typical month, and savings.
4. **"What do you need help with?"** Answer in your own words. **Gemma** writes your
   personal plan from your numbers and the health check. If you mention a cost ("a laptop
   for £900", "£30 a month"), the code works out what it means first and Gemma just
   explains it. Gemma takes about a minute (it always "thinks" first), so the coach says
   so and plays a soft tick while it waits. If Gemma fails, Gemini writes the plan and the
   chat says so.
5. Then it carries on listening: ask anything, or say "help".

**Safety:** the money routes on the server only work after unlocking. The app locks after
10 minutes without use (or when you say "lock the app") and the face check runs again.
Clearing your answers needs a face check first.

The app runs at http://localhost:5000 (it moves you there automatically from 127.0.0.1),
because passkeys need a site name.

## How the numbers are worked out (all in code, never by the AI)

`forecast()` and `health_check()` in server.py. The guidelines are constants at
the top of server.py so they are easy to check and change.

| Check | How it is worked out | Guideline it is compared with |
|---|---|---|
| Money left each month | income minus all spending | Anything left is good; 10% or more of income gives breathing room |
| Safety net | savings divided by essential costs (rent, bills, food and travel, debt repayments) | Money guidance often suggests 3 to 6 months of essential costs |
| Debt repayments | monthly repayments as a share of take-home pay | Over 20% is a common warning sign; under 10% is comfortable |
| Rent or mortgage | housing as a share of income | Up to 30% is a common rule of thumb; over 40% is seen as overstretched |
| Budget balance | needs, wants and what is left, as shares of income | The 50/30/20 rule (treated as a target, not a pass mark: only spending more than you earn is marked "needs attention") |
| Goal | months to reach it; with a deadline, the amount needed each month | Realistic when the monthly amount fits in what is left over |

Each check is marked Good, Keep an eye on, or Needs attention (always as a word,
not just a colour). The score out of 10 gives 2 points for Good and 1 for Keep
an eye on.

**Looking ahead ("financial time travel"):** savings in 3, 6 and 12 months if
things stay the same. If income changes month to month, it also shows a likely
range, assuming income can move 15% either way. An **early warning** appears if
money could run short (every month if already short, or in a bad month if
income varies). A **confidence level** (high, medium or low) and the reason come
from how regular the income is and how much is left over.

**What-if questions** ("what if my rent went up by 50?", "can I afford a £900
laptop today?", "a £40 a month gym?"): the AI calls the `what_if` tool. The code
recalculates and also writes a plain-English verdict, for example "Savings of
£500 do NOT cover the £900 cost. £400 more is needed... about 2 months." The AI
is told to base its answer on that verdict, so it never does sums itself.

## How the rest works

| Part | Where | What it does |
|---|---|---|
| Coach rules | `RULES` in server.py | Answers the question first in short spoken sentences, amounts in words. Answers general money questions (ISAs, APR, credit scores, scams). Uses the health check and forecast, gives a personal plan in the chosen budgeting style, says how sure it is. Remembers the last few turns. Never names a specific product, says guidance not regulated advice, points to Citizens Advice, StepChange or National Debtline when someone is struggling, warns about scams, mentions blind and partially sighted support only when it fits. |
| AI call | `ask_model()` in server.py | Sends rules, facts, conversation and question to Google, runs the what_if tool, tries backup models when one is busy or over the free limit. |
| Natural voice | `/api/speak` in server.py | Sends the words to ElevenLabs (voice Alice or George, model `eleven_flash_v2_5`, about 0.3 seconds a sentence) and returns the audio. Called from the server so the key never reaches the browser. If it fails, the browser's own voice is used. Short phrases are cached in the page to save time and credits. |
| Speech backup | `/api/transcribe` in server.py | Turns a short voice recording into text with the AI when the browser's own speech-to-text gives nothing. Nothing is stored. |
| Home numbers | `/api/forecast` in server.py | The maths and health check for the home screen. No AI, nothing leaves the laptop. |
| App screens | static/index.html | The phone-style banking app. |

### The screens

- **Home:** "Good afternoon, Sam", a big money card (left over each month; turns red-brown when short) with an eye button to hide amounts, **Money health** (score out of 10, each check with a "Why?" that opens the guideline), **Get my personal plan**, **Looking ahead** (3, 6, 12 months, early warning, confidence), and four quick help buttons.
- **My money:** the setup, one question per screen (amount boxes, text, yes/no and multiple choice), a progress bar, "Answer by voice", then a review list with "Change" buttons.
- **Coach:** chat bubbles, typing dots, topic chips (including "My personal plan"), text box, microphone, "Read aloud" on each reply.
- **Settings:** language, voice (Alice, George, or the basic browser voice), read typed replies aloud, hide amounts, larger text, voice command list, clear my answers.
- **Talk** (big round button in the middle, or Ctrl+M): voice control for everything.
- **Feel:** screens slide and fade, buttons react when pressed, short vibration on Android, the balance counts up. All movement turns off with the phone's "reduce motion" setting.
- **Accessibility:** 18px text (21px with "Larger text"), strong contrast in light and dark mode, every control labelled, statuses as words not just colours, focus moves to each new screen's heading, Escape stops speech.
- **Privacy:** answers live only in the page's memory, so closing the tab clears them. Only settings are remembered.

### Hands-free conversation

The app is voice-first: it talks first and keeps listening by itself.

- After every answer it listens again (a short beep means "your turn"). No button needs pressing.
- After two quiet spells it says "I'll wait quietly" and waits, without beeps, for **"hey coach"**.
  "Go to sleep" does the same straight away.
- "Goodbye" (or Escape) stops listening; any key starts it again.
- Pressing keys never cuts it off while it is talking. Only Escape stops it.
- While waiting, room noise is not sent anywhere: a recording only goes to the server if
  someone actually spoke and the browser could not make out the words.
- It stops listening when the window is in the background and carries on when it comes back.
- The round button in the middle and Ctrl+M still work, for sighted helpers.

### Voice commands

| Say | What happens |
|---|---|
| "Read my balance", "How am I doing?", "What's my score?" | Reads a summary built in code: left over, score, what needs attention, 12-month outlook, how sure it is. Asks first if you are somewhere private or using headphones (once per session). |
| "Set up my money" | The five questions, out loud. |
| "My personal plan", "I need help", "New plan" | Asks what you need help with (or reuses your answer) and reads Gemma's plan. |
| "Lock the app" | Locks it; say "unlock" or press any key, then look at the camera. |
| "My rent is 650", "Set bills to 200", "I earn two thousand", "I owe 2000" | Changes one figure after you say yes. |
| "Hide amounts" / "Show amounts", "Bigger text", "Go home", "Open coach", "Settings", "Repeat", "Help" | As it says. |
| "Go to sleep" / "Hey coach" / "Goodbye" | Wait quietly / wake up / stop listening. |
| "Stop" during setup | Ends the setup early; the conversation carries on. |
| Anything else, e.g. "Can I afford a new phone?" | Goes to the AI coach and the answer is read aloud. Works in every language in the picker. |

How voice is built (static/index.html): `speak()` is the only place that talks
(ElevenLabs first, browser voice as backup). `hear()` runs the browser's own
speech-to-text and our own recording together; if the browser gives no words but
someone spoke, the recording goes to `/api/transcribe`. It also measures the
sound level to spot a muted microphone. `handleCommand()` matches the fixed
commands (English, whole phrases only); everything else goes to the coach.
Voice is never used as a password, because voices can be copied.

### Which AI model

The original plan used Gemma. In November 2026 the key can reach
`gemma-4-26b-a4b-it` and `gemma-4-31b-it`, but they always "think" first and took
40 to 100 seconds or failed, which is too slow for a voice app. The default is
`gemini-3.5-flash-lite` (about 2 to 4 seconds), with three backups. To use Gemma,
add `GEMMA_MODEL=gemma-4-26b-a4b-it` to `.env`.

### Free tier limits

Google's free tier allows about 15 AI requests a minute per model. A what-if
question uses 2. The server spreads the load over four models, but if the whole
team tests hard at once the coach may say it is busy for a minute. ElevenLabs
free accounts have a monthly character allowance; the whole team shares it.

## Progress

**Done**
- The app runs end to end: setup, maths, health check, forecast, coach, voice in and out.
- Banking-app design with smooth screen changes.
- ElevenLabs natural voice through the server, with the browser voice as fallback (goal 4).
- Voice setup and help flow, with read-back and yes/no confirmation (goal 5).
- Forecast with irregular income, early shortfall warning and a confidence level (goal 6, except bills with due dates).

**Partly done**
- Accessibility: see "The screens". Not yet checked against all of WCAG 2.2 AA or with NVDA.
- Privacy: hide amounts, clear my answers, private-or-headphones check before money is read aloud. No lock or consent screen yet.

- Camera face check on opening (demo, any face unlocks, with an Unlock button fallback); passkeys with Windows Hello built and tested as the secure option; auto-lock, rate limits on passkey unlocks, face check before clearing data (goals 2 and 3).
- Consent screen before anything is sent (goal 7, except encrypted storage).
- Five-question setup, then "what do you need help with?" and a personal plan from Gemma.

**Not started yet (in order)**
1. A hashed app PIN as a backup for computers without Windows Hello.
2. Bills with due dates in the forecast.
3. Encrypted storage so answers can be kept between sessions (UK GDPR: minimum data, encrypted).
5. Tests for the ethics rules (never recommend a specific loan or investment).
6. Full WCAG 2.2 AA check and an NVDA or Narrator guide.
7. If time allows: view-only trusted helper and recovery through a trusted contact.

## Other files

- `advice.py` is an earlier command-line test of the Gemini key. The web app does not use it.
- `file` and `randomTestfile` are team test files and are not part of the app.
