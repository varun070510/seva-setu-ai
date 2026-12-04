import { SupportedLanguage } from "../types";

export const CATEGORY_LABELS: Record<string, Record<SupportedLanguage, string>> = {
  All: { en: "All", kn: "ಎಲ್ಲಾ", hi: "सभी" },
  Education: { en: "Education", kn: "ಶಿಕ್ಷಣ", hi: "शिक्षा" },
  Agriculture: { en: "Agriculture", kn: "ಕೃಷಿ", hi: "कृषि" },
  Employment: { en: "Employment", kn: "ಉದ್ಯೋಗ", hi: "रोजगार" },
  "Skill development": { en: "Skill development", kn: "ಕೌಶಲ್ಯ ಅಭಿವೃದ್ಧಿ", hi: "कौशल विकास" },
  Healthcare: { en: "Healthcare", kn: "ಆರೋಗ್ಯ ಸೇವೆ", hi: "स्वास्थ्य सेवा" },
  Housing: { en: "Housing", kn: "ವಸತಿ", hi: "आवास" },
  "Women and child welfare": { en: "Women and child welfare", kn: "ಮಹಿಳಾ ಮತ್ತು ಮಕ್ಕಳ ಕಲ್ಯಾಣ", hi: "महिला एवं बाल कल्याण" },
  "Social welfare": { en: "Social welfare", kn: "ಸಾಮಾಜಿಕ ಕಲ್ಯಾಣ", hi: "सामाजिक कल्याण" },
  "Financial assistance": { en: "Financial assistance", kn: "ಆರ್ಥಿಕ ನೆರವು", hi: "वित्तीय सहायता" },
};

export const LEVEL_LABELS: Record<string, Record<SupportedLanguage, string>> = {
  All: { en: "All", kn: "ಎಲ್ಲಾ", hi: "सभी" },
  Central: { en: "Central", kn: "ಕೇಂದ್ರ ಸರ್ಕಾರ", hi: "केंद्र सरकार" },
  State: { en: "State", kn: "ರಾಜ್ಯ ಸರ್ಕಾರ", hi: "राज्य सरकार" },
};

