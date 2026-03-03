import requests
from bs4 import BeautifulSoup
from utils.config import SERP_API_KEY
import time

def find_company_url(company_name):
    """
    Finds the official company website URL using SerpAPI.
    Returns the first organic result URL.
    """
    search_url = "https://serpapi.com/search"
    params = {
        "engine": "google",
        "q": f"{company_name} official website",
        "api_key": SERP_API_KEY,
        "num": 3  # We only need top results
    }

    try:
        response = requests.get(search_url, params=params)
        response.raise_for_status()
        data = response.json()

        if "organic_results" in data and len(data["organic_results"]) > 0:
            # Get the first result's link
            first_result = data["organic_results"][0]
            link = first_result.get("link")
            print(f"DEBUG: Found URL for {company_name}: {link}")
            return link
        else:
            print(f"DEBUG: No organic results found for {company_name}")
            return None

    except Exception as e:
        print(f"Error finding company URL: {e}")
        return None

def scrape_company_website(url):
    """
    Scrapes the text content from the given URL.
    Returns a string of the visible text.
    """
    if not url:
        return ""

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }

    try:
        # Timeout after 10 seconds to avoid hanging
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style", "nav", "footer"]):
            script.decompose()
            
        # Get text
        text = soup.get_text()
        
        # Break into lines and remove leading and trailing space on each
        lines = (line.strip() for line in text.splitlines())
        # Break multi-headlines into a line each
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        # Drop blank lines
        text = '\n'.join(chunk for chunk in chunks if chunk)
        
        # Limit text length to avoid token limits (e.g., first 3000 chars)
        return text[:5000]

    except Exception as e:
        print(f"Error scraping website {url}: {e}")
        return ""

def get_company_data(company_name):
    """
    Orchestrates the finding and scraping process.
    """
    url = find_company_url(company_name)
    if url:
        content = scrape_company_website(url)
        if len(content) < 100: # If scraping failed or returned very little text
            print(f"DEBUG: Scraped content too short for {company_name}, searching for snippets instead.")
            return fallback_search_snippets(company_name)
        return content
    else:
        return fallback_search_snippets(company_name)

def fallback_search_snippets(company_name):
    """
    Fallback method using the original search snippet approach if website scraping fails.
    """
    # Import locally to avoid circular dependency if search.py imports this
    # But here we reproduce the logic or call search.py's function
    from search import search_company_info
    return search_company_info(company_name)
