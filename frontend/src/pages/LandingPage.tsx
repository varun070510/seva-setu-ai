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
import { t } from "../i18n/translations";
import { SupportedLanguage } from "../types";
import { Badge, Button, Card, CardContent } from "../components/ui/primitives";

const SERVICE_CATEGORIES = [
  { name: "Education", desc: "Central & State scholarships for degree, engineering & diploma students.", icon: BookOpenCheck },
  { name: "Agriculture", desc: "Direct farmer income support, crop insurance, and subsidized KCC credit.", icon: Sprout },
  { name: "Employment & Skills", desc: "PMKVY 4.0 training, NAPS apprenticeships, PMEGP & Yuva Nidhi.", icon: Briefcase },
  { name: "Healthcare", desc: "Ayushman Bharat PM-JAY cashless hospitalization & 70+ senior cover.", icon: HeartPulse },
  { name: "Housing", desc: "PMAY-Urban & PMAY-Gramin support for pucca housing construction.", icon: Home },
  { name: "Women & Child", desc: "Ujjwala LPG, PMMVY maternity benefits, and Gruha Lakshmi assistance.", icon: Users },
  { name: "Financial & Social Welfare", desc: "IGNOAPS old-age pensions, Rashtriya Vayoshri aids & Atal Pension.", icon: Wallet },
  { name: "Skill Development", desc: "Industry-aligned NSQF training and certification portals.", icon: Layers },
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
                GovTech AI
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
                <Link to={user ? "/assistant" : "/auth"}>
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
                    Example Citizen Request
                  </span>
                  <Badge variant="teal">6-Agent Pipeline</Badge>
                </div>
                <p className="mb-5 rounded-xl bg-slate-950/40 p-3.5 text-sm italic text-slate-100">
                  "I am a 20-year-old engineering student from Karnataka. My family's annual income is ₹1.5 lakh. I need financial assistance for my education."
                </p>
                <div className="space-y-2.5 text-xs">
                  {[
                    ["1. Intent Agent", "Extracts Age=20, State=Karnataka, Income=₹1.5L, Course=Engineering"],
                    ["2. Discovery Agent", "Queries Qdrant RAG for Central & Karnataka schemes"],
                    ["3. Eligibility Agent", "Runs deterministic Python rule checks (PASS / FAIL / UNKNOWN)"],
                    ["4. Document Agent", "Builds personalized checklist + Nadakacheri/NSP sources"],
                    ["5. Verification Agent", "Verifies official .gov.in/.nic.in citations & dates"],
                    ["6. Guidance Agent", "Outputs verified roadmap with official portal links"],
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
          <Badge variant="info">Platform Introduction</Badge>
          <h2 className="text-2xl font-bold text-[#0F2744] sm:text-3xl">
            Situation-First Public Service Navigation
          </h2>
          <p className="text-slate-600">
            Citizens shouldn't have to memorize ministry names, scholarship portals, or complex eligibility circulars. SEVA SETU AI translates real-life needs into verified, step-by-step action plans backed by Qdrant Retrieval-Augmented Generation and deterministic rule evaluation.
          </p>
        </div>
      </section>

      {/* 3. How It Works */}
      <section className="border-y border-slate-200/80 bg-white py-16">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="mb-10 text-center">
            <Badge variant="teal">How It Works</Badge>
            <h2 className="mt-2 text-2xl font-bold text-[#0F2744] sm:text-3xl">
              LangGraph Supervisor Orchestration
            </h2>
          </div>
          <div className="grid gap-5 md:grid-cols-3">
            {[
              {
                step: "Step 01",
                title: "Describe Your Situation",
                desc: "Share your age, state, education, occupation, or family situation in English, Kannada, or Hindi.",
              },
              {
                step: "Step 02",
                title: "Six-Agent Verification",
                desc: "LangGraph routes structured state across Intent, Qdrant Discovery, Deterministic Eligibility, Document, Verification, and Guidance agents.",
              },
              {
                step: "Step 03",
                title: "Prepare Docs & Apply Officially",
                desc: "Verify document completeness with OCR, track citizen-confirmed progress, and apply directly on official .gov.in portals.",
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
            <Badge variant="info">AI Capabilities</Badge>
            <h2 className="mt-2 text-2xl font-bold text-[#0F2744] sm:text-3xl">
              Built for Grounded Accuracy & Full Traceability
            </h2>
          </div>
          <Link to="/inspector">
            <Button variant="outline" size="sm">
              <Activity className="h-4 w-4 text-teal-600" />
              Open Agent Inspector
            </Button>
          </Link>
        </div>
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-4">
          {[
            {
              icon: Cpu,
              title: "6-Agent LangGraph",
              desc: "Conditional routing handles missing citizen context instead of guessing answers.",
            },
            {
              icon: CheckCircle2,
              title: "Deterministic Rules",
              desc: "Python rule engine evaluates income, age, state, and occupation with PASS / FAIL / UNKNOWN.",
            },
            {
              icon: FileCheck2,
              title: "Document OCR",
              desc: "Extract fields from PDF, PNG, JPG documents and check scheme readiness with instant delete control.",
            },
            {
              icon: Activity,
              title: "Agent Inspector Mode",
              desc: "Inspect real step timings, structured payloads, source citations, and verification warnings.",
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

      {/* 5. Citizen Benefits & 6. Supported Service Categories */}
      <section className="border-y border-slate-200/80 bg-white py-16">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="mb-10 text-center">
            <Badge variant="teal">Citizen Benefits & Service Categories</Badge>
            <h2 className="mt-2 text-2xl font-bold text-[#0F2744] sm:text-3xl">
              Unified Access Across 9 Citizen Welfare Domains
            </h2>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {SERVICE_CATEGORIES.map(({ name, desc, icon: Icon }) => (
              <Link
                key={name}
                to={`/schemes?category=${encodeURIComponent(name.split(" ")[0])}`}
                className="group rounded-2xl border border-slate-200 bg-slate-50/60 p-5 transition-all hover:border-teal-400 hover:bg-white hover:shadow-md"
              >
                <Icon className="mb-3 h-6 w-6 text-teal-600 transition-transform group-hover:scale-110" />
                <h3 className="font-bold text-[#0F2744]">{name}</h3>
                <p className="mt-1 text-xs text-slate-600">{desc}</p>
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
              <Badge variant="success">Trust & Transparency Commitments</Badge>
              <h2 className="text-2xl font-bold text-[#0F2744] sm:text-3xl">
                Strict Guardrails Against Hallucinations & Overclaiming
              </h2>
              <p className="text-sm text-slate-600">
                Every recommendation on SEVA SETU AI is checked by our Verification Agent for supporting official portal references and verification dates.
              </p>
            </div>
            <div className="grid gap-3 text-sm">
              {[
                "Never fabricates government schemes, application URLs, or official deadlines.",
                "Never infers missing personal eligibility attributes — missing rules are marked UNKNOWN.",
                "Never claims OCR authenticates documents or simulates live government approval status.",
                "No Aadhaar numbers or bank details required; uploaded documents can be purged immediately.",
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
            Ready to Discover Schemes Tailored to Your Situation?
          </h2>
          <p className="mx-auto mt-3 max-w-2xl text-sm text-slate-200">
            Start with our AI Citizen Assistant, test the deterministic Eligibility Checker, or inspect live multi-agent orchestration traces.
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <Link to={user ? "/dashboard" : "/auth"}>
              <Button variant="secondary" size="lg">
                Open Citizen Dashboard
              </Button>
            </Link>
            <Link to="/assistant">
              <Button
                variant="outline"
                size="lg"
                className="border-white/30 bg-white/10 text-white hover:bg-white/20"
              >
                Try AI Citizen Assistant
              </Button>
            </Link>
          </div>
        </div>
      </section>

      {/* 9. Footer */}
      <footer className="border-t border-slate-200 bg-white py-8 text-xs text-slate-500">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 sm:flex-row sm:px-6">
          <div>
            <span className="font-bold text-[#0F2744]">SEVA SETU AI</span> — One Citizen. Every Service. One Intelligent Platform.
          </div>
          <div className="flex gap-4">
            <Link to="/schemes" className="hover:text-[#0F2744]">Schemes</Link>
            <Link to="/eligibility" className="hover:text-[#0F2744]">Eligibility</Link>
            <Link to="/inspector" className="hover:text-[#0F2744]">Agent Inspector</Link>
            <Link to="/settings" className="hover:text-[#0F2744]">Privacy & Settings</Link>
          </div>
        </div>
      </footer>
    </div>
  );
};
