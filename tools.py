import os
import PyPDF2
from io import BytesIO
from langchain_community.tools.tavily_search import TavilySearchResults
# We need two tools, a pdf parsing tool and a role search tool (tavily)

def parse_resume_pdf(uploaded_file) -> str:
    """Returns extracted text, or an empty string if extraction fails / is garbled. It is considered 'garbled' if the % of printable ASCII characters falls below 60%, we consider the output garbled and return "" so the caller can fall back to the text-input field."""
    try:
        if isinstance(uploaded_file, (bytes, bytearray)):
            uploaded_file = BytesIO(uploaded_file)
 
        reader = PyPDF2.PdfReader(uploaded_file)
        pages_text = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages_text.append(text)
 
        full_text = "\n".join(pages_text).strip()
 
        if not full_text:
            return ""

        printable = sum(1 for c in full_text if c.isprintable())
        check = printable / len(full_text)
        if check < 0.60:
            return ""          # return empty string to signal for text input
 
        return full_text
 
    except Exception:
        return ""
 

#search tool that returns up to 8 results per search query; include the raw content and answer to help report generation.
 
search_tool = TavilySearchResults(
    max_results=8,
    include_raw_content=True,
    include_answer=True,
    tavily_api_key=os.environ.get("TAVILY_API_KEY"),
)
 
 
def multi_search(queries: list[str]) -> str:
    """Runs multiple Tavily queries and returns a single concatenated string
    of results, deduplicating by URL.
    """
    seen_urls: set[str] = set()
    content_blocks: list[str] = []
 
    for query in queries:
        try:
            search_results = search_tool.invoke(query)
            for r in search_results:
                url = r.get("url", "")
                if url in seen_urls:
                    continue
                seen_urls.add(url)
                content = r.get("raw_content") or r.get("content", "")
                if content:
                    content_blocks.append(content)
        except Exception:
            continue
 
    return "\n\n---\n\n".join(content_blocks)
