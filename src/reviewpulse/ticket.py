# Block 7: Support ticket
from reviewpulse.routing import clean, is_spam, is_urgent


# Turn the analysis results and the reply into the final support ticket.
# This uses plain Python rules, so no model call is needed.
def make_ticket(x):
    severity = clean(x["severity"])
    # Names of the problems the guard found, such as ["personal_data"]
    flags = [name for name, found in x["guard"].model_dump().items() if found]

    # Decide the priority and which team handles it (first match wins)
    if is_spam(x):
        priority, team = "none", "Spam filter"
    elif is_urgent(x):
        priority, team = "URGENT", "Escalation team"
    elif clean(x["sentiment"]) in ["negative", "mixed"]:
        priority, team = "normal", "Customer support"
    else:
        priority, team = "low", "Community team"

    # A person should check urgent or flagged reviews before anything is sent
    return {
        "priority": priority,
        "team": team,
        "needs_human_check": priority == "URGENT" or bool(flags),
        "flags": flags,
        "sentiment": clean(x["sentiment"]),
        "severity": severity,
        "topics": x["topics"],
        "reply": x["reply"],
    }