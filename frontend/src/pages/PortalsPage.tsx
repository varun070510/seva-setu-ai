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
import {
  ApiAdapterEntry,
  ConnectedPortalItem,
  ConsentItem,
  JurisdictionItem,
} from "../types";

export const PortalsPage: React.FC = () => {
  const { user } = useAuth();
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
      setError("Could not load government portal sources.");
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
      setMsg("Consent recorded for connected government integration.");
    } catch {
      setError("Failed to record consent.");
    }
  };

  const handleRevokeConsent = async (id: string) => {
    try {
      await api.delete(`/api/consent/${id}`);
      const res = await api.get<ConsentItem[]>("/api/consent");
      setConsents(res.data);
    } catch {
      setError("Failed to revoke consent.");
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
          Government Portals, 36 Jurisdictions & API Gateway
        </h1>
        <p className="text-sm text-slate-600">
          Shared Government Integration Gateway connecting National DPI platforms (myScheme, UMANG, API Setu, DigiLocker, BHASHINI, IGOD, data.gov.in), Central Ministries, and all 28 States & 8 Union Territories.
        </p>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2">
        {[
          { id: "portals", label: `Official Portals & Ministries (${portals.length})`, icon: Building2 },
          { id: "jurisdictions", label: `28 States & 8 UTs (${jurisdictions.length})`, icon: Globe2 },
          { id: "adapters", label: `API Gateway Registry (${adapters.length})`, icon: KeyRound },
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
                    placeholder="Search government portals (e.g., Nadakacheri, Income Certificate, Passport, e-Shram, Udyam)..."
                    className="pl-10"
                  />
                </div>
                <div className="md:col-span-4">
                  <Select value={domainFilter} onChange={(e) => setDomainFilter(e.target.value)}>
                    <option value="All">All Domain Agents</option>
                    <option value="Citizen Services">Citizen Services Agent</option>
                    <option value="Education">Education Agent</option>
                    <option value="Agriculture">Agriculture Agent</option>
                    <option value="Employment">Employment & Enterprise Agent</option>
                    <option value="Healthcare">Healthcare Agent</option>
                    <option value="Social Welfare">Social Welfare Agent</option>
                  </Select>
                </div>
                <div className="md:col-span-2">
                  <Button type="submit" className="w-full">Search</Button>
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
                        {p.government_level}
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
                      <span className="font-semibold text-[#0F2744]">Guidance: </span>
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
                      Open Official Portal <ExternalLink className="h-3 w-3" />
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
            {["All", "Central", "State", "Union Territory"].map((jt) => (
              <button
                key={jt}
                type="button"
                onClick={() => setJurTypeFilter(jt)}
                className={`rounded-full px-3 py-1 text-xs font-semibold ${
                  jurTypeFilter === jt
                    ? "bg-[#0F2744] text-white"
                    : "border border-slate-200 bg-white text-slate-600"
                }`}
              >
                {jt}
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
                        Main Portal <ExternalLink className="h-3 w-3" />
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
                      {a.runtime_configured ? "Credentials Configured" : a.access_status}
                    </Badge>
                  </div>
                  <div className="font-semibold text-blue-700">{a.api_name}</div>
                  <p className="text-slate-600">{a.data_categories}</p>
                  <div className="rounded-lg bg-slate-50 p-2.5 space-y-1 text-slate-600">
                    <div><span className="font-semibold">Auth:</span> {a.auth_type}</div>
                    <div><span className="font-semibold">Purpose:</span> {a.permitted_purpose}</div>
                    <div><span className="font-semibold">Rate Limit:</span> {a.rate_limit}</div>
                  </div>
                  <div className="flex items-center justify-between pt-1">
                    <span className="text-slate-500">Checked: {a.last_checked_at}</span>
                    <a
                      href={a.official_documentation_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 font-semibold text-teal-700 hover:underline"
                    >
                      API Docs <ExternalLink className="h-3 w-3" />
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
                Citizen API Integration Consent Records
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
                    placeholder="Consent scope..."
                  />
                  <Button type="submit">Grant Explicit Consent</Button>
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
                              title="Revoke consent"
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
