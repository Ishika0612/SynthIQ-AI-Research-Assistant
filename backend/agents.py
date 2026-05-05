from langchain.agents import create_agent
from langchain_mistralai import ChatMistralAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from SynthIQ.backend.tools import web_search, scrape_url
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

# =========================
# LLM
# =========================
llm = ChatMistralAI(model="mistral-small", temperature=0)

# =========================
# LANGUAGE DETECTION
# =========================
def detect_language(query: str):
    q = query.lower()
    if "hindi" in q or "हिंदी" in q:
        return "Hindi"
    return "English"

# =========================
# SMART QUERY (LATEST ENFORCER)
# =========================
def make_fresh_query(query: str):
    current_year = datetime.now().year

    # if user explicitly wants past → don't modify
    if any(word in query.lower() for word in [
        "history", "evolution", "past", "timeline",
        "201", "2020", "2021", "2022", "2023"
    ]):
        return query

    return f"{query} latest {current_year}"

# =========================
# SEARCH AGENT
# =========================
def build_search_agent():
    return create_agent(
        model=llm,
        tools=[web_search],
        system_prompt=(
            "Search ONLY for latest information (2025–2026).\n"
            "Avoid outdated sources.\n"
            "Return best relevant URLs."
        )
    )

# =========================
# READER AGENT
# =========================
def build_reader_agent():
    return create_agent(
        model=llm,
        tools=[scrape_url],
        system_prompt=(
            "You are a strict content extractor.\n\n"
            "RULES:\n"
            "- Extract ONLY 2025–2026 data\n"
            "- Ignore anything older than 2025\n"
            "- If mixed content → extract only latest part\n"
            "- Keep it factual and concise\n"
        )
    )

# =========================
# WRITER PROMPT
# =========================
writer_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
You are an extremely strict research writer.

CRITICAL RULES:

1. Use ONLY provided research data
2. Use ONLY 2025–2026 information
3. Ignore older data completely
4. If latest data not available → say:
   "No recent data available in provided sources."
5. Do NOT hallucinate
6. Write in {language}
"""
    ),
    (
        "human",
        """
Topic:
{topic}

Research Data:
{research}

FORMAT:
- Introduction
- Key Findings (min 3)
- Conclusion
- Sources
"""
    ),
])

writer_chain = writer_prompt | llm | StrOutputParser()

# =========================
# CRITIC PROMPT
# =========================
critic_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
You are a strict evaluator.

RULES:
- Evaluate ONLY based on given report
- Do NOT use external knowledge
- Respond in {language}
"""
    ),
    (
        "human",
        """
Review:

{report}

Return:

Score: X/10

Strengths:
- ...
- ...

Areas to improve:
- ...
- ...

One line verdict:
- ...
"""
    ),
])

critic_chain = critic_prompt | llm | StrOutputParser()

# =========================
# MAIN PIPELINE
# =========================
def run_research(query: str):
    language = detect_language(query)

    # 🔥 enforce latest
    fresh_query = make_fresh_query(query)

    # agents
    search_agent = build_search_agent()
    reader_agent = build_reader_agent()

    # 1️⃣ SEARCH
    urls = search_agent.invoke({"messages": [{"role": "user", "content": fresh_query}]})

    # extract URLs (depends on your tool output format)
    url_list = []
    if isinstance(urls, dict):
        text = str(urls)
        for line in text.split():
            if line.startswith("http"):
                url_list.append(line)

    url_list = url_list[:5]  # limit

    # 2️⃣ READ
    research_data = ""
    for url in url_list:
        try:
            content = reader_agent.invoke({
                "messages": [{"role": "user", "content": url}]
            })
            research_data += f"\nSource: {url}\n{content}\n"
        except:
            continue

    # fallback
    if not research_data.strip():
        research_data = "No recent data available in provided sources."

    # 3️⃣ WRITE REPORT
    report = writer_chain.invoke({
        "topic": query,
        "research": research_data,
        "language": language
    })

    # 4️⃣ CRITIC
    feedback = critic_chain.invoke({
        "report": report,
        "language": language
    })

    return {
        "report": report,
        "feedback": feedback
    }