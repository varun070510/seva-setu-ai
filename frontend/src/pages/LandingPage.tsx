import React from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  Bot,
  BookOpenCheck,
  Briefcase,
  CheckCircle2,
  Compass,
  Cpu,
  FileCheck2,
  Globe,
  HeartPulse,
  Home,
  Layers,
  Lock,
  ShieldCheck,
  Sprout,
  Users,
  Wallet,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { t, tr } from "../i18n/translations";
import { SupportedLanguage } from "../types";
import { Badge, Button, Card, CardContent } from "../components/ui/primitives";

const SERVICE_CATEGORIES = [
  {
    key: "Education",
    name: { en: "Education", kn: "ಶಿಕ್ಷಣ", hi: "शिक्षा" },
    desc: {
      en: "Central & State scholarships for degree, engineering & diploma students.",
      kn: "ಪದವಿ, ಇಂಜಿನಿಯರಿಂಗ್ ಮತ್ತು ಡಿಪ್ಲೊಮಾ ವಿದ್ಯಾರ್ಥಿಗಳಿಗೆ ಕೇಂದ್ರ ಮತ್ತು ರಾಜ್ಯ ವಿದ್ಯಾರ್ಥಿವೇತನಗಳು.",
      hi: "डिग्री, इंजीनियरिंग और डिप्लोमा छात्रों के लिए केंद्र एवं राज्य छात्रवृत्तियाँ।",
    },
    icon: BookOpenCheck,
  },
  {
    key: "Agriculture",
    name: { en: "Agriculture", kn: "ಕೃಷಿ", hi: "कृषि" },
    desc: {
      en: "Direct farmer income support, crop insurance, and subsidized KCC credit.",
      kn: "ರೈತರಿಗೆ ನೇರ ಆದಾಯ ನೆರವು, ಬೆಳೆ ವಿಮೆ ಮತ್ತು ರಿಯಾಯಿತಿ KCC ಸಾಲ.",
      hi: "किसानों को प्रत्यक्ष आय सहायता, फसल बीमा और सस्ता KCC ऋण।",
    },
    icon: Sprout,
  },
  {
    key: "Employment",
    name: { en: "Employment & Skills", kn: "ಉದ್ಯೋಗ ಮತ್ತು ಕೌಶಲ್ಯ", hi: "रोजगार व कौशल" },
    desc: {
      en: "PMKVY 4.0 training, NAPS apprenticeships, PMEGP & Yuva Nidhi.",
      kn: "PMKVY 4.0 ತರಬೇತಿ, NAPS ಅಪ್ರೆಂಟಿಸ್‌ಶಿಪ್, PMEGP ಮತ್ತು ಯುವ ನಿಧಿ.",
      hi: "PMKVY 4.0 प्रशिक्षण, NAPS अप्रेंटिसशिप, PMEGP और युवा निधि।",
    },
    icon: Briefcase,
  },
  {
    key: "Healthcare",
    name: { en: "Healthcare", kn: "ಆರೋಗ್ಯ ಸೇವೆ", hi: "स्वास्थ्य सेवा" },
    desc: {
      en: "Ayushman Bharat PM-JAY cashless hospitalization & 70+ senior cover.",
      kn: "ಆಯುಷ್ಮಾನ್ ಭಾರತ್ PM-JAY ನಗದು-ರಹಿತ ಆಸ್ಪತ್ರೆ ಚಿಕಿತ್ಸೆ ಮತ್ತು 70+ ಹಿರಿಯರ ವಿಮೆ.",
      hi: "आयुष्मान भारत PM-JAY कैशलेस इलाज और 70+ वरिष्ठ नागरिक सुरक्षा।",
    },
    icon: HeartPulse,
  },
  {
    key: "Housing",
    name: { en: "Housing", kn: "ವಸತಿ", hi: "आवास" },
    desc: {
      en: "PMAY-Urban & PMAY-Gramin support for pucca housing construction.",
      kn: "ಪಕ್ಕಾ ಮನೆ ನಿರ್ಮಾಣಕ್ಕಾಗಿ PMAY-ನಗರ ಮತ್ತು PMAY-ಗ್ರಾಮೀಣ ನೆರವು.",
      hi: "पक्का मकान निर्माण हेतु PMAY-शहरी और PMAY-ग्रामीण सहायता।",
    },
    icon: Home,
  },
  {
    key: "Women",
    name: { en: "Women & Child", kn: "ಮಹಿಳಾ ಮತ್ತು ಮಕ್ಕಳ ಕಲ್ಯಾಣ", hi: "महिला एवं बाल कल्याण" },
    desc: {
      en: "Ujjwala LPG, PMMVY maternity benefits, and Gruha Lakshmi assistance.",
      kn: "ಉಜ್ವಲ LPG, PMMVY ಮಾತೃ ವಂದನಾ ಮತ್ತು ಗೃಹಲಕ್ಷ್ಮಿ ನೆರವು.",
      hi: "उज्ज्वला एलपीजी, PMMVY मातृत्व लाभ और गृहलक्ष्मी सहायता।",
    },
    icon: Users,
  },
  {
    key: "Financial",
    name: { en: "Financial & Social Welfare", kn: "ಆರ್ಥಿಕ ಮತ್ತು ಸಾಮಾಜಿಕ ಕಲ್ಯಾಣ", hi: "वित्तीय व सामाजिक कल्याण" },
    desc: {
      en: "IGNOAPS old-age pensions, Rashtriya Vayoshri aids & Atal Pension.",
      kn: "IGNOAPS ವೃದ್ಧಾಪ್ಯ ಪಿಂಚಣಿ, ರಾಷ್ಟ್ರೀಯ ವಯೋಶ್ರೀ ಸಾಧನಗಳು ಮತ್ತು ಅಟಲ್ ಪಿಂಚಣಿ.",
      hi: "IGNOAPS वृद्धावस्था पेंशन, राष्ट्रीय वयोश्री उपकरण और अटल पेंशन।",
    },
    icon: Wallet,
  },
  {
    key: "Skill",
    name: { en: "Skill Development", kn: "ಕೌಶಲ್ಯ ಅಭಿವೃದ್ಧಿ", hi: "कौशल विकास" },
    desc: {
      en: "Industry-aligned NSQF training and certification portals.",
      kn: "ಉದ್ಯಮ ಆಧಾರಿತ NSQF ತರಬೇತಿ ಮತ್ತು ಪ್ರಮಾಣಪತ್ರ ಪೋರ್ಟಲ್‌ಗಳು.",
      hi: "उद्योग-आधारित NSQF प्रशिक्षण और प्रमाणन पोर्टल।",
    },
    icon: Layers,
  },
];

export const LandingPage: React.FC = () => {
  const { user, language, setLanguage } = useAuth();

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Top Header */}
      <header className="sticky top-0 z-40 border-b border-slate-200/70 gov-glass">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#0F2744] text-teal-300">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <span className="text-base font-extrabold tracking-tight text-[#0F2744]">
                {t(language, "brand")}
              </span>
              <span className="ml-2 hidden rounded-full bg-teal-50 px-2 py-0.5 text-[11px] font-semibold text-teal-700 sm:inline">
                {tr(language, "GovTech AI", "ಸರ್ಕಾರಿ ಸೇವಾ AI", "गवटेक AI")}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs">
              <Globe className="h-3.5 w-3.5 text-teal-600" />
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value as SupportedLanguage)}
                className="bg-transparent font-medium text-slate-700 focus:outline-none"
              >
                <option value="en">English</option>
                <option value="kn">ಕನ್ನಡ</option>
                <option value="hi">हिन्दी</option>
              </select>
            </div>
            <Link to="/schemes" className="hidden text-sm font-semibold text-slate-600 hover:text-[#0F2744] sm:inline">
              {t(language, "navSchemes")}
            </Link>
            <Link to="/inspector" className="hidden text-sm font-semibold text-slate-600 hover:text-[#0F2744] sm:inline">
              {t(language, "navInspector")}
            </Link>
            <Link to={user ? "/dashboard" : "/auth"}>
              <Button size="sm">{user ? t(language, "navDashboard") : t(language, "signIn")}</Button>
            </Link>
          </div>
        </div>
      </header>

      {/* 1. Hero Section */}
      <section className="gov-hero-gradient text-white">
        <div className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:py-24">
          <div className="grid items-center gap-12 lg:grid-cols-12">
            <div className="space-y-6 lg:col-span-7">
              <div className="inline-flex items-center gap-2 rounded-full border border-teal-400/30 bg-teal-500/10 px-3.5 py-1.5 text-xs font-semibold text-teal-200">
                <Cpu className="h-3.5 w-3.5" />
                {t(language, "heroBadge")}
              </div>
              <h1 className="text-3xl font-extrabold leading-tight tracking-tight sm:text-5xl">
                {t(language, "heroTitle")}
              </h1>
              <p className="text-base text-slate-200 sm:text-lg">
                {t(language, "heroSubtitle")}
              </p>
              <p className="text-sm font-medium text-teal-300">
                {t(language, "tagline")}
              </p>
              <div className="flex flex-wrap gap-3 pt-2">
                <Link to="/assistant">
                  <Button variant="secondary" size="lg">
                    <Bot className="h-4 w-4" />
                    {t(language, "getStarted")}
                    <ArrowRight className="h-4 w-4" />
                  </Button>
                </Link>
                <Link to="/schemes">
                  <Button
                    variant="outline"
                    size="lg"
                    className="border-white/30 bg-white/10 text-white hover:bg-white/20"
                  >
                    <Compass className="h-4 w-4" />
                    {t(language, "exploreSchemes")}
                  </Button>
                </Link>
              </div>
            </div>

            {/* Live Pipeline Preview Card */}
            <div className="lg:col-span-5">
              <div className="rounded-2xl border border-white/15 bg-white/10 p-6 backdrop-blur-md shadow-2xl">
                <div className="mb-4 flex items-center justify-between">
                  <span className="text-xs font-bold uppercase tracking-wider text-teal-300">
                    {tr(language, "Example Citizen Request", "ಉದಾಹರಣೆ ನಾಗರಿಕ ವಿನಂತಿ", "उदाहरण नागरिक प्रश्न")}
                  </span>
                  <Badge variant="teal">
                    {tr(language, "6-Agent Pipeline", "6-ಏಜೆಂಟ್ ವ್ಯವಸ್ಥೆ", "6-एजेंट पाइपलाइन")}
                  </Badge>
                </div>
                <p className="mb-5 rounded-xl bg-slate-950/40 p-3.5 text-sm italic text-slate-100">
                  {tr(
                    language,
                    '"I am a 20-year-old engineering student from Karnataka. My family\'s annual income is ₹1.5 lakh. I need financial assistance for my education."',
                    '"ನಾನು ಕರ್ನಾಟಕದ 20 ವರ್ಷದ ಇಂಜಿನಿಯರಿಂಗ್ ವಿದ್ಯಾರ್ಥಿ. ಕುಟುಂಬದ ವಾರ್ಷಿಕ ಆದಾಯ ₹1.5 ಲಕ್ಷ. ನನ್ನ ಶಿಕ್ಷಣಕ್ಕೆ ವಿದ್ಯಾರ್ಥಿವೇತನ ಸಹಾಯ ಬೇಕು."',
                    '"मैं कर्नाटक से 20 वर्षीय इंजीनियरिंग छात्र हूँ। मेरे परिवार की वार्षिक आय ₹1.5 लाख है। मुझे पढ़ाई के लिए छात्रवृत्ति चाहिए।"'
                  )}
                </p>
                <div className="space-y-2.5 text-xs">
                  {[
                    [
                      tr(language, "1. Intent Agent", "1. ಉದ್ದೇಶ ಏಜೆಂಟ್", "1. इंटेंट एजेंट"),
                      tr(language, "Extracts Age=20, State=Karnataka, Income=₹1.5L, Course=Engineering", "ವಯಸ್ಸು=20, ರಾಜ್ಯ=ಕರ್ನಾಟಕ, ಆದಾಯ=₹1.5 ಲಕ್ಷ ಪತ್ತೆ", "आयु=20, राज्य=कर्नाटक, आय=₹1.5 लाख की पहचान"),
                    ],
                    [
                      tr(language, "2. Discovery Agent", "2. ಅನ್ವೇಷಣೆ ಏಜೆಂಟ್", "2. खोज एजेंट"),
                      tr(language, "Queries Qdrant RAG for Central & Karnataka schemes", "Qdrant RAG ಮೂಲಕ ಕೇಂದ್ರ ಮತ್ತು ರಾಜ್ಯ ಯೋಜನೆಗಳ ಹುಡುಕಾಟ", "Qdrant RAG से केंद्र व राज्य योजनाओं की खोज"),
                    ],
                    [
                      tr(language, "3. Eligibility Agent", "3. ಅರ್ಹತೆ ಏಜೆಂಟ್", "3. पात्रता एजेंट"),
                      tr(language, "Runs deterministic rule checks (PASS / FAIL / UNKNOWN)", "ನಿಯಮ ಆಧಾರಿತ ಅರ್ಹತೆ ಪರಿಶೀಲನೆ", "नियम आधारित पात्रता मूल्यांकन"),
                    ],
                    [
                      tr(language, "4. Document Agent", "4. ದಾಖಲೆ ಏಜೆಂಟ್", "4. दस्तावेज़ एजेंट"),
                      tr(language, "Builds personalized checklist + Nadakacheri/NSP sources", "ವೈಯಕ್ತಿಕ ದಾಖಲೆ ಪಟ್ಟಿ ಮತ್ತು ಪೋರ್ಟಲ್ ಮೂಲಗಳು", "व्यक्तिगत दस्तावेज़ सूची व पोर्टल स्रोत"),
                    ],
                    [
                      tr(language, "5. Verification Agent", "5. ಪರಿಶೀಲನೆ ಏಜೆಂಟ್", "5. सत्यापन एजेंट"),
                      tr(language, "Verifies official .gov.in/.nic.in citations & dates", "ಅಧಿಕೃತ .gov.in/.nic.in ಲಿಂಕ್ ದೃಢೀಕರಣ", "आधिकारिक .gov.in/.nic.in लिंक का सत्यापन"),
                    ],
                    [
                      tr(language, "6. Guidance Agent", "6. ಮಾರ್ಗದರ್ಶನ ಏಜೆಂಟ್", "6. मार्गदर्शन एजेंट"),
                      tr(language, "Outputs verified roadmap with official portal links", "ಅಧಿಕೃತ ಪೋರ್ಟಲ್ ಲಿಂಕ್‌ಗಳೊಂದಿಗೆ ಸ್ಪಷ್ಟ ಮಾರ್ಗದರ್ಶನ", "आधिकारिक पोर्टल लिंक सहित स्पष्ट मार्गदर्शन"),
                    ],
                  ].map(([title, desc]) => (
                    <div
                      key={title}
                      className="flex items-start gap-2.5 rounded-lg bg-white/5 px-3 py-2"
                    >
                      <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-300" />
                      <div>
                        <span className="font-semibold text-white">{title}:</span>{" "}
                        <span className="text-slate-300">{desc}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 2. Platform Introduction */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="mx-auto max-w-3xl text-center space-y-3">
          <Badge variant="info">
            {tr(language, "Platform Introduction", "ವೇದಿಕೆಯ ಪರಿಚಯ", "प्लेटफ़ॉर्म परिचय")}
          </Badge>
          <h2 className="text-2xl font-bold text-[#0F2744] sm:text-3xl">
            {tr(
              language,
              "Situation-First Public Service Navigation",
              "ನಾಗರಿಕರ ಪರಿಸ್ಥಿತಿಗೆ ತಕ್ಕ ಸರ್ಕಾರಿ ಸೇವಾ ಮಾರ್ಗದರ್ಶನ",
              "नागरिक की आवश्यकता के अनुसार सरकारी सेवा मार्गदर्शन"
            )}
          </h2>
          <p className="text-slate-600">
            {tr(
              language,
              "Citizens shouldn't have to memorize ministry names, scholarship portals, or complex eligibility circulars. SEVA SETU AI translates real-life needs into verified, step-by-step action plans backed by official portals and deterministic rule evaluation.",
              "ನಾಗರಿಕರು ಸಚಿವಾಲಯಗಳ ಹೆಸರು ಅಥವಾ ಸಂಕೀರ್ಣ ನಿಯಮಗಳನ್ನು ನೆನಪಿಟ್ಟುಕೊಳ್ಳಬೇಕಾಗಿಲ್ಲ. ಸೇವಾ ಸೇತು AI ನಿಮ್ಮ ಅಗತ್ಯಗಳನ್ನು ಅಧಿಕೃತ ಪೋರ್ಟಲ್‌ಗಳ ಆಧಾರದ ಮೇಲೆ ಹಂತ-ಹಂತದ ಕ್ರಮಗಳಾಗಿ ಪರಿವರ್ತಿಸುತ್ತದೆ.",
              "नागरिकों को मंत्रालयों या जटिल नियमों को याद रखने की जरूरत नहीं है। सेवा सेतु AI आपकी वास्तविक जरूरतों को सत्यापित, चरण-दर-चरण सरकारी कार्ययोजना में बदलता है।"
            )}
          </p>
        </div>
      </section>

      {/* 3. How It Works */}
      <section className="border-y border-slate-200/80 bg-white py-16">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="mb-10 text-center">
            <Badge variant="teal">{tr(language, "How It Works", "ಕಾರ್ಯವಿಧಾನ", "यह कैसे काम करता है")}</Badge>
            <h2 className="mt-2 text-2xl font-bold text-[#0F2744] sm:text-3xl">
              {tr(language, "LangGraph Supervisor Orchestration", "ಬಹು-ಏಜೆಂಟ್ ಪರಿಶೀಲನಾ ವ್ಯವಸ್ಥೆ", "मल्टी-एजेंट सत्यापन प्रणाली")}
            </h2>
          </div>
          <div className="grid gap-5 md:grid-cols-3">
            {[
              {
                step: tr(language, "Step 01", "ಹಂತ 01", "चरण 01"),
                title: tr(language, "Describe Your Situation", "ನಿಮ್ಮ ಪರಿಸ್ಥಿತಿಯನ್ನು ತಿಳಿಸಿ", "अपनी स्थिति बताएं"),
                desc: tr(
                  language,
                  "Ask in English, Kannada, Hindi, or mixed speech via text or voice.",
                  "ಇಂಗ್ಲಿಷ್, ಕನ್ನಡ, ಹಿಂದಿ ಅಥವಾ ಮಿಶ್ರ ಭಾಷೆಯಲ್ಲಿ ಟೈಪ್ ಮಾಡಿ ಅಥವಾ ಮಾತನಾಡಿ ಕೇಳಿ.",
                  "अंग्रेज़ी, कन्नड़, हिन्दी या मिश्रित भाषा में लिखकर या बोलकर पूछें।"
                ),
              },
              {
                step: tr(language, "Step 02", "ಹಂತ 02", "चरण 02"),
                title: tr(language, "Six-Agent Verification", "ಆರು-ಏಜೆಂಟ್ ಪರಿಶೀಲನೆ", "छह-एजेंट सत्यापन"),
                desc: tr(
                  language,
                  "Routes across Intent, RAG Discovery, Eligibility Rules, Document OCR, Verification, and Guidance.",
                  "ಉದ್ದೇಶ, ಅನ್ವೇಷಣೆ, ಅರ್ಹತೆ ನಿಯಮ, ದಾಖಲೆ OCR, ಪರಿಶೀಲನೆ ಮತ್ತು ಮಾರ್ಗದರ್ಶನ ಏಜೆಂಟ್‌ಗಳ ಮೂಲಕ ನಿಖರ ವಿಶ್ಲೇಷಣೆ.",
                  "इंटेंट, RAG खोज, पात्रता नियम, दस्तावेज़ OCR, सत्यापन और मार्गदर्शन एजेंटों द्वारा सटीक जांच।"
                ),
              },
              {
                step: tr(language, "Step 03", "ಹಂತ 03", "चरण 03"),
                title: tr(language, "Prepare Docs & Apply Officially", "ದಾಖಲೆ ಸಿದ್ಧಪಡಿಸಿ ಅರ್ಜಿ ಸಲ್ಲಿಸಿ", "दस्तावेज़ तैयार कर आवेदन करें"),
                desc: tr(
                  language,
                  "Verify document validity/expiry with OCR and apply directly on official .gov.in portals.",
                  "OCR ಮೂಲಕ ದಾಖಲೆ ಅವಧಿ ಮತ್ತು ನವೀಕರಣ ಪರಿಶೀಲಿಸಿ ನೇರವಾಗಿ ಅಧಿಕೃತ .gov.in ಪೋರ್ಟಲ್‌ನಲ್ಲಿ ಅರ್ಜಿ ಸಲ್ಲಿಸಿ.",
                  "OCR से दस्तावेज़ की वैधता व नवीनीकरण जांचें और सीधे आधिकारिक .gov.in पोर्टल पर आवेदन करें।"
                ),
              },
            ].map((item) => (
              <Card key={item.step}>
                <CardContent className="space-y-2.5">
                  <span className="text-xs font-bold uppercase tracking-wider text-teal-600">
                    {item.step}
                  </span>
                  <h3 className="text-lg font-bold text-[#0F2744]">{item.title}</h3>
                  <p className="text-sm text-slate-600">{item.desc}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* 4. AI Capabilities */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="mb-10 flex flex-wrap items-end justify-between gap-4">
          <div>
            <Badge variant="info">{tr(language, "AI Capabilities", "AI ಸಾಮರ್ಥ್ಯಗಳು", "AI क्षमताएं")}</Badge>
            <h2 className="mt-2 text-2xl font-bold text-[#0F2744] sm:text-3xl">
              {tr(
                language,
                "Built for Grounded Accuracy & Full Traceability",
                "ನಿಖರತೆ ಮತ್ತು ಸಂಪೂರ್ಣ ಪಾರದರ್ಶಕತೆಗಾಗಿ ನಿರ್ಮಿತ",
                "सटीकता और पूर्ण पारदर्शिता के लिए निर्मित"
              )}
            </h2>
          </div>
          <Link to="/inspector">
            <Button variant="outline" size="sm">
              <Activity className="h-4 w-4 text-teal-600" />
              {t(language, "navInspector")}
            </Button>
          </Link>
        </div>
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-4">
          {[
            {
              icon: Cpu,
              title: tr(language, "6-Agent LangGraph", "6-ಏಜೆಂಟ್ LangGraph", "6-एजेंट LangGraph"),
              desc: tr(
                language,
                "Conditional routing asks targeted clarifications instead of guessing.",
                "ಅಸ್ಪಷ್ಟ ಪ್ರಶ್ನೆಗಳಿಗೆ ಊಹಿಸುವ ಬದಲು ಸ್ಪಷ್ಟ ಮಾಹಿತಿ ಕೇಳುತ್ತದೆ.",
                "अस्पष्ट प्रश्नों पर अनुमान लगाने के बजाय सटीक स्पष्टीकरण पूछता है।"
              ),
            },
            {
              icon: CheckCircle2,
              title: tr(language, "Deterministic Rules", "ನಿಖರ ನಿಯಮ ಪರಿಶೀಲನೆ", "सटीक नियम मूल्यांकन"),
              desc: tr(
                language,
                "Evaluates income, age, state, and occupation with PASS / FAIL / UNKNOWN.",
                "ಆದಾಯ, ವಯಸ್ಸು, ರಾಜ್ಯ ಮತ್ತು ವೃತ್ತಿಯನ್ನು ನಿಯಮದ ಪ್ರಕಾರ ಪರಿಶೀಲಿಸುತ್ತದೆ.",
                "आय, आयु, राज्य और व्यवसाय के आधार पर नियम जांचता है।"
              ),
            },
            {
              icon: FileCheck2,
              title: tr(language, "Document OCR & Validity", "ದಾಖಲೆ OCR ಮತ್ತು ಮಾನ್ಯತೆ", "दस्तावेज़ OCR व वैधता"),
              desc: tr(
                language,
                "Extracts details, expiry dates & renewal steps from PDF/JPG/PNG files.",
                "PDF/JPG/PNG ದಾಖಲೆಗಳಿಂದ ವಿವರಗಳು, ಮುಕ್ತಾಯ ದಿನಾಂಕ ಮತ್ತು ನವೀಕರಣ ಕ್ರಮಗಳನ್ನು ನೀಡುತ್ತದೆ.",
                "PDF/JPG/PNG दस्तावेज़ों से विवरण, एक्सपायरी तिथि व नवीनीकरण प्रक्रिया निकालता है।"
              ),
            },
            {
              icon: Activity,
              title: tr(language, "Agent Inspector Mode", "ಏಜೆಂಟ್ ಇನ್ಸ್‌ಪೆಕ್ಟರ್", "एजेंट इंस्पेक्टर मोड"),
              desc: tr(
                language,
                "Inspect execution steps, official citations, and verification warnings.",
                "ಪ್ರತಿ ಹಂತದ ಸಮಯ, ಅಧಿಕೃತ ಮೂಲಗಳು ಮತ್ತು ಎಚ್ಚರಿಕೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
                "प्रत्येक चरण, आधिकारिक स्रोत उद्धरण और चेतावनियां देखें।"
              ),
            },
          ].map(({ icon: Icon, title, desc }) => (
            <Card key={title}>
              <CardContent className="space-y-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-blue-700">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="font-bold text-[#0F2744]">{title}</h3>
                <p className="text-sm text-slate-600">{desc}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>

      {/* 5. Citizen Benefits & Service Categories */}
      <section className="border-y border-slate-200/80 bg-white py-16">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="mb-10 text-center">
            <Badge variant="teal">
              {tr(language, "Citizen Benefits & Service Categories", "ನಾಗರಿಕ ಸೇವೆಗಳು ಮತ್ತು ವಿಭಾಗಗಳು", "नागरिक सेवाएँ एवं श्रेणियाँ")}
            </Badge>
            <h2 className="mt-2 text-2xl font-bold text-[#0F2744] sm:text-3xl">
              {tr(
                language,
                "Unified Access Across Citizen Welfare Domains",
                "ಎಲ್ಲಾ ನಾಗರಿಕ ಕಲ್ಯಾಣ ಸೇವೆಗಳಿಗೆ ಒಂದೇ ವೇದಿಕೆ",
                "सभी नागरिक कल्याण सेवाओं के लिए एकीकृत मंच"
              )}
            </h2>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {SERVICE_CATEGORIES.map(({ key, name, desc, icon: Icon }) => (
              <Link
                key={key}
                to={`/schemes?category=${encodeURIComponent(key)}`}
                className="group rounded-2xl border border-slate-200 bg-slate-50/60 p-5 transition-all hover:border-teal-400 hover:bg-white hover:shadow-md"
              >
                <Icon className="mb-3 h-6 w-6 text-teal-600 transition-transform group-hover:scale-110" />
                <h3 className="font-bold text-[#0F2744]">{name[language]}</h3>
                <p className="mt-1 text-xs text-slate-600">{desc[language]}</p>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* 7. Trust & Transparency */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="rounded-3xl border border-slate-200 bg-white p-8 shadow-sm lg:p-12">
          <div className="grid gap-8 lg:grid-cols-2 lg:items-center">
            <div className="space-y-4">
              <Badge variant="success">
                {tr(language, "Trust & Transparency Commitments", "ನಂಬಿಕೆ ಮತ್ತು ಪಾರದರ್ಶಕತೆ ಬದ್ಧತೆ", "विश्वास एवं पारदर्शिता प्रतिबद्धता")}
              </Badge>
              <h2 className="text-2xl font-bold text-[#0F2744] sm:text-3xl">
                {tr(
                  language,
                  "Strict Guardrails Against Hallucinations & Overclaiming",
                  "ತಪ್ಪು ಮಾಹಿತಿ ಮತ್ತು ನಕಲಿ ಭರವಸೆಗಳ ವಿರುದ್ಧ ಕಟ್ಟುನಿಟ್ಟಿನ ರಕ್ಷಣೆ",
                  "गलत जानकारी और झूठे दावों के विरुद्ध सख्त सुरक्षा नियम"
                )}
              </h2>
              <p className="text-sm text-slate-600">
                {tr(
                  language,
                  "Every recommendation on SEVA SETU AI is checked by our Verification Agent for supporting official portal references and verification dates.",
                  "ಸೇವಾ ಸೇತು AI ನ ಪ್ರತಿಯೊಂದು ಮಾಹಿತಿಯನ್ನು ಅಧಿಕೃತ ಸರ್ಕಾರಿ ಪೋರ್ಟಲ್ ಲಿಂಕ್ ಮತ್ತು ಪರಿಶೀಲನೆ ದಿನಾಂಕಗಳೊಂದಿಗೆ ದೃಢೀಕರಿಸಲಾಗುತ್ತದೆ.",
                  "सेवा सेतु AI पर प्रत्येक अनुशंसा को हमारे सत्यापन एजेंट द्वारा आधिकारिक पोर्टल संदर्भों और तिथियों से जांचा जाता है।"
                )}
              </p>
            </div>
            <div className="grid gap-3 text-sm">
              {[
                tr(
                  language,
                  "Never fabricates government schemes, application URLs, or official deadlines.",
                  "ಯಾವತ್ತೂ ನಕಲಿ ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು, ಲಿಂಕ್‌ಗಳು ಅಥವಾ ಗಡುವುಗಳನ್ನು ಸೃಷ್ಟಿಸುವುದಿಲ್ಲ.",
                  "कभी भी नकली सरकारी योजनाएं, लिंक या अंतिम तिथियां नहीं बनाता।"
                ),
                tr(
                  language,
                  "Never infers missing personal eligibility attributes — missing rules are marked UNKNOWN.",
                  "ನೀಡದ ವೈಯಕ್ತಿಕ ವಿವರಗಳನ್ನು ಊಹಿಸುವುದಿಲ್ಲ — ಅಗತ್ಯವಿದ್ದಲ್ಲಿ ಪರಿಶೀಲಿಸಲು ತಿಳಿಸುತ್ತದೆ.",
                  "अस्पष्ट व्यक्तिगत विवरण का अनुमान नहीं लगाता — अपूर्ण नियमों को स्पष्ट चिह्नित करता है।"
                ),
                tr(
                  language,
                  "Never claims OCR authenticates documents or simulates live government approval status.",
                  "OCR ದಾಖಲೆಗಳನ್ನು ಅಧಿಕೃತವಾಗಿ ದೃಢೀಕರಿಸುತ್ತದೆ ಎಂದು ಎಂದಿಗೂ ಸುಳ್ಳು ಹೇಳುವುದಿಲ್ಲ.",
                  "कभी दावा नहीं करता कि OCR दस्तावेज़ प्रमाणित करता है या लाइव सरकारी मंजूरी दिखाता है।"
                ),
                tr(
                  language,
                  "No Aadhaar OTPs, PINs, or bank passwords required; uploaded documents can be purged immediately.",
                  "ಯಾವುದೇ ಆಧಾರ್ OTP, PIN ಅಥವಾ ಬ್ಯಾಂಕ್ ಪಾಸ್‌ವರ್ಡ್ ಕೇಳುವುದಿಲ್ಲ; ಅಪ್‌ಲೋಡ್ ದಾಖಲೆಗಳನ್ನು ತಕ್ಷಣ ಅಳಿಸಬಹುದು.",
                  "कभी आधार OTP, PIN या बैंक पासवर्ड नहीं मांगता; अपलोड दस्तावेज़ तुरंत हटाए जा सकते हैं।"
                ),
              ].map((rule) => (
                <div
                  key={rule}
                  className="flex items-start gap-3 rounded-xl border border-slate-100 bg-slate-50 p-3.5"
                >
                  <Lock className="mt-0.5 h-4 w-4 shrink-0 text-teal-600" />
                  <span className="text-slate-700">{rule}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* 8. Call to Action */}
      <section className="mx-auto max-w-7xl px-4 pb-16 sm:px-6">
        <div className="gov-hero-gradient rounded-3xl px-8 py-12 text-center text-white shadow-lg">
          <h2 className="text-2xl font-bold sm:text-3xl">
            {tr(
              language,
              "Ready to Discover Schemes Tailored to Your Situation?",
              "ನಿಮಗೆ ಸೂಕ್ತವಾದ ಸರ್ಕಾರಿ ಸೇವೆಗಳು ಮತ್ತು ಯೋಜನೆಗಳನ್ನು ತಿಳಿಯಲು ಸಿದ್ಧರಿದ್ದೀರಾ?",
              "क्या आप अपनी आवश्यकता के अनुसार सरकारी योजनाएं और सेवाएं जानने के लिए तैयार हैं?"
            )}
          </h2>
          <p className="mx-auto mt-3 max-w-2xl text-sm text-slate-200">
            {tr(
              language,
              "Start with our AI Citizen Assistant, test the deterministic Eligibility Checker, or analyze your documents with OCR.",
              "ನಮ್ಮ AI ನಾಗರಿಕ ಸಹಾಯಕರೊಂದಿಗೆ ಪ್ರಾರಂಭಿಸಿ, ಅರ್ಹತೆ ಪರಿಶೀಲಿಸಿ ಅಥವಾ OCR ಮೂಲಕ ದಾಖಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
              "हमारे AI नागरिक सहायक से शुरू करें, पात्रता जांचें, या OCR से दस्तावेज़ों का विश्लेषण करें।"
            )}
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <Link to={user ? "/dashboard" : "/auth"}>
              <Button variant="secondary" size="lg">
                {tr(language, "Open Citizen Dashboard", "ನಾಗರಿಕ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್ ತೆರೆಯಿರಿ", "नागरिक डैशबोर्ड खोलें")}
              </Button>
            </Link>
            <Link to="/assistant">
              <Button
                variant="outline"
                size="lg"
                className="border-white/30 bg-white/10 text-white hover:bg-white/20"
              >
                {tr(language, "Try AI Citizen Assistant", "AI ನಾಗರಿಕ ಸಹಾಯಕವನ್ನು ಬಳಸಿ", "AI नागरिक सहायक आज़माएँ")}
              </Button>
            </Link>
          </div>
        </div>
      </section>

      {/* 9. Footer */}
      <footer className="border-t border-slate-200 bg-white py-8 text-xs text-slate-500">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 sm:flex-row sm:px-6">
          <div>
            <span className="font-bold text-[#0F2744]">{t(language, "brand")}</span> — {t(language, "taglineShort")}
          </div>
          <div className="flex gap-4">
            <Link to="/schemes" className="hover:text-[#0F2744]">{t(language, "navSchemes")}</Link>
            <Link to="/eligibility" className="hover:text-[#0F2744]">{t(language, "navEligibility")}</Link>
            <Link to="/inspector" className="hover:text-[#0F2744]">{t(language, "navInspector")}</Link>
            <Link to="/settings" className="hover:text-[#0F2744]">{t(language, "navSettings")}</Link>
          </div>
        </div>
      </footer>
    </div>
  );
};
