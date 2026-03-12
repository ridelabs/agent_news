import json
import os
import urllib.request
from html.parser import HTMLParser
from typing import TypedDict

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph

from app.schemas import CrawlNewsRequest, CrawlNewsResponse
import structlog

logger = structlog.get_logger()

load_dotenv()

NEWS_SITES_BY_TOPIC = {
  "major_international": [
    "https://www.bbc.com/news",
    "https://www.reuters.com",
    "https://apnews.com",
    "https://www.aljazeera.com",
    "https://www.cnn.com",
    "https://www.nytimes.com",
    "https://www.washingtonpost.com",
    "https://www.theguardian.com",
    "https://www.ft.com",
    "https://www.economist.com",
    "https://www.bloomberg.com",
    "https://www.wsj.com",
    "https://www.france24.com",
    "https://www.dw.com",
    "https://www.euronews.com",
    "https://news.sky.com"
  ],
  "united_states": [
    "https://www.usatoday.com",
    "https://www.latimes.com",
    "https://nypost.com",
    "https://www.chicagotribune.com",
    "https://www.houstonchronicle.com",
    "https://www.miamiherald.com",
    "https://www.seattletimes.com",
    "https://www.bostonglobe.com",
    "https://www.nbcnews.com",
    "https://abcnews.go.com",
    "https://www.cbsnews.com",
    "https://www.politico.com",
    "https://thehill.com",
    "https://www.axios.com",
    "https://www.propublica.org",
    "https://www.vox.com",
    "https://www.buzzfeednews.com"
  ],
  "united_kingdom": [
    "https://www.thetimes.co.uk",
    "https://www.telegraph.co.uk",
    "https://www.independent.co.uk",
    "https://www.standard.co.uk",
    "https://www.mirror.co.uk",
    "https://www.express.co.uk",
    "https://inews.co.uk"
  ],
  "canada": [
    "https://www.cbc.ca/news",
    "https://www.ctvnews.ca",
    "https://globalnews.ca",
    "https://nationalpost.com",
    "https://www.thestar.com"
  ],
  "australia": [
    "https://www.abc.net.au/news",
    "https://www.smh.com.au",
    "https://www.theaustralian.com.au",
    "https://www.news.com.au"
  ],
  "india": [
    "https://timesofindia.indiatimes.com",
    "https://www.thehindu.com",
    "https://indianexpress.com",
    "https://www.hindustantimes.com",
    "https://www.ndtv.com",
    "https://www.news18.com"
  ],
  "europe": [
    "https://www.lemonde.fr",
    "https://www.lefigaro.fr",
    "https://www.spiegel.de",
    "https://www.elpais.com",
    "https://www.corriere.it",
    "https://www.politico.eu"
  ],
  "asia": [
    "https://www.scmp.com",
    "https://www.japantimes.co.jp",
    "https://www.asahi.com",
    "https://www.straitstimes.com",
    "https://www.channelnewsasia.com"
  ],
  "middle_east_and_africa": [
    "https://www.haaretz.com",
    "https://www.jpost.com",
    "https://english.alarabiya.net",
    "https://www.arabnews.com",
    "https://www.news24.com"
  ],
  "tech_and_business": [
    "https://slashdot.org",
    "https://techcrunch.com",
    "https://www.theverge.com",
    "https://arstechnica.com",
    "https://www.wired.com",
    "https://www.cnbc.com",
    "https://venturebeat.com",
    "https://www.fastcompany.com",
    "https://www.inc.com"
  ],
  "aggregators": [
    "https://news.google.com",
    "https://www.msn.com/news",
    "https://news.yahoo.com",
    "https://flipboard.com",
    "https://www.drudgereport.com",
    "https://www.realclearpolitics.com"
  ],
  "sports_news": [
    "https://www.espn.com",
    "https://www.si.com",
    "https://www.bleacherreport.com",
    "https://www.sbnation.com",
    "https://www.foxsports.com",
    "https://www.cbssports.com",
    "https://www.sportingnews.com/us",
    "https://www.reuters.com/sports"
  ],
  "mountain_biking": [
    "https://www.pinkbike.com",
    "https://www.vitalmtb.com",
    "https://www.bikeradar.com/mtb",
    "https://singletrackworld.com",
    "https://www.mbr.co.uk",
    "https://enduro-mtb.com",
    "https://www.mtbr.com"
  ],
  "cycling_general": [
    "https://www.cyclingnews.com",
    "https://www.velonews.com",
    "https://road.cc"
  ],
  "tennis": [
    "https://www.atptour.com",
    "https://www.wtatennis.com",
    "https://www.tennis.com",
    "https://www.tennis365.com",
    "https://www.ubitennis.net"
  ],
  "pickleball": [
    "https://www.pickleball.com",
    "https://www.thedinkpickleball.com",
    "https://pickleballwire.com",
    "https://www.ppatour.com",
    "https://majorleaguepickleball.net"
  ],
  "american_football": [
    "https://www.nfl.com",
    "https://www.profootballtalk.nbcsports.com",
    "https://www.footballoutsiders.com",
    "https://www.pro-football-reference.com",
    "https://www.yardbarker.com/nfl"
  ],
  "soccer": [
    "https://www.goal.com",
    "https://www.espn.com/soccer",
    "https://www.skysports.com/football",
    "https://www.fotmob.com",
    "https://www.fifa.com"
  ],
  "basketball": [
    "https://www.nba.com",
    "https://www.basketball-reference.com",
    "https://www.slamonline.com",
    "https://www.eurohoops.net",
    "https://www.yardbarker.com/nba"
  ],
  "combat_sports": [
    "https://www.ufc.com",
    "https://www.mmafighting.com",
    "https://www.boxingscene.com",
    "https://www.badlefthook.com",
    "https://www.fightmag.com"
  ],
  "motorsports": [
    "https://www.formula1.com",
    "https://www.motorsport.com",
    "https://www.autosport.com",
    "https://www.crash.net",
    "https://www.nascar.com"
  ],
  "olympics": [
    "https://olympics.com",
    "https://www.teamusa.com",
    "https://www.insidethegames.biz",
    "https://www.olympicchannel.com"
  ]
}


# --- HTML Parsers ---


class HeadlineParser(HTMLParser):
    """Extracts <a> tags with href, capturing link text as headline."""

    def __init__(self):
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self._current_href: str | None = None
        self._current_text: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            attrs_dict = dict(attrs)
            href = attrs_dict.get("href", "")
            if href and not href.startswith(("#", "javascript:")):
                self._current_href = href
                self._current_text = []

    def handle_data(self, data):
        if self._current_href is not None:
            self._current_text.append(data.strip())

    def handle_endtag(self, tag):
        if tag == "a" and self._current_href is not None:
            text = " ".join(self._current_text).strip()
            if text and len(text) > 10:
                self.links.append((self._current_href, text))
            self._current_href = None
            self._current_text = []


class ArticleTextParser(HTMLParser):
    """Extracts visible text, skipping <script> and <style> blocks."""

    SKIP_TAGS = {"script", "style", "noscript", "svg", "head"}

    def __init__(self):
        super().__init__()
        self.parts: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP_TAGS:
            self._skip_depth += 1

    def handle_endtag(self, tag):
        if tag in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data):
        if self._skip_depth == 0:
            text = data.strip()
            if text:
                self.parts.append(text)


def _fetch_url(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        },
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _resolve_url(href: str, base_url: str) -> str:
    if href.startswith("http"):
        return href
    if href.startswith("//"):
        return "https:" + href
    if href.startswith("/"):
        from urllib.parse import urlparse

        parsed = urlparse(base_url)
        return f"{parsed.scheme}://{parsed.netloc}{href}"
    return base_url.rstrip("/") + "/" + href


# --- Tools (for crawler agent) ---


@tool
def fetch_news_headlines(url: str) -> str:
    """Fetch a news site homepage and extract article headlines with their URLs.

    Args:
        url: The full URL of a news site homepage (e.g. https://apnews.com/)

    Returns:
        A formatted list of headlines with URLs, capped at 50 results.
    """
    try:
        html = _fetch_url(url)
    except Exception as e:
        return f"Error fetching {url}: {e}"

    parser = HeadlineParser()
    parser.feed(html)

    seen: set[str] = set()
    lines: list[str] = []
    for href, text in parser.links:
        full_url = _resolve_url(href, url)
        if full_url in seen:
            continue
        seen.add(full_url)
        lines.append(f"- {text}\n  {full_url}")
        if len(lines) >= 50:
            break

    if not lines:
        return f"No headlines found on {url}."
    return f"Headlines from {url}:\n\n" + "\n".join(lines)


@tool
def fetch_article_content(url: str) -> str:
    """Fetch a specific article URL and extract its text content.

    Args:
        url: The full URL of a news article to read.

    Returns:
        The first ~5000 characters of visible article text.
    """
    try:
        html = _fetch_url(url)
    except Exception as e:
        return f"Error fetching {url}: {e}"

    parser = ArticleTextParser()
    parser.feed(html)
    text = "\n".join(parser.parts)
    if len(text) > 5000:
        text = text[:5000] + "\n...[truncated]"
    if not text.strip():
        return f"No readable text extracted from {url}."
    return f"Content from {url}:\n\n{text}"


# --- Prompts ---

