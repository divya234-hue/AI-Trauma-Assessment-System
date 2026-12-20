// Navigation, the safety notice, the check-in and the support page are
// translated. The reviewer workspace is English only.
const STRINGS = {
  en: {
    appName: "Sahaara",
    tagline: "Case review prototype",
    overview: "Overview",
    cases: "Case Explorer",
    analysis: "AI Analysis",
    reviews: "Human Review",
    checkIn: "Wellbeing Check-in",
    audio: "Audio Transcription",
    analytics: "Analytics",
    support: "Support Resources",
    settings: "Settings",
    models: "Model Evaluation",
    team: "Team",
    signIn: "Sign in",
    signOut: "Sign out",
    signInIntro:
      "A study project for reviewing fictional cases. The software points at words; a person decides what they mean.",
    signInWrong: "The username or password is not correct.",
    signedOutNotice: "Your session has ended. Please sign in again.",
    setUpTitle: "Create the first account",
    setUpIntro:
      "This installation has no accounts yet. The first one is an administrator and can add the others.",
    createAccount: "Create account",
    username: "Username",
    usernameHint: "3 to 32 letters, digits, dots, dashes or underscores",
    displayName: "Name shown to others",
    displayNameHint: "Use a test name, not a real one",
    password: "Password",
    passwordHint: "At least 10 characters",
    safetyNotice:
      "Academic prototype for fictional data only. It is not a clinical or safety tool.",
    emergencyNotice: "In immediate danger in India, call 112.",

    checkInIntro:
      "A short, optional check-in about today. Every question can be skipped, and nothing you enter is stored.",
    checkInWarning:
      "Academic demonstration using fictional answers only. Do not enter real personal or trauma-related information.",
    consent:
      "I agree to my fictional answers being processed for this demonstration. Answers are not stored.",
    start: "Start check-in",
    back: "Back",
    next: "Next",
    skip: "Skip",
    question: "Question",
    of: "of",
    followUp: "Optional follow-up",
    reflectionTitle: "Would you like to add anything else? (optional)",
    reflectionHint: "Fictional text only, up to 500 characters.",
    reviewAnswers: "Review your answers",
    notAnswered: "Not answered",
    edit: "Edit",
    submit: "Submit",
    working: "Working…",
    complete: "Check-in complete",
    completeness: "Questions answered",
    observations: "What you reported",
    noObservations:
      "None of your answers reached the level this demo points out. That does not mean everything is fine.",
    languageCues: "Words noticed in your text",
    noCues: "No listed words were found. That does not mean anything about how you feel.",
    distress_related: "Distress-related words",
    supportive: "Supportive words",
    limitations: "Please remember",
    startAgain: "Start again",

    supportIntro:
      "Public services in India. This app does not contact anyone for you, and an AI result never decides whether you may ask for help.",
    emergencyTitle: "Emergency",
    infoTitle: "Information and support services",
    source: "Official source",
    call: "Call",
    checkedOn:
      "Each entry shows when it was last compared with its official source. Services can change, so confirm before relying on them.",
    hours: "Hours",
    hours24: "24 hours, stated by the official source",
    hoursUnknown: "Not stated by the official source",
    area: "Area",
    lastChecked: "Last checked",
    pendingCheck: "Not yet verified",

    syntheticOnly: "Fictional data only",
    skipToContent: "Skip to content",
    openMenu: "Open menu",
    closeMenu: "Close menu",
    useLight: "Use light theme",
    useDark: "Use dark theme",
    errorTitle: "Something went wrong",
    tryAgain: "Try again",
    errorFailed: "The request could not be completed. Please try again.",
    errorPage: "This page could not be shown. Please try again.",
    errorOffline: "The app’s server cannot be reached. Check that it is running.",

    privacy: "Privacy notice",
    privacyIntro:
      "Sahaara is an academic demonstration that runs on this computer. This page explains what happens to the text and audio you enter.",
    privacyDoNotEnter: "What not to enter",
    privacyDoNotEnterItems: [
      "Do not enter a real person’s story, name, address, phone number or any other detail that could identify someone.",
      "The app can spot e-mail addresses and long numbers, but not names or places. Please check the text yourself.",
    ],
    privacyStored: "What is stored",
    privacyStoredItems: [
      "Cases, analyses, reviews, notes and transcripts that you choose to save.",
      "Their text is encrypted in a file on this computer. Case numbers, languages, dates, review status and the names of corrected indicators are not encrypted.",
      "Account names, roles, an unreadable form of each password, and a history of who did what. Names and history are not encrypted.",
      "Administrators and reviewers can read every case. Operators can read the samples and the cases they added.",
      "Your language and theme choices are kept in this browser.",
    ],
    privacyNotStored: "What is not stored",
    privacyNotStoredItems: [
      "Check-in answers and one-off text analyses.",
      "Audio recordings. A large file may be held in a temporary file while it is being processed.",
      "Your text and audio are not sent to any online service. The speech model is downloaded once.",
    ],
    privacyDelete: "Deleting saved information",
    privacyDeleteItems: [
      "You can delete a case from its page and a transcript from the audio page.",
      "The app keeps a record of the deleted number and the time of deletion, but not the content.",
      "Backups made earlier can still contain deleted information until those backups are deleted too.",
    ],
    retentionOn:
      "Automatic deletion is on: cases and transcripts you added are deleted after {days} days without a change, when the app’s server starts.",
    retentionOff:
      "Automatic deletion is off: saved information stays until someone deletes it.",
  },
  hi: {
    appName: "सहारा",
    tagline: "केस समीक्षा प्रोटोटाइप",
    overview: "अवलोकन",
    cases: "केस सूची",
    analysis: "AI विश्लेषण",
    reviews: "मानव समीक्षा",
    checkIn: "हालचाल चेक-इन",
    audio: "ऑडियो से लेख",
    analytics: "आँकड़े",
    support: "सहायता संसाधन",
    settings: "सेटिंग्स",
    models: "मॉडल मूल्यांकन",
    team: "टीम",
    signIn: "साइन इन करें",
    signOut: "साइन आउट करें",
    signInIntro:
      "काल्पनिक केस की समीक्षा के लिए एक अध्ययन प्रोजेक्ट। सॉफ़्टवेयर केवल शब्द दिखाता है; उनका मतलब इंसान तय करता है।",
    signInWrong: "यूज़रनेम या पासवर्ड सही नहीं है।",
    signedOutNotice: "आपका सत्र समाप्त हो गया है। कृपया फिर से साइन इन करें।",
    setUpTitle: "पहला खाता बनाएँ",
    setUpIntro:
      "यहाँ अभी कोई खाता नहीं है। पहला खाता एडमिनिस्ट्रेटर का होगा, जो बाकी खाते जोड़ सकता है।",
    createAccount: "खाता बनाएँ",
    username: "यूज़रनेम",
    usernameHint: "3 से 32 अंग्रेज़ी अक्षर, अंक, डॉट, डैश या अंडरस्कोर",
    displayName: "दूसरों को दिखने वाला नाम",
    displayNameHint: "असली नाम नहीं, परीक्षण के लिए कोई नाम लिखें",
    password: "पासवर्ड",
    passwordHint: "कम से कम 10 अक्षर",
    safetyNotice:
      "केवल काल्पनिक डेटा के लिए अकादमिक प्रोटोटाइप। यह चिकित्सीय या सुरक्षा उपकरण नहीं है।",
    emergencyNotice: "भारत में अगर आप तुरंत खतरे में हैं, तो 112 पर कॉल करें।",

    checkInIntro:
      "आज के बारे में एक छोटा, वैकल्पिक चेक-इन। हर सवाल छोड़ा जा सकता है और आपका लिखा कुछ भी सहेजा नहीं जाता।",
    checkInWarning:
      "यह केवल काल्पनिक जवाबों के लिए अकादमिक डेमो है। अपनी वास्तविक निजी या आघात संबंधी जानकारी दर्ज न करें।",
    consent:
      "मैं इस डेमो में अपने काल्पनिक जवाबों के इस्तेमाल के लिए सहमत हूँ। जवाब सहेजे नहीं जाते।",
    start: "चेक-इन शुरू करें",
    back: "वापस",
    next: "आगे",
    skip: "छोड़ें",
    question: "सवाल",
    of: "/",
    followUp: "एक और सवाल (वैकल्पिक)",
    reflectionTitle: "क्या कुछ और जोड़ना है? (वैकल्पिक)",
    reflectionHint: "केवल काल्पनिक बात लिखें, अधिकतम 500 अक्षर।",
    reviewAnswers: "अपने जवाब देखें",
    notAnswered: "जवाब नहीं दिया",
    edit: "बदलें",
    submit: "जमा करें",
    working: "प्रक्रिया जारी है…",
    complete: "चेक-इन पूरा हुआ",
    completeness: "सवालों के जवाब दिए",
    observations: "आपने क्या बताया",
    noObservations:
      "आपका कोई जवाब उस स्तर तक नहीं पहुँचा जिसे यह डेमो दिखाता है। इसका मतलब यह नहीं कि सब ठीक है।",
    languageCues: "आपके लिखे में दिखे शब्द",
    noCues: "सूची का कोई शब्द नहीं मिला। इससे आपकी भावनाओं के बारे में कुछ पता नहीं चलता।",
    distress_related: "परेशानी से जुड़े शब्द",
    supportive: "सहारा देने वाले शब्द",
    limitations: "कृपया ध्यान रखें",
    startAgain: "फिर से शुरू करें",

    supportIntro:
      "भारत की सार्वजनिक सेवाएँ। यह ऐप आपकी ओर से किसी से संपर्क नहीं करता, और AI का परिणाम कभी यह तय नहीं करता कि मदद माँगी जा सकती है या नहीं।",
    emergencyTitle: "आपातकाल",
    infoTitle: "जानकारी और सहायता सेवाएँ",
    source: "आधिकारिक स्रोत",
    call: "कॉल करें",
    checkedOn:
      "हर सेवा के साथ लिखा है कि उसे आधिकारिक स्रोत से आखिरी बार कब मिलाया गया। सेवाएँ बदल सकती हैं, इसलिए भरोसा करने से पहले पुष्टि करें।",
    hours: "समय",
    hours24: "24 घंटे, आधिकारिक स्रोत के अनुसार",
    hoursUnknown: "आधिकारिक स्रोत में समय नहीं बताया गया",
    area: "क्षेत्र",
    lastChecked: "पिछली जाँच",
    pendingCheck: "अभी जाँचा नहीं गया",

    syntheticOnly: "केवल काल्पनिक डेटा",
    skipToContent: "सीधे मुख्य सामग्री पर जाएँ",
    openMenu: "मेनू खोलें",
    closeMenu: "मेनू बंद करें",
    useLight: "हल्की थीम चुनें",
    useDark: "गहरी थीम चुनें",
    errorTitle: "कुछ गड़बड़ हो गई",
    tryAgain: "फिर से कोशिश करें",
    errorFailed: "यह काम पूरा नहीं हो सका। कृपया फिर से कोशिश करें।",
    errorPage: "यह पेज नहीं दिखाया जा सका। कृपया फिर से कोशिश करें।",
    errorOffline: "ऐप के सर्वर से संपर्क नहीं हो पा रहा। देखें कि सर्वर चल रहा है या नहीं।",

    privacy: "गोपनीयता सूचना",
    privacyIntro:
      "सहारा एक अकादमिक डेमो है जो इसी कंप्यूटर पर चलता है। यहाँ बताया गया है कि आपके लिखे शब्दों और ऑडियो का क्या होता है।",
    privacyDoNotEnter: "क्या दर्ज न करें",
    privacyDoNotEnterItems: [
      "किसी असली व्यक्ति की कहानी, नाम, पता, फ़ोन नंबर या पहचान बताने वाली कोई भी जानकारी दर्ज न करें।",
      "ऐप ईमेल पते और लंबे नंबर पहचान सकता है, लेकिन नाम या जगहें नहीं। कृपया खुद भी जाँच लें।",
    ],
    privacyStored: "क्या सहेजा जाता है",
    privacyStoredItems: [
      "वे केस, विश्लेषण, समीक्षाएँ, नोट और ऑडियो से बने लेख जिन्हें आप सहेजना चुनते हैं।",
      "इनका लिखित हिस्सा इसी कंप्यूटर की एक फ़ाइल में एन्क्रिप्ट (सुरक्षित कोड में) करके रखा जाता है। केस नंबर, भाषा, तारीख, समीक्षा की स्थिति और सुधारे गए संकेतों के नाम एन्क्रिप्ट नहीं होते।",
      "खातों के नाम, भूमिकाएँ, पासवर्ड का ऐसा रूप जिसे पढ़ा नहीं जा सकता, और किसने क्या किया इसका इतिहास। नाम और इतिहास एन्क्रिप्ट नहीं होते।",
      "एडमिनिस्ट्रेटर और समीक्षक सभी केस पढ़ सकते हैं। ऑपरेटर नमूना केस और अपने जोड़े हुए केस पढ़ सकते हैं।",
      "आपकी चुनी हुई भाषा और थीम इसी ब्राउज़र में रहती है।",
    ],
    privacyNotStored: "क्या नहीं सहेजा जाता",
    privacyNotStoredItems: [
      "चेक-इन के जवाब और बिना सहेजे किए गए विश्लेषण।",
      "ऑडियो रिकॉर्डिंग। बड़ी फ़ाइल प्रक्रिया के दौरान कुछ समय के लिए अस्थायी फ़ाइल में रह सकती है।",
      "आपका लिखा और आपका ऑडियो किसी ऑनलाइन सेवा को नहीं भेजा जाता। बोली पहचानने वाला मॉडल केवल एक बार डाउनलोड होता है।",
    ],
    privacyDelete: "सहेजी गई जानकारी हटाना",
    privacyDeleteItems: [
      "आप केस को उसके पेज से और ऑडियो से बने लेख को ऑडियो पेज से हटा सकते हैं।",
      "ऐप हटाए गए रिकॉर्ड का नंबर और हटाने का समय रखता है, उसकी सामग्री नहीं।",
      "पहले बनाए गए बैकअप में हटाई गई जानकारी तब तक रह सकती है, जब तक वे बैकअप भी न हटाए जाएँ।",
    ],
    retentionOn:
      "अपने-आप हटाना चालू है: आपके जोड़े केस और लेख {days} दिन तक कोई बदलाव न होने पर, ऐप का सर्वर शुरू होते समय हटा दिए जाते हैं।",
    retentionOff:
      "अपने-आप हटाना बंद है: सहेजी गई जानकारी तब तक रहती है, जब तक कोई उसे न हटाए।",
  },
};

export function translate(language, key) {
  return STRINGS[language]?.[key] ?? STRINGS.en[key] ?? key;
}

export const LANGUAGE_KEYS = Object.fromEntries(
  Object.entries(STRINGS).map(([language, strings]) => [
    language,
    Object.keys(strings),
  ])
);
