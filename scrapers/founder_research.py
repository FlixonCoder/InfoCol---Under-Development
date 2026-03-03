import requests
from utils.config import SERP_API_KEY

def get_founder_info(founder_name, linkedin_url=None):
    """
    Retrieves founder information (headline, summary) using Google Search (SerpAPI).
    Avoids direct LinkedIn scraping.
    """
    query = f"{founder_name} LinkedIn"
    if linkedin_url:
        # If we have the URL, searching for it directly often yields the exact profile snippet
        query = linkedin_url

    print(f"DEBUG: Searching Google for: {query}")
    
    url = "https://serpapi.com/search"
    params = {
        "engine": "google",
        "q": query,
        "api_key": SERP_API_KEY,
        "num": 3
    }

    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()

        if "organic_results" in data and len(data["organic_results"]) > 0:
            # The first result should be the profile
            result = data["organic_results"][0]
            
            title = result.get("title", "")
            snippet = result.get("snippet", "")
            
            # Additional rich snippet data if available
            rich_snippet = result.get("rich_snippet", {})
            
            combined_text = f"Title: {title}\nSnippet: {snippet}"
            
            if rich_snippet:
                 for key, value in rich_snippet.items():
                     combined_text += f"\n{key}: {value}"
            
            return combined_text
        else:
            return "Profile not found in search results."

    except Exception as e:
        print(f"Error researching founder {founder_name}: {e}")
        return f"Error: {e}"

if __name__ == "__main__":
    # Test
    name = "Lotanna Ezeike"
    url = "https://www.linkedin.com/in/lottsnomad"
    print(get_founder_info(name, url))
