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
      "Numbers were checked against the linked government sources on 18 December 2026. Availability can change, so confirm before relying on them.",
  },
  hi: {
    appName: "सहारा",
    tagline: "केस समीक्षा प्रोटोटाइप",
    overview: "अवलोकन",
    cases: "केस एक्सप्लोरर",
    analysis: "AI विश्लेषण",
    reviews: "मानव समीक्षा",
    checkIn: "वेलबीइंग चेक-इन",
    audio: "ऑडियो ट्रांसक्रिप्शन",
    analytics: "आँकड़े",
    support: "सहायता संसाधन",
    settings: "सेटिंग्स",
    safetyNotice:
      "केवल काल्पनिक डेटा के लिए अकादमिक प्रोटोटाइप। यह चिकित्सीय या सुरक्षा उपकरण नहीं है।",
    emergencyNotice: "भारत में तुरंत खतरा हो तो 112 पर कॉल करें।",

    checkInIntro:
      "आज के बारे में एक छोटा, वैकल्पिक चेक-इन। हर सवाल छोड़ा जा सकता है और आपका लिखा कुछ भी सहेजा नहीं जाता।",
    checkInWarning:
      "यह केवल काल्पनिक जवाबों के लिए अकादमिक डेमो है। अपनी वास्तविक निजी या आघात संबंधी जानकारी दर्ज न करें।",
    consent:
      "मैं इस डेमो के लिए अपने काल्पनिक जवाबों को संसाधित करने की सहमति देता/देती हूँ। जवाब सहेजे नहीं जाते।",
    start: "चेक-इन शुरू करें",
    back: "वापस",
    next: "आगे",
    skip: "छोड़ें",
    question: "सवाल",
    of: "/",
    followUp: "वैकल्पिक अतिरिक्त सवाल",
    reflectionTitle: "क्या आप कुछ और जोड़ना चाहते हैं? (वैकल्पिक)",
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
      "भारत की सार्वजनिक सेवाएँ। यह ऐप आपकी ओर से किसी से संपर्क नहीं करता, और AI का परिणाम यह तय नहीं करता कि आप मदद माँग सकते हैं या नहीं।",
    emergencyTitle: "आपातकाल",
    infoTitle: "जानकारी और सहायता सेवाएँ",
    source: "आधिकारिक स्रोत",
    call: "कॉल करें",
    checkedOn:
      "नंबर 18 दिसंबर 2026 को दिए गए सरकारी स्रोतों से जाँचे गए। सेवाएँ बदल सकती हैं, इसलिए भरोसा करने से पहले पुष्टि करें।",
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
