# Stale Docs Detector

Find the places where a project's README no longer matches its code.

## What it does

- Checks function and class names (Python), file paths and environment variables
- Accepts a public GitHub repository or a ZIP upload
- Suggests the closest match or a corrected line
- In Gemini mode, reviews code evidence and labels each flag as `stale`, `fine` or `needs review`

## How it works

A LangGraph workflow with three steps:

1. **Extract:** pull references from the README
2. **Verify:** compare them with the code
3. **Investigate:** gather evidence for anything that doesn't match

| Mode | Extracting references | Judging flags |
|---|---|---|
| Offline | Pattern matching | Left for manual review |
| Gemini | LLM | LLM with code evidence |

## Tech stack

Python, LangGraph, LangChain (Gemini integration), Pydantic, Streamlit, Pytest

## Run it locally

You need Python 3.10+ and Git.

```bash
git clone https://github.com/sohamsontakke/stale-docs-detector.git
cd stale-docs-detector
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Offline mode needs no API key. For Gemini mode, paste your Gemini API key in the sidebar and choose a model.

## Tests

```bash
python -m pytest -q
```

## Privacy

In Gemini mode, the README and short code excerpts are sent to the Gemini API. Don't use it on code you aren't allowed to share.

## Limitations

- Function and class checks cover Python only
- A name found anywhere in the project counts as a match
- Results can include false alarms, so review them before editing your docs

## Author

Soham Sontakke: [GitHub](https://github.com/sohamsontakke) | [LinkedIn](https://linkedin.com/in/soham-sontakke)