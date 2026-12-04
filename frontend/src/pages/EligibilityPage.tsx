import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { CheckCircle2, ExternalLink, HelpCircle, Scale, XCircle } from "lucide-react";
import { api } from "../api/client";
import { AppShell } from "../components/layout/AppShell";
import { Alert, Badge, Button, Card, CardContent, CardHeader, Input, Select } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { localizeCategory, localizeLevel, localizeSchemeDisplay } from "../i18n/schemeTranslations";
import { tr } from "../i18n/translations";
import { SchemeEligibilityResult, SchemeSummary } from "../types";

export const EligibilityPage: React.FC = () => {
  const { user, language } = useAuth();
  const [searchParams] = useSearchParams();
  const [schemes, setSchemes] = useState<SchemeSummary[]>([]);
  const [schemeId, setSchemeId] = useState(searchParams.get("scheme") || "");

  const [age, setAge] = useState<string>("20");
  const [stateName, setStateName] = useState("Karnataka");
  const [occupation, setOccupation] = useState("student");
  const [education, setEducation] = useState("engineering");
  const [annualIncome, setAnnualIncome] = useState<string>("150000");
  const [gender, setGender] = useState("");
  const [socialCategory, setSocialCategory] = useState("");
  const [areaType, setAreaType] = useState("");
  const [bplStatus, setBplStatus] = useState<string>("");
  const [ownsLand, setOwnsLand] = useState<string>("");
  const [ownsPucca, setOwnsPucca] = useState<string>("");
  const [hasLpg, setHasLpg] = useState<string>("");
  const [taxPayer, setTaxPayer] = useState<string>("false");
  const [class12Pct, setClass12Pct] = useState<string>("");

  const [results, setResults] = useState<SchemeEligibilityResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.get<SchemeSummary[]>("/api/schemes").then((res) => setSchemes(res.data)).catch(() => {});
    if (user) {
      api
        .get("/api/citizen/profile")
        .then((res) => {
          const p = res.data;
          if (p.age != null) setAge(String(p.age));
          if (p.state) setStateName(p.state);
          if (p.occupation) setOccupation(p.occupation);
          if (p.education) setEducation(p.education);
          if (p.annual_income != null) setAnnualIncome(String(p.annual_income));
          if (p.gender) setGender(p.gender);
          if (p.social_category) setSocialCategory(p.social_category);
          if (p.area_type) setAreaType(p.area_type);
        })
        .catch(() => {});
    }
  }, [user]);

  const toBool = (val: string): boolean | null =>
    val === "true" ? true : val === "false" ? false : null;

  const handleCheck = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await api.post<SchemeEligibilityResult[]>("/api/eligibility/check", {
        scheme_id: schemeId || null,
        profile: {
          age: age ? Number(age) : null,
          state: stateName || null,
          occupation: occupation || null,
          education: education || null,
          annual_income: annualIncome ? Number(annualIncome) : null,
          gender: gender || null,
          social_category: socialCategory || null,
          area_type: areaType || null,
          bpl_status: toBool(bplStatus),
          owns_cultivable_land: toBool(ownsLand),
          owns_pucca_house: toBool(ownsPucca),
          has_existing_lpg: toBool(hasLpg),
          is_income_tax_payer: toBool(taxPayer),
          class12_percentile: class12Pct ? Number(class12Pct) : null,
        },
      });
      setResults(res.data);
    } catch {
      setError(tr(language, "Failed to evaluate eligibility criteria.", "ಅರ್ಹತಾ ಮಾನದಂಡಗಳನ್ನು ಪರಿಶೀಲಿಸಲು ವಿಫಲವಾಗಿದೆ.", "पात्रता मानदंडों की जांच करने में विफल।"));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppShell>
      <div>
        <h1 className="text-2xl font-bold text-[#0F2744] flex items-center gap-2">
          <Scale className="h-6 w-6 text-teal-600" />
          {tr(language, "Deterministic Eligibility Checker", "ನಿಖರ ಅರ್ಹತೆ ಪರಿಶೀಲಕ", "नियम आधारित पात्रता जांच")}
        </h1>
        <p className="text-sm text-slate-600">
          {tr(
            language,
            "Rule-based evaluation comparing your details against published scheme conditions. Unprovided fields remain UNKNOWN — never inferred.",
            "ಪ್ರಕಟಿತ ಯೋಜನಾ ನಿಯಮಗಳೊಂದಿಗೆ ನಿಮ್ಮ ವಿವರಗಳನ್ನು ಹೋಲಿಸುತ್ತದೆ. ನೀಡದ ವಿವರಗಳನ್ನು ಎಂದಿಗೂ ಊಹಿಸುವುದಿಲ್ಲ.",
            "प्रकाशित योजना शर्तों के साथ आपके विवरण की तुलना करता है। अज्ञात जानकारी का अनुमान नहीं लगाया जाता।"
          )}
        </p>
      </div>

      <Card>
        <CardHeader className="font-bold text-[#0F2744]">
          {tr(language, "Citizen Eligibility Parameters", "ನಾಗರಿಕ ಅರ್ಹತಾ ವಿವರಗಳು", "नागरिक पात्रता विवरण")}
        </CardHeader>
        <CardContent>
          <form onSubmit={handleCheck} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                {tr(language, "Scheme Scope", "ಯೋಜನೆ ಆಯ್ಕೆ", "योजना चुनें")}
              </label>
              <Select value={schemeId} onChange={(e) => setSchemeId(e.target.value)}>
                <option value="">{tr(language, "Evaluate All Verified Schemes", "ಎಲ್ಲಾ ಪರಿಶೀಲಿತ ಯೋಜನೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ", "सभी सत्यापित योजनाओं की जांच करें")}</option>
                {schemes.map((s) => (
                  <option key={s.id} value={s.id}>
                    {localizeSchemeDisplay(s.id, language, s.name, s.benefits).name}
                  </option>
                ))}
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "State", "ರಾಜ್ಯ", "राज्य")}</label>
              <Input value={stateName} onChange={(e) => setStateName(e.target.value)} placeholder="e.g., Karnataka" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "Age", "ವಯಸ್ಸು", "आयु")}</label>
              <Input type="number" min={0} max={120} value={age} onChange={(e) => setAge(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "Annual Family Income (₹)", "ಕುಟುಂಬದ ವಾರ್ಷಿಕ ಆದಾಯ (₹)", "वार्षिक पारिवारिक आय (₹)")}</label>
              <Input type="number" min={0} value={annualIncome} onChange={(e) => setAnnualIncome(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "Occupation", "ವೃತ್ತಿ", "व्यवसाय")}</label>
              <Select value={occupation} onChange={(e) => setOccupation(e.target.value)}>
                <option value="">{tr(language, "Not specified", "ತಿಳಿಸಿಲ್ಲ", "निर्दिष्ट नहीं")}</option>
                <option value="student">{tr(language, "Student", "ವಿದ್ಯಾರ್ಥಿ", "छात्र")}</option>
                <option value="farmer">{tr(language, "Farmer", "ರೈತ", "किसान")}</option>
                <option value="unemployed">{tr(language, "Unemployed", "ನಿರುದ್ಯೋಗಿ", "बेरोज़गार")}</option>
                <option value="homemaker">{tr(language, "Homemaker", "ಗೃಹಿಣಿ", "गृहिणी")}</option>
                <option value="retired">{tr(language, "Retired / Senior Citizen", "ನಿವೃತ್ತ / ಹಿರಿಯ ನಾಗರಿಕ", "सेवानिवृत्त / वरिष्ठ नागरिक")}</option>
                <option value="worker">{tr(language, "Worker", "ಕಾರ್ಮಿಕ", "श्रमिक")}</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "Education", "ಶಿಕ್ಷಣ", "शिक्षा")}</label>
              <Select value={education} onChange={(e) => setEducation(e.target.value)}>
                <option value="">{tr(language, "Not specified", "ತಿಳಿಸಿಲ್ಲ", "निर्दिष्ट नहीं")}</option>
                <option value="engineering">{tr(language, "Engineering (B.E./B.Tech)", "ಇಂಜಿನಿಯರಿಂಗ್", "इंजीनियरिंग")}</option>
                <option value="undergraduate">{tr(language, "Undergraduate", "ಪದವಿಪೂರ್ವ / ಪದವಿ", "स्नातक छात्र")}</option>
                <option value="graduate">{tr(language, "Graduate", "ಪದವೀಧರ", "स्नातक")}</option>
                <option value="postgraduate">{tr(language, "Postgraduate", "ಸ್ನಾತಕೋತ್ತರ", "स्नातकोत्तर")}</option>
                <option value="diploma">{tr(language, "Diploma / Polytechnic", "ಡಿಪ್ಲೊಮಾ", "डिप्लोमा")}</option>
                <option value="12th">{tr(language, "12th / PUC", "12ನೇ / ಪಿಯುಸಿ", "12वीं / पीयूसी")}</option>
                <option value="10th">{tr(language, "10th / SSLC", "10ನೇ / ಎಸ್‌ಎಸ್‌ಎಲ್‌ಸಿ", "10वीं / एसएसएलसी")}</option>
                <option value="8th">{tr(language, "8th Pass", "8ನೇ ತರಗತಿ", "8वीं पास")}</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "Gender", "ಲಿಂಗ", "लिंग")}</label>
              <Select value={gender} onChange={(e) => setGender(e.target.value)}>
                <option value="">{tr(language, "Not specified", "ತಿಳಿಸಿಲ್ಲ", "निर्दिष्ट नहीं")}</option>
                <option value="female">{tr(language, "Female", "ಮಹಿಳೆ", "महिला")}</option>
                <option value="male">{tr(language, "Male", "ಪುರುಷ", "पुरुष")}</option>
                <option value="other">{tr(language, "Other", "ಇತರೆ", "अन्य")}</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "Social Category", "ಸಾಮಾಜಿಕ ಪ್ರವರ್ಗ", "सामाजिक श्रेणी")}</label>
              <Select value={socialCategory} onChange={(e) => setSocialCategory(e.target.value)}>
                <option value="">{tr(language, "Not specified", "ತಿಳಿಸಿಲ್ಲ", "निर्दिष्ट नहीं")}</option>
                <option value="General">General</option>
                <option value="OBC">OBC</option>
                <option value="SC">SC</option>
                <option value="ST">ST</option>
                <option value="Category-1">Category-1</option>
                <option value="2A">2A</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "Area Type", "ಪ್ರದೇಶ", "क्षेत्र प्रकार")}</label>
              <Select value={areaType} onChange={(e) => setAreaType(e.target.value)}>
                <option value="">{tr(language, "Not specified", "ತಿಳಿಸಿಲ್ಲ", "निर्दिष्ट नहीं")}</option>
                <option value="urban">{tr(language, "Urban", "ನಗರ", "शहरी")}</option>
                <option value="rural">{tr(language, "Rural", "ಗ್ರಾಮೀಣ", "ग्रामीण")}</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "BPL Household?", "BPL ಕುಟುಂಬವೇ?", "क्या BPL परिवार है?")}</label>
              <Select value={bplStatus} onChange={(e) => setBplStatus(e.target.value)}>
                <option value="">{tr(language, "Unknown", "ತಿಳಿದಿಲ್ಲ", "अज्ञात")}</option>
                <option value="true">{tr(language, "Yes (BPL)", "ಹೌದು (BPL)", "हाँ (BPL)")}</option>
                <option value="false">{tr(language, "No", "ಇಲ್ಲ", "नहीं")}</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "Owns Cultivable Land?", "ಕೃಷಿ ಭೂಮಿ ಹೊಂದಿದ್ದೀರಾ?", "क्या कृषि भूमि है?")}</label>
              <Select value={ownsLand} onChange={(e) => setOwnsLand(e.target.value)}>
                <option value="">{tr(language, "Unknown", "ತಿಳಿದಿಲ್ಲ", "अज्ञात")}</option>
                <option value="true">{tr(language, "Yes", "ಹೌದು", "हाँ")}</option>
                <option value="false">{tr(language, "No", "ಇಲ್ಲ", "नहीं")}</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "Owns Pucca House?", "ಪಕ್ಕಾ ಮನೆ ಇದೆಯೇ?", "क्या पक्का मकान है?")}</label>
              <Select value={ownsPucca} onChange={(e) => setOwnsPucca(e.target.value)}>
                <option value="">{tr(language, "Unknown", "ತಿಳಿದಿಲ್ಲ", "अज्ञात")}</option>
                <option value="false">{tr(language, "No Pucca House", "ಪಕ್ಕಾ ಮನೆ ಇಲ್ಲ", "पक्का मकान नहीं")}</option>
                <option value="true">{tr(language, "Yes", "ಹೌದು", "हाँ")}</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "Has Existing LPG?", "LPG ಗ್ಯಾಸ್ ಸಂಪರ್ಕ ಇದೆಯೇ?", "क्या पहले से LPG है?")}</label>
              <Select value={hasLpg} onChange={(e) => setHasLpg(e.target.value)}>
                <option value="">{tr(language, "Unknown", "ತಿಳಿದಿಲ್ಲ", "अज्ञात")}</option>
                <option value="false">{tr(language, "No Existing LPG", "LPG ಸಂಪರ್ಕ ಇಲ್ಲ", "LPG नहीं है")}</option>
                <option value="true">{tr(language, "Yes", "ಹೌದು", "हाँ")}</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "Income Tax Payer?", "ಆದಾಯ ತೆರಿಗೆ ಪಾವತಿದಾರರೇ?", "आयकर दाता?")}</label>
              <Select value={taxPayer} onChange={(e) => setTaxPayer(e.target.value)}>
                <option value="">{tr(language, "Unknown", "ತಿಳಿದಿಲ್ಲ", "अज्ञात")}</option>
                <option value="false">{tr(language, "No", "ಇಲ್ಲ", "नहीं")}</option>
                <option value="true">{tr(language, "Yes", "ಹೌದು", "हाँ")}</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "Class 12 Percentile (optional)", "12ನೇ ತರಗತಿ ಶೇಕಡಾವಾರು", "12वीं पर्सेंटाइल")}</label>
              <Input
                type="number"
                step="0.1"
                min={0}
                max={100}
                value={class12Pct}
                onChange={(e) => setClass12Pct(e.target.value)}
                placeholder="e.g., 85"
              />
            </div>

            <div className="sm:col-span-2 lg:col-span-4 flex justify-end">
              <Button type="submit" size="lg" disabled={loading}>
                {loading
                  ? tr(language, "Evaluating Rules...", "ನಿಯಮಗಳನ್ನು ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ...", "नियम जांचे जा रहे हैं...")
                  : tr(language, "Run Deterministic Eligibility Check", "ಅರ್ಹತೆ ಪರಿಶೀಲನೆ ನಡೆಸಿ", "पात्रता जाँच चलाएँ")}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {error && <Alert variant="danger">{error}</Alert>}

      {results.length > 0 && (
        <div className="space-y-4">
          {results.map((r) => {
            const loc = localizeSchemeDisplay(r.scheme_id, language, r.scheme_name, "");
            return (
              <Card key={r.scheme_id}>
                <CardContent className="space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h3 className="font-bold text-[#0F2744]">{loc.name}</h3>
                      <p className="text-xs text-slate-500">
                        {localizeLevel(r.government_level, language)} • {localizeCategory(r.category, language)} • {tr(language, "Verified", "ಪರಿಶೀಲಿತ", "सत्यापित")} {r.last_verified_at}
                      </p>
                    </div>
                    <Badge
                      variant={
                        r.overall_status === "PASS"
                          ? "success"
                          : r.overall_status === "FAIL"
                          ? "danger"
                          : "warning"
                      }
                    >
                      {r.overall_status}
                    </Badge>
                  </div>

                  <p className="text-sm text-slate-700">{r.explanation}</p>

                  <div className="grid gap-2 sm:grid-cols-3 text-xs">
                    <div className="rounded-xl bg-emerald-50/70 p-3">
                      <div className="font-bold text-emerald-800 flex items-center gap-1 mb-1">
                        <CheckCircle2 className="h-3.5 w-3.5" /> {tr(language, "Passed", "ಹೊಂದಿಕೆಯಾಗಿದೆ", "पूर्ण")} ({r.passed_conditions.length})
                      </div>
                      {r.passed_conditions.map((c, idx) => (
                        <div key={idx} className="text-emerald-900">• {c.description}</div>
                      ))}
                    </div>
                    <div className="rounded-xl bg-amber-50/70 p-3">
                      <div className="font-bold text-amber-800 flex items-center gap-1 mb-1">
                        <HelpCircle className="h-3.5 w-3.5" /> {tr(language, "Unknown", "ದೃಢೀಕರಿಸಿ", "अज्ञात")} ({r.unknown_conditions.length})
                      </div>
                      {r.unknown_conditions.map((c, idx) => (
                        <div key={idx} className="text-amber-900">• {c.field_name}: {c.description}</div>
                      ))}
                    </div>
                    <div className="rounded-xl bg-rose-50/70 p-3">
                      <div className="font-bold text-rose-800 flex items-center gap-1 mb-1">
                        <XCircle className="h-3.5 w-3.5" /> {tr(language, "Failed", "ಅನರ್ಹ", "असफल")} ({r.failed_conditions.length})
                      </div>
                      {r.failed_conditions.map((c, idx) => (
                        <div key={idx} className="text-rose-900">• {c.description}</div>
                      ))}
                    </div>
                  </div>

                  <div className="flex items-center justify-between text-[11px] text-slate-500 pt-1">
                    <span>{r.official_notice}</span>
                    <a
                      href={r.application_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 font-semibold text-teal-700 hover:underline"
                    >
                      {tr(language, "Official Portal", "ಅಧಿಕೃತ ಪೋರ್ಟಲ್", "आधिकारिक पोर्टल")} <ExternalLink className="h-3 w-3" />
                    </a>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </AppShell>
  );
};
