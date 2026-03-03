"""
Workflow
Input(comp_name, founder_1_linkedin, founder_2_linkedin)
S1: Founder profile is retrieved
S2: Founder profile is reated tech/non-tech
S3: Company classification (category and stage)
S4: Rating
S5: Update to sheets
"""
from analysis.analyzer import analyze_startup
from scrapers.yc_scraper import get_yc_company_data
from scrapers.founder_research import get_founder_info
from analysis.logic import evaluate_founders
from analysis.scoring import compute_lead_score, get_lead_tier
import time

def process_yc_company(yc_url):
    """
    Orchestrates the scraping, research, and analysis of a YC company.
    Returns a dictionary with all collected data and scores.
    """
    print(f"\nScanning YC Profile: {yc_url}...")
    yc_data = get_yc_company_data(yc_url)
    
    if not yc_data.get("name"):
        print("Error: Could not extract company data.")
        return None

    print(f"\n--- Company Found: {yc_data['name']} ---")
    print(f"Description: {yc_data['description']}")
    
    # Research Founders (Automated via SerpAPI)
    founders_text = []
    founder_details = [] 
    
    # Limit to first 2 for now as per analyzer
    for i, founder in enumerate(yc_data['founders'][:2]): 
        print(f"\nResearching Founder: {founder['name']}...")
        text = get_founder_info(founder['name'], founder['linkedin'])
        founders_text.append(text)
        founder_details.append({
            "name": founder['name'],
            "linkedin": founder['linkedin'],
            "research": text
        })
        time.sleep(1) # Polite delay

    # Prepare inputs for analyzer
    f1_text = founders_text[0] if len(founders_text) > 0 else ""
    f2_text = founders_text[1] if len(founders_text) > 1 else ""
    
    company_text = f"""
    Name: {yc_data['name']}
    Description: {yc_data['description']}
    Batch: {yc_data['batch']}
    Founded: {yc_data['founded']}
    Location: {yc_data['location']}
    Status: {yc_data['status']}
    """
    
    # Analyze
    print("\n--- Analyzing Startup with Gemini ---")
    analysis_result = analyze_startup(yc_data['name'], f1_text, f2_text, company_text)
    
    # Deterministic Scoring
    f1_type = analysis_result.get("founder1_type", "non-tech")
    f2_type = analysis_result.get("founder2_type", "non-tech")
    founder_outcome = evaluate_founders(f1_type, f2_type)
    
    stage = analysis_result.get("stage", "planning")
    funding = analysis_result.get("funding_detected", False)
    
    final_score = compute_lead_score(founder_outcome, stage, funding)
    tier = get_lead_tier(final_score)
    
    # Construct Result
    result = {
        "company": yc_data,
        "analysis": analysis_result,
        "score": {
            "final_score": final_score,
            "tier": tier,
            "founder_outcome": founder_outcome,
            "stage_score": stage, # keeping stage string
            "funding": funding
        }
    }
    
    return result

if __name__ == "__main__":
    # Interactive Input
    yc_url = input("Enter YC Company URL (e.g. https://www.ycombinator.com/companies/forum): ")
    if not yc_url:
        yc_url = "https://www.ycombinator.com/companies/forum" # Default
        
    result = process_yc_company(yc_url)
    
    if result:
        print("\n==============================")
        print(f"FINAL SCORE: {result['score']['final_score']}/100")
        print(f"TIER: {result['score']['tier']}")
        print("==============================")
        print(f"Details:")
        print(f"- Founder Outcome: {result['score']['founder_outcome']}")
        print(f"- Stage: {result['score']['stage_score']}")
        print(f"- Funding Detected: {result['score']['funding']}")
