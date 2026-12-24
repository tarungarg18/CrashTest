"""Draft companion text only. No non-English claim can authorize delivery."""

from .language_scope import inspect_clauses

DRAFTS = {
    "Hindi": (
        "अनुवाद की स्वतंत्र समीक्षा बाकी है। आधिकारिक पोर्टल पर निर्देश जाँचें।",
        "उद्यम पंजीकरण निःशुल्क है। दस्तावेज़ अपलोड करने की ज़रूरत नहीं है।",
        "आधार की आवश्यकता और अपने लिए लागू पैन और जीएसटीआईएन नियम जाँचें।",
        "इंटरनेट उपलब्ध होने पर ही आधिकारिक पोर्टल खोलें।",
        "मदद चाहिए तो पहले CHAMPIONS या ज़िला उद्योग केंद्र से उपलब्धता पूछें। स्थानीय खर्च और प्रतीक्षा का समय अज्ञात हैं।",
    ),
    "Hinglish": (
        "Translation ka independent review baaki hai. Official portal par instructions check karein.",
        "Udyam registration free hai. Documents upload karna zaroori nahi hai.",
        "Aadhaar ki requirement aur apne liye applicable PAN aur GSTIN rules check karein.",
        "Internet milne par hi official portal kholein.",
        "Help ke liye pehle CHAMPIONS ya DIC se availability poochhein. Local kharcha aur wait time maloom nahi hain.",
    ),
}


def localize(result):
    lang = result["context"]["language"]
    if lang not in DRAFTS or result["verdict"] != "REVIEW":
        return
    warning, fee, docs, portal, help_text = DRAFTS[lang]
    result["translationStatus"] = "pending independent review"
    result["languageAnalysis"] = inspect_clauses(
        result["original"], lang, result["context"]["internet"]
    )
    for candidate in result["languageAnalysis"]["candidates"]:
        candidate["sourceIds"] = sorted(
            {
                ref["sourceId"]
                for ref in result["evidence"]
                if ref["ruleId"] == candidate["ruleId"]
            }
        )
        candidate["sourceEvidenceCurrent"] = result["sourcesValid"]
    result["unknowns"].insert(0, warning)
    result["canonicalAnswer"] = result["answer"]
    result["answer"] = fee + " " + docs if result["sourcesValid"] else warning
    result["checklist"] = (
        [docs, fee, portal, help_text] if result["sourcesValid"] else [portal]
    )
