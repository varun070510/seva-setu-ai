import React, { useEffect, useState } from "react";
import {
  Building2,
  CheckCircle2,
  ExternalLink,
  Globe2,
  KeyRound,
  Landmark,
  Search,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { api } from "../api/client";
import { AppShell } from "../components/layout/AppShell";
import { Alert, Badge, Button, Card, CardContent, CardHeader, Input, Select } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { localizeLevel } from "../i18n/schemeTranslations";
import { tr } from "../i18n/translations";
import {
  ApiAdapterEntry,
  ConnectedPortalItem,
  ConsentItem,
  JurisdictionItem,
} from "../types";

export const PortalsPage: React.FC = () => {
  const { user, language } = useAuth();
  const [tab, setTab] = useState<"portals" | "jurisdictions" | "adapters">("portals");

  const [portals, setPortals] = useState<ConnectedPortalItem[]>([]);
  const [jurisdictions, setJurisdictions] = useState<JurisdictionItem[]>([]);
  const [adapters, setAdapters] = useState<ApiAdapterEntry[]>([]);
  const [consents, setConsents] = useState<ConsentItem[]>([]);

  const [query, setQuery] = useState("");
  const [domainFilter, setDomainFilter] = useState("All");
  const [jurTypeFilter, setJurTypeFilter] = useState("All");
  const [consentProvider, setConsentProvider] = useState("DigiLocker (NeGD / MeitY)");
  const [consentScope, setConsentScope] = useState("Read citizen-selected certificates with explicit consent");
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadPortals = async (searchText?: string) => {
    try {
      const res = await api.get<ConnectedPortalItem[]>("/api/sources", {
        params: {
          q: (searchText ?? query).trim() || undefined,
          domain_agent: domainFilter !== "All" ? domainFilter : undefined,
        },
      });
      setPortals(res.data);
    } catch {
      setError(tr(language, "Could not load government portal sources.", "ಸರ್ಕಾರಿ ಪೋರ್ಟಲ್ ಮೂಲಗಳನ್ನು ಲೋಡ್ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.", "सरकारी पोर्टल स्रोत लोड नहीं हो सके।"));
    }
  };

  useEffect(() => {
    loadPortals();
    api.get<JurisdictionItem[]>("/api/jurisdictions").then((r) => setJurisdictions(r.data)).catch(() => {});
    api.get<ApiAdapterEntry[]>("/api/gateway/adapters").then((r) => setAdapters(r.data)).catch(() => {});
    if (user) {
      api.get<ConsentItem[]>("/api/consent").then((r) => setConsents(r.data)).catch(() => {});
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [domainFilter, user]);

  const handleGrantConsent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) return;
    setMsg(null);
    setError(null);
    try {
      await api.post("/api/consent", {
        provider_name: consentProvider,
        scope: consentScope,
      });
      const res = await api.get<ConsentItem[]>("/api/consent");
      setConsents(res.data);
      setMsg(tr(language, "Consent recorded for connected government integration.", "ಸರ್ಕಾರಿ ಏಕೀಕರಣಕ್ಕೆ ಒಪ್ಪಿಗೆ ದಾಖಲಾಗಿದೆ.", "सरकारी एकीकरण हेतु सहमति दर्ज हो गई।"));
    } catch {
      setError(tr(language, "Failed to record consent.", "ಒಪ್ಪಿಗೆ ದಾಖಲಿಸಲು ವಿಫಲವಾಗಿದೆ.", "सहमति दर्ज करने में विफल।"));
    }
  };

  const handleRevokeConsent = async (id: string) => {
    try {
      await api.delete(`/api/consent/${id}`);
      const res = await api.get<ConsentItem[]>("/api/consent");
      setConsents(res.data);
    } catch {
      setError(tr(language, "Failed to revoke consent.", "ಒಪ್ಪಿಗೆ ಹಿಂಪಡೆಯಲು ವಿಫಲವಾಗಿದೆ.", "सहमति रद्द करने में विफल।"));
    }
  };

  const filteredJurisdictions = jurisdictions.filter(
    (j) => jurTypeFilter === "All" || j.jurisdiction_type === jurTypeFilter
  );

  return (
    <AppShell>
      <div>
        <h1 className="text-2xl font-bold text-[#0F2744] flex items-center gap-2">
          <Landmark className="h-6 w-6 text-teal-600" />
          {tr(language, "Government Portals, 36 Jurisdictions & API Gateway", "ಸರ್ಕಾರಿ ಪೋರ್ಟಲ್‌ಗಳು, ರಾಜ್ಯಗಳು ಮತ್ತು API ಗೇಟ್‌ವೇ", "सरकारी पोर्टल, 36 राज्य/केंद्र शासित प्रदेश व API गेटवे")}
        </h1>
        <p className="text-sm text-slate-600">
          {tr(
            language,
            "Shared Government Integration Gateway connecting myScheme, UMANG, API Setu, DigiLocker, BHASHINI, and all 28 States & 8 UTs.",
            "myScheme, UMANG, API Setu, DigiLocker, BHASHINI ಹಾಗೂ ಎಲ್ಲಾ 28 ರಾಜ್ಯಗಳು ಮತ್ತು 8 ಕೇಂದ್ರಾಡಳಿತ ಪ್ರದೇಶಗಳನ್ನು ಸಂಪರ್ಕಿಸುವ ಗೇಟ್‌ವೇ.",
            "myScheme, UMANG, API Setu, DigiLocker, BHASHINI तथा सभी 28 राज्यों और 8 केंद्र शासित प्रदेशों को जोड़ने वाला एकीकृत गेटवे।"
          )}
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {[
          {
            id: "portals",
            label: `${tr(language, "Official Portals & Ministries", "ಅಧಿಕೃತ ಪೋರ್ಟಲ್‌ಗಳು ಮತ್ತು ಸಚಿವಾಲಯಗಳು", "आधिकारिक पोर्टल व मंत्रालय")} (${portals.length})`,
            icon: Building2,
          },
          {
            id: "jurisdictions",
            label: `${tr(language, "28 States & 8 UTs", "28 ರಾಜ್ಯಗಳು ಮತ್ತು 8 UT ಗಳು", "28 राज्य व 8 केंद्र शासित प्रदेश")} (${jurisdictions.length})`,
            icon: Globe2,
          },
          {
            id: "adapters",
            label: `${tr(language, "API Gateway Registry", "API ಗೇಟ್‌ವೇ ಪಟ್ಟಿ", "API गेटवे रजिस्ट्री")} (${adapters.length})`,
            icon: KeyRound,
          },
        ].map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id as any)}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold transition-all ${
              tab === id
                ? "bg-[#0F2744] text-white shadow-sm"
                : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
            }`}
          >
            <Icon className="h-4 w-4" />
            {label}
          </button>
        ))}
      </div>

      {msg && <Alert variant="success">{msg}</Alert>}
      {error && <Alert variant="danger">{error}</Alert>}

      {tab === "portals" && (
        <div className="space-y-4">
          <Card>
            <CardContent>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  loadPortals(query);
                }}
                className="grid gap-3 md:grid-cols-12"
              >
                <div className="md:col-span-6 relative">
                  <Search className="absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
                  <Input
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    placeholder={tr(
                      language,
                      "Search portals (e.g., Nadakacheri, Income Certificate, Passport, e-Shram)...",
                      "ಪೋರ್ಟಲ್‌ಗಳನ್ನು ಹುಡುಕಿ (ಉದಾ: ನಾಡಕಚೇರಿ, ಆದಾಯ ಪ್ರಮಾಣಪತ್ರ, ಪಾಸ್‌ಪೋರ್ಟ್)...",
                      "पोर्टल खोजें (उदा: नादकचेरी, आय प्रमाण पत्र, पासपोर्ट)..."
                    )}
                    className="pl-10"
                  />
                </div>
                <div className="md:col-span-4">
                  <Select value={domainFilter} onChange={(e) => setDomainFilter(e.target.value)}>
                    <option value="All">{tr(language, "All Domain Agents", "ಎಲ್ಲಾ ವಿಭಾಗಗಳು", "सभी विभाग एजेंट")}</option>
                    <option value="Citizen Services">{tr(language, "Citizen Services", "ನಾಗರಿಕ ಸೇವೆಗಳು", "नागरिक सेवाएँ")}</option>
                    <option value="Education">{tr(language, "Education", "ಶಿಕ್ಷಣ", "शिक्षा")}</option>
                    <option value="Agriculture">{tr(language, "Agriculture", "ಕೃಷಿ", "कृषि")}</option>
                    <option value="Employment">{tr(language, "Employment & Enterprise", "ಉದ್ಯೋಗ ಮತ್ತು ಉದ್ಯಮ", "रोजगार व उद्यम")}</option>
                    <option value="Healthcare">{tr(language, "Healthcare", "ಆರೋಗ್ಯ", "स्वास्थ्य")}</option>
                    <option value="Social Welfare">{tr(language, "Social Welfare", "ಸಾಮಾಜಿಕ ಕಲ್ಯಾಣ", "सामाजिक कल्याण")}</option>
                  </Select>
                </div>
                <div className="md:col-span-2">
                  <Button type="submit" className="w-full">{tr(language, "Search", "ಹುಡುಕಿ", "खोजें")}</Button>
                </div>
              </form>
            </CardContent>
          </Card>

          <div className="grid gap-4 md:grid-cols-2">
            {portals.map((p) => (
              <Card key={p.id}>
                <CardContent className="space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex gap-1.5">
                      <Badge variant={p.government_level === "Central" ? "info" : "teal"}>
                        {localizeLevel(p.government_level, language)}
                      </Badge>
                      <Badge variant="default">{p.domain_agent}</Badge>
                    </div>
                    <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-700">
                      <CheckCircle2 className="h-3.5 w-3.5" /> {p.source_status} ({p.last_verified_at})
                    </span>
                  </div>
                  <h3 className="font-bold text-sm text-[#0F2744]">{p.name}</h3>
                  <p className="text-xs font-medium text-slate-500">{p.department}</p>
                  <p className="text-xs text-slate-700">{p.description}</p>
                  {p.procedure_steps && (
                    <div className="rounded-lg bg-slate-50 p-2.5 text-xs text-slate-600">
                      <span className="font-semibold text-[#0F2744]">
                        {tr(language, "Guidance", "ಮಾರ್ಗದರ್ಶನ", "मार्गदर्शन")}:{" "}
                      </span>
                      {p.procedure_steps}
                    </div>
                  )}
                  <div className="flex items-center justify-between border-t border-slate-100 pt-2 text-xs">
                    <span className="text-slate-500">{p.integration_mode}</span>
                    <a
                      href={p.official_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 font-semibold text-teal-700 hover:underline"
                    >
                      {tr(language, "Open Official Portal", "ಅಧಿಕೃತ ಪೋರ್ಟಲ್ ತೆರೆಯಿರಿ", "आधिकारिक पोर्टल खोलें")} <ExternalLink className="h-3 w-3" />
                    </a>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}

      {tab === "jurisdictions" && (
        <div className="space-y-4">
          <div className="flex flex-wrap gap-2">
            {[
              { val: "All", label: tr(language, "All", "ಎಲ್ಲಾ", "सभी") },
              { val: "Central", label: tr(language, "Central", "ಕೇಂದ್ರ", "केंद्र") },
              { val: "State", label: tr(language, "State", "ರಾಜ್ಯ", "राज्य") },
              { val: "Union Territory", label: tr(language, "Union Territory", "ಕೇಂದ್ರಾಡಳಿತ ಪ್ರದೇಶ", "केंद्र शासित प्रदेश") },
            ].map((jt) => (
              <button
                key={jt.val}
                type="button"
                onClick={() => setJurTypeFilter(jt.val)}
                className={`rounded-full px-3 py-1 text-xs font-semibold ${
                  jurTypeFilter === jt.val
                    ? "bg-[#0F2744] text-white"
                    : "border border-slate-200 bg-white text-slate-600"
                }`}
              >
                {jt.label}
              </button>
            ))}
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {filteredJurisdictions.map((j) => (
              <Card key={j.code}>
                <CardContent className="space-y-2.5">
                  <div className="flex items-center justify-between">
                    <Badge variant="info">{j.code}</Badge>
                    <Badge variant={j.jurisdiction_type === "State" ? "teal" : "default"}>
                      {j.jurisdiction_type}
                    </Badge>
                  </div>
                  <h3 className="font-bold text-[#0F2744]">{j.name}</h3>
                  <div className="space-y-1 text-xs">
                    <div>
                      <a
                        href={j.main_portal_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 font-semibold text-teal-700 hover:underline"
                      >
                        {tr(language, "Main Portal", "ಮುಖ್ಯ ಪೋರ್ಟಲ್", "मुख्य पोर्टल")} <ExternalLink className="h-3 w-3" />
                      </a>
                    </div>
                    {j.portal_directory.slice(0, 4).map((dir, i) => (
                      <div key={i}>
                        <a
                          href={dir.url}
                          target="_blank"
                          rel="noreferrer"
                          className="text-slate-600 hover:underline"
                        >
                          • {dir.name}
                        </a>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}

      {tab === "adapters" && (
        <div className="space-y-6">
          <div className="grid gap-4 md:grid-cols-2">
            {adapters.map((a) => (
              <Card key={a.id}>
                <CardContent className="space-y-2.5 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold text-sm text-[#0F2744]">{a.provider_name}</span>
                    <Badge variant={a.runtime_configured ? "success" : "warning"}>
                      {a.runtime_configured
                        ? tr(language, "Credentials Configured", "ಕಾನ್ಫಿಗರ್ ಆಗಿದೆ", "कॉन्फ़िगर किया गया")
                        : a.access_status}
                    </Badge>
                  </div>
                  <div className="font-semibold text-blue-700">{a.api_name}</div>
                  <p className="text-slate-600">{a.data_categories}</p>
                  <div className="rounded-lg bg-slate-50 p-2.5 space-y-1 text-slate-600">
                    <div><span className="font-semibold">{tr(language, "Auth", "ದೃಢೀಕರಣ", "प्रमाणीकरण")}:</span> {a.auth_type}</div>
                    <div><span className="font-semibold">{tr(language, "Purpose", "ಉದ್ದೇಶ", "उद्देश्य")}:</span> {a.permitted_purpose}</div>
                    <div><span className="font-semibold">{tr(language, "Rate Limit", "ಮಿತಿ", "दर सीमा")}:</span> {a.rate_limit}</div>
                  </div>
                  <div className="flex items-center justify-between pt-1">
                    <span className="text-slate-500">{tr(language, "Checked", "ಪರಿಶೀಲಿತ", "जांचा गया")}: {a.last_checked_at}</span>
                    <a
                      href={a.official_documentation_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 font-semibold text-teal-700 hover:underline"
                    >
                      {tr(language, "API Docs", "API ದಾಖಲೆ", "API दस्तावेज़")} <ExternalLink className="h-3 w-3" />
                    </a>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>

          {user && (
            <Card>
              <CardHeader className="font-bold text-[#0F2744] flex items-center gap-2">
                <ShieldCheck className="h-4 w-4 text-teal-600" />
                {tr(language, "Citizen API Integration Consent Records", "ನಾಗರಿಕ API ಸಮ್ಮತಿ ದಾಖಲೆಗಳು", "नागरिक API सहमति रिकॉर्ड")}
              </CardHeader>
              <CardContent className="space-y-4">
                <form onSubmit={handleGrantConsent} className="grid gap-3 sm:grid-cols-3">
                  <Select value={consentProvider} onChange={(e) => setConsentProvider(e.target.value)}>
                    <option value="DigiLocker (NeGD / MeitY)">DigiLocker (NeGD / MeitY)</option>
                    <option value="BHASHINI (Digital India)">BHASHINI (Digital India)</option>
                    <option value="API Setu (NeGD / MeitY)">API Setu (NeGD / MeitY)</option>
                  </Select>
                  <Input
                    value={consentScope}
                    onChange={(e) => setConsentScope(e.target.value)}
                    placeholder={tr(language, "Consent scope...", "ಸಮ್ಮತಿ ವ್ಯಾಪ್ತಿ...", "सहमति दायरा...")}
                  />
                  <Button type="submit">{tr(language, "Grant Explicit Consent", "ಒಪ್ಪಿಗೆ ನೀಡಿ", "स्पष्ट सहमति दें")}</Button>
                </form>

                {consents.length > 0 && (
                  <div className="space-y-2 text-xs">
                    {consents.map((c) => (
                      <div
                        key={c.id}
                        className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 p-3"
                      >
                        <div>
                          <span className="font-bold text-[#0F2744]">{c.provider_name}</span> —{" "}
                          <span className="text-slate-600">{c.scope}</span>
                        </div>
                        <div className="flex items-center gap-2">
                          <Badge variant={c.status === "granted" ? "success" : "danger"}>
                            {c.status}
                          </Badge>
                          {c.status === "granted" && (
                            <button
                              type="button"
                              onClick={() => handleRevokeConsent(c.id)}
                              className="rounded-lg p-1 text-rose-600 hover:bg-rose-50"
                              title={tr(language, "Revoke consent", "ಒಪ್ಪಿಗೆ ಹಿಂಪಡೆಯಿರಿ", "सहमति रद्द करें")}
                            >
                              <Trash2 className="h-4 w-4" />
                            </button>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          )}
        </div>
      )}
    </AppShell>
  );
};