const SCHEME_UI_I18N: Record<string, Record<SupportedLanguage, { name: string; benefits: string }>> = {
  "csss-pm-usp": {
    en: { name: "Central Sector Scheme of Scholarship (PM-USP CSSS)", benefits: "₹12,000 per annum (Years 1–3) & ₹20,000/yr (Years 4–5)" },
    kn: { name: "ಕೇಂದ್ರ ವಲಯ ವಿದ್ಯಾರ್ಥಿವೇತನ (PM-USP CSSS)", benefits: "ಪದವಿ ಮೊದಲ 3 ವರ್ಷ ವಾರ್ಷಿಕ ₹12,000 ಮತ್ತು 4ನೇ/5ನೇ ವರ್ಷ ₹20,000" },
    hi: { name: "पीएम-यूएसपी केंद्रीय क्षेत्र छात्रवृत्ति (CSSS)", benefits: "स्नातक पहले 3 वर्ष ₹12,000/वर्ष और 4थे-5वें वर्ष ₹20,000/वर्ष" },
  },
  "aicte-pragati": {
    en: { name: "AICTE Pragati Scholarship for Girl Students", benefits: "₹50,000 per annum for technical degree/diploma students" },
    kn: { name: "AICTE ಪ್ರಗತಿ ವಿದ್ಯಾರ್ಥಿವೇತನ (ವಿದ್ಯಾರ್ಥಿನಿಯರಿಗೆ)", benefits: "ತಾಂತ್ರಿಕ ಪದವಿ/ಡಿಪ್ಲೊಮಾ ವಿದ್ಯಾರ್ಥಿನಿಯರಿಗೆ ವಾರ್ಷಿಕ ₹50,000" },
    hi: { name: "AICTE प्रगति छात्रवृत्ति (तकनीकी छात्राओं हेतु)", benefits: "तकनीकी डिग्री/डिप्लोमा छात्राओं को ₹50,000 प्रति वर्ष" },
  },
  "karnataka-vidyasiri-ssp": {
    en: { name: "Karnataka Vidyasiri & SSP Post-Matric Scholarship", benefits: "₹1,500/month food & accommodation + fee reimbursement" },
    kn: { name: "ಕರ್ನಾಟಕ ವಿದ್ಯಾಸಿರಿ ಮತ್ತು SSP ವಿದ್ಯಾರ್ಥಿವೇತನ", benefits: "ತಿಂಗಳಿಗೆ ₹1,500 ಭತ್ಯೆ ಹಾಗೂ ಶುಲ್ಕ ಮರುಪಾವತಿ" },
    hi: { name: "कर्नाटक विद्यासिरी एवं SSP छात्रवृत्ति", benefits: "₹1,500 प्रतिमाह भोजन/आवास सहायता व शुल्क प्रतिपूर्ति" },
  },
  "pm-kisan": {
    en: { name: "Pradhan Mantri Kisan Samman Nidhi (PM-KISAN)", benefits: "₹6,000/year in 3 equal ₹2,000 DBT instalments" },
    kn: { name: "ಪ್ರಧಾನಮಂತ್ರಿ ಕಿಸಾನ್ ಸಮ್ಮಾನ್ ನಿಧಿ (PM-KISAN)", benefits: "ರೈತ ಕುಟುಂಬಗಳಿಗೆ ವಾರ್ಷಿಕ ₹6,000 (₹2,000 × 3 ಕಂತು)" },
    hi: { name: "प्रधानमंत्री किसान सम्मान निधि (PM-KISAN)", benefits: "किसान परिवारों को ₹6,000/वर्ष (₹2,000 की 3 किस्तें)" },
  },
  pmfby: {
    en: { name: "Pradhan Mantri Fasal Bima Yojana (PMFBY)", benefits: "Comprehensive crop loss insurance at 1.5%–5% premium" },
    kn: { name: "ಪ್ರಧಾನಮಂತ್ರಿ ಫಸಲ್ ಬಿಮಾ ಯೋಜನೆ (PMFBY)", benefits: "ಕಡಿಮೆ ಪ್ರೀಮಿಯಂನಲ್ಲಿ (1.5%–5%) ಬೆಳೆ ನಷ್ಟ ವಿಮೆ ರಕ್ಷಣೆ" },
    hi: { name: "प्रधानमंत्री फसल बीमा योजना (PMFBY)", benefits: "1.5%–5% प्रीमियम पर फसल नुकसान की पूर्ण बीमा सुरक्षा" },
  },
  "kisan-credit-card": {
    en: { name: "Kisan Credit Card (KCC)", benefits: "Crop loan up to ₹3 lakh at effective 4% annual interest" },
    kn: { name: "ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್ (KCC)", benefits: "₹3 ಲಕ್ಷದವರೆಗೆ 4% ಬಡ್ಡಿದರದಲ್ಲಿ ಕೃಷಿ ಸಾಲ" },
    hi: { name: "किसान क्रेडिट कार्ड (KCC)", benefits: "₹3 लाख तक 4% प्रभावी ब्याज दर पर कृषि ऋण" },
  },
  "pmkvy-4": {
    en: { name: "Pradhan Mantri Kaushal Vikas Yojana 4.0 (PMKVY 4.0)", benefits: "Free NSQF skill training, certification & placement support" },
    kn: { name: "ಪ್ರಧಾನಮಂತ್ರಿ ಕೌಶಲ್ ವಿಕಾಸ್ ಯೋಜನೆ 4.0 (PMKVY 4.0)", benefits: "ಉಚಿತ NSQF ಕೌಶಲ್ಯ ತರಬೇತಿ ಮತ್ತು ಉದ್ಯೋಗ ನೆರವು" },
    hi: { name: "प्रधानमंत्री कौशल विकास योजना 4.0 (PMKVY 4.0)", benefits: "मुफ्त NSQF कौशल प्रशिक्षण और प्लेसमेंट सहायता" },
  },
  naps: {
    en: { name: "National Apprenticeship Promotion Scheme (NAPS-2)", benefits: "Monthly stipend with government share during industry training" },
    kn: { name: "ರಾಷ್ಟ್ರೀಯ ಅಪ್ರೆಂಟಿಸ್‌ಶಿಪ್ ಪ್ರೋತ್ಸಾಹಕ ಯೋಜನೆ (NAPS-2)", benefits: "ಉದ್ಯಮ ತರಬೇತಿ ಅವಧಿಯಲ್ಲಿ ಸರ್ಕಾರಿ ಪಾಲು ಸಹಿತ ಮಾಸಿಕ ಸ್ಟೈಫಂಡ್" },
    hi: { name: "राष्ट्रीय शिक्षुता प्रोत्साहन योजना (NAPS-2)", benefits: "औद्योगिक प्रशिक्षण के दौरान सरकारी अंशदान सहित मासिक स्टाइपेंड" },
  },
  pmegp: {
    en: { name: "Prime Minister's Employment Generation Programme (PMEGP)", benefits: "15%–35% subsidy on new micro-enterprise project cost" },
    kn: { name: "ಪ್ರಧಾನಮಂತ್ರಿ ಉದ್ಯೋಗ ಸೃಜನ ಕಾರ್ಯಕ್ರಮ (PMEGP)", benefits: "ಹೊಸ ಸೂಕ್ಷ್ಮ ಉದ್ಯಮಗಳಿಗೆ 15%–35% ಸಬ್ಸಿಡಿ" },
    hi: { name: "प्रधानमंत्री रोजगार सृजन कार्यक्रम (PMEGP)", benefits: "नए सूक्ष्म उद्यम परियोजना लागत पर 15%–35% सब्सिडी" },
  },
  "karnataka-yuva-nidhi": {
    en: { name: "Karnataka Yuva Nidhi", benefits: "₹3,000/month (graduates) & ₹1,500/month (diploma) allowance" },
    kn: { name: "ಕರ್ನಾಟಕ ಯುವ ನಿಧಿ ಯೋಜನೆ", benefits: "ಪದವೀಧರರಿಗೆ ₹3,000 ಮತ್ತು ಡಿಪ್ಲೊಮಾದಾರರಿಗೆ ₹1,500 ಮಾಸಿಕ ಭತ್ಯೆ" },
    hi: { name: "कर्नाटक युवा निधि योजना", benefits: "स्नातकों को ₹3,000/माह और डिप्लोमा धारकों को ₹1,500/माह सहायता" },
  },
  "ab-pmjay": {
    en: { name: "Ayushman Bharat PM-JAY (incl. 70+ Senior Cover)", benefits: "₹5 lakh/year cashless hospital cover per eligible family" },
    kn: { name: "ಆಯುಷ್ಮಾನ್ ಭಾರತ್ PM-JAY (70+ ಹಿರಿಯರ ವ್ಯಾಪ್ತಿ)", benefits: "ವಾರ್ಷಿಕ ₹5 ಲಕ್ಷದವರೆಗೆ ಉಚಿತ ಆಸ್ಪತ್ರೆ ಚಿಕಿತ್ಸೆ" },
    hi: { name: "आयुष्मान भारत PM-JAY (70+ वरिष्ठ कवर सहित)", benefits: "प्रति परिवार ₹5 लाख/वर्ष तक मुफ्त कैशलेस इलाज" },
  },
  "pmay-u": {
    en: { name: "Pradhan Mantri Awas Yojana – Urban (PMAY-U 2.0)", benefits: "Financial support & interest subsidy for urban pucca house" },
    kn: { name: "ಪ್ರಧಾನಮಂತ್ರಿ ಆವಾಸ್ ಯೋಜನೆ — ನಗರ (PMAY-U 2.0)", benefits: "ನಗರ ಕುಟುಂಬಗಳಿಗೆ ಪಕ್ಕಾ ಮನೆ ನಿರ್ಮಾಣ / ಬಡ್ಡಿ ಸಬ್ಸಿಡಿ" },
    hi: { name: "प्रधानमंत्री आवास योजना — शहरी (PMAY-U 2.0)", benefits: "शहरी परिवारों को पक्का घर निर्माण व ब्याज सब्सिडी" },
  },
  "pmay-g": {
    en: { name: "Pradhan Mantri Awas Yojana – Gramin (PMAY-G)", benefits: "₹1.20L–₹1.30L rural housing grant + MGNREGA wage support" },
    kn: { name: "ಪ್ರಧಾನಮಂತ್ರಿ ಆವಾಸ್ ಯೋಜನೆ — ಗ್ರಾಮೀಣ (PMAY-G)", benefits: "ಗ್ರಾಮೀಣ ಪಕ್ಕಾ ಮನೆಗೆ ₹1.20 ಲಕ್ಷ–₹1.30 ಲಕ್ಷ ನೆರವು" },
    hi: { name: "प्रधानमंत्री आवास योजना — ग्रामीण (PMAY-G)", benefits: "ग्रामीण पक्का घर निर्माण हेतु ₹1.20 लाख–₹1.30 लाख अनुदान" },
  },
  pmuy: {
    en: { name: "Pradhan Mantri Ujjwala Yojana (PMUY – Ujjwala 2.0)", benefits: "Deposit-free LPG connection, first refill & stove for women" },
    kn: { name: "ಪ್ರಧಾನಮಂತ್ರಿ ಉಜ್ವಲ ಯೋಜನೆ (PMUY)", benefits: "ಮಹಿಳೆಯರಿಗೆ ಠೇವಣಿ-ರಹಿತ ಉಚಿತ LPG ಗ್ಯಾಸ್ ಸಂಪರ್ಕ ಮತ್ತು ಒಲೆ" },
    hi: { name: "प्रधानमंत्री उज्ज्वला योजना (PMUY)", benefits: "पात्र महिलाओं को मुफ्त बिना जमानत एलपीजी कनेक्शन और चूल्हा" },
  },
  pmmvy: {
    en: { name: "Pradhan Mantri Matru Vandana Yojana (PMMVY 2.0)", benefits: "₹5,000 (1st child) & ₹6,000 (2nd girl child) DBT maternity aid" },
    kn: { name: "ಪ್ರಧಾನಮಂತ್ರಿ ಮಾತೃ ವಂದನಾ ಯೋಜನೆ (PMMVY 2.0)", benefits: "ಮೊದಲ ಮಗುವಿಗೆ ₹5,000 ಮತ್ತು ಎರಡನೇ ಹೆಣ್ಣು ಮಗುವಿಗೆ ₹6,000 ನೆರವು" },
    hi: { name: "प्रधानमंत्री मातृ वंदना योजना (PMMVY 2.0)", benefits: "पहले शिशु पर ₹5,000 व दूसरी कन्या पर ₹6,000 मातृत्व सहायता" },
  },
  "karnataka-gruha-lakshmi": {
    en: { name: "Karnataka Gruha Lakshmi", benefits: "₹2,000/month DBT to woman head of household" },
    kn: { name: "ಕರ್ನಾಟಕ ಗೃಹಲಕ್ಷ್ಮಿ ಯೋಜನೆ", benefits: "ಕುಟುಂಬದ ಯಜಮಾನಿ ಮಹಿಳೆಗೆ ತಿಂಗಳಿಗೆ ₹2,000 DBT ನೆರವು" },
    hi: { name: "कर्नाटक गृहलक्ष्मी योजना", benefits: "परिवार की महिला मुखिया को ₹2,000 प्रतिमाह DBT सहायता" },
  },
  ignoaps: {
    en: { name: "Indira Gandhi National Old Age Pension Scheme (IGNOAPS)", benefits: "Monthly pension for 60+ BPL senior citizens" },
    kn: { name: "ಇಂದಿರಾ ಗಾಂಧಿ ರಾಷ್ಟ್ರೀಯ ವೃದ್ಧಾಪ್ಯ ಪಿಂಚಣಿ (IGNOAPS)", benefits: "60+ BPL ಹಿರಿಯ ನಾಗರಿಕರಿಗೆ ಮಾಸಿಕ ಪಿಂಚಣಿ" },
    hi: { name: "इंदिरा गांधी राष्ट्रीय वृद्धावस्था पेंशन (IGNOAPS)", benefits: "60+ आयु के BPL वरिष्ठ नागरिकों को मासिक पेंशन" },
  },
  "rashtriya-vayoshri": {
    en: { name: "Rashtriya Vayoshri Yojana (RVY)", benefits: "Free hearing aids, spectacles & wheelchairs for 60+ BPL/low-income seniors" },
    kn: { name: "ರಾಷ್ಟ್ರೀಯ ವಯೋಶ್ರೀ ಯೋಜನೆ (RVY)", benefits: "60+ ಹಿರಿಯರಿಗೆ ಉಚಿತ ಶ್ರವಣ ಸಾಧನ, ಕನ್ನಡಕ ಮತ್ತು ವೀಲ್‌ಚೇರ್" },
    hi: { name: "राष्ट्रीय वयोश्री योजना (RVY)", benefits: "60+ वरिष्ठ नागरिकों को मुफ्त श्रवण यंत्र, चश्मा व व्हीलचेयर" },
  },
  "atal-pension-yojana": {
    en: { name: "Atal Pension Yojana (APY)", benefits: "Guaranteed ₹1,000–₹5,000/month pension after age 60" },
    kn: { name: "ಅಟಲ್ ಪಿಂಚಣಿ ಯೋಜನೆ (APY)", benefits: "60 ವರ್ಷದ ನಂತರ ₹1,000–₹5,000 ಖಚಿತ ಮಾಸಿಕ ಪಿಂಚಣಿ" },
    hi: { name: "अटल पेंशन योजना (APY)", benefits: "60 वर्ष के बाद ₹1,000–₹5,000 प्रतिमाह गारंटीड पेंशन" },
  },
};

export function localizeCategory(cat: string, lang: SupportedLanguage): string {
  return CATEGORY_LABELS[cat]?.[lang] || cat;
}

export function localizeLevel(lvl: string, lang: SupportedLanguage): string {
  return LEVEL_LABELS[lvl]?.[lang] || lvl;
}

export function localizeSchemeDisplay(
  schemeId: string,
  lang: SupportedLanguage,
  fallbackName: string,
  fallbackBenefits: string
): { name: string; benefits: string } {
  const entry = SCHEME_UI_I18N[schemeId]?.[lang];
  if (!entry || lang === "en") {
    return { name: fallbackName, benefits: fallbackBenefits };
  }
  return entry;
}
