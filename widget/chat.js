/*! AU Sahayak chat bundle (lazy-loaded by widget.js). No dependencies. All dynamic text is inserted with textContent. */
(function () {
  'use strict';

  var UI = {
    en: {
      gate_title: 'Before we start', gate_sub: 'Please share a few details to begin the chat.', f_name: 'Full name', f_mobile: 'Mobile number', f_email: 'Email address',
      start_chat: 'Start chat', gate_note: 'Used only to help with your request. Do not share account numbers, card numbers, PINs or OTPs in this chat.',
      err_name: 'Enter your full name (letters only).', err_mobile: 'Enter a valid 10-digit Indian mobile number.', err_email: 'Enter a valid email address.', err_save: 'Could not save your details. Please try again.', sending: 'Please wait…',
title: 'AU Sahayak', sub: 'Verified answers from official AU pages', placeholder: 'Ask about accounts, cards, loans, fees…',
      send: 'Send', mic: 'Speak your question', close: 'Close chat', thinking: 'Checking official pages…', human: 'Talk to a human',
      sources: 'Proof Card', source: 'source', sources_n: 'sources', helpful: 'Was this helpful?', thanks: 'Thanks for the feedback.',
      yes: 'Helpful', no: 'Not helpful', verified: 'Verified from official pages', partial: 'Partly verified', abstained: 'Could not verify',
      routed: 'Official channel', refused: 'Cannot help with this', clarify: 'A few questions', search_only: 'Search results', info: 'AU Sahayak',
      published: 'Published', effective: 'Effective from', crawled: 'Page last checked', verifiedOn: 'Verified on', open: 'Open page',
      start: 'Start with a common task', mic_consent: 'Voice input uses your browser\'s speech service to turn speech into text. You can edit the text before sending.',
      allow: 'Allow', notnow: 'Not now', listening: 'Listening… speak now', nomic: 'Voice input is not supported in this browser.',
      error: 'Could not reach AU Sahayak. Please try again.', ratelimit: 'Too many requests. Please wait a moment.', langs: 'Language',
      auto: 'Auto', closest: 'Closest official page', related: 'Related pages on au.bank.in', passed: 'passed', failed: 'failed', disclaimer: 'Informational only. I cannot access your account or make transactions.',
      conflicts: 'Sources differ', site: 'Visit the official AU Small Finance Bank website',
      clear: 'New chat', copy: 'Copy', copied: 'Copied', share: 'Share', retry: 'Try again',
      tools: 'Quick calculators', emi_t: 'EMI calculator', fd_t: 'FD maturity calculator',
      c_amount: 'Loan amount (₹)', c_dep: 'Deposit amount (₹)', c_rate: 'Interest rate (% per year)', c_tenure: 'Tenure', c_months: 'months', c_years: 'years', c_calc: 'Calculate',
      c_emi: 'Monthly EMI', c_int: 'Total interest', c_pay: 'Total payable', c_mat: 'Maturity value', c_earn: 'Interest earned',
      c_note: 'Illustrative only, based on the numbers you enter. The actual rate, fees and terms are set by AU Small Finance Bank.', c_fdnote: 'Assumes interest compounded quarterly.',
      c_err: 'Enter positive numbers: rate up to 50% a year, tenure up to 40 years.',
      f_consent: 'I agree that AU Sahayak may store my name, mobile number and email to help with my request. They are deleted after {days} days.', err_consent: 'Please tick the box to continue.',
      f_slot: 'Preferred time for a call (optional)', slot_none: 'No preference', slot_morning: 'Morning', slot_afternoon: 'Afternoon', slot_evening: 'Evening',
      thanks_name: 'Thanks, {name}.', thanks_slot: 'Your preferred call time ({slot}) is noted.', hidden: '[details hidden]' },
    hi: {
      gate_title: 'शुरू करने से पहले', gate_sub: 'चैट शुरू करने के लिए कृपया कुछ जानकारी दें।', f_name: 'पूरा नाम', f_mobile: 'मोबाइल नंबर', f_email: 'ईमेल पता',
      start_chat: 'चैट शुरू करें', gate_note: 'इसका उपयोग केवल आपकी मदद के लिए होगा। इस चैट में खाता नंबर, कार्ड नंबर, PIN या OTP साझा न करें।',
      err_name: 'अपना पूरा नाम लिखें (केवल अक्षर)।', err_mobile: 'सही 10 अंकों का भारतीय मोबाइल नंबर लिखें।', err_email: 'सही ईमेल पता लिखें।', err_save: 'आपकी जानकारी सहेजी नहीं जा सकी। कृपया पुनः प्रयास करें।', sending: 'कृपया प्रतीक्षा करें…',
title: 'AU सहायक', sub: 'AU के आधिकारिक पेजों से प्रमाणित जवाब', placeholder: 'खाते, कार्ड, लोन, शुल्क के बारे में पूछें…',
      send: 'भेजें', mic: 'बोलकर पूछें', close: 'चैट बंद करें', thinking: 'आधिकारिक पेज जांच रहा हूं…', human: 'किसी व्यक्ति से बात करें',
      sources: 'प्रूफ कार्ड', source: 'स्रोत', sources_n: 'स्रोत', helpful: 'क्या यह उपयोगी था?', thanks: 'फीडबैक के लिए धन्यवाद।',
      yes: 'उपयोगी', no: 'उपयोगी नहीं', verified: 'आधिकारिक पेजों से सत्यापित', partial: 'आंशिक रूप से सत्यापित', abstained: 'सत्यापित नहीं हो सका',
      routed: 'आधिकारिक चैनल', refused: 'इसमें मदद संभव नहीं', clarify: 'कुछ सवाल', search_only: 'सर्च परिणाम', info: 'AU सहायक',
      published: 'प्रकाशित', effective: 'प्रभावी तिथि', crawled: 'पेज की अंतिम जांच', verifiedOn: 'सत्यापन की तिथि', open: 'पेज खोलें',
      start: 'आम कामों से शुरू करें', mic_consent: 'वॉइस इनपुट आपके ब्राउज़र की स्पीच सेवा से आवाज़ को टेक्स्ट में बदलता है। भेजने से पहले आप टेक्स्ट बदल सकते हैं।',
      allow: 'अनुमति दें', notnow: 'अभी नहीं', listening: 'सुन रहा हूं… बोलिए', nomic: 'इस ब्राउज़र में वॉइस इनपुट उपलब्ध नहीं है।',
      error: 'AU सहायक से जुड़ नहीं सका। कृपया पुनः प्रयास करें।', ratelimit: 'बहुत अधिक अनुरोध। कृपया थोड़ी देर रुकें।', langs: 'भाषा',
      auto: 'ऑटो', closest: 'सबसे नज़दीकी आधिकारिक पेज', related: 'au.bank.in पर संबंधित पेज', passed: 'सफल', failed: 'असफल', disclaimer: 'केवल जानकारी के लिए। मैं आपका खाता नहीं देख सकता और लेनदेन नहीं कर सकता।',
      conflicts: 'स्रोतों में अंतर', site: 'AU स्मॉल फाइनेंस बैंक की आधिकारिक वेबसाइट देखें',
      clear: 'नई चैट', copy: 'कॉपी', copied: 'कॉपी हो गया', share: 'शेयर', retry: 'फिर कोशिश करें',
      tools: 'त्वरित कैलकुलेटर', emi_t: 'EMI कैलकुलेटर', fd_t: 'FD मैच्योरिटी कैलकुलेटर',
      c_amount: 'लोन राशि (₹)', c_dep: 'जमा राशि (₹)', c_rate: 'ब्याज दर (% प्रति वर्ष)', c_tenure: 'अवधि', c_months: 'महीने', c_years: 'वर्ष', c_calc: 'गणना करें',
      c_emi: 'मासिक EMI', c_int: 'कुल ब्याज', c_pay: 'कुल देय राशि', c_mat: 'मैच्योरिटी राशि', c_earn: 'अर्जित ब्याज',
      c_note: 'केवल उदाहरण के लिए, आपके दिए आंकड़ों पर आधारित। वास्तविक दर, शुल्क और शर्तें AU स्मॉल फाइनेंस बैंक तय करता है।', c_fdnote: 'ब्याज तिमाही चक्रवृद्धि मानकर गणना की गई है।',
      c_err: 'सकारात्मक संख्याएं लिखें: दर अधिकतम 50% प्रति वर्ष, अवधि अधिकतम 40 वर्ष।',
      f_consent: 'मैं सहमत हूं कि AU सहायक मेरी मदद के लिए मेरा नाम, मोबाइल नंबर और ईमेल सहेज सकता है। ये {days} दिन बाद हटा दिए जाते हैं।', err_consent: 'आगे बढ़ने के लिए बॉक्स पर टिक करें।',
      f_slot: 'कॉल के लिए पसंदीदा समय (वैकल्पिक)', slot_none: 'कोई पसंद नहीं', slot_morning: 'सुबह', slot_afternoon: 'दोपहर', slot_evening: 'शाम',
      thanks_name: 'धन्यवाद, {name}।', thanks_slot: 'कॉल के लिए आपका पसंदीदा समय ({slot}) नोट कर लिया गया है।', hidden: '[जानकारी छिपाई गई]' },
    hinglish: {
      gate_title: 'Shuru karne se pehle', gate_sub: 'Chat shuru karne ke liye kuch details share karein.', f_name: 'Poora naam', f_mobile: 'Mobile number', f_email: 'Email address',
      start_chat: 'Chat shuru karein', gate_note: 'Sirf aapki madad ke liye use hoga. Is chat mein account number, card number, PIN ya OTP share na karein.',
      err_name: 'Apna poora naam likhein (sirf letters).', err_mobile: 'Sahi 10 digit ka Indian mobile number likhein.', err_email: 'Sahi email address likhein.', err_save: 'Aapki details save nahi ho payeen. Kripya dobara try karein.', sending: 'Kripya wait karein…',
title: 'AU Sahayak', sub: 'AU ke official pages se verified jawab', placeholder: 'Accounts, cards, loans, fees ke baare mein poochiye…',
      send: 'Bhejein', mic: 'Bolkar poochiye', close: 'Chat band karein', thinking: 'Official pages check kar raha hoon…', human: 'Kisi insaan se baat karein',
      sources: 'Proof Card', source: 'source', sources_n: 'sources', helpful: 'Kya ye helpful tha?', thanks: 'Feedback ke liye shukriya.',
      yes: 'Helpful', no: 'Helpful nahi', verified: 'Official pages se verified', partial: 'Partly verified', abstained: 'Verify nahi ho paya',
      routed: 'Official channel', refused: 'Isme madad nahi kar sakta', clarify: 'Kuch sawal', search_only: 'Search results', info: 'AU Sahayak',
      published: 'Published', effective: 'Effective from', crawled: 'Page last checked', verifiedOn: 'Verified on', open: 'Page kholein',
      start: 'Common tasks se shuru karein', mic_consent: 'Voice input aapke browser ki speech service se awaaz ko text mein badalta hai. Bhejne se pehle text edit kar sakte hain.',
      allow: 'Allow', notnow: 'Abhi nahi', listening: 'Sun raha hoon… boliye', nomic: 'Is browser mein voice input available nahi hai.',
      error: 'AU Sahayak tak nahi pahunch paya. Kripya dobara try karein.', ratelimit: 'Bahut zyada requests. Thodi der rukein.', langs: 'Bhasha',
      auto: 'Auto', closest: 'Sabse nazdeeki official page', related: 'au.bank.in par related pages', passed: 'pass', failed: 'fail', disclaimer: 'Sirf jaankari ke liye. Main aapka account nahi dekh sakta aur transactions nahi kar sakta.',
      conflicts: 'Sources mein difference', site: 'AU Small Finance Bank ki official website dekhein',
      clear: 'Nayi chat', copy: 'Copy', copied: 'Copy ho gaya', share: 'Share', retry: 'Dobara try karein',
      tools: 'Quick calculators', emi_t: 'EMI calculator', fd_t: 'FD maturity calculator',
      c_amount: 'Loan amount (₹)', c_dep: 'Deposit amount (₹)', c_rate: 'Interest rate (% per year)', c_tenure: 'Tenure', c_months: 'mahine', c_years: 'saal', c_calc: 'Calculate karein',
      c_emi: 'Monthly EMI', c_int: 'Total interest', c_pay: 'Total payable', c_mat: 'Maturity value', c_earn: 'Interest earned',
      c_note: 'Sirf example ke liye, aapke diye numbers par based. Asli rate, fees aur terms AU Small Finance Bank tay karta hai.', c_fdnote: 'Interest quarterly compounding maana gaya hai.',
      c_err: 'Positive numbers likhein: rate max 50% per year, tenure max 40 saal.',
      f_consent: 'Main sahmat hoon ki AU Sahayak meri madad ke liye mera naam, mobile number aur email save kar sakta hai. Ye {days} din baad delete ho jaate hain.', err_consent: 'Aage badhne ke liye box tick karein.',
      f_slot: 'Call ke liye pasandida time (optional)', slot_none: 'Koi preference nahi', slot_morning: 'Subah', slot_afternoon: 'Dopahar', slot_evening: 'Shaam',
      thanks_name: 'Shukriya, {name}.', thanks_slot: 'Call ke liye aapka pasandida time ({slot}) note kar liya gaya hai.', hidden: '[details hidden]' }
  };
  var SPEECH = { en: 'en-IN', hi: 'hi-IN', hinglish: 'en-IN' };

  var CSS = [
    ':host{all:initial}',
    '*{box-sizing:border-box}',
    '.panel{--bg:#fff;--surface:#f7f4fc;--fg:#1d1530;--muted:#645d78;--line:#e7e2f1;--bot:#fff;--user:linear-gradient(135deg,#f6853f,#f26b21);--userfg:#1a0d33;--card:#fbf9fe;--teal:#0b6f66;--tealbg:#e3f5f2;--orange:#f26b21;--warn:#8a4b00;--warnbg:#fff3e6;--shadow:0 1px 2px rgba(42,20,80,.08),0 2px 8px rgba(42,20,80,.06);',
    'position:fixed;bottom:88px;width:404px;max-width:calc(100vw - 24px);height:640px;max-height:calc(100vh - 110px);display:none;flex-direction:column;',
    'background:var(--bg);color:var(--fg);border-radius:22px;border:1px solid rgba(42,20,80,.08);box-shadow:0 24px 70px rgba(30,12,60,.35),0 4px 14px rgba(30,12,60,.12);overflow:hidden;z-index:2147483001;font:14px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans Devanagari",sans-serif}',
    '.panel.dark{--bg:#17102a;--surface:#120b22;--fg:#f1edfa;--muted:#b6aed0;--line:#33275a;--bot:#241a42;--user:linear-gradient(135deg,#f6853f,#f26b21);--userfg:#1a0d33;--card:#1d1436;--teal:#4fd1c5;--tealbg:#14363a;--warn:#ffc98a;--warnbg:#3b2610;--shadow:none}',
    '.panel.right{right:20px}.panel.left{left:20px}.panel.open{display:flex}',
    '@media (prefers-reduced-motion:no-preference){.panel.open{animation:rise .22s ease-out}.msg{animation:pop .2s ease-out}}',
    '@keyframes rise{from{opacity:0;transform:translateY(14px) scale(.98)}to{opacity:1;transform:none}}',
    '@keyframes pop{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}',
    '@keyframes dot{0%,80%,100%{transform:translateY(0);opacity:.35}40%{transform:translateY(-4px);opacity:1}}',
    '@media (max-width:480px){.panel{right:0!important;left:0!important;bottom:0;width:100%;max-width:100%;height:100%;max-height:100%;border-radius:0;border:0}}',
    'header{background:radial-gradient(120% 140% at 0% 0%,#5a2bb0 0%,#3a1a78 45%,#2a1450 100%);color:#fff;padding:16px 14px 14px 16px;display:flex;gap:12px;align-items:center;position:relative}',
    'header:after{content:"";position:absolute;left:0;right:0;bottom:0;height:3px;background:linear-gradient(90deg,#f26b21,#ffb27a,#f26b21)}',
    'header .logo{position:relative;width:42px;height:42px;border-radius:14px;background:linear-gradient(135deg,#ff8a45,#f26b21);color:#2a1450;display:grid;place-items:center;font-weight:800;font-size:15px;letter-spacing:.2px;flex:none;box-shadow:0 4px 12px rgba(0,0,0,.25)}',
    'header .logo i{position:absolute;right:-3px;bottom:-3px;width:12px;height:12px;border-radius:50%;background:#34d399;border:2px solid #3a1a78}',
    'header h2{margin:0;font-size:16.5px;font-weight:700;letter-spacing:.1px}header p{margin:1px 0 0;font-size:12px;opacity:.82;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
    'header .grow{flex:1;min-width:0}',
    '.iconbtn{background:rgba(255,255,255,.12);border:0;color:inherit;cursor:pointer;border-radius:10px;width:32px;height:32px;display:grid;place-items:center;font:inherit;line-height:1;transition:background .15s}',
    '.iconbtn:hover{background:rgba(255,255,255,.24)}.iconbtn svg{width:16px;height:16px;stroke:currentColor;fill:none;stroke-width:2.2;stroke-linecap:round}',
    'button:focus-visible,input:focus-visible,summary:focus-visible,a:focus-visible,textarea:focus-visible{outline:3px solid #f26b21;outline-offset:2px}',
    '.langbar{display:flex;gap:4px;padding:8px 12px;background:var(--bg);border-bottom:1px solid var(--line);align-items:center;font-size:12px;color:var(--muted)}',
    '.langbar span{margin-right:4px}',
    '.langbar button{border:0;background:var(--surface);color:var(--fg);border-radius:999px;padding:4px 11px;cursor:pointer;font:inherit;font-weight:600;transition:background .15s}',
    '.langbar button:hover{background:var(--line)}',
    '.langbar button[aria-pressed=true]{background:#2a1450;color:#fff}',
    '.panel.dark .langbar button[aria-pressed=true]{background:#f26b21;color:#1a0d33}',
    '.log{flex:1;overflow-y:auto;padding:16px 14px;display:flex;flex-direction:column;gap:12px;scroll-behavior:smooth;background:var(--surface)}',
    '.log::-webkit-scrollbar{width:8px}.log::-webkit-scrollbar-thumb{background:var(--line);border-radius:8px}',
    '@media (prefers-reduced-motion:reduce){.log{scroll-behavior:auto}}',
    '.msg{max-width:92%;padding:11px 14px;border-radius:18px;word-wrap:break-word;overflow-wrap:anywhere}',
    '.msg.user{align-self:flex-end;background:var(--user);color:var(--userfg);border-bottom-right-radius:6px;white-space:pre-wrap;font-weight:500;box-shadow:0 2px 8px rgba(242,107,33,.3)}',
    '.msg.bot{align-self:flex-start;background:var(--bot);border:1px solid var(--line);border-bottom-left-radius:6px;width:92%;box-shadow:var(--shadow)}',
    '.msg.bot a{color:var(--teal);font-weight:600}',
    '.msg p{margin:0 0 7px}.msg p:last-child{margin-bottom:0}.msg p.head{font-weight:700;margin-top:6px}.msg ul,.msg ol{margin:0 0 7px;padding-left:20px}.msg li{margin:3px 0}',
    '.note{font-size:12.5px;color:var(--warn);background:var(--warnbg);border-radius:10px;padding:7px 10px;margin:7px 0}',
    '.badge{display:inline-flex;align-items:center;gap:5px;font-size:11.5px;font-weight:700;border-radius:999px;padding:3px 10px;margin-bottom:8px;letter-spacing:.1px}',
    '.badge.verified{color:var(--teal);background:var(--tealbg)}.badge.partial,.badge.abstained,.badge.search_only{color:var(--warn);background:var(--warnbg)}.badge.routed,.badge.clarify,.badge.info,.badge.refused{color:var(--muted);background:var(--surface)}',
    '.cite{border:0;background:var(--tealbg);color:var(--teal);font-weight:700;cursor:pointer;padding:0 5px;margin-left:3px;border-radius:6px;font:inherit;font-size:11px;font-weight:700;vertical-align:super;line-height:1.5}',
    '.chips{display:flex;flex-wrap:wrap;gap:7px;margin-top:10px}',
    '.chip{border:1px solid var(--line);background:var(--bg);color:inherit;border-radius:999px;padding:6px 12px;cursor:pointer;font:inherit;font-size:13px;font-weight:500;transition:all .15s}',
    '.chip:hover{border-color:#2a1450;background:#2a1450;color:#fff}.panel.dark .chip:hover{border-color:#f26b21;background:#f26b21;color:#1a0d33}',
    '.chip[aria-pressed=true]{background:#2a1450;color:#fff;border-color:#2a1450}',
    '.hello{display:flex;gap:10px;align-items:center;margin-bottom:4px}.hello .wave{font-size:26px;line-height:1}',
    '.hello strong{display:block;font-size:15px}',
    '.starters{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:10px}',
    '.starter{display:flex;flex-direction:column;align-items:flex-start;gap:4px;text-align:left;border:1px solid var(--line);background:var(--card);color:inherit;border-radius:14px;padding:10px 11px;cursor:pointer;font:inherit;font-size:13px;font-weight:600;line-height:1.3;transition:all .15s}',
    '.starter .ico{font-size:19px;line-height:1}',
    '.starter:hover{border-color:#f26b21;box-shadow:0 4px 14px rgba(242,107,33,.18);transform:translateY(-1px)}',
    '.qs{margin:6px 0 0;padding:0;list-style:none}.qs li{margin-bottom:8px}.qs .q{font-weight:600}',
    'table{border-collapse:separate;border-spacing:0;width:100%;margin:8px 0;font-size:12.5px;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}',
    '.tw{overflow-x:auto;max-width:100%}.tw table{min-width:100%;width:max-content}.tw td{white-space:nowrap}.tw th{white-space:normal;vertical-align:bottom}.tw tr>*:first-child{max-width:130px;white-space:normal}.tw tbody tr:nth-child(even) td,.tw tbody tr:nth-child(even) th{background:var(--surface)}',
    'th,td{border-bottom:1px solid var(--line);border-right:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}th:last-child,td:last-child{border-right:0}tr:last-child th,tr:last-child td{border-bottom:0}th{background:var(--surface)}',
    'td.conflict{background:var(--warnbg)}td.missing{color:var(--muted);font-style:italic}',
    '.links{display:flex;flex-direction:column;gap:6px;margin:6px 0 2px}',
    '.links .lh{font-size:11.5px;font-weight:700;color:var(--muted);text-transform:uppercase;letter-spacing:.5px;margin:6px 0 0}',
    '.msg.bot a.lc{display:flex;align-items:center;gap:9px;padding:8px 10px;border:1px solid var(--line);background:var(--card);border-radius:12px;text-decoration:none;color:var(--fg);font-weight:600;font-size:13px;transition:all .15s}',
    '.lc:hover{border-color:var(--teal);background:var(--tealbg)}',
    '.lc .ar{margin-left:auto;color:var(--teal);font-size:15px}.lc .gl{flex:none;width:26px;height:26px;border-radius:8px;background:var(--tealbg);color:var(--teal);display:grid;place-items:center;font-size:13px}',
    'details.proof{margin-top:10px;border:1px solid var(--line);border-radius:12px;background:var(--card);overflow:hidden}',
    'details.proof>summary{cursor:pointer;padding:9px 12px;font-weight:700;font-size:13px;color:var(--teal);list-style:none;display:flex;align-items:center;gap:7px}',
    'details.proof>summary::-webkit-details-marker{display:none}details.proof>summary:before{content:"\\1F6E1\\FE0F";font-size:14px}',
    'details.proof>summary:after{content:"\\25BE";margin-left:auto;transition:transform .15s}details.proof[open]>summary:after{transform:rotate(180deg)}',
    '.pc{padding:10px 12px;border-top:1px solid var(--line);font-size:12.5px}.pc h3{margin:0 0 3px;font-size:13px}',
    '.pc .rank{display:inline-block;background:var(--tealbg);color:var(--teal);border-radius:999px;padding:1px 8px;font-size:11.5px;font-weight:600;margin:2px 0}',
    '.pc .crumb{color:var(--muted);font-size:12px}.pc blockquote{margin:7px 0;padding:6px 10px;border-left:3px solid var(--orange);background:rgba(242,107,33,.08);border-radius:0 8px 8px 0}',
    '.pc dl{display:grid;grid-template-columns:auto 1fr;gap:1px 10px;margin:5px 0;color:var(--muted)}.pc dt{font-weight:600}.pc dd{margin:0}',
    '.pc ul.checks{list-style:none;margin:5px 0 0;padding:0;display:flex;flex-wrap:wrap;gap:4px}',
    '.pc .checks li{font-size:11.5px;border-radius:999px;padding:1px 8px;background:var(--tealbg);color:var(--teal);margin:0}',
    '.pc .checks li.bad{background:var(--warnbg);color:var(--warn)}',
    '.pc a{color:var(--teal);font-weight:600}.pc.hl{background:rgba(242,107,33,.12)}',
    '.fb{display:flex;align-items:center;gap:6px;margin-top:10px;font-size:12px;color:var(--muted)}',
    '.fb button{border:1px solid var(--line);background:var(--bg);color:var(--fg);border-radius:999px;padding:2px 10px;cursor:pointer;font:inherit;font-size:13px}.fb button:hover{background:var(--surface)}',
    '.typing{display:flex!important;align-items:center;gap:5px;width:auto!important;padding:13px 16px!important}',
    '.typing i{width:7px;height:7px;border-radius:50%;background:var(--muted);animation:dot 1.2s infinite ease-in-out}.typing i:nth-child(2){animation-delay:.15s}.typing i:nth-child(3){animation-delay:.3s}',
    '@media (prefers-reduced-motion:reduce){.typing i{animation:none;opacity:.6}}',
    'form{display:flex;gap:8px;padding:10px 12px 8px;background:var(--bg);align-items:center}',
    '.field{flex:1;min-width:0;display:flex;align-items:center;gap:4px;border:1.5px solid var(--line);border-radius:999px;background:var(--surface);padding:3px 4px 3px 14px;transition:border-color .15s,box-shadow .15s}',
    '.field:focus-within{border-color:#f26b21;box-shadow:0 0 0 3px rgba(242,107,33,.18)}',
    '.field input{flex:1;min-width:0;border:0;outline:0;background:transparent;color:var(--fg);font:inherit;padding:8px 0}',
    '.field input::placeholder{color:var(--muted)}',
    '.mic{border:0;border-radius:50%;width:34px;height:34px;background:transparent;color:var(--muted);cursor:pointer;flex:none;display:grid;place-items:center;transition:background .15s}',
    '.mic:hover{background:var(--line)}.mic svg,.send svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}',
    '.mic.on{background:#c0392b;color:#fff}.mic[disabled]{opacity:.4;cursor:not-allowed}',
    '.send{border:0;border-radius:50%;width:42px;height:42px;background:linear-gradient(135deg,#f6853f,#f26b21);color:#1a0d33;cursor:pointer;flex:none;display:grid;place-items:center;box-shadow:0 4px 12px rgba(242,107,33,.4);transition:transform .15s}',
    '.send:hover{transform:scale(1.06)}',
    '.foot{display:flex;flex-direction:column;gap:3px;padding:0 16px 10px;font-size:11px;color:var(--muted);background:var(--bg)}',
    '.foot span:last-child{white-space:nowrap}',
    '.foot button{border:0;background:none;color:var(--teal);cursor:pointer;font:inherit;font-size:11.5px;font-weight:700;padding:0}.foot button:hover{text-decoration:underline}',
    '.foot a{color:var(--teal);font-weight:700;font-size:11.5px;text-decoration:none}.foot a:hover{text-decoration:underline}',
    '.consent{margin:0 12px 6px;padding:10px 12px;border:1px solid var(--line);border-radius:12px;background:var(--card);font-size:12.5px}',
    '.consent button{margin:8px 6px 0 0}',
    '.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}',
    '.gate{display:none;flex:1;overflow-y:auto;padding:16px 20px;background:var(--surface)}',
    '.panel.gated .gate{display:block}.panel.gated .log,.panel.gated .chatform,.panel.gated .consent{display:none}',
    '.gate h3{margin:0 0 2px;font-size:18px}.gate .gsub{margin:0 0 12px;color:var(--muted)}',
    '.gate form{display:block;padding:0;background:none}',
    '.gate label{display:block;font-weight:600;font-size:13px;margin:0 0 5px}',
    '.gate .row{margin-bottom:9px}',
    '.gate input{width:100%;border:1.5px solid var(--line);border-radius:12px;background:var(--bg);color:var(--fg);font:inherit;padding:9px 12px;outline:0;transition:border-color .15s,box-shadow .15s}',
    '.gate input:focus{border-color:#f26b21;box-shadow:0 0 0 3px rgba(242,107,33,.18)}',
    '.gate input[aria-invalid=true]{border-color:#c0392b}',
    '.gate .err{color:#c0392b;font-size:12.5px;margin-top:3px}.panel.dark .gate .err{color:#ff8f80}',
    '.gate .go{width:100%;border:0;border-radius:999px;padding:11px;margin-top:2px;background:linear-gradient(135deg,#f6853f,#f26b21);color:#1a0d33;font:inherit;font-weight:700;cursor:pointer;box-shadow:0 4px 12px rgba(242,107,33,.4)}',
    '.gate .go[disabled]{opacity:.6;cursor:wait}',
    '.gate .gnote{margin:10px 0 0;font-size:12px;color:var(--muted)}',
    '.gate .consentrow{display:flex;gap:9px;align-items:flex-start;margin:4px 0 6px;line-height:1.4}',
    '.gate .consentrow input{width:18px;height:18px;margin:1px 0 0;padding:0;flex:none;accent-color:#f26b21}',
    '.gate .consentrow label{font-weight:500;font-size:12.5px;margin:0}',
    '.gate select{width:100%;border:1.5px solid var(--line);border-radius:12px;background:var(--bg);color:var(--fg);font:inherit;padding:9px 12px}',
    '.acts{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}',
    '.acts button{border:1px solid var(--line);background:var(--bg);color:var(--fg);border-radius:999px;padding:3px 11px;cursor:pointer;font:inherit;font-size:12px;font-weight:600}',
    '.acts button:hover{background:var(--surface)}.acts .hum{border-color:var(--teal);color:var(--teal)}',
    '.tools{display:flex;flex-wrap:wrap;gap:7px;margin-top:8px}',
    '.msg.calc{display:block;width:92%;align-self:flex-start}',
    '.calc label{display:block;font-weight:600;font-size:12.5px;margin:8px 0 3px}',
    '.calc input,.calc select{width:100%;border:1.5px solid var(--line);border-radius:10px;background:var(--bg);color:var(--fg);font:inherit;padding:7px 10px;outline:0}',
    '.calc input:focus,.calc select:focus{border-color:#f26b21;box-shadow:0 0 0 3px rgba(242,107,33,.18)}',
    '.calc .two{display:grid;grid-template-columns:1fr 1fr;gap:8px}',
    '.calc .go{margin-top:10px;border:0;border-radius:999px;padding:8px 18px;background:linear-gradient(135deg,#f6853f,#f26b21);color:#1a0d33;font:inherit;font-weight:700;cursor:pointer}',
    '.calc .res{margin-top:8px}.calc .res div{display:flex;justify-content:space-between;gap:10px;padding:5px 0;border-bottom:1px solid var(--line)}.calc .res div:last-child{border-bottom:0}.calc .res b{font-size:15px}',
    '.calc .cerr{color:#c0392b;font-size:12.5px;margin-top:6px}.panel.dark .calc .cerr{color:#ff8f80}'
  ].join('');

  function h(tag, attrs) {
    var el = document.createElement(tag);
    if (attrs) for (var k in attrs) {
      if (k === 'text') el.textContent = attrs[k];
      else if (k === 'class') el.className = attrs[k];
      else if (k.slice(0, 2) === 'on') el.addEventListener(k.slice(2), attrs[k]);
      else if (attrs[k] !== null && attrs[k] !== undefined) el.setAttribute(k, attrs[k]);
    }
    for (var i = 2; i < arguments.length; i++) {
      var c = arguments[i];
      if (c === null || c === undefined || c === false) continue;
      el.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
    }
    return el;
  }
  var NS = 'http://www.w3.org/2000/svg';
  function svgIcon(d, vb) {
    var s = document.createElementNS(NS, 'svg'); s.setAttribute('viewBox', vb || '0 0 24 24'); s.setAttribute('aria-hidden', 'true');
    d.split('|').forEach(function (part) { var p = document.createElementNS(NS, 'path'); p.setAttribute('d', part); s.appendChild(p); });
    return s;
  }
  var ICON_MIC = 'M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3z|M19 11a7 7 0 0 1-14 0|M12 18v3';
  var ICON_SEND = 'M5 12h14|M13 6l6 6-6 6';
  var STARTER_ICONS = ['\uD83C\uDFE6', '\uD83D\uDCB3', '\uD83D\uDCC4', '\uD83D\uDCB0', '\uD83D\uDCDE', '\uD83D\uDCC8', '\uD83C\uDFE0', '\uD83C\uDF0D'];
  function safeUrl(u) {
    try { var x = new URL(u, location.href); return (x.protocol === 'http:' || x.protocol === 'https:') ? x.href : null; } catch (e) { return null; }
  }

  function mount(root, opts, hooks) {
    var state = { lang: opts.lang, uiLang: opts.lang === 'auto' ? 'en' : opts.lang, token: null, journeys: [], busy: false, greeted: false, open: false, gen: 0, retention: 180 };
    var style = h('style'); style.textContent = CSS; root.appendChild(style);

    var panel = h('section', { class: 'panel ' + (opts.position === 'bottom-left' ? 'left' : 'right') + (opts.theme === 'dark' ? ' dark' : ''),
      role: 'dialog', 'aria-label': 'AU Sahayak chat', 'aria-modal': 'false' });
    var titleEl = h('h2'), subEl = h('p');
    var closeBtn = h('button', { class: 'iconbtn', type: 'button', onclick: function () { api.close(); } }, svgIcon('M6 6l12 12M18 6L6 18'));
    var clearBtn = h('button', { class: 'iconbtn', type: 'button', onclick: function () { newChat(); } }, svgIcon('M3 12a9 9 0 1 0 3-6.7L3 8|M3 3v5h5'));
    panel.appendChild(h('header', null, h('div', { class: 'logo', 'aria-hidden': 'true' }, 'AU', h('i')), h('div', { class: 'grow' }, titleEl, subEl), clearBtn, closeBtn));

    var langBar = h('div', { class: 'langbar', role: 'group' });
    var langLabel = h('span');
    langBar.appendChild(langLabel);
    var langBtns = {};
    [['auto', null], ['en', 'EN'], ['hi', 'हिं'], ['hinglish', 'Hinglish']].forEach(function (p) {
      var b = h('button', { type: 'button', onclick: function () { setLang(p[0]); } }, p[1] || '');
      langBtns[p[0]] = b; langBar.appendChild(b);
    });
    panel.appendChild(langBar);

    // ---- details gate: shown every time the chat is opened, before the conversation ----
    var gateTitle = h('h3'), gateSub = h('p', { class: 'gsub' }), gateNote = h('p', { class: 'gnote' });
    var gateFields = {};
    function gateRow(key, type, auto, mode, max) {
      var id = 'au-lead-' + key, lab = h('label', { for: id }), err = h('div', { class: 'err', id: id + '-err', role: 'alert' });
      var inp = h('input', { id: id, name: key, type: type, autocomplete: auto, maxlength: max, 'aria-describedby': id + '-err', required: 'required' });
      if (mode) inp.setAttribute('inputmode', mode);
      gateFields[key] = { input: inp, label: lab, err: err };
      return h('div', { class: 'row' }, lab, inp, err);
    }
    var gateBtn = h('button', { class: 'go', type: 'submit' });
    var slotLab = h('label', { for: 'au-lead-slot' }), slotSel = h('select', { id: 'au-lead-slot', name: 'callback' });
    ['none', 'morning', 'afternoon', 'evening'].forEach(function (k) { slotSel.appendChild(h('option', { value: k })); });
    var consentIn = h('input', { id: 'au-lead-consent', type: 'checkbox', 'aria-describedby': 'au-lead-consent-err' });
    var consentLab = h('label', { for: 'au-lead-consent' }), consentErr = h('div', { class: 'err', id: 'au-lead-consent-err', role: 'alert' });
    var gateForm = h('form', { novalidate: 'novalidate', onsubmit: function (e) { e.preventDefault(); submitGate(); } },
      gateRow('name', 'text', 'name', null, '80'), gateRow('mobile', 'tel', 'tel-national', 'numeric', '16'), gateRow('email', 'email', 'email', 'email', '120'),
      h('div', { class: 'row' }, slotLab, slotSel),
      h('div', { class: 'row' }, h('div', { class: 'consentrow' }, consentIn, consentLab), consentErr), gateBtn);
    var gate = h('div', { class: 'gate' }, gateTitle, gateSub, gateForm, gateNote);
    panel.appendChild(gate);

    var log = h('div', { class: 'log', role: 'log', 'aria-live': 'polite', 'aria-relevant': 'additions', tabindex: '0' });
    panel.appendChild(log);

    var consentBox = h('div');
    panel.appendChild(consentBox);
    var input = h('input', { type: 'text', maxlength: '1000', autocomplete: 'off', enterkeyhint: 'send' });
    var micBtn = h('button', { class: 'mic', type: 'button', onclick: toggleMic }, svgIcon(ICON_MIC));
    var sendBtn = h('button', { class: 'send', type: 'submit' }, svgIcon(ICON_SEND));
    var form = h('form', { class: 'chatform', onsubmit: function (e) { e.preventDefault(); submit(); } }, h('div', { class: 'field' }, input, micBtn), sendBtn);
    panel.appendChild(form);
    var humanBtn = h('button', { type: 'button', onclick: function () { send('How do I contact customer care?'); } });
    var disc = h('span');
    var officialUrl = safeUrl(opts.official || 'https://www.au.bank.in');
    var siteLink = officialUrl ? h('a', { href: officialUrl, target: '_blank', rel: 'noopener noreferrer' }, 'au.bank.in') : null;
    panel.appendChild(h('div', { class: 'foot' }, disc, h('span', null, siteLink, siteLink ? '  ·  ' : '', humanBtn)));
    root.appendChild(panel);

    function T(k) { return (UI[state.uiLang] || UI.en)[k] || UI.en[k] || k; }
    function TP(k, o) { return T(k).replace(/\{(\w+)\}/g, function (m, n) { return o && o[n] !== undefined ? o[n] : m; }); }
    function applyChrome() {
      titleEl.textContent = T('title'); subEl.textContent = T('sub'); subEl.title = T('sub');
      closeBtn.setAttribute('aria-label', T('close'));
      clearBtn.setAttribute('aria-label', T('clear')); clearBtn.title = T('clear');
      langLabel.textContent = T('langs') + ':'; langBtns.auto.textContent = T('auto');
      Object.keys(langBtns).forEach(function (k) { langBtns[k].setAttribute('aria-pressed', String(state.lang === k)); });
      input.placeholder = T('placeholder'); input.setAttribute('aria-label', T('placeholder'));
      sendBtn.setAttribute('aria-label', T('send')); sendBtn.title = T('send'); micBtn.setAttribute('aria-label', T('mic')); micBtn.title = T('mic');
      humanBtn.textContent = T('human'); disc.textContent = T('disclaimer');
      gateTitle.textContent = T('gate_title'); gateSub.textContent = T('gate_sub'); gateNote.textContent = T('gate_note');
      gateFields.name.label.textContent = T('f_name'); gateFields.mobile.label.textContent = T('f_mobile'); gateFields.email.label.textContent = T('f_email');
      slotLab.textContent = T('f_slot'); [].forEach.call(slotSel.options, function (o) { o.textContent = T('slot_' + o.value); });
      consentLab.textContent = TP('f_consent', { days: state.retention });
      if (!gateBtn.disabled) gateBtn.textContent = T('start_chat');
    }
    function setLang(l) { state.lang = l; state.uiLang = l === 'auto' ? state.uiLang : l; applyChrome(); }

    function scrollEnd() { log.scrollTop = log.scrollHeight; }
    function scrollToMsg(m) {  // long answers: show the question and where the answer starts, the user scrolls on
      var prev = m.previousElementSibling;
      if (prev && prev.classList.contains('user')) m = prev;
      var top = m.getBoundingClientRect().top - log.getBoundingClientRect().top + log.scrollTop - 8;
      log.scrollTop = Math.min(top, log.scrollHeight);
    }
    function addUser(text) { log.appendChild(h('div', { class: 'msg user', text: text })); scrollEnd(); }

    // ---- tab-scoped history: survives a page reload, cleared when the tab closes or on New chat ---------
    var HKEY = 'au-sahayak-chat-v1';
    var hist = [];
    try { var saved = JSON.parse(sessionStorage.getItem(HKEY) || '[]'); if (Array.isArray(saved)) hist = saved.slice(-24); } catch (e) { /* storage blocked */ }
    function saveHist() { hist = hist.slice(-24); try { sessionStorage.setItem(HKEY, JSON.stringify(hist)); } catch (e) { /* quota or blocked */ } }
    function slim(resp) { var c = {}; Object.keys(resp).forEach(function (k) { if (k !== 'trace') c[k] = resp[k]; }); return c; }
    function restore() {
      state.greeted = true;
      hist.forEach(function (e) { if (e.u !== undefined) log.appendChild(h('div', { class: 'msg user', text: e.u })); else if (e.b) renderBot(e.b, true); });
      scrollEnd();
    }
    function newChat() {
      state.gen++; state.busy = false; state.token = null; state.greeted = false;
      hist = []; saveHist(); log.textContent = ''; consentBox.textContent = '';
      if (!state.gated) greet();
    }

    // ---- session ------------------------------------------------------------------------------
    function ensureSession(force) {
      if (state.token && !force) return Promise.resolve();
      return fetch(opts.api + '/v1/session', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ site_id: opts.site, lang: state.lang === 'auto' ? null : state.lang }) })
        .then(function (r) { if (!r.ok) throw new Error('session'); return r.json(); })
        .then(function (d) {
          state.token = d.token; state.journeys = d.journeys || []; state.greeting = d.greeting;
          if (d.lead_retention_days) { state.retention = d.lead_retention_days; applyChrome(); }
        });
    }
    function call(path, body, retry) {
      return ensureSession(false).then(function () {
        return fetch(opts.api + path, { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + state.token }, body: JSON.stringify(body) });
      }).then(function (r) {
        if (r.status === 401 && !retry) { state.token = null; return call(path, body, true); }
        return r;
      });
    }

    // ---- sending --------------------------------------------------------------------------------
    function submit() { var v = input.value.trim(); if (v) { input.value = ''; send(v); } }
    var CALC_RE = /\b(?:(emi|fd|fixed deposit)\s+calc(?:ulator)?|calculate\s+(?:my\s+)?(emi|maturity))\b/i;
    function send(text, isRetry) {
      if (state.busy) return;
      if (!isRetry && CALC_RE.test(text)) { addUser(text); openCalc(/fd|fixed|maturity/i.test(text) ? 'fd' : 'emi'); return; }
      state.busy = true;
      var gen = state.gen, uEntry = { u: text };
      if (!isRetry) { addUser(text); hist.push(uEntry); saveHist(); }
      var typing = h('div', { class: 'msg bot typing', role: 'status', 'aria-label': T('thinking') }, h('i'), h('i'), h('i')); log.appendChild(typing); scrollEnd();
      call('/v1/chat', { message: text, lang: state.lang === 'auto' ? null : state.lang })
        .then(function (r) {
          if (r.status === 429) throw new Error('ratelimit');
          if (!r.ok) throw new Error('http');
          return r.json();
        })
        .then(function (resp) {
          typing.remove();
          if (gen !== state.gen) return;  // New chat was pressed while this was in flight
          state.uiLang = resp.language || state.uiLang; applyChrome();
          if (resp.pii_masked && resp.pii_masked.length) { uEntry.u = T('hidden'); }  // never keep sensitive numbers in storage
          hist.push({ b: slim(resp) }); saveHist();
          renderBot(resp);
        })
        .catch(function (e) {
          typing.remove();
          if (gen !== state.gen) return;
          var err = h('div', { class: 'msg bot', role: 'alert' }, h('p', { text: e.message === 'ratelimit' ? T('ratelimit') : T('error') }),
            h('div', { class: 'acts' }, h('button', { type: 'button', text: T('retry'), onclick: function () { err.remove(); send(text, true); } })));
          log.appendChild(err); scrollEnd();
        })
        .then(function () { if (gen === state.gen) state.busy = false; input.focus({ preventScroll: true }); });
    }

    // ---- rendering ------------------------------------------------------------------------------
    function chipRow(items) {
      var row = h('div', { class: 'chips' });
      items.forEach(function (s) { row.appendChild(h('button', { class: 'chip', type: 'button', text: s.label, onclick: function () { send(s.query); } })); });
      return row;
    }
    function link(url, text) {
      var u = safeUrl(url);
      return u ? h('a', { href: u, target: '_blank', rel: 'noopener noreferrer', text: text }) : h('span', { text: text });
    }
    function linkCard(url, title) {
      var u = safeUrl(url);
      if (!u) return h('span', { text: title });
      return h('a', { class: 'lc', href: u, target: '_blank', rel: 'noopener noreferrer' }, h('span', { class: 'gl', 'aria-hidden': 'true', text: '\u2197' }), h('span', { text: title }), h('span', { class: 'ar', 'aria-hidden': 'true', text: '\u203A' }));
    }
    function linkList(heading, pages) {
      var box = h('div', { class: 'links' }, h('div', { class: 'lh', text: heading }));
      pages.forEach(function (p) { box.appendChild(linkCard(p.url, p.title)); });
      return box;
    }
    function citeBtns(nums, msg) {
      var f = document.createDocumentFragment();
      (nums || []).forEach(function (n) {
        f.appendChild(h('button', { class: 'cite', type: 'button', 'aria-label': T('source') + ' ' + n, text: '[' + n + ']', onclick: function () { focusCard(msg, n); } }));
      });
      return f;
    }
    function focusCard(msg, n) {
      var d = msg.querySelector('details.proof'); if (!d) return;
      d.open = true;
      var card = d.querySelector('[data-n="' + n + '"]');
      if (card) { card.classList.add('hl'); card.scrollIntoView({ block: 'nearest' }); card.setAttribute('tabindex', '-1'); card.focus(); setTimeout(function () { card.classList.remove('hl'); }, 1800); }
    }
    function renderBlocks(blocks, msg) {
      var box = h('div'), list = null, listType = null;
      (blocks || []).forEach(function (b) {
        if (b.t === 'li' || b.t === 'n') {
          var want = b.t === 'n' ? 'ol' : 'ul';
          if (!list || listType !== want) { list = h(want); listType = want; box.appendChild(list); }
          list.appendChild(h('li', null, b.text, citeBtns(b.cite, msg)));
          return;
        }
        list = null;
        if (b.t === 'grid') {
          var g = h('table', { class: 'grid' }), hr = h('tr');
          b.columns.forEach(function (c) { hr.appendChild(h('th', { scope: 'col', text: c })); });
          g.appendChild(h('thead', null, hr));
          var gb = h('tbody');
          b.rows.forEach(function (r) {
            var tr = h('tr', null, h('th', { scope: 'row', text: r.label }));
            r.cells.forEach(function (c, i) { tr.appendChild(h('td', null, c, i === r.cells.length - 1 ? citeBtns(r.cite, msg) : null)); });
            gb.appendChild(tr);
          });
          g.appendChild(gb);
          box.appendChild(h('div', { class: 'tw' }, g));
          return;
        }
        if (b.t === 'h') box.appendChild(h('p', { class: 'head', text: b.text }));
        else if (b.t === 'note') box.appendChild(h('div', { class: 'note', text: b.text }));
        else box.appendChild(h('p', null, b.text, citeBtns(b.cite, msg)));
      });
      return box;
    }
    function renderTable(tb, msg) {
      var t = h('table'), head = h('tr', null, h('th', { scope: 'col', text: '' }));
      tb.columns.forEach(function (c) { head.appendChild(h('th', { scope: 'col', text: c })); });
      t.appendChild(h('thead', null, head));
      var body = h('tbody');
      tb.rows.forEach(function (r) {
        var tr = h('tr', null, h('th', { scope: 'row', text: r.label }));
        r.cells.forEach(function (c) { tr.appendChild(h('td', { class: c.status === 'ok' ? '' : c.status }, c.text, citeBtns(c.cites, msg))); });
        body.appendChild(tr);
      });
      t.appendChild(body);
      return t;
    }
    function proofCards(cites) {
      var d = h('details', { class: 'proof' });
      d.appendChild(h('summary', { text: T('sources') + ' · ' + cites.length + ' ' + (cites.length === 1 ? T('source') : T('sources_n')) }));
      cites.forEach(function (c) {
        var dl = h('dl');
        [['published', c.published], ['effective', c.effective_from], ['crawled', c.last_crawled ? String(c.last_crawled).slice(0, 10) : null], ['verifiedOn', c.verified_on]]
          .forEach(function (p) { if (p[1]) { dl.appendChild(h('dt', { text: T(p[0]) })); dl.appendChild(h('dd', { text: String(p[1]) })); } });
        var checks = h('ul', { class: 'checks' });
        (c.check_labels || []).forEach(function (k) { checks.appendChild(h('li', { class: k.ok ? '' : 'bad', text: (k.ok ? '✓ ' : '✗ ') + k.label, 'aria-label': k.label + ' ' + (k.ok ? T('passed') : T('failed')) })); });
        var card = h('div', { class: 'pc', 'data-n': String(c.n) },
          h('h3', null, '[' + c.n + '] ', link(c.url, c.title)),
          h('span', { class: 'rank', text: c.rank_label || '' }),
          h('div', { class: 'crumb', text: c.breadcrumb || '' }));
        (c.quotes || []).forEach(function (q) { card.appendChild(h('blockquote', { text: q })); });
        card.appendChild(dl);
        if (checks.childNodes.length) card.appendChild(checks);
        (c.flags || []).forEach(function (f) { card.appendChild(h('div', { class: 'note', text: f.replace(/_/g, ' ') })); });
        d.appendChild(card);
      });
      return d;
    }
    function renderBot(resp, restoring) {
      var msg = h('div', { class: 'msg bot', tabindex: '-1' });
      var label = T(resp.status) !== resp.status ? T(resp.status) : null;
      if (label && resp.status !== 'info') msg.appendChild(h('div', { class: 'badge ' + resp.status, text: (resp.status === 'verified' ? '✓ ' : '') + label }));
      if (resp.blocks && resp.blocks.length) msg.appendChild(renderBlocks(resp.blocks, msg));
      else msg.appendChild(h('p', { text: resp.answer || '' }));
      if (resp.table) msg.appendChild(renderTable(resp.table, msg));
      if (resp.clarify) {
        var qs = h('ul', { class: 'qs' });
        resp.clarify.questions.forEach(function (q) {
          var row = h('div', { class: 'chips' });
          q.options.forEach(function (o) { row.appendChild(h('button', { class: 'chip', type: 'button', 'aria-pressed': 'false', text: o, onclick: function (e) { var b = e.currentTarget; b.setAttribute('aria-pressed', b.getAttribute('aria-pressed') === 'true' ? 'false' : 'true'); } })); });
          qs.appendChild(h('li', null, h('div', { class: 'q', text: q.q }), row));
        });
        msg.appendChild(qs);
      }
      (resp.caveats || []).forEach(function (c) { msg.appendChild(h('div', { class: 'note', text: c })); });
      if (resp.closest_page) msg.appendChild(linkList(T('closest'), [resp.closest_page]));
      if (resp.related_pages && resp.related_pages.length) msg.appendChild(linkList(T('related'), resp.related_pages));
      if (resp.routing && resp.routing.page) msg.appendChild(linkList(T('open'), [resp.routing.page]));
      if (officialUrl && (resp.status === 'abstained' || resp.status === 'routed' || resp.status === 'refused')) {
        msg.appendChild(h('div', { class: 'links' }, linkCard(officialUrl, T('site') + ' (au.bank.in)')));
      }
      if (resp.citations && resp.citations.length) msg.appendChild(proofCards(resp.citations));
      if (resp.suggestions && resp.suggestions.length) msg.appendChild(chipRow(resp.suggestions));
      if (!restoring && (resp.status === 'verified' || resp.status === 'partial' || resp.status === 'abstained')) msg.appendChild(feedback(resp));
      var acts = actions(resp);
      if (acts) msg.appendChild(acts);
      log.appendChild(msg);
      if (restoring) scrollEnd(); else scrollToMsg(msg);
    }
    function plainText(resp) {
      var s = String(resp.answer || '').replace(/\s*\[\d+\]/g, '');
      var urls = (resp.citations || []).map(function (c) { return safeUrl(c.url); }).filter(Boolean);
      return urls.length ? s + '\n\n' + T('sources_n') + ':\n' + urls.join('\n') : s;
    }
    function copyText(txt) {
      function legacy() {
        return new Promise(function (ok, no) {
          var ta = h('textarea', { class: 'sr', 'aria-hidden': 'true' }); ta.value = txt; root.appendChild(ta); ta.select();
          var done = false; try { done = document.execCommand('copy'); } catch (e) { /* unsupported */ }
          ta.remove(); done ? ok() : no(new Error('copy'));
        });
      }
      if (navigator.clipboard && navigator.clipboard.writeText) return navigator.clipboard.writeText(txt).catch(legacy);
      return legacy();
    }
    function actions(resp) {
      var canCopy = resp.status === 'verified' || resp.status === 'partial' || resp.status === 'search_only';
      var handoff = resp.status === 'abstained' || resp.status === 'partial';
      if (!canCopy && !handoff) return null;
      var row = h('div', { class: 'acts' });
      if (canCopy && resp.answer) {
        var cb = h('button', { type: 'button', text: T('copy'), onclick: function () {
          copyText(plainText(resp)).then(function () { cb.textContent = T('copied'); setTimeout(function () { cb.textContent = T('copy'); }, 1800); }, function () {});
        } });
        row.appendChild(cb);
        if (navigator.share) row.appendChild(h('button', { type: 'button', text: T('share'), onclick: function () { navigator.share({ text: plainText(resp) }).catch(function () {}); } }));
      }
      if (handoff) row.appendChild(h('button', { class: 'hum', type: 'button', text: T('human'), onclick: function () { send('How do I contact customer care?'); } }));
      return row.childNodes.length ? row : null;
    }

    // ---- calculators: run in the browser on the numbers the visitor enters; no data leaves the page --------
    function num(v) { var n = parseFloat(String(v).replace(/[,\s\u20b9]/g, '')); return isFinite(n) ? n : NaN; }
    function inr(n) { return '\u20b9' + Math.round(n).toLocaleString('en-IN'); }
    function openCalc(kind) {
      var fd = kind === 'fd';
      var amt = h('input', { type: 'text', inputmode: 'decimal', autocomplete: 'off', placeholder: fd ? '100000' : '500000' });
      var rate = h('input', { type: 'text', inputmode: 'decimal', autocomplete: 'off', placeholder: '8' });
      var ten = h('input', { type: 'text', inputmode: 'numeric', autocomplete: 'off', placeholder: fd ? '12' : '60' });
      var unit = h('select', { 'aria-label': T('c_tenure') }, h('option', { value: 'm', text: T('c_months') }), h('option', { value: 'y', text: T('c_years') }));
      var out = h('div', { role: 'status', 'aria-live': 'polite' });
      var msg = h('form', { class: 'msg bot calc', novalidate: 'novalidate', onsubmit: function (e) {
        e.preventDefault(); out.textContent = '';
        var p = num(amt.value), r = num(rate.value), t = num(ten.value), months = unit.value === 'y' ? t * 12 : t;
        if (!(p > 0 && p <= 1e10 && r > 0 && r <= 50 && months >= 1 && months <= 480)) { out.appendChild(h('div', { class: 'cerr', text: T('c_err') })); return; }
        var rows;
        if (fd) {
          var mat = p * Math.pow(1 + r / 400, 4 * months / 12);
          rows = [[T('c_mat'), inr(mat)], [T('c_earn'), inr(mat - p)]];
        } else {
          var n = Math.round(months), i = r / 1200, f = Math.pow(1 + i, n), emi = p * i * f / (f - 1);
          rows = [[T('c_emi'), inr(emi)], [T('c_int'), inr(emi * n - p)], [T('c_pay'), inr(emi * n)]];
        }
        var res = h('div', { class: 'res' }); rows.forEach(function (x) { res.appendChild(h('div', null, h('span', { text: x[0] }), h('b', { text: x[1] }))); });
        out.appendChild(res);
        out.appendChild(h('div', { class: 'note', text: T('c_note') + (fd ? ' ' + T('c_fdnote') : '') }));
        scrollEnd();
      } },
        h('p', { class: 'head', text: T(fd ? 'fd_t' : 'emi_t') }),
        h('label', null, T(fd ? 'c_dep' : 'c_amount'), amt), h('label', null, T('c_rate'), rate),
        h('label', null, T('c_tenure'), h('div', { class: 'two' }, ten, unit)),
        h('button', { class: 'go', type: 'submit', text: T('c_calc') }), out);
      log.appendChild(msg); scrollEnd(); amt.focus();
    }
    function feedback(resp) {
      var row = h('div', { class: 'fb' }, h('span', { text: T('helpful') }));
      function rate(r) {
        call('/v1/feedback', { rating: r, status: resp.status }).catch(function () {});
        row.textContent = T('thanks');
      }
      row.appendChild(h('button', { type: 'button', 'aria-label': T('yes'), text: '👍', onclick: function () { rate('up'); } }));
      row.appendChild(h('button', { type: 'button', 'aria-label': T('no'), text: '👎', onclick: function () { rate('down'); } }));
      return row;
    }

    // ---- greeting -----------------------------------------------------------------------------------
    function greet(thanks) {
      if (state.greeted) return;
      state.greeted = true;
      ensureSession(false).then(function () {
        var l = state.uiLang;
        var msg = h('div', { class: 'msg bot' },
          h('div', { class: 'hello' }, h('span', { class: 'wave', 'aria-hidden': 'true', text: '\uD83D\uDC4B' }), h('div', null, h('p', { text: (thanks ? thanks + ' ' : '') + (state.greeting || T('title')) }))),
          h('p', { class: 'head', text: T('start') }));
        var grid = h('div', { class: 'starters' });
        state.journeys.forEach(function (j, i) {
          var q = j.query[l] || j.query.en;
          grid.appendChild(h('button', { class: 'starter', type: 'button', onclick: function () { send(q); } },
            h('span', { class: 'ico', 'aria-hidden': 'true', text: STARTER_ICONS[i % STARTER_ICONS.length] }), h('span', { text: j.label[l] || j.label.en })));
        });
        msg.appendChild(grid);
        msg.appendChild(h('p', { class: 'head', text: T('tools') }));
        msg.appendChild(h('div', { class: 'tools' },
          h('button', { class: 'chip', type: 'button', text: T('emi_t'), onclick: function () { openCalc('emi'); } }),
          h('button', { class: 'chip', type: 'button', text: T('fd_t'), onclick: function () { openCalc('fd'); } })));
        log.appendChild(msg);
      }).catch(function () { log.appendChild(h('div', { class: 'msg bot', role: 'alert', text: T('error') })); state.greeted = false; });
    }

    // ---- voice input (Web Speech API; consent first; transcript stays editable) -----------------------
    var rec = null, listening = false;
    var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) { micBtn.disabled = true; }
    function toggleMic() {
      if (!SR) { log.appendChild(h('div', { class: 'msg bot', text: T('nomic') })); return; }
      if (listening) { rec.stop(); return; }
      var ok = false; try { ok = sessionStorage.getItem('au-voice-consent') === '1'; } catch (e) { /* storage blocked */ }
      if (ok) return startMic();
      consentBox.textContent = '';
      var box = h('div', { class: 'consent', role: 'group', 'aria-label': T('mic') }, h('div', { text: T('mic_consent') }),
        h('button', { class: 'chip', type: 'button', text: T('allow'), onclick: function () { try { sessionStorage.setItem('au-voice-consent', '1'); } catch (e) { /* ignore */ } consentBox.textContent = ''; startMic(); } }),
        h('button', { class: 'chip', type: 'button', text: T('notnow'), onclick: function () { consentBox.textContent = ''; input.focus(); } }));
      consentBox.appendChild(box);
    }
    function startMic() {
      rec = new SR(); rec.lang = SPEECH[state.uiLang] || 'en-IN'; rec.interimResults = true; rec.maxAlternatives = 1;
      rec.onstart = function () { listening = true; micBtn.classList.add('on'); input.placeholder = T('listening'); };
      rec.onresult = function (e) { var s = ''; for (var i = 0; i < e.results.length; i++) s += e.results[i][0].transcript; input.value = s; };
      rec.onend = function () { listening = false; micBtn.classList.remove('on'); input.placeholder = T('placeholder'); input.focus(); };
      rec.onerror = function () { listening = false; micBtn.classList.remove('on'); };
      try { rec.start(); } catch (e) { /* already started */ }
    }

    // ---- details gate logic ---------------------------------------------------------------------------
    var pendingAsk = null, lead = { name: '', mobile: '', email: '', callback: 'none' };
    function normMobile(v) {
      var m = /^(?:\+?91[\s-]?|0)?([6-9]\d{9})$/.exec(String(v).replace(/[\s-]/g, ''));
      return m ? m[1] : null;
    }
    function setErr(key, msg) {
      var f = gateFields[key]; f.err.textContent = msg || '';
      if (msg) f.input.setAttribute('aria-invalid', 'true'); else f.input.removeAttribute('aria-invalid');
    }
    function showGate() {
      state.gated = true; panel.classList.add('gated');
      ['name', 'mobile', 'email'].forEach(function (k) { gateFields[k].input.value = lead[k]; setErr(k, ''); });
      consentIn.checked = false; consentErr.textContent = ''; consentIn.removeAttribute('aria-invalid'); slotSel.value = lead.callback;
      gateBtn.disabled = false; gateBtn.textContent = T('start_chat');
      ensureSession(false).catch(function () { /* submit reports a connection problem */ });  // also learns the retention period shown in the consent text
      setTimeout(function () { gateFields.name.input.focus(); }, 0);
    }
    function passGate() {
      state.gated = false; panel.classList.remove('gated');
      if (hist.length && !state.greeted) restore();
      else greet(TP('thanks_name', { name: lead.name.split(' ')[0] }) + (lead.callback !== 'none' ? ' ' + TP('thanks_slot', { slot: T('slot_' + lead.callback) }) : ''));
      setTimeout(function () { input.focus(); }, 0);
      if (pendingAsk) { var q = pendingAsk; pendingAsk = null; send(q); }
    }
    function submitGate() {
      var name = gateFields.name.input.value.replace(/\s+/g, ' ').trim();
      var mobile = normMobile(gateFields.mobile.input.value);
      var email = gateFields.email.input.value.trim();
      var okName = name.length >= 2 && /^[^\d_!@#$%^&*()+=\[\]{}<>\/\\|?~`]+$/.test(name);
      var okEmail = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$/.test(email) && email.length <= 120;
      setErr('name', okName ? '' : T('err_name')); setErr('mobile', mobile ? '' : T('err_mobile')); setErr('email', okEmail ? '' : T('err_email'));
      var first = !okName ? gateFields.name.input : !mobile ? gateFields.mobile.input : !okEmail ? gateFields.email.input : !consentIn.checked ? consentIn : null;
      consentErr.textContent = consentIn.checked ? '' : T('err_consent');
      if (consentIn.checked) consentIn.removeAttribute('aria-invalid'); else consentIn.setAttribute('aria-invalid', 'true');
      if (first) { first.focus(); return; }
      lead = { name: name, mobile: mobile, email: email, callback: slotSel.value };
      gateBtn.disabled = true; gateBtn.textContent = T('sending');
      call('/v1/lead', { name: name, mobile: mobile, email: email, consent: true, callback: slotSel.value }).then(function (r) {
        if (!r.ok) throw new Error('lead');
        passGate();
      }).catch(function () {
        gateBtn.disabled = false; gateBtn.textContent = T('start_chat');
        setErr('email', T('err_save'));
      });
    }

    // ---- controller ---------------------------------------------------------------------------------
    function isMobileView() { return !!(window.matchMedia && window.matchMedia('(max-width:480px)').matches); }
    panel.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { e.stopPropagation(); api.close(); return; }
      if (e.key !== 'Tab' || !isMobileView()) return;  // full-screen on phones: keep Tab inside the dialog
      var f = [].filter.call(panel.querySelectorAll('button,input,select,textarea,a[href]'), function (n) { return !n.disabled && n.getClientRects().length > 0; });
      if (!f.length) return;
      var cur = root.activeElement, a = f[0], z = f[f.length - 1];
      if (e.shiftKey && (cur === a || !panel.contains(cur))) { e.preventDefault(); z.focus(); }
      else if (!e.shiftKey && cur === z) { e.preventDefault(); a.focus(); }
    });
    var api = {
      isOpen: function () { return state.open; },
      open: function () { state.open = true; panel.classList.add('open'); panel.setAttribute('aria-modal', isMobileView() ? 'true' : 'false'); showGate(); if (hooks && hooks.onToggle) hooks.onToggle(); },
      close: function () { state.open = false; panel.classList.remove('open'); if (hooks && hooks.launcher) hooks.launcher.focus(); if (hooks && hooks.onToggle) hooks.onToggle(); },
      toggle: function () { state.open ? api.close() : api.open(); },
      ask: function (q) { if (state.gated) pendingAsk = q; else send(q); }
    };
    applyChrome();
    return api;
  }

  window.AUSahayakChat = { mount: mount };
})();
