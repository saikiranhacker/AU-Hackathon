"""Reply templates in English, Hindi (Devanagari) and Hinglish (Roman). Product names, numbers and quoted
source values are never translated: only the framing sentence is."""
from __future__ import annotations

T: dict[str, dict[str, str]] = {
    # ---- topic headers (product-specific) ----
    "h_documents": {
        "en": "{product} needs these documents:",
        "hi": "{product} खोलने के लिए ये दस्तावेज़ चाहिए:",
        "hinglish": "{product} kholne ke liye ye documents chahiye:"},
    "h_min_balance": {
        "en": "Minimum balance for {product}:",
        "hi": "{product} के लिए न्यूनतम बैलेंस:",
        "hinglish": "{product} ke liye minimum balance:"},
    "h_interest": {
        "en": "Interest rate for {product}:",
        "hi": "{product} पर ब्याज दर:",
        "hinglish": "{product} par interest rate:"},
    "h_eligibility": {
        "en": "Eligibility for {product}:",
        "hi": "{product} की पात्रता:",
        "hinglish": "{product} ki eligibility:"},
    "h_fees": {
        "en": "Fees and charges for {product}:",
        "hi": "{product} के शुल्क:",
        "hinglish": "{product} ke fees aur charges:"},
    "h_apply": {
        "en": "How to apply for {product}:",
        "hi": "{product} के लिए आवेदन कैसे करें:",
        "hinglish": "{product} ke liye apply kaise karein:"},
    "h_features": {
        "en": "Features of {product}:",
        "hi": "{product} की विशेषताएं:",
        "hinglish": "{product} ke features:"},
    "h_support": {
        "en": "Published steps if you are unable to complete a process:",
        "hi": "अगर आप कोई प्रक्रिया पूरी नहीं कर पा रहे हैं तो प्रकाशित चरण:",
        "hinglish": "Agar process complete nahi ho pa raha, to ye published steps follow karein:"},
    "h_generic": {
        "en": "From AU's official pages:",
        "hi": "AU के आधिकारिक पेजों से:",
        "hinglish": "AU ke official pages se:"},
    "h_schedule": {
        "en": "The current Schedule of Charges is \"{title}\".",
        "hi": "वर्तमान शुल्क अनुसूची \"{title}\" है।",
        "hinglish": "Current Schedule of Charges \"{title}\" hai."},
    # ---- general ----
    "not_found": {
        "en": "I could not find this reliably on AU's official pages.",
        "hi": "मुझे AU के आधिकारिक पेजों पर यह जानकारी भरोसेमंद रूप से नहीं मिली।",
        "hinglish": "Mujhe AU ke official pages par ye jaankari bharosemand tareeke se nahi mili."},
    "closest_page": {
        "en": "Closest official page: {title}",
        "hi": "सबसे नज़दीकी आधिकारिक पेज: {title}",
        "hinglish": "Sabse nazdeeki official page: {title}"},
    "support_channel": {
        "en": "For help, use the AU 0101 app (Help and Support) or visit your nearest AU branch.",
        "hi": "मदद के लिए AU 0101 ऐप (Help and Support) इस्तेमाल करें या नज़दीकी AU शाखा जाएं।",
        "hinglish": "Madad ke liye AU 0101 app (Help and Support) use karein ya nazdeeki AU branch jayein."},
    "refusal": {
        "en": "I can't help with that. I can answer questions about AU Small Finance Bank products, charges and eligibility using official pages.",
        "hi": "मैं इसमें मदद नहीं कर सकता। मैं AU स्मॉल फाइनेंस बैंक के प्रोडक्ट, शुल्क और पात्रता के बारे में आधिकारिक पेजों से जवाब दे सकता हूं।",
        "hinglish": "Main isme madad nahi kar sakta. Main AU Small Finance Bank ke products, charges aur eligibility ke baare mein official pages se jawab de sakta hoon."},
    "route_account": {
        "en": "I can't see or access your account. For balance, statements or transaction questions, please use the AU 0101 app or net banking.",
        "hi": "मैं आपका खाता नहीं देख सकता। बैलेंस, स्टेटमेंट या लेनदेन की जानकारी के लिए कृपया AU 0101 ऐप या नेट बैंकिंग का उपयोग करें।",
        "hinglish": "Main aapka account nahi dekh sakta. Balance, statement ya transaction ki jaankari ke liye kripya AU 0101 app ya net banking use karein."},
    "route_fraud": {
        "en": "This may be urgent. Please act now through official AU channels: block your card in the AU 0101 app (Cards) and contact AU customer care using the number on AU's official contact page. Never share your OTP, PIN or CVV.",
        "hi": "यह जरूरी हो सकता है। कृपया अभी आधिकारिक AU चैनल से कार्रवाई करें: AU 0101 ऐप (Cards) में कार्ड ब्लॉक करें और AU की आधिकारिक संपर्क पेज पर दिए नंबर पर कस्टमर केयर से बात करें। अपना OTP, PIN या CVV किसी से साझा न करें।",
        "hinglish": "Ye urgent ho sakta hai. Kripya abhi official AU channels se action lein: AU 0101 app (Cards) mein card block karein aur AU ke official contact page par diye number par customer care se baat karein. Apna OTP, PIN ya CVV kisi se share na karein."},
    "route_scope": {
        "en": "I can only answer about AU Small Finance Bank, using AU's official pages. For other banks, please check their own websites.",
        "hi": "मैं केवल AU स्मॉल फाइनेंस बैंक के बारे में, AU के आधिकारिक पेजों से जवाब दे सकता हूं। अन्य बैंकों की जानकारी के लिए कृपया उनकी अपनी वेबसाइट देखें।",
        "hinglish": "Main sirf AU Small Finance Bank ke baare mein, AU ke official pages se jawab de sakta hoon. Doosre banks ki jaankari ke liye kripya unki apni website dekhein."},
    "route_branch": {
        "en": "Branch timings and addresses differ by branch. Please use AU's official Branch Locator to find your nearest branch or ATM and its working hours.",
        "hi": "हर शाखा का समय और पता अलग होता है। अपनी नज़दीकी शाखा या ATM और उसका समय जानने के लिए कृपया AU का आधिकारिक Branch Locator देखें।",
        "hinglish": "Har branch ki timing aur address alag hota hai. Apni nearest branch ya ATM aur uski timing ke liye kripya AU ka official Branch Locator dekhein."},
    "route_offtopic": {
        "en": "I'm AU Sahayak, so I only answer questions about AU Small Finance Bank. Try one of these:",
        "hi": "मैं AU सहायक हूं, इसलिए केवल AU स्मॉल फाइनेंस बैंक के बारे में जवाब देता हूं। इनमें से कुछ पूछें:",
        "hinglish": "Main AU Sahayak hoon, isliye sirf AU Small Finance Bank ke baare mein jawab deta hoon. Inmein se kuch poochiye:"},
    "greeting": {
        "en": "Hello! I'm AU Sahayak. Ask me about AU accounts, cards, loans, fees or eligibility, and I will answer with sources.",
        "hi": "नमस्ते! मैं AU सहायक हूं। AU के खाते, कार्ड, लोन, शुल्क या पात्रता के बारे में पूछें, मैं स्रोत के साथ जवाब दूंगा।",
        "hinglish": "Namaste! Main AU Sahayak hoon. AU ke accounts, cards, loans, fees ya eligibility ke baare mein poochiye, main sources ke saath jawab dunga."},
    "pii_notice": {
        "en": "I masked sensitive details in your message. Please never share OTP, PIN, CVV or full card numbers.",
        "hi": "मैंने आपके संदेश में संवेदनशील जानकारी छिपा दी है। कृपया OTP, PIN, CVV या पूरा कार्ड नंबर कभी साझा न करें।",
        "hinglish": "Maine aapke message mein sensitive details mask kar di hain. Kripya OTP, PIN, CVV ya poora card number kabhi share na karein."},
    "clarify": {
        "en": "I can't pick an account for you, but I can compare the published features. A few quick questions:",
        "hi": "मैं आपके लिए खाता नहीं चुन सकता, लेकिन प्रकाशित सुविधाओं की तुलना कर सकता हूं। कुछ छोटे सवाल:",
        "hinglish": "Main aapke liye account select nahi kar sakta, lekin published features ki tulna kar sakta hoon. Kuch chhote sawal:"},
    "compare_intro": {
        "en": "Side-by-side comparison from official AU pages:",
        "hi": "AU के आधिकारिक पेजों से तुलना:",
        "hinglish": "AU ke official pages se side-by-side comparison:"},
    "compare_no_pick": {
        "en": "I can't recommend one; choose based on what matters to you.",
        "hi": "मैं किसी एक की सिफारिश नहीं कर सकता; अपनी जरूरत के अनुसार चुनें।",
        "hinglish": "Main kisi ek ki recommendation nahi de sakta; apni zaroorat ke hisaab se chunein."},
    "search_only": {
        "en": "Search-only mode is on because of high load. Here are the most relevant official pages:",
        "hi": "अधिक लोड के कारण अभी केवल सर्च मोड चालू है। सबसे प्रासंगिक आधिकारिक पेज:",
        "hinglish": "High load ki wajah se abhi search-only mode on hai. Sabse relevant official pages:"},
    "gaps_intro": {
        "en": "I could not verify: {gaps}",
        "hi": "मैं इन्हें सत्यापित नहीं कर सका: {gaps}",
        "hinglish": "Main ye verify nahi kar saka: {gaps}"},
    "conflict_intro": {
        "en": "Official sources differ on this. Showing both with dates; this is queued for review:",
        "hi": "इस पर आधिकारिक स्रोतों में अंतर है। दोनों तारीख के साथ दिखाए गए हैं; समीक्षा के लिए भेजा गया है:",
        "hinglish": "Is par official sources mein difference hai. Dono dates ke saath dikhaye gaye hain; review ke liye bheja gaya hai:"},
    "blog_caveat": {
        "en": "Note: this comes from a blog (supporting source), not an official product page.",
        "hi": "ध्यान दें: यह जानकारी ब्लॉग (सहायक स्रोत) से है, आधिकारिक प्रोडक्ट पेज से नहीं।",
        "hinglish": "Dhyan dein: ye jaankari blog (supporting source) se hai, official product page se nahi."},
    "stale_caveat": {
        "en": "Note: the source page is past its review age; please confirm with AU.",
        "hi": "ध्यान दें: स्रोत पेज की समीक्षा की अवधि बीत चुकी है; कृपया AU से पुष्टि करें।",
        "hinglish": "Dhyan dein: source page ki review age beet chuki hai; kripya AU se confirm karein."},
    "ambiguous_product": {
        "en": "Showing {product}. Ask about another AU account if you need a different one.",
        "hi": "{product} की जानकारी दिखाई जा रही है। किसी और AU खाते के लिए उसका नाम पूछें।",
        "hinglish": "{product} ki jaankari dikhayi ja rahi hai. Kisi aur AU account ke liye uska naam poochiye."},
    "no_context": {
        "en": "Which AU product do you mean? Please name the account, card or loan.",
        "hi": "आप किस AU प्रोडक्ट के बारे में पूछ रहे हैं? कृपया खाते, कार्ड या लोन का नाम बताएं।",
        "hinglish": "Aap kis AU product ke baare mein pooch rahe hain? Kripya account, card ya loan ka naam batayein."},
    "empty": {
        "en": "Please type your question.",
        "hi": "कृपया अपना सवाल लिखें।",
        "hinglish": "Kripya apna sawal likhein."},
    "overloaded": {
        "en": "Too many requests. Please try again in a moment.",
        "hi": "बहुत अधिक अनुरोध। कृपया थोड़ी देर बाद प्रयास करें।",
        "hinglish": "Bahut zyada requests. Kripya thodi der baad try karein."},
    "not_covered": {
        "en": "AU's official pages do not explain this term, so I won't guess.",
        "hi": "AU के आधिकारिक पेजों पर यह शब्द समझाया नहीं गया है, इसलिए मैं अनुमान नहीं लगाऊंगा।",
        "hinglish": "AU ke official pages par ye term explain nahi kiya gaya hai, isliye main guess nahi karunga."},
}