SELECTOR_PROMPT = """You are a news source selector. Given a user's query, pick the most relevant news sites to crawl.

Here are the available topic categories and their sites:

{topics}

Instructions:
1. Analyze the user's query to determine which topic categories are most relevant.
2. Select 5-10 specific URLs that are most likely to have articles about the query.
3. Prefer specialized/niche sites when the topic matches, but always include 1-2 major international sources for breadth.
4. Respond with ONLY a JSON array of URL strings. No markdown, no commentary.

Example response:
["https://techcrunch.com", "https://www.theverge.com", "https://www.reuters.com"]"""

CRAWLER_PROMPT = """You are a news research agent. Your job is to find news articles relevant to the user's interest.

You have been given a curated list of news sites to scan. Use your tools to find relevant articles.

Instructions:
1. Use fetch_news_headlines on the provided sites to scan for relevant headlines.
2. When you find promising headlines related to the user's query, use fetch_article_content to read the full article (check up to 5 articles).
3. After your research, respond with ONLY a JSON array of matching articles. Each object must have:
   - "url": the article URL
   - "summary": a 1-2 sentence summary of the article
   - "reasoning": why this article is relevant to the user's query

If no relevant articles are found, respond with an empty JSON array: []

IMPORTANT: Your final response must be ONLY valid JSON — no markdown, no commentary, just the JSON array."""


# --- Helpers ---


def _extract_json_array(text: str) -> list:
    """Parse a JSON array from text, tolerating extra content after the array."""
    text = text.strip()
    start = text.find("[")
    if start == -1:
        raise ValueError("No JSON array found in response")
    depth = 0
    i = start
    in_string = False
    escape = False
    while i < len(text):
        c = text[i]
        if escape:
            escape = False
            i += 1
            continue
        if c == "\\" and in_string:
            escape = True
            i += 1
            continue
        if in_string:
            if c == '"':
                in_string = False
            i += 1
            continue
        if c == '"':
            in_string = True
            i += 1
            continue
        if c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                return json.loads(text[start : i + 1])
        i += 1
    raise ValueError("Unclosed JSON array in response")


def _get_llm() -> ChatOpenAI:
    return ChatOpenAI(
        model="gpt-4.1-mini",
        temperature=0,
        api_key=os.environ["OPENAI_API_KEY"],
    )


# --- LangGraph Pipeline State ---


class PipelineState(TypedDict):
    query: str
    selected_urls: list[str]
    articles: list[dict]


# --- Graph Nodes ---


def select_sites(state: PipelineState) -> dict:
    """Agent 1: Analyze the query and pick the best news site URLs."""
    topics_text = ""
    for topic, urls in NEWS_SITES_BY_TOPIC.items():
        topics_text += f"\n{topic}:\n"
        for url in urls:
            topics_text += f"  - {url}\n"

    prompt = SELECTOR_PROMPT.format(topics=topics_text)
    llm = _get_llm()

    response = llm.invoke([
        {"role": "system", "content": prompt},
        {"role": "user", "content": f"Find the best news sources for: {state['query']}"},
    ])

    urls = _extract_json_array(response.content)
    logger.info(f"Selected URLs: {urls}")
    return {"selected_urls": urls}


def crawl_sites(state: PipelineState) -> dict:
    """Agent 2: ReAct agent that crawls the selected sites and finds articles."""
    sites_list = "\n".join(f"- {url}" for url in state["selected_urls"])
    prompt = CRAWLER_PROMPT + f"\n\nSites to scan:\n{sites_list}"

    llm = _get_llm()
    agent = create_agent(
        model=llm,
        tools=[fetch_news_headlines, fetch_article_content],
        system_prompt=prompt,
    )

    result = agent.invoke(
        {"messages": [HumanMessage(content=f"Find news articles about: {state['query']}")]},
        config={"recursion_limit": 50},
    )

    logger.info(f"Result: {result}")

    last_message = result["messages"][-1].content

    # Strip markdown code fences if present
    text = last_message.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()

    articles = _extract_json_array(text)
    return {"articles": articles}


# --- Build Graph ---


def _build_pipeline() -> StateGraph:
    graph = StateGraph(PipelineState)
    graph.add_node("select_sites", select_sites)
    graph.add_node("crawl_sites", crawl_sites)
    graph.add_edge(START, "select_sites")
    graph.add_edge("select_sites", "crawl_sites")
    graph.add_edge("crawl_sites", END)
    return graph.compile()


# --- Entry Point ---


def crawl_news_agent(request: CrawlNewsRequest) -> list[CrawlNewsResponse]:
    pipeline = _build_pipeline()
    result = pipeline.invoke({
        "query": request.to_find,
        "selected_urls": [],
        "articles": [],
    })

    return [
        CrawlNewsResponse(url=a["url"], summary=a["summary"], reasoning=a["reasoning"])
        for a in result["articles"]
    ]
