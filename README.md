# Lead Research Agent

An AI agent that finds new restaurant and hotel leads for a pest control business in Bhopal, India. It searches the web, checks each business, saves qualified leads to a spreadsheet, and learns from each run.

## What it does
- Searches the web and reads pages using tools it chooses itself
- Saves leads (name, area, link, contact, fit score, evidence) to a CSV file
- Never guesses contact details: if it did not see a phone or email, it writes "not found"
- Drafts outreach messages only. A human sends them

## How it works
- **Agent loop:** the model picks a tool, the code runs it, and the result goes back to the model
- **Memory:** after each run it keeps up to 3 reusable lessons. A new lesson on a topic replaces the old one, and the file is capped at 20
- **Cost control:** retries with fallback models when one is busy, a hard limit on leads and tool calls per run, and a log of tokens per call
- **Rules:** public business information only, no messaging, no personal data

## Setup
1. Install Python 3.10+
2. `pip install google-genai python-dotenv requests beautifulsoup4 ddgs`
3. Create a `.env` file containing `GEMINI_API_KEY=your-key`
4. Edit `goal.md` and `rules.md` for your business
5. Run `python agent.py` (or `python agent.py "your task"`)

## Results
Spot-checked leads: contact details matched the businesses' own websites.
(Add your numbers here as you test more.)

## Known limits
- Cost log may undercount tokens when many tool calls happen in one request
- Free search can be slow or rate-limited
- Social media pages are only read through public search results

## Next steps
- Compare a cheap and a stronger model on lead quality
- A second agent that writes daily Instagram post drafts