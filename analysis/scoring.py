def compute_lead_score(founder_outcome, stage, funding_detected):
    score = 0

    # Founder score
    if founder_outcome == 2:
        score += 40
    elif founder_outcome == 1:
        score += 20

    # Stage score
    stage_points = {
        "planning": 40,
        "mvp": 30,
        "launched": 10,
        "scaling": 0
    }
    score += stage_points.get(stage, 0)

    # Funding score
    if not funding_detected:
        score += 20

    return min(score, 100)


def get_lead_tier(score):
    if score >= 80:
        return "perfect_target"
    elif score >= 60:
        return "good_target"
    elif score >= 40:
        return "medium_target"
    else:
        return "low_priority"
