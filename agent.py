import csv, json, os, sys, time
from datetime import datetime
import requests
from bs4 import BeautifulSoup
from ddgs import DDGS
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client()
MODELS = ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-3.5-flash"]
MAX_LEADS = 3
saved_this_run = 0
MEMORY_FILE = "memory.json"

def web_search(query: str) -> str:
    """Search the web. Returns title, link and snippet for the top results."""
    print("Searching:", query)
    try:
        results = DDGS(timeout=10).text(query, max_results=8)
        return "\n".join(f"{r['title']} | {r['href']} | {r['body']}" for r in results)
    except Exception as e:
        return f"Search failed: {e}"

def fetch_page(url: str) -> str:
    """Download a web page and return its cleaned text."""
    print("Reading:", url)
    try:
        r = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
        soup = BeautifulSoup(r.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer"]):
            tag.decompose()
        return " ".join(soup.get_text(" ").split())[:4000]
    except Exception as e:
        return f"Fetch failed: {e}"

def save_lead(name: str, business_type: str, area: str, website: str,
              contact: str, fit_score: int, reason: str) -> str:
    """Save one qualified lead to leads.csv. Skips duplicates."""
    global saved_this_run
    print("Saving lead:", name)
    if saved_this_run >= MAX_LEADS:
        return f"Limit of {MAX_LEADS} leads reached. Stop now and write a short summary."
    path = "leads.csv"
    rows = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            rows = list(csv.reader(f))
    if any(r and r[0].lower() == name.lower() for r in rows):
        return "Duplicate, already saved. Find a different business."
    with open(path, "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow([name, business_type, area, website, contact, fit_score, reason])
    saved_this_run += 1
    return "Saved."

def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()

def load_memory():
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, encoding="utf-8") as f:
            return json.load(f)
    return []

def update_memory(summary):
    prompt = ("From this run summary, list up to 3 reusable lessons about finding good "
              "pest control leads. Skip one-off details. Return JSON only: "
              '[{"topic": "short_key", "note": "lesson"}]. Return [] if nothing useful.\n\n'
              + summary)
    try:
        r = client.models.generate_content(
            model=MODELS[0], contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json"))
        new = json.loads(r.text)
    except Exception:
        return
    memory = load_memory()
    for item in new:
        memory = [m for m in memory if m["topic"] != item["topic"]]
        item["date"] = datetime.now().strftime("%Y-%m-%d")
        memory.append(item)
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(memory[-20:], f, indent=2)

def log_cost(model, reply):
    u = reply.usage_metadata
    new_file = not os.path.exists("cost_log.csv")
    with open("cost_log.csv", "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["time", "model", "tokens_in", "tokens_out"])
        w.writerow([datetime.now().isoformat(timespec="seconds"), model,
                    u.prompt_token_count or 0, u.candidates_token_count or 0])

lessons = "\n".join("- " + m["note"] for m in load_memory())
instructions = (
    "You are a lead research agent.\n\n" + read("goal.md") + "\n\n" + read("rules.md")
    + f"\n\nToday's date is {datetime.now():%Y-%m-%d}. Use this year in searches."
    + "\n\nLessons from earlier runs:\n" + (lessons or "- none yet")
    + "\n\nWork like this: run at least 8 different searches with different wording "
      "(areas of Bhopal, 'grand opening', 'now open', 'coming soon', Instagram, Facebook, "
      "Justdial, news). Search results alone are valid evidence, so you do not need to open "
      "every page. If a page fails to load, move on to another source. "
      "Save a lead when you have a business name, an area, a link, and evidence it is new. "
      "If the phone or email is not visible, write 'not found'. "
      "Do not stop until you have saved the number of leads asked for or tried 8 searches."
)

config = types.GenerateContentConfig(
    system_instruction=instructions,
    tools=[web_search, fetch_page, save_lead],
    automatic_function_calling=types.AutomaticFunctionCallingConfig(maximum_remote_calls=20),
)

def ask(task):
    for attempt in range(6):
        model = MODELS[attempt % len(MODELS)]
        try:
            print(f"Asking {model}...")
            reply = client.models.generate_content(model=model, contents=task, config=config)
            log_cost(model, reply)
            return reply.text
        except Exception as e:
            wait = 5 * (attempt + 1)
            print(f"{model} failed: {str(e)[:70]}. Retrying in {wait}s...")
            time.sleep(wait)
    return None

task = " ".join(sys.argv[1:]) or "Find 3 NEW restaurants or hotels in Bhopal that opened recently or open soon."
answer = ask(task)
if answer:
    print(answer)
    update_memory(answer)
else:
    print("All attempts failed. Try again in a few minutes.")