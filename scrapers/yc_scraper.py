import requests
from bs4 import BeautifulSoup

def get_yc_company_data(yc_url):
    """
    Scrapes a YC company profile for structured data.
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    
    try:
        response = requests.get(yc_url, headers=headers)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')
        
        data = {
            "name": "",
            "description": "",
            "founded": "",
            "team_size": "",
            "location": "",
            "batch": "",
            "status": "",
            "founders": []
        }

        # 1. Company Name & Description
        # Title usually "Company Name: Description | Y Combinator"
        title_text = soup.title.string if soup.title else ""
        if ":" in title_text:
            parts = title_text.split(":")
            data["name"] = parts[0].strip()
            # The description part might be long, let's prefer meta description
        else:
            data["name"] = title_text.replace("| Y Combinator", "").strip()

        # Meta Description is often cleaner
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc:
            data["description"] = meta_desc['content']
        
        # 2. Facts (Founded, Team Size, Location, etc.)
        # These are often in a list or grid. We search for the LABEL text.
        for label, key in [("Founded:", "founded"), 
                           ("Team Size:", "team_size"), 
                           ("Location:", "location"),
                           ("Batch:", "batch")]:
            # Find the element containing the label
            label_elem = soup.find(string=lambda t: t and label in t) # exact match often better? No, often "Founded:" text node
            if label_elem:
                # The value is usually the NEXT sibling or in the parent's next sibling
                # Case 1: <span>Founded:</span> <span>2026</span>
                # Case 2: <div>Founded:</div> <div>2026</div>
                parent = label_elem.parent
                
                # Check siblings of parent
                if parent:
                    # Try next sibling element
                    next_sibling = parent.find_next_sibling()
                    if next_sibling:
                        # Sometimes YC puts multiple spans in one div, so next sibling of span is value
                        data[key] = next_sibling.get_text().strip()
                    else:
                        # Sometimes value is just text after the label in same parent?
                        # Or maybe inside the parent if it's "Founded: 2026"
                        full_text = parent.get_text().strip()
                        if label in full_text:
                            data[key] = full_text.replace(label, "").strip()

        # Status badge often has a specific class or is a pill
        # Search for common status texts
        for status in ["Active", "Acquired", "Inactive", "Public"]:
             status_elem = soup.find(string=lambda t: t and status == t)
             if status_elem:
                 # Check if it looks like a badge (small classes)
                 # This is heuristic
                 data["status"] = status
                 break

        # 3. Founders - Robust Search
        # Instead of relying on section nesting which varies, let's find all LinkedIn links
        # that are NOT in the footer or social sharing block.
        
        seen_linkedins = set()
        
        # Find all LinkedIn links
        for link in soup.find_all('a', href=True):
            href = link['href']
            if "linkedin.com" in href:
                # Filter out likely footer/company page links
                # Check 1: Is it in a footer?
                if link.find_parent('footer') or link.find_parent('div', class_=lambda c: c and 'footer' in c):
                    continue
                
                # Check 2: Is it a company page? (usually company pages end in /company/name, people in /in/name)
                # But sometimes founders have company pages? Unlikely for personal profile.
                if "/company/" in href:
                    continue

                # Check 3: Is it inside a social sharing container? (e.g. "Share this page")
                parent_text = link.parent.get_text().lower()
                if "share" in parent_text or "twitter" in parent_text:
                    continue

                if href not in seen_linkedins:
                    # Get Name
                    # Try: Link text
                    name = link.get_text().strip()
                    
                    # Try: Previous sibling text (often name is in h3/div before the icons)
                    if not name:
                         # Traverse up to find a container (card)
                         card = link.find_parent('div')
                         if card:
                             # Look for the boldest text or h3/h4 in this card
                             header = card.find(['h3', 'h4', 'div'], class_=lambda c: c and 'font-bold' in c)
                             if header:
                                 name = header.get_text().strip()
                             else:
                                 # Just take the first meaningful text in the card
                                 card_text = card.get_text(strip=True)
                                 # Cleanup overlap with other links
                                 if card_text:
                                     name = card_text.split("Doc")[0] # Heuristic cleanup if needed
                    
                    if not name or "Founder (Name not found)" in name:
                        # Fallback: Parse name from URL
                        # https://www.linkedin.com/in/joseph-philip-thomas/
                        try:
                            slug = href.split("/in/")[-1].strip("/")
                            name = slug.replace("-", " ").title()
                        except:
                            name = "Founder"

                    data["founders"].append({"name": name, "linkedin": href})
                    seen_linkedins.add(href)

        return data

    except Exception as e:
        print(f"Error scraping YC: {e}")
        return {}

if __name__ == "__main__":
    # Test
    url = "https://www.ycombinator.com/companies/forum"
    print(f"Testing YC Scraper on {url}...")
    result = get_yc_company_data(url)
    import json
    print(json.dumps(result, indent=2))
