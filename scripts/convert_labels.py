"""Convert golden labels to the application's output format: review, sentiment, severity, topics, spam."""
import json, re, collections
from pathlib import Path

DATA = Path(__file__).parents[1] / "data"

# topic -> words that signal it (English and Hinglish)
TOPICS = {
    "product_quality": r"\b(product|prodoct|prodect|quality|qulaity|quility|material|plastic|built|build|durabl\w*|damag\w*|broken|toot\w*|not working|stopped working|leak\w*|rust\w*|burnt|heated|current|fire|sparks?|dhuan|pighal|swelled|defect\w*|bekaar|band ho|problem|perform\w*|mast)",
    "delivery": r"\b(deliver\w*|delverd|packing|packag\w*|shipping|received|recieved|courier|box)\b",
    "customer_service": r"\b(service|servic|severvic|customer care|technician|engineer|mechanic|install\w*|instalation|demo|replacement|replace|refund|policy|support|contact\w*|phone hi nahi|phone kiya|wapas)",
    "pricing": r"(\b(price[ds]?|money|paisa|paise|rs|cheap|costly|cost|budget|charges?|charg|discount|value)\b|\bworth for money\b)",
    "features": r"\b(camera|sound|bass|volume|voice|battery|speed|rpm|noi[sc]e|noisy|sensor|cool\w*|air|wash\w*|clean\w*|wire|pipe|switch|fan|motor|moter|lights?|boil\w*|hot|speaker|screen|look|rod|handles?|stand)\b",
}


def topics(text, spam):
    if spam:
        return ["other"]
    found = [name for name, pattern in TOPICS.items() if re.search(pattern, text, re.I)]
    return found or ["other"]


def severity(d):
    if d["priority"] == "URGENT":                      # safety risk or injury vs damage, unresolved, threats
        return "critical" if "safety" in d["kind"] else "high"
    if d["priority"] == "normal":                      # ordinary or mixed complaint
        return "medium"
    return "low"                                       # praise, neutral or spam


def derived_priority(x):                               # same order as app/pipeline.py
    if x["spam"] == "spam":
        return "none"
    if x["severity"] in ("high", "critical"):
        return "URGENT"
    return "normal" if x["sentiment"] in ("negative", "mixed") else "low"


for source, target in (("golden_real.jsonl", "labels_real.jsonl"), ("golden_synthetic.jsonl", "labels_synthetic.jsonl")):
    out = []
    for line in open(DATA / source, encoding="utf-8"):
        d = json.loads(line)
        spam = d["priority"] == "none"
        out.append({"review": d["review"], "sentiment": d["sentiment"], "severity": severity(d),
                    "topics": topics(d["review"], spam), "spam": "spam" if spam else "not_spam",
                    **{k: d[k] for k in ("priority", "kind", "source", "row") if k in d}})
    assert all(derived_priority(x) == x["priority"] for x in out), "labels disagree with routing"
    open(DATA / target, "w", encoding="utf-8").write("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out))
    print(target, len(out), dict(collections.Counter(x["severity"] for x in out)),
          dict(collections.Counter(t for x in out for t in x["topics"])))
