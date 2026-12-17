import os, re, subprocess, tempfile, zipfile
import streamlit as st
import detector

st.set_page_config(page_title="Stale Docs Detector", page_icon="🔎", layout="wide")
st.title("Stale Docs Detector")
st.write("Find the places where a README no longer matches the code.")


@st.cache_data(ttl=3600, show_spinner="Loading models...")
def list_models(api_key):
    from google import genai
    skip = ("image", "tts", "live", "audio", "embedding", "robotics", "transcribe", "computer")
    client = genai.Client(api_key=api_key)
    names = [m.name.removeprefix("models/") for m in client.models.list()
             if "generateContent" in (m.supported_actions or [])]
    names = [n for n in names if n.startswith("gemini") and not any(s in n for s in skip)]
    # Flash-Lite first (usually fastest), then Flash, newest first
    names.sort(reverse=True)
    names.sort(key=lambda n: 0 if "flash-lite" in n else 1 if "flash" in n else 2)
    return names


with st.sidebar:
    mode = st.radio("Checking mode", ["Offline (no API key)", "Gemini"])
    key, model = "", ""
    if mode == "Gemini":
        key = st.text_input("Gemini API key", type="password")
        if key:
            try:
                model = st.selectbox("Model", list_models(key))
            except Exception:
                st.error("Couldn't load models. Check your API key.")

source = st.radio("Project to check", ["GitHub URL", "ZIP upload"], horizontal=True)
url, upload = "", None
if source == "GitHub URL":
    url = st.text_input("Public repository URL", placeholder="https://github.com/user/repo").strip().rstrip("/")
elif source == "ZIP upload":
    upload = st.file_uploader("Project ZIP (with a README.md)", type="zip")


def prepare(folder):
    if source == "GitHub URL":
        if not re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+", url):
            raise ValueError("Enter a URL like https://github.com/user/repo")
        subprocess.run(["git", "clone", "--depth", "1", url, folder], check=True,
                       capture_output=True, timeout=120, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    else:
        if upload is None:
            raise ValueError("Choose a ZIP file first.")
        with zipfile.ZipFile(upload) as z:
            if sum(i.file_size for i in z.infolist()) > 100_000_000:
                raise ValueError("The unzipped project is over 100 MB. Upload a smaller one.")
            z.extractall(folder)
    return folder


if st.button("Check docs", type="primary"):
    st.session_state.pop("results", None)
    try:
        if mode == "Gemini" and not key:
            raise ValueError("Add your Gemini API key in the sidebar, or switch to Offline mode.")
        if mode == "Gemini" and not model:
            raise ValueError("No model selected. Check your API key.")
        with st.spinner("Checking the project..."), tempfile.TemporaryDirectory() as tmp:
            llm = detector.make_llm(key, model) if mode == "Gemini" else None
            st.session_state.results = detector.run(prepare(tmp), llm)
    except subprocess.CalledProcessError:
        st.error("Couldn't clone the repository. Check that the URL is correct and the repo is public.")
    except Exception as e:
        st.error(f"Check failed: {e}")

if "results" in st.session_state:
    results = st.session_state.results
    stale = [r for r in results if not r["ok"] and r["verdict"] != "fine"]
    cleared = [r for r in results if r.get("verdict") == "fine"]
    a, b, c = st.columns(3)
    a.metric("References checked", len(results))
    b.metric("Matching", len(results) - len(stale))
    c.metric("Needs attention", len(stale))
    if not results:
        st.info("No checkable references found. Try Gemini mode, or a README that names functions or files.")
    elif not stale:
        st.success("Every reference was found in the project.")
    for r in stale:
        with st.expander(f"{r['name']} ({r['kind']}): {r['verdict']}", expanded=True):
            st.caption("README says")
            st.code(r["line"], language="markdown")
            st.text(r["reason"])
            if r["suggestion"]:
                st.caption("Suggestion")
                st.code(r["suggestion"], language="markdown")
            if r["evidence"]:
                st.caption("Evidence from the code")
                st.code("\n".join(r["evidence"]), language="text")
    if cleared:
        with st.expander(f"Cleared after checking the code ({len(cleared)})"):
            for r in cleared:
                st.text(f"{r['name']}: {r['reason']}")
    if results:
        st.subheader("All references")
        st.dataframe([{k: r[k] for k in ("kind", "name", "ok", "line")} for r in results])
        report = "\n\n".join(f"{r['name']}\n  README: {r['line']}\n  Suggestion: {r['suggestion']}" for r in stale)
        st.download_button("Download report", report or "No stale references found.", "report.txt")