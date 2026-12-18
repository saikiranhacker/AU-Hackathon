"""Hindi / Hinglish -> English keyword lexicon, spelling vocabulary and function words."""
from __future__ import annotations

NUKTA = "\u093c"

# Function words that carry no retrieval value (Roman Hinglish + Devanagari)
HINGLISH_STOP = {
    "kya", "kyaa", "hai", "hain", "h", "ha", "hota", "hoti", "hote", "hoga", "hogi", "tha", "thi", "the", "ka", "ki",
    "ke", "ko", "ek", "mein", "mai", "se", "par", "pe", "liye", "lie", "toh", "bhi", "hi", "na", "mujhe", "mera",
    "meri", "mere", "hum", "humko", "aap", "apna", "apni", "batao", "bataiye", "btao", "bataye", "bata", "dijiye",
    "dikhao", "kitna", "kitni", "kitne", "kitana", "raha", "rahi", "rahe", "ho", "karna", "karne", "kar", "karo",
    "wala", "wali", "wale", "ye", "yeh", "woh", "is", "us", "sakta", "sakte", "sakti", "chahta", "chahti", "chahte",
    "lena", "dena", "leni", "kaun", "kaunsa", "konsa", "kaunsi", "kon", "ji", "bhai", "plz", "pls", "please",
    "के", "की", "का", "को", "है", "हैं", "होता", "होती", "होते", "में", "से", "पर", "लिए", "क्या", "कौन", "कौनसा",
    "कितना", "कितनी", "कितने", "मुझे", "मेरा", "मेरी", "एक", "भी", "तो", "बताओ", "बताइए", "ये", "यह", "वह", "कर",
    "सकता", "सकते", "सकती", "चाहता", "चाहती", "चाहिए", "करें",
}

# Roman Hinglish and Devanagari tokens -> English keyword ("" = drop)
WORD_MAP = {
    # account / savings
    "khata": "account", "khaata": "account", "khate": "account", "acount": "account", "accnt": "account",
    "acc": "account", "bachat": "savings", "खाता": "account", "खाते": "account", "खातों": "account",
    "अकाउंट": "account", "बचत": "savings", "सेविंग्स": "savings", "सेविंग": "savings",
    # open / apply
    "kholne": "open", "kholna": "open", "kholein": "open", "khol": "open", "khulwane": "open", "khulwana": "open",
    "kholni": "open", "खोलने": "open", "खोलना": "open", "खुलवाने": "open", "खोलें": "open",
    "apply": "apply", "aavedan": "apply", "आवेदन": "apply",
    # documents
    "dastavez": "documents", "dastavej": "documents", "docs": "documents", "doc": "documents",
    "documnt": "documents", "document": "documents", "kagaz": "documents", "kagzat": "documents",
    "दस्तावेज": "documents", "डॉक्यूमेंट": "documents", "कागजात": "documents",
    "chahiye": "required", "chahiy": "required", "chaiye": "required", "chahie": "required",
    "zaruri": "required", "jaruri": "required", "जरूरी": "required", "आवश्यक": "required",
    "चाहिए": "required",
    # money words
    "byaj": "interest", "byaaj": "interest", "vyaj": "interest", "intrest": "interest", "intrst": "interest",
    "ब्याज": "interest", "इंटरेस्ट": "interest", "dar": "rate", "दर": "rate",
    "shulk": "charges", "charge": "charges", "chrges": "charges", "fee": "fees", "fees": "fees",
    "शुल्क": "charges", "चार्ज": "charges", "फीस": "fees",
    "nyunatam": "minimum", "min": "minimum", "minimun": "minimum", "न्यूनतम": "minimum", "मिनिमम": "minimum",
    "bal": "balance", "balence": "balance", "balnce": "balance", "बैलेंस": "balance", "शेष": "balance",
    "rashi": "amount", "राशि": "amount",
    "paise": "money", "paisa": "money", "पैसे": "money",
    # products
    "credit": "credit", "क्रेडिट": "credit", "कार्ड": "card", "card": "card", "creditcard": "credit card",
    "loan": "loan", "karz": "loan", "rin": "loan", "लोन": "loan", "ऋण": "loan", "पर्सनल": "personal",
    "डिजिटल": "digital", "रॉयल": "royale", "रॉयले": "royale", "जीरो": "zero",
    "adhaar": "aadhaar", "aadhar": "aadhaar", "आधार": "aadhaar", "पैन": "pan",
    # eligibility / compare / support
    "patrata": "eligibility", "yogyata": "eligibility", "yogya": "eligibility", "elegibility": "eligibility",
    "पात्रता": "eligibility", "योग्यता": "eligibility",
    "tulna": "compare", "tulana": "compare", "vs": "compare", "versus": "compare", "antar": "compare",
    "fark": "compare", "farak": "compare", "तुलना": "compare", "अंतर": "compare", "फर्क": "compare",
    "shikayat": "complaint", "शिकायत": "complaint", "dhokhadhadi": "fraud", "धोखाधड़ी": "fraud",
    "darj": "raise register", "दर्ज": "raise register",
    "kaise": "how", "कैसे": "how", "nahi": "not", "nahin": "not", "नहीं": "not",
    "naya": "latest", "nayi": "latest", "नई": "latest", "नया": "latest", "latest": "latest", "नवीनतम": "latest", "ताज़ा": "latest",
    "matlab": "meaning", "मतलब": "meaning", "arth": "meaning", "अर्थ": "meaning",
    "samjhao": "explain", "समझाओ": "explain", "samjhaiye": "explain", "समझाइए": "explain",
    "और": "aur", "tulnaa": "compare", "अनुसूची": "schedule of",
    "एनईएफटी": "neft", "केवाईसी": "kyc", "आईएफएससी": "ifsc",
    # real-site products: home / car loan, fixed deposit
    "होम": "home", "हाउसिंग": "housing", "कार": "car", "गाड़ी": "car", "गाडी": "car", "gaadi": "car",
    "वाहन": "vehicle", "गोल्ड": "gold", "सोने": "gold", "सोना": "gold", "फिक्स्ड": "fixed", "डिपॉजिट": "deposit", "डिपोजिट": "deposit", "एफडी": "fd", "आरडी": "recurring deposit", "रेकरिंग": "recurring", "आवर्ती": "recurring",
    "जमा": "deposit", "वरिष्ठ": "senior", "सीनियर": "senior", "नागरिक": "citizen", "नागरिकों": "citizen",
    "kisht": "emi", "किस्त": "emi", "ईएमआई": "emi", "प्रोसेसिंग": "processing",
    "एनुअल": "annual", "वार्षिक": "annual", "सालाना": "annual",
}

