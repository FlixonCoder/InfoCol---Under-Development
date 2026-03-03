import requests
from utils.config import SERP_API_KEY

def search_company_info(company_name):
    url = "https://serpapi.com/search"

    params = {
        "engine": "google",
        "q": f"{company_name} funding valuation users revenue IPO",
        "api_key": SERP_API_KEY
    }

    response = requests.get(url, params=params)
    data = response.json()

    snippets = []

    if "organic_results" in data:
        for result in data["organic_results"][:5]:
            if "snippet" in result:
                snippets.append(result["snippet"])

    return " ".join(snippets)
