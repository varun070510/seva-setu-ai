import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { CheckCircle2, ExternalLink, HelpCircle, Scale, XCircle } from "lucide-react";
import { api } from "../api/client";
import { AppShell } from "../components/layout/AppShell";
import { Alert, Badge, Button, Card, CardContent, CardHeader, Input, Select } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { SchemeEligibilityResult, SchemeSummary } from "../types";

export const EligibilityPage: React.FC = () => {
  const { user } = useAuth();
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
      setError("Failed to evaluate eligibility criteria.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppShell>
      <div>
        <h1 className="text-2xl font-bold text-[#0F2744] flex items-center gap-2">
          <Scale className="h-6 w-6 text-teal-600" />
          Deterministic Eligibility Checker
        </h1>
        <p className="text-sm text-slate-600">
          Rule-based Python evaluation comparing your details against published scheme conditions. Unprovided fields remain UNKNOWN — never inferred.
        </p>
      </div>

      <Card>
        <CardHeader className="font-bold text-[#0F2744]">Citizen Eligibility Parameters</CardHeader>
        <CardContent>
          <form onSubmit={handleCheck} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-semibold text-slate-700">Scheme Scope</label>
              <Select value={schemeId} onChange={(e) => setSchemeId(e.target.value)}>
                <option value="">Evaluate All Verified Schemes</option>
                {schemes.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">State</label>
              <Input value={stateName} onChange={(e) => setStateName(e.target.value)} placeholder="e.g., Karnataka" />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Age</label>
              <Input type="number" min={0} max={120} value={age} onChange={(e) => setAge(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Annual Family Income (₹)</label>
              <Input type="number" min={0} value={annualIncome} onChange={(e) => setAnnualIncome(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Occupation</label>
              <Select value={occupation} onChange={(e) => setOccupation(e.target.value)}>
                <option value="">Not specified</option>
                <option value="student">Student</option>
                <option value="farmer">Farmer</option>
                <option value="unemployed">Unemployed</option>
                <option value="homemaker">Homemaker</option>
                <option value="retired">Retired / Senior Citizen</option>
                <option value="worker">Worker</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Education</label>
              <Select value={education} onChange={(e) => setEducation(e.target.value)}>
                <option value="">Not specified</option>
                <option value="engineering">Engineering (B.E./B.Tech)</option>
                <option value="undergraduate">Undergraduate</option>
                <option value="graduate">Graduate (B.Sc/B.A/B.Com)</option>
                <option value="postgraduate">Postgraduate</option>
                <option value="diploma">Diploma / Polytechnic</option>
                <option value="12th">12th / PUC</option>
                <option value="10th">10th / SSLC</option>
                <option value="8th">8th Pass</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Gender</label>
              <Select value={gender} onChange={(e) => setGender(e.target.value)}>
                <option value="">Not specified</option>
                <option value="female">Female</option>
                <option value="male">Male</option>
                <option value="other">Other</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Social Category</label>
              <Select value={socialCategory} onChange={(e) => setSocialCategory(e.target.value)}>
                <option value="">Not specified</option>
                <option value="General">General</option>
                <option value="OBC">OBC</option>
                <option value="SC">SC</option>
                <option value="ST">ST</option>
                <option value="Category-1">Category-1</option>
                <option value="2A">2A</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Area Type</label>
              <Select value={areaType} onChange={(e) => setAreaType(e.target.value)}>
                <option value="">Not specified</option>
                <option value="urban">Urban</option>
                <option value="rural">Rural</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">BPL Household?</label>
              <Select value={bplStatus} onChange={(e) => setBplStatus(e.target.value)}>
                <option value="">Unknown</option>
                <option value="true">Yes (BPL)</option>
                <option value="false">No</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Owns Cultivable Land?</label>
              <Select value={ownsLand} onChange={(e) => setOwnsLand(e.target.value)}>
                <option value="">Unknown</option>
                <option value="true">Yes</option>
                <option value="false">No</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Owns Pucca House?</label>
              <Select value={ownsPucca} onChange={(e) => setOwnsPucca(e.target.value)}>
                <option value="">Unknown</option>
                <option value="false">No Pucca House</option>
                <option value="true">Yes</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Has Existing LPG?</label>
              <Select value={hasLpg} onChange={(e) => setHasLpg(e.target.value)}>
                <option value="">Unknown</option>
                <option value="false">No Existing LPG</option>
                <option value="true">Yes</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Income Tax Payer?</label>
              <Select value={taxPayer} onChange={(e) => setTaxPayer(e.target.value)}>
                <option value="">Unknown</option>
                <option value="false">No</option>
                <option value="true">Yes</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Class 12 Percentile (optional)</label>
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
                {loading ? "Evaluating Rules..." : "Run Deterministic Eligibility Check"}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {error && <Alert variant="danger">{error}</Alert>}

      {results.length > 0 && (
        <div className="space-y-4">
          {results.map((r) => (
            <Card key={r.scheme_id}>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="font-bold text-[#0F2744]">{r.scheme_name}</h3>
                    <p className="text-xs text-slate-500">
                      {r.government_level} • {r.category} • Verified {r.last_verified_at}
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
                      <CheckCircle2 className="h-3.5 w-3.5" /> Passed ({r.passed_conditions.length})
                    </div>
                    {r.passed_conditions.map((c, idx) => (
                      <div key={idx} className="text-emerald-900">• {c.description}</div>
                    ))}
                  </div>
                  <div className="rounded-xl bg-amber-50/70 p-3">
                    <div className="font-bold text-amber-800 flex items-center gap-1 mb-1">
                      <HelpCircle className="h-3.5 w-3.5" /> Unknown ({r.unknown_conditions.length})
                    </div>
                    {r.unknown_conditions.map((c, idx) => (
                      <div key={idx} className="text-amber-900">• {c.field_name}: {c.description}</div>
                    ))}
                  </div>
                  <div className="rounded-xl bg-rose-50/70 p-3">
                    <div className="font-bold text-rose-800 flex items-center gap-1 mb-1">
                      <XCircle className="h-3.5 w-3.5" /> Failed ({r.failed_conditions.length})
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
                    Official Portal <ExternalLink className="h-3 w-3" />
                  </a>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </AppShell>
  );
};
