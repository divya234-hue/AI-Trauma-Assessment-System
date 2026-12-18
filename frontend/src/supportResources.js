// Evidence for every entry is in docs/support-resource-verification.md.
// Do not add a contact without an official source. `checked` is the day the
// entry was compared with `source`; use null while that is still pending.
// Set `open24Hours` only when the official source says so.
const ALL_INDIA = { en: "All India", hi: "पूरा भारत" };
export const SUPPORT_RESOURCES = [
  {
    id: "emergency",
    category: "emergency",
    emergency: true,
    name: {
      en: "Emergency Response Support System",
      hi: "आपातकालीन प्रतिक्रिया सहायता प्रणाली",
    },
    phone: "112",
    description: {
      en: "Single emergency number for police, medical, fire and other help. Each state runs its own response.",
      hi: "पुलिस, चिकित्सा, अग्निशमन और अन्य सहायता के लिए एक ही आपातकालीन नंबर। हर राज्य अपनी सेवा खुद चलाता है।",
    },
    area: ALL_INDIA,
    open24Hours: false,
    checked: "2026-12-18",
    source:
      "https://www.mha.gov.in/emergency-response-support-system-erss",
  },
  {
    id: "nhaa",
    category: "complaint",
    name: {
      en: "National Helpline Against Atrocities",
      hi: "अत्याचार के विरुद्ध राष्ट्रीय हेल्पलाइन",
    },
    phone: "14566",
    description: {
      en: "Toll-free information and grievance help on the Scheduled Castes and Scheduled Tribes (Prevention of Atrocities) Act.",
      hi: "अनुसूचित जाति और अनुसूचित जनजाति (अत्याचार निवारण) अधिनियम से जुड़ी जानकारी और शिकायत के लिए निःशुल्क सहायता।",
    },
    caveat: {
      en: "Focused on members of Scheduled Castes and Scheduled Tribes. For immediate police help, call 112.",
      hi: "मुख्य रूप से अनुसूचित जाति और जनजाति के सदस्यों के लिए। तुरंत पुलिस सहायता के लिए 112 पर कॉल करें।",
    },
    area: ALL_INDIA,
    open24Hours: true,
    checked: "2026-12-18",
    source: "https://pib.gov.in/PressReleasePage.aspx?PRID=1780741",
  },
  {
    id: "telemanas",
    category: "counselling",
    name: { en: "Tele MANAS", hi: "टेली मानस" },
    phone: "14416",
    description: {
      en: "Toll-free tele-mental-health service of the Ministry of Health and Family Welfare. Callers can choose their language.",
      hi: "स्वास्थ्य एवं परिवार कल्याण मंत्रालय की निःशुल्क टेली-मानसिक स्वास्थ्य सेवा। कॉल करने वाले अपनी भाषा चुन सकते हैं।",
    },
    area: ALL_INDIA,
    open24Hours: true,
    checked: "2026-12-18",
    source: "https://pib.gov.in/PressReleasePage.aspx?PRID=1866498",
  },
  {
    id: "women",
    category: "counselling",
    name: { en: "Women Helpline", hi: "महिला हेल्पलाइन" },
    phone: "181",
    description: {
      en: "Toll-free support and information for women affected by violence, linked with the emergency number 112.",
      hi: "हिंसा से प्रभावित महिलाओं के लिए निःशुल्क सहायता और जानकारी, आपातकालीन नंबर 112 से जुड़ी हुई।",
    },
    caveat: {
      en: "For women. The official source does not name the region that is not covered.",
      hi: "महिलाओं के लिए। आधिकारिक स्रोत में उस क्षेत्र का नाम नहीं है जहाँ सेवा उपलब्ध नहीं है।",
    },
    area: { en: "35 States and Union Territories", hi: "35 राज्य और केंद्र शासित प्रदेश" },
    open24Hours: true,
    checked: "2026-12-18",
    source: "https://pib.gov.in/PressReleasePage.aspx?PRID=2245904",
  },
  {
    id: "legal",
    category: "legal",
    name: {
      en: "National Legal Services Authority (NALSA)",
      hi: "राष्ट्रीय विधिक सेवा प्राधिकरण (NALSA)",
    },
    phone: "15100",
    description: {
      en: "Toll-free legal aid helpline, and the route to your District Legal Services Authority.",
      hi: "निःशुल्क कानूनी सहायता हेल्पलाइन और आपके ज़िला विधिक सेवा प्राधिकरण तक पहुँचने का रास्ता।",
    },
    caveat: {
      en: "Free representation depends on Section 12 of the Legal Services Authorities Act, which includes women, children and members of Scheduled Castes and Tribes. The authority decides eligibility, not this app.",
      hi: "निःशुल्क वकील विधिक सेवा प्राधिकरण अधिनियम की धारा 12 पर निर्भर है, जिसमें महिलाएँ, बच्चे और अनुसूचित जाति व जनजाति के सदस्य शामिल हैं। पात्रता प्राधिकरण तय करता है, यह ऐप नहीं।",
    },
    area: ALL_INDIA,
    open24Hours: false,
    checked: "2026-12-18",
    source: "https://nalsa.gov.in/faqs/",
  },
  {
    id: "medical",
    category: "medical",
    name: { en: "Medical assistance", hi: "चिकित्सा सहायता" },
    description: {
      en: "For urgent medical help call 112. Otherwise contact the nearest government hospital or a doctor you trust.",
      hi: "तुरंत चिकित्सा सहायता के लिए 112 पर कॉल करें। अन्यथा नज़दीकी सरकारी अस्पताल या अपने भरोसेमंद डॉक्टर से संपर्क करें।",
    },
    caveat: {
      en: "No separate national number is listed because local ambulance numbers differ.",
      hi: "स्थानीय एम्बुलेंस नंबर अलग-अलग होते हैं, इसलिए कोई अलग राष्ट्रीय नंबर नहीं दिया गया।",
    },
    area: ALL_INDIA,
    checked: "2026-12-18",
    source:
      "https://www.mha.gov.in/emergency-response-support-system-erss",
  },
  {
    id: "witness",
    category: "witness_protection",
    name: {
      en: "Witness Protection Scheme, 2018",
      hi: "साक्षी संरक्षण योजना, 2018",
    },
    description: {
      en: "A witness can apply to the Competent Authority of the district where the offence took place, through that authority’s Member Secretary.",
      hi: "गवाह (साक्षी) उस ज़िले के सक्षम प्राधिकारी को आवेदन दे सकते हैं जहाँ अपराध हुआ। आवेदन प्राधिकारी के सदस्य सचिव के माध्यम से दिया जाता है।",
    },
    caveat: {
      en: "There is no national helpline. The authority decides on protection; a legal services authority can explain the process.",
      hi: "इसके लिए कोई राष्ट्रीय हेल्पलाइन नहीं है। संरक्षण का निर्णय प्राधिकारी करता है; विधिक सेवा प्राधिकरण प्रक्रिया समझा सकता है।",
    },
    area: ALL_INDIA,
    checked: "2026-12-18",
    source:
      "https://delhi.nalsa.gov.in/scheme/delhi-witness-protection-scheme-2018/",
  },
];

export const CATEGORY_LABELS = {
  emergency: { en: "Emergency support", hi: "आपातकालीन सहायता" },
  complaint: { en: "Atrocity complaints", hi: "अत्याचार संबंधी शिकायत" },
  police: { en: "Police assistance", hi: "पुलिस सहायता" },
  counselling: { en: "Counselling support", hi: "परामर्श सहायता" },
  legal: { en: "Legal assistance", hi: "कानूनी सहायता" },
  medical: { en: "Medical assistance", hi: "चिकित्सा सहायता" },
  witness_protection: {
    en: "Witness protection",
    hi: "गवाह सुरक्षा (साक्षी संरक्षण)",
  },
};
