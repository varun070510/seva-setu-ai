import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  BookmarkCheck,
  Bot,
  CalendarClock,
  CheckCircle2,
  ClipboardList,
  ExternalLink,
  FileText,
  Sparkles,
  UserCheck,
} from "lucide-react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api/client";
import { AppShell } from "../components/layout/AppShell";
import { Alert, Badge, Button, Card, CardContent, CardHeader } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { t } from "../i18n/translations";

interface DashboardData {
  user: { id: string; name: string; email: string; preferred_language: string };
  profile: Record<string, any>;
  recommended_schemes: Array<Record<string, any>>;
  saved_schemes: Array<Record<string, any>>;
  document_checklist: Array<Record<string, any>>;
  uploaded_documents_count: number;
  progress_items: Array<Record<string, any>>;
  upcoming_deadlines: Array<Record<string, any>>;
  recent_activity: Array<Record<string, any>>;
}

export const DashboardPage: React.FC = () => {
  const { user, language } = useAuth();
  const navigate = useNavigate();
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [quickPrompt, setQuickPrompt] = useState("");

  useEffect(() => {
    if (!user) {
      setLoading(false);
      return;
    }
    api
      .get<DashboardData>("/api/dashboard")
      .then((res) => setData(res.data))
      .catch(() => setError("Unable to load dashboard summary."))
      .finally(() => setLoading(false));
  }, [user]);

  if (!user) {
    return (
      <AppShell>
        <Card>
          <CardContent className="space-y-4 py-12 text-center">
            <Bot className="mx-auto h-10 w-10 text-teal-600" />
            <h2 className="text-xl font-bold text-[#0F2744]">Sign In for Personalized Citizen Dashboard</h2>
            <p className="mx-auto max-w-lg text-sm text-slate-600">
              Create a citizen account with explicit consent to save recommendations, track application progress, store document checklists, and sync profile details. You can also explore schemes or run the AI Citizen Assistant directly.
            </p>
            <div className="flex justify-center gap-3">
              <Link to="/auth">
                <Button>Sign In / Register</Button>
              </Link>
              <Link to="/assistant">
                <Button variant="outline">Try AI Assistant</Button>
              </Link>
            </div>
          </CardContent>
        </Card>
      </AppShell>
    );
  }

  const profileFields = ["age", "state", "district", "occupation", "education", "annual_income"];
  const filledCount = data
    ? profileFields.filter((f) => data.profile?.[f] !== null && data.profile?.[f] !== undefined && data.profile?.[f] !== "").length
    : 0;
  const profilePct = Math.round((filledCount / profileFields.length) * 100);

  const eligibilityCounts = { PASS: 0, UNKNOWN: 0, FAIL: 0 };
  (data?.recommended_schemes || []).forEach((s) => {
    const st = s.eligibility_status as keyof typeof eligibilityCounts;
    if (st in eligibilityCounts) eligibilityCounts[st] += 1;
  });

  const chartData = [
    { name: "Passed", count: eligibilityCounts.PASS },
    { name: "Verify Info", count: eligibilityCounts.UNKNOWN },
    { name: "Tracked", count: data?.progress_items.length || 0 },
    { name: "Docs Uploaded", count: data?.uploaded_documents_count || 0 },
  ];

  const handleQuickAsk = (e: React.FormEvent) => {
    e.preventDefault();
    if (!quickPrompt.trim()) return;
    navigate(`/assistant?q=${encodeURIComponent(quickPrompt.trim())}`);
  };

  return (
    <AppShell>
      {/* Welcome + Quick AI Entry */}
      <div className="gov-hero-gradient rounded-2xl p-6 text-white shadow-md sm:p-8">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
          <div className="space-y-2">
            <Badge variant="teal">Citizen Service Workspace</Badge>
            <h1 className="text-2xl font-bold sm:text-3xl">
              Welcome back, {data?.user.name || user.name}
            </h1>
            <p className="text-sm text-slate-200">
              Your personalized hub for verified Indian government schemes, eligibility tracking, and document readiness.
            </p>
          </div>
          <Link to="/assistant">
            <Button variant="secondary" size="lg">
              <Bot className="h-4 w-4" />
              Open AI Citizen Assistant
              <ArrowRight className="h-4 w-4" />
            </Button>
          </Link>
        </div>

        <form onSubmit={handleQuickAsk} className="mt-6 flex flex-col gap-2 sm:flex-row">
          <input
            type="text"
            value={quickPrompt}
            onChange={(e) => setQuickPrompt(e.target.value)}
            placeholder={t(language, "askPlaceholder")}
            className="flex-1 rounded-xl border border-white/20 bg-white/10 px-4 py-3 text-sm text-white placeholder:text-slate-300 focus:border-teal-300 focus:outline-none"
          />
          <Button type="submit" variant="secondary">
            <Sparkles className="h-4 w-4" />
            Ask AI
          </Button>
        </form>
      </div>

      {error && <Alert variant="danger">{error}</Alert>}

      {loading ? (
        <div className="grid gap-4 md:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <Card key={i}>
              <CardContent className="h-36 animate-pulse bg-slate-100/70" />
            </Card>
          ))}
        </div>
      ) : (
        <>
          {/* Top Metrics + Profile Summary */}
          <div className="grid gap-5 lg:grid-cols-3">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <div className="flex items-center gap-2 font-bold text-[#0F2744]">
                  <UserCheck className="h-4 w-4 text-teal-600" />
                  Citizen Profile Summary
                </div>
                <Badge variant={profilePct >= 80 ? "success" : "warning"}>{profilePct}% Complete</Badge>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div className="rounded-lg bg-slate-50 p-2.5">
                    <span className="text-slate-500">State</span>
                    <div className="font-semibold text-slate-900">{data?.profile.state || "Not set"}</div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2.5">
                    <span className="text-slate-500">Age</span>
                    <div className="font-semibold text-slate-900">{data?.profile.age ?? "Not set"}</div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2.5">
                    <span className="text-slate-500">Occupation</span>
                    <div className="font-semibold text-slate-900 capitalize">{data?.profile.occupation || "Not set"}</div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2.5">
                    <span className="text-slate-500">Annual Income</span>
                    <div className="font-semibold text-slate-900">
                      {data?.profile.annual_income != null
                        ? `₹${Number(data.profile.annual_income).toLocaleString("en-IN")}`
                        : "Not set"}
                    </div>
                  </div>
                </div>
                <Link to="/profile" className="inline-flex items-center gap-1 text-xs font-semibold text-blue-700 hover:underline">
                  Update citizen profile <ArrowRight className="h-3 w-3" />
                </Link>
              </CardContent>
            </Card>

            <Card className="lg:col-span-2">
              <CardHeader className="flex flex-row items-center justify-between">
                <span className="font-bold text-[#0F2744]">Eligibility & Progress Overview</span>
                <span className="text-xs text-slate-500">Live backend telemetry</span>
              </CardHeader>
              <CardContent className="h-48">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#0D9488" radius={[8, 8, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </div>

          {/* Recommended Schemes & Saved Schemes */}
          <div className="grid gap-5 lg:grid-cols-2">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <div className="flex items-center gap-2 font-bold text-[#0F2744]">
                  <CheckCircle2 className="h-4 w-4 text-teal-600" />
                  {t(language, "recommendedSchemes")}
                </div>
                <Link to="/assistant" className="text-xs font-semibold text-blue-700 hover:underline">
                  Discover more
                </Link>
              </CardHeader>
              <CardContent className="space-y-3">
                {!data?.recommended_schemes.length ? (
                  <p className="text-sm text-slate-500">
                    No recommendations yet. Ask the AI Citizen Assistant to evaluate your situation!
                  </p>
                ) : (
                  data.recommended_schemes.slice(0, 4).map((rec) => (
                    <div key={rec.id} className="rounded-xl border border-slate-100 bg-slate-50/70 p-3.5">
                      <div className="flex items-start justify-between gap-2">
                        <Link to={`/schemes/${rec.scheme_id}`} className="font-semibold text-sm text-[#0F2744] hover:underline">
                          {rec.scheme_name}
                        </Link>
                        <Badge variant={rec.eligibility_status === "PASS" ? "success" : "warning"}>
                          {rec.eligibility_status}
                        </Badge>
                      </div>
                      <p className="mt-1 text-xs text-slate-600 line-clamp-2">{rec.benefits}</p>
                      <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500">
                        <span>Verified: {rec.last_verified_at}</span>
                        <a
                          href={rec.application_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 font-semibold text-teal-700 hover:underline"
                        >
                          Official Portal <ExternalLink className="h-3 w-3" />
                        </a>
                      </div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <div className="flex items-center gap-2 font-bold text-[#0F2744]">
                  <BookmarkCheck className="h-4 w-4 text-blue-600" />
                  {t(language, "savedSchemes")} & {t(language, "applicationProgress")}
                </div>
                <Link to="/tracker" className="text-xs font-semibold text-blue-700 hover:underline">
                  Open Tracker
                </Link>
              </CardHeader>
              <CardContent className="space-y-3">
                {!data?.progress_items.length ? (
                  <p className="text-sm text-slate-500">
                    Start tracking an application from any scheme page or the Application Tracker.
                  </p>
                ) : (
                  data.progress_items.slice(0, 4).map((p) => (
                    <div key={p.id} className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50/70 p-3">
                      <div>
                        <div className="text-sm font-semibold text-[#0F2744]">{p.scheme_name}</div>
                        {p.notes && <div className="text-xs text-slate-500">{p.notes}</div>}
                      </div>
                      <Badge variant="info">{p.status}</Badge>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          </div>

          {/* Document Checklist, Deadlines, Recent Activity */}
          <div className="grid gap-5 lg:grid-cols-3">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <div className="flex items-center gap-2 font-bold text-[#0F2744]">
                  <FileText className="h-4 w-4 text-teal-600" />
                  {t(language, "documentChecklist")}
                </div>
                <Link to="/documents" className="text-xs font-semibold text-blue-700 hover:underline">
                  Verify via OCR
                </Link>
              </CardHeader>
              <CardContent className="space-y-2 text-xs">
                {!data?.document_checklist.length ? (
                  <p className="text-slate-500">Checklist builds automatically when schemes are recommended.</p>
                ) : (
                  data.document_checklist.slice(0, 5).map((doc, idx) => (
                    <div key={idx} className="rounded-lg bg-slate-50 p-2.5">
                      <div className="font-semibold text-slate-800">{doc.document_name}</div>
                      <div className="text-slate-500">For: {doc.scheme_name}</div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center gap-2 font-bold text-[#0F2744]">
                <CalendarClock className="h-4 w-4 text-amber-600" />
                {t(language, "upcomingDeadlines")}
              </CardHeader>
              <CardContent className="space-y-2 text-xs">
                {!data?.upcoming_deadlines.length ? (
                  <p className="text-slate-500">No scheme deadlines tracked yet.</p>
                ) : (
                  data.upcoming_deadlines.slice(0, 5).map((d, idx) => (
                    <div key={idx} className="rounded-lg bg-slate-50 p-2.5">
                      <div className="font-semibold text-slate-800">{d.scheme_name}</div>
                      <div className="text-amber-700">{d.deadline}</div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center gap-2 font-bold text-[#0F2744]">
                <ClipboardList className="h-4 w-4 text-blue-600" />
                {t(language, "recentActivity")}
              </CardHeader>
              <CardContent className="space-y-2 text-xs">
                {!data?.recent_activity.length ? (
                  <p className="text-slate-500">Your recent assistant and document actions appear here.</p>
                ) : (
                  data.recent_activity.slice(0, 5).map((act, idx) => (
                    <div key={idx} className="rounded-lg bg-slate-50 p-2.5">
                      <div className="font-semibold text-slate-800">{act.title}</div>
                      <div className="text-slate-500 line-clamp-1">{act.detail}</div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          </div>
        </>
      )}
    </AppShell>
  );
};