def t(key: str, lang: str, **kw) -> str:
    entry = T[key]
    text = entry.get(lang) or entry["en"]
    return text.format(**kw) if kw else text


# Follow-up suggestion chips by language
CHIPS = {
    "documents": {"en": "Documents required", "hi": "ज़रूरी दस्तावेज़", "hinglish": "Documents kya chahiye"},
    "min_balance": {"en": "Minimum balance", "hi": "न्यूनतम बैलेंस", "hinglish": "Minimum balance"},
    "interest": {"en": "Interest rate", "hi": "ब्याज दर", "hinglish": "Interest rate"},
    "eligibility": {"en": "Eligibility", "hi": "पात्रता", "hinglish": "Eligibility"},
    "fees": {"en": "Fees and charges", "hi": "शुल्क", "hinglish": "Fees aur charges"},
    "compare": {"en": "Compare accounts", "hi": "खातों की तुलना", "hinglish": "Accounts compare karein"},
    "schedule": {"en": "Latest schedule of charges", "hi": "नवीनतम शुल्क अनुसूची", "hinglish": "Latest schedule of charges"},
    "apply": {"en": "How to apply", "hi": "आवेदन कैसे करें", "hinglish": "Apply kaise karein"},
    "features": {"en": "Features and benefits", "hi": "सुविधाएं और लाभ", "hinglish": "Features aur benefits"},
}
