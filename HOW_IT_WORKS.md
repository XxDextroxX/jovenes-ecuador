# How the News Analysis Pipeline Works

Technical overview of the web scraping and sentiment analysis process behind the project.

## 1. News Scraping (Article Extraction)

- **URL discovery**: URLs are gathered first via Google Custom Search API (`site:` operator scoped to each newspaper's domain) or Perplexity search, then queued in a `pending_urls` table before any content is fetched.
- **Two-phase extraction**:
  - Phase 1 (title filter): fetches just the page `<title>` and asks an AI filter (Gemini/Perplexity) whether it's actually relevant to the topic — cheap check before spending tokens on full extraction.
  - Phase 2 (content extraction): only relevant URLs go through full extraction.
- **Multiple extraction engines available**:
  - **Gemini** (Google AI, free tier, ~15 requests/min)
  - **Perplexity** (reads live web pages directly, most reliable for bulk extraction)
  - **OpenAI GPT-4o-mini** (cheapest, ~10x lower cost per token, used for classification-only tasks)
  - Traditional HTML scrapers (BeautifulSoup-based) as a fallback for supported newspapers
- **Structured extraction output**: each article call returns title, publish date, author, cleaned full text, a short summary, and 5-7 keywords — the AI is prompted to return JSON only.
- **Deduplication**: before insert, articles are checked against the DB both by exact URL and by an MD5 hash of the content, to avoid storing the same story twice from different URLs.
- **Storage**: saved to a PostgreSQL `articles` table, linked back to the originating `pending_urls` row (marks it as scraped).

## 2. Exploitation Labeling (during or after scraping)

- Optional "auto-label" step runs in the same extraction call (saves ~50% in API cost vs. a separate pass).
- The AI is prompted to classify each article into one of: `investment_fraud`, `online_loan`, `gambling`, `none` (based on digital economic exploitation targeting youth).
- Output includes a confidence score and a short justification, stored alongside the article.
- Multiple models are run independently (Perplexity, Xiaomi MiMo, Nvidia Nemotron, Mistral) so their labels can be compared against each other and against manually-reviewed labels.

## 3. Sentiment Analysis

- Runs as a separate module (`sentiment_analyzer.py`) using **OpenAI GPT-4o-mini**.
- Input: article title + first 3,000 characters of content (kept short to control token cost).
- Prompt asks the model to classify tone as `positive`, `negative`, or `neutral`, with:
  - a confidence score (0.0–1.0)
  - a brief reasoning string
- Classification criteria given to the model:
  - **Positive**: hopeful framing, solutions, achievements, favorable outcomes
  - **Negative**: focus on problems, victims, losses, negative consequences
  - **Neutral**: objective, informative, no clear emotional charge
- Uses `temperature=0.0` and forces strict JSON output for consistent, parseable results.
- Can run on a single article or in batch over many articles with progress tracking.

## 4. Where results live

- Everything lands in a single PostgreSQL database (`newsdb`), queried through a multi-page Streamlit dashboard for browsing articles, comparing model labels, and reviewing sentiment trends over time.
