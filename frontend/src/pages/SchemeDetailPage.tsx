import React, { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  ArrowLeft,
  BookmarkPlus,
  CheckCircle2,
  ClipboardPlus,
  ExternalLink,
  FileText,
  Scale,
} from "lucide-react";
import { api } from "../api/client";
import { AppShell } from "../components/layout/AppShell";
import { Alert, Badge, Button, Card, CardContent, CardHeader } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { SchemeDetail } from "../types";

export const SchemeDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const navigate = useNavigate();

  const [scheme, setScheme] = useState<SchemeDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionMsg, setActionMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    api
      .get<SchemeDetail>(`/api/schemes/${id}`)
      .then((res) => setScheme(res.data))
      .catch(() => setError("Scheme record could not be found."))
      .finally(() => setLoading(false));
  }, [id]);

  const handleSaveScheme = async () => {
    if (!user || !scheme) {
      navigate("/auth");
      return;
    }
    try {
      await api.post("/api/recommendations/save", {
        scheme_id: scheme.id,
        eligibility_status: "UNKNOWN",
        explanation: `Saved by citizen from Scheme Details (${scheme.name}).`,
        is_saved: true,
      });
      setActionMsg("Scheme saved to your Citizen Dashboard.");
    } catch {
      setError("Could not save scheme.");
    }
  };

  const handleStartTracking = async () => {
    if (!user || !scheme) {
      navigate("/auth");
      return;
    }
    try {
      await api.post("/api/progress", {
        scheme_id: scheme.id,
        status: "Not Started",
        notes: "Added from Scheme Details page.",
      });
      setActionMsg("Added to Application Progress Tracker.");
    } catch {
      setError("Could not add scheme to tracker.");
    }
  };

  if (loading) {
    return (
      <AppShell>
        <Card>
          <CardContent className="h-64 animate-pulse bg-slate-100" />
        </Card>
      </AppShell>
    );
  }

  if (!scheme) {
    return (
      <AppShell>
        <Alert variant="danger">{error || "Scheme not found."}</Alert>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="flex items-center justify-between">
        <Link to="/schemes" className="inline-flex items-center gap-1.5 text-sm font-semibold text-slate-600 hover:text-[#0F2744]">
          <ArrowLeft className="h-4 w-4" /> Back to Scheme Explorer
        </Link>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={handleSaveScheme}>
            <BookmarkPlus className="h-4 w-4" /> Save Scheme
          </Button>
          <Button variant="secondary" size="sm" onClick={handleStartTracking}>
            <ClipboardPlus className="h-4 w-4" /> Track Progress
          </Button>
        </div>
      </div>

      {actionMsg && <Alert variant="success">{actionMsg}</Alert>}
      {error && <Alert variant="danger">{error}</Alert>}

      <Card>
        <CardContent className="space-y-4 p-7">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant={scheme.government_level === "Central" ? "info" : "teal"}>
              {scheme.government_level}
            </Badge>
            <Badge variant="default">{scheme.category}</Badge>
            <Badge variant="success">
              <CheckCircle2 className="h-3 w-3" /> Verified {scheme.last_verified_at}
            </Badge>
          </div>
          <h1 className="text-2xl font-extrabold text-[#0F2744]">{scheme.name}</h1>
          <p className="text-sm font-medium text-slate-500">{scheme.department}</p>
          <p className="text-sm text-slate-700 leading-relaxed">{scheme.description}</p>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 pt-2">
            <div className="rounded-xl bg-slate-50 p-3.5 text-xs">
              <div className="font-semibold text-slate-500">Applicable States</div>
              <div className="mt-1 font-bold text-[#0F2744]">{scheme.state_applicability.join(", ")}</div>
            </div>
            <div className="rounded-xl bg-slate-50 p-3.5 text-xs">
              <div className="font-semibold text-slate-500">Income Criteria</div>
              <div className="mt-1 text-slate-800">{scheme.income_summary || "See official rules"}</div>
            </div>
            <div className="rounded-xl bg-slate-50 p-3.5 text-xs">
              <div className="font-semibold text-slate-500">Age Criteria</div>
              <div className="mt-1 text-slate-800">{scheme.age_summary || "See official rules"}</div>
            </div>
            <div className="rounded-xl bg-slate-50 p-3.5 text-xs">
              <div className="font-semibold text-slate-500">Application Window</div>
              <div className="mt-1 text-slate-800">{scheme.application_deadline || "Verify on portal"}</div>
            </div>
          </div>

          <div className="rounded-xl border border-teal-100 bg-teal-50/70 p-4 text-sm text-teal-950">
            <span className="font-bold">Benefits: </span>
            {scheme.benefits}
          </div>

          {scheme.application_process && (
            <div className="rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-700">
              <div className="mb-1 font-bold text-[#0F2744]">Application Process</div>
              {scheme.application_process}
            </div>
          )}

          <div className="flex flex-wrap gap-3 pt-2">
            <a href={scheme.application_url} target="_blank" rel="noreferrer">
              <Button>
                Apply on Official Portal <ExternalLink className="h-4 w-4" />
              </Button>
            </a>
            <a href={scheme.source_url} target="_blank" rel="noreferrer">
              <Button variant="outline">
                Official Source Reference <ExternalLink className="h-4 w-4" />
              </Button>
            </a>
            <Link to={`/eligibility?scheme=${scheme.id}`}>
              <Button variant="outline">
                <Scale className="h-4 w-4" /> Run Eligibility Check
              </Button>
            </Link>
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader className="font-bold text-[#0F2744] flex items-center gap-2">
            <Scale className="h-4 w-4 text-teal-600" />
            Published Eligibility Conditions
          </CardHeader>
          <CardContent className="space-y-2.5 text-sm">
            {scheme.rules.map((r, i) => (
              <div key={i} className="rounded-xl border border-slate-100 bg-slate-50 p-3">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-semibold text-blue-700">
                    {r.field_name} {r.operator} {JSON.stringify(r.expected_value)}
                  </span>
                  <Badge variant={r.is_mandatory ? "info" : "default"}>
                    {r.is_mandatory ? "Mandatory" : "Advisory"}
                  </Badge>
                </div>
                <p className="mt-1 text-xs text-slate-600">{r.description}</p>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="font-bold text-[#0F2744] flex items-center gap-2">
            <FileText className="h-4 w-4 text-teal-600" />
            Required Documents Checklist
          </CardHeader>
          <CardContent className="space-y-2.5 text-sm">
            {scheme.required_documents.map((d, i) => (
              <div key={i} className="rounded-xl border border-slate-100 bg-slate-50 p-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-[#0F2744]">{d.document_name}</span>
                  <Badge variant={d.mandatory ? "warning" : "default"}>
                    {d.mandatory ? "Required" : "If Applicable"}
                  </Badge>
                </div>
                <p className="mt-1 text-xs text-slate-600">{d.description}</p>
                {d.obtain_from && (
                  <p className="mt-1 text-[11px] font-medium text-teal-700">
                    Obtain from: {d.obtain_from}
                  </p>
                )}
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
};