# 'aur' / 'and' as follow-up openers
FOLLOWUP_OPENERS = {"aur", "और", "and", "also", "uska", "iska", "uske", "iske", "isme", "usme", "same", "then", "toh"}
FOLLOWUP_PHRASES = ("what about", "how about", "aur ", "और ", "and what", "uska ", "iska ", "iske ", "uske ")

HINGLISH_MARKERS = {
    "kya", "kaise", "hai", "hain", "h", "ka", "ki", "ke", "kitna", "kitni", "kitne", "chahiye", "kholne",
    "kholna", "aur", "mujhe", "batao", "bataiye", "nahi", "nahin", "karna", "karne", "liye", "mein", "wala",
    "kaun", "kaunsa", "konsa", "karo", "dikhao", "paise", "mera", "meri", "mere", "byaj", "shulk", "khata",
    "hota", "hoga", "sakta", "sakte", "lena", "dena", "dastavez", "ho", "raha", "rahi", "ye", "yeh", "kaise",
    "intrest", "acount",
}

# English domain words used as the spelling-correction vocabulary
DOMAIN_VOCAB = {
    "savings", "saving", "account", "accounts", "interest", "rate", "rates", "minimum", "balance", "documents",
    "required", "eligibility", "eligible", "charges", "fees", "fee", "credit", "card", "loan", "personal", "digital",
    "royale", "zero", "compare", "difference", "complaint", "support", "schedule", "neft", "rtgs", "imps", "ifsc",
    "kyc", "aadhaar", "pan", "apply", "open", "monthly", "average", "debit", "cheque", "book", "tenure",
    "processing", "annual", "joining", "benefits", "features", "online", "branch", "transfer", "withdrawal",
    "salary", "income", "age", "nominee", "statement", "application", "status", "fraud", "block", "lost", "stolen",
    "explain", "meaning", "latest", "everyday", "premium", "limit", "mobile", "banking", "internet", "bank",
    "home", "housing", "vehicle", "fixed", "deposit", "deposits", "fd", "senior", "citizen", "citizens", "emi",
    "premature", "penalty", "maturity", "purchase",
}

DEFINITION_RE = (
    r"\bwhat (is|are|does)\b|\bmeaning of\b|\bexplain\b|\bdefine\b|\bdefinition\b|\bkya (hai|hota|hoti|hote)\b|"
    r"\b(matlab|arth)\b|क्या (है|होता|होती|होते)|मतलब|समझाओ|\bwhat do you mean\b|\bsimple (language|words)\b|\bexplain\b"
)
SUITABILITY_RE = (
    r"\bsuitable\b|\bbest (savings |bank )?account\b|which (savings )?account (is|should|would)|kaun ?sa (savings )?account|"
    r"konsa (savings )?account|\bright account\b|\brecommend|mere liye (sahi|best|accha)|मेरे लिए.{0,20}(सही|बेहतर|अच्छा)|"
    r"which account\b|kaun sa khata"
)
SUPPORT_RE = (
    r"\bunable\b|\bstuck\b|not working|\bfail(ed|ing|s|ure)?\b|can'?t (complete|finish|apply|open|login)|cannot (complete|finish|apply)|"
    r"not able|\bproblem\b|\bissue\b|\berror\b|what next|\bcomplain|nahi ho (raha|rahi|pa)|\bshikayat|शिकायत|नहीं हो (रहा|रही|पा)|नहीं पा (रहा|रही)|खुल नहीं|अटक|\bnahi (khul|ho pa)"
)
COMPARE_RE = r"\bcompare\b|comparison|\bdifference\b|\bvs\.?\b|\bversus\b|तुलना|अंतर|\bfark\b|\btulna"
