// Every number here was checked against the linked government page on
// 2026-12-18. Do not add a contact without an official source.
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
      en: "Single emergency number for police, medical and fire help. Response is run by each state.",
      hi: "पुलिस, चिकित्सा और अग्निशमन सहायता के लिए एक ही आपातकालीन नंबर। सेवा हर राज्य चलाता है।",
    },
    source:
      "https://www.mha.gov.in/en/commoncontent/emergency-response-support-system-erss",
  },
  {
    id: "nhaa",
    category: "police",
    name: {
      en: "National Helpline Against Atrocities",
      hi: "अत्याचार के विरुद्ध राष्ट्रीय हेल्पलाइन",
    },
    phone: "14566",
    description: {
      en: "Round-the-clock information and grievance help on the Scheduled Castes and Scheduled Tribes (Prevention of Atrocities) Act.",
      hi: "अनुसूचित जाति और अनुसूचित जनजाति (अत्याचार निवारण) अधिनियम पर चौबीसों घंटे जानकारी और शिकायत सहायता।",
    },
    caveat: {
      en: "Focused on members of Scheduled Castes and Scheduled Tribes. For immediate police help, call 112.",
      hi: "मुख्य रूप से अनुसूचित जाति और जनजाति के सदस्यों के लिए। तुरंत पुलिस सहायता के लिए 112 पर कॉल करें।",
    },
    source: "https://pib.gov.in/PressReleasePage.aspx?PRID=1780741",
  },
  {
    id: "telemanas",
    category: "counselling",
    name: { en: "Tele MANAS", hi: "टेली मानस" },
    phone: "14416",
    description: {
      en: "Free, 24×7 tele-mental-health service of the Ministry of Health and Family Welfare, in many Indian languages.",
      hi: "स्वास्थ्य एवं परिवार कल्याण मंत्रालय की निःशुल्क, 24×7 टेली-मानसिक स्वास्थ्य सेवा, कई भारतीय भाषाओं में।",
    },
    source: "https://pib.gov.in/PressReleasePage.aspx?PRID=1866498",
  },
  {
    id: "women",
    category: "counselling",
    name: { en: "Women Helpline", hi: "महिला हेल्पलाइन" },
    phone: "181",
    description: {
      en: "24-hour support and information for women affected by violence, linked to emergency services.",
      hi: "हिंसा से प्रभावित महिलाओं के लिए 24 घंटे सहायता और जानकारी, आपातकालीन सेवाओं से जुड़ी हुई।",
    },
    caveat: {
      en: "For women. Run by states, so services vary.",
      hi: "महिलाओं के लिए। राज्यों द्वारा संचालित, इसलिए सेवाएँ अलग हो सकती हैं।",
    },
    source: "https://www.myscheme.gov.in/schemes/whl-181",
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
      en: "Legal aid helpline, and the route to your District Legal Services Authority.",
      hi: "कानूनी सहायता हेल्पलाइन और आपके ज़िला विधिक सेवा प्राधिकरण तक पहुँचने का रास्ता।",
    },
    caveat: {
      en: "Free representation depends on Section 12 of the Legal Services Authorities Act, which includes women, children and members of Scheduled Castes and Tribes. The authority decides eligibility, not this app.",
      hi: "निःशुल्क वकील विधिक सेवा प्राधिकरण अधिनियम की धारा 12 पर निर्भर है, जिसमें महिलाएँ, बच्चे और अनुसूचित जाति व जनजाति के सदस्य शामिल हैं। पात्रता प्राधिकरण तय करता है, यह ऐप नहीं।",
    },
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
    source:
      "https://www.mha.gov.in/en/commoncontent/emergency-response-support-system-erss",
  },
  {
    id: "witness",
    category: "witness_protection",
    name: {
      en: "Witness Protection Scheme, 2018",
      hi: "साक्षी संरक्षण योजना, 2018",
    },
    description: {
      en: "A witness can apply to the Competent Authority of the district where the offence took place, through the head of the prosecution in that district.",
      hi: "साक्षी उस ज़िले के सक्षम प्राधिकारी को, जहाँ अपराध हुआ, ज़िला अभियोजन प्रमुख के माध्यम से आवेदन कर सकता है।",
    },
    caveat: {
      en: "There is no national helpline. The authority decides on protection; a legal services authority can explain the process.",
      hi: "इसके लिए कोई राष्ट्रीय हेल्पलाइन नहीं है। संरक्षण का निर्णय प्राधिकारी करता है; विधिक सेवा प्राधिकरण प्रक्रिया समझा सकता है।",
    },
    source: "https://delhi.nalsa.gov.in/?p=7468",
  },
];

export const CATEGORY_LABELS = {
  emergency: { en: "Emergency support", hi: "आपातकालीन सहायता" },
  police: { en: "Police assistance", hi: "पुलिस सहायता" },
  counselling: { en: "Counselling support", hi: "परामर्श सहायता" },
  legal: { en: "Legal assistance", hi: "कानूनी सहायता" },
  medical: { en: "Medical assistance", hi: "चिकित्सा सहायता" },
  witness_protection: { en: "Witness protection", hi: "साक्षी संरक्षण" },
};
