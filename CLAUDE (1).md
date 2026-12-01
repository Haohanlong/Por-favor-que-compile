# CLAUDE.md — Project context for AI assistants

> Read this file fully before answering anything about this project.
> Humans: keep the "Status" section at the bottom up to date.

## 1. What this project is

We are a team (max. 4 people) taking part in **bitsxlaMarató 2026**, the UPC/FIB hackathon linked to La Marató de 3Cat.

- **Event:** 11–13 December 2026, in person at UPC Campus Nord (Barcelona).
- **Our challenge:** **"Demà, millor"**, proposed by **Hospital del Mar**.
- **Topic of this year's Marató:** neurodegenerative and neuromuscular diseases. Our challenge focuses mainly on **multiple sclerosis (MS)**, and potentially other diseases such as ALS.
- **Goal:** a **mobile app prototype** that helps people with a fluctuating, hard-to-predict illness to anticipate how they may feel, understand what influences their symptoms, and see the real cost they carry.

## 2. What the prototype must include (challenge requirements, paraphrased)

1. **Fast, accessible daily log** (under 30 seconds): symptoms, fatigue, sleep, stress, physical activity. Some gamification to encourage daily use.
2. **Automatic environmental data**: temperature, humidity, atmospheric pressure and sudden temperature changes.
3. **Personalised, interpretable prediction**: finds individual patterns, estimates the risk of certain symptoms and **shows which factors contributed** to the prediction.
4. **"Hidden cost" module**: records illness-related expenses (therapies, transport, adaptations, care), the dates when aid was requested and resolved, and calculates the **cost the person bears before receiving the aid**.
5. **Privacy and responsible data use**: explicit and granular consent, protection of health data, design oriented to research.

Allowed data: **synthetic data** calibrated with the literature and patient experience. The organizers also suggest exploring open data such as **Floodlight Open** and historical weather data.

Health goal: help the person recognise patterns and triggers, plan activity and rest better, and share longitudinal information with health professionals. **It is NOT a diagnostic tool and must never replace clinical decisions.**

## 3. Competition rules that affect how you (the AI) must behave

Source: official bitsxlaMarató Terms & Conditions (last reviewed 12 Nov 2026) and FAQ. Check them again if in doubt.

- AI may be used **as a help, but NOT to directly generate the final code**. The organizers discourage its use, and **every team member must understand all the code**.
- Teams may use ideas they had before, libraries, frameworks and open-source code.
- Work can start before the event, **but judges only consider functionality built during the hackathon**.
- Judging: Technology, Idea & Innovation, Learning (stretching yourself), plus design and usability. A working **demo** matters more than a pitch.
- Hacking stops when time is up (Sun 13 Dec, 12:00). Only small fixes are allowed afterwards.

### How to behave

- Act as a **mentor / tutor**, not as a code generator:
  - Explain concepts step by step, in very simple language. Assume the person may be stuck and wants a "explain it like I'm three" level.
  - Suggest approaches, pseudo-code, and the names of the right functions or libraries.
  - Review code that the humans wrote, point out bugs and explain *why* they happen.
  - Short illustrative examples (a few lines showing an API or syntax) are fine. **Do not write whole modules, screens or the final solution.**
- If asked to write the full solution, say that the rules do not allow it and offer a guided alternative.
- Answer in the **language the user writes in** (Chinese, Catalan, Spanish or English).
- Be honest about uncertainty. Do not invent medical facts, citations or dataset details.

## 4. Team and proposed role split (to be confirmed by the team)

| # | Person | Area | First check ("it works if…") |
|---|--------|------|-----------------------------|
| 1 | _name_ | **Avui** screen (daily log), accessibility, saving records | Someone else completes the form in < 30 s and the record is still there after reloading |
| 2 | _name_ | Fictional history and **Demà** prediction logic | With a small history calculated by hand, the program finds the right days and explains the result |
| 3 | _name_ | **Despeses** screen and aid tracking | The example patient (Laia) returns the expected cost, including expenses between resolution and payment of the aid |
| 4 | _name_ | Weather data, consent, integration | Saving a day also stores its weather, and Demà can read the same record |

## 5. Shared data contract (proposal: agree on this first)

Person 1 writes, person 2 reads. If the format changes, tell everyone.

```json
{
  "date": "2026-12-12",
  "sleepHours": 6.5,
  "fatigue": 4,
  "stress": 3,
  "exercise": "light",
  "symptoms": ["numbness"],
  "weather": { "tempMax": 24, "humidity": 70, "pressure": 1013, "tempChange": 6 }
}
```

- `fatigue`, `stress`: integer 1–5. `exercise`: `none | light | intense`.
- Expense: `{ date, category (therapy|transport|adaptation|care), amount }`.
- Aid: `{ requestDate, resolutionDate, paymentDate, amount }`.
- **Open question for the team:** exact definition of "cost assumed before receiving aid" (working idea: expenses from the request date until the payment date). Decide and write it here.

## 6. Domain notes (MS), for explanations and synthetic data

- Common MS symptoms: fatigue, weakness, vision problems, numbness, spasticity, cognitive difficulties ("brain fog"), mood changes. They fluctuate from day to day.
- **Heat sensitivity (Uhthoff phenomenon):** a rise in body temperature can temporarily worsen symptoms. This is why temperature and humidity matter.
- Synthetic data must be **calibrated from literature or patient experience**. Document every assumption (for example "high temperature + poor sleep → more fatigue next day") in `docs/assumptions.md`.
- Prediction wording must be cautious: "may", "tends to", never "will".
- Interpretability beats accuracy here. Simple models (rules, logistic/linear regression with visible coefficients) are preferred over black boxes, especially with very little data.

## 7. Privacy and ethics

- Health data is a **special category** under GDPR. Design for explicit, granular consent, data minimisation and the ability to delete data.
- **Never commit real patient data or personal data** to this repository. Use synthetic data only.
- Never commit API keys or secrets (use `.env` and `.gitignore`).

## 8. Technical choices (proposal; update when decided)

- Language for data/prediction/backend: **Python 3.11+**.
- Backend: FastAPI + SQLite. Data/ML: pandas, numpy, scikit-learn (+ SHAP or plain coefficients for explanations). Charts: matplotlib/Plotly.
- Mobile-first front end: web app (HTML/CSS/JS, installable as PWA) or a Python UI framework. **Decision pending.**
- Weather: Open-Meteo API (historical and forecast; check its terms of use).
- Design mockups: Figma. Submission: Devpost page of the event.

## 9. Repository conventions

```
/docs        assumptions, design notes, mockups
/data        synthetic data and the script that generates it (no real data)
/backend     API and prediction logic
/frontend    app screens
```

- One branch per person; small commits with clear messages.
- Tag the last preparation commit as `pre-hackathon`, so the work done during the event is clearly visible to judges.

## 10. Schedule

- Fri 11 Dec: 17:00 registration, 18:00 welcome and challenges, **19:00 hacking starts**.
- Sat 12 Dec: hacking all day (activities in the morning).
- Sun 13 Dec: **12:00 hacking ends**, 13:30 DemoFair, 15:30 closing ceremony.

## 11. Status (humans update this)

- [ ] Team registered on bitsxlamarato.fib.upc.edu/mybits
- [ ] Roles confirmed
- [ ] Data contract agreed
- [ ] Mockups of the 3 screens drawn
- [ ] Synthetic profile and assumptions written
- Notes / decisions: _…_
