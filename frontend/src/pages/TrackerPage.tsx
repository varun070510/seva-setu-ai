import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ClipboardList, ExternalLink, Plus, Save } from "lucide-react";
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { api } from "../api/client";
import { AppShell } from "../components/layout/AppShell";
import { Alert, Badge, Button, Card, CardContent, CardHeader, Input, Select } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { ProgressItem, ProgressStatus, SchemeSummary } from "../types";

const STATUS_OPTIONS: ProgressStatus[] = [
  "Not Started",
  "Documents Pending",
  "Ready to Apply",
  "Application Submitted (citizen-confirmed)",
  "Under Review (citizen-confirmed)",
  "Approved (citizen-confirmed)",
  "Rejected (citizen-confirmed)",
];

const CHART_COLORS = ["#0F2744", "#0D9488", "#2563EB", "#D97706", "#10B981", "#E11D48", "#64748B"];

export const TrackerPage: React.FC = () => {
  const { user } = useAuth();
  const [items, setItems] = useState<ProgressItem[]>([]);
  const [schemes, setSchemes] = useState<SchemeSummary[]>([]);
  const [newSchemeId, setNewSchemeId] = useState("");
  const [newStatus, setNewStatus] = useState<ProgressStatus>("Not Started");
  const [newNotes, setNewNotes] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  const loadData = async () => {
    if (!user) return;
    const [pRes, sRes] = await Promise.all([
      api.get<ProgressItem[]>("/api/progress"),
      api.get<SchemeSummary[]>("/api/schemes"),
    ]);
    setItems(pRes.data);
    setSchemes(sRes.data);
    if (!newSchemeId && sRes.data.length > 0) {
      setNewSchemeId(sRes.data[0].id);
    }
  };

  useEffect(() => {
    loadData().catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newSchemeId) return;
    setError(null);
    setSavedMsg(null);
    try {
      await api.post("/api/progress", {
        scheme_id: newSchemeId,
        status: newStatus,
        notes: newNotes || null,
      });
      setNewNotes("");
      setSavedMsg("Application tracking record saved.");
      await loadData();
    } catch {
      setError("Failed to save progress record.");
    }
  };

  const handleUpdate = async (id: string, statusVal: ProgressStatus, notesVal: string) => {
    setError(null);
    setSavedMsg(null);
    try {
      await api.put(`/api/progress/${id}`, {
        status: statusVal,
        notes: notesVal,
      });
      setSavedMsg("Progress updated.");
      await loadData();
    } catch {
      setError("Could not update progress status.");
    }
  };

  if (!user) {
    return (
      <AppShell>
        <Card>
          <CardContent className="py-12 text-center space-y-4">
            <ClipboardList className="mx-auto h-10 w-10 text-teal-600" />
            <h2 className="text-xl font-bold text-[#0F2744]">Sign In to Track Your Applications</h2>
            <p className="text-sm text-slate-600 max-w-md mx-auto">
              Maintain your personal citizen-confirmed application statuses and document notes across all Central & State schemes.
            </p>
            <Link to="/auth">
              <Button>Sign In / Register</Button>
            </Link>
          </CardContent>
        </Card>
      </AppShell>
    );
  }

  const statusDistribution = STATUS_OPTIONS.map((st) => ({
    name: st,
    value: items.filter((i) => i.status === st).length,
  })).filter((d) => d.value > 0);

  return (
    <AppShell>
      <div>
        <h1 className="text-2xl font-bold text-[#0F2744] flex items-center gap-2">
          <ClipboardList className="h-6 w-6 text-teal-600" />
          Citizen Application Progress Tracker
        </h1>
        <p className="text-sm text-slate-600">
          Manually track your application journey from preparation through citizen-confirmed submission and outcome.
        </p>
      </div>

      <Alert variant="info" title="Transparency Notice">
        SEVA SETU AI never invents live government application statuses. Statuses such as Submitted, Under Review, Approved, or Rejected are strictly citizen-confirmed self-tracking logs unless an authorized government API integration is active.
      </Alert>

      {error && <Alert variant="danger">{error}</Alert>}
      {savedMsg && <Alert variant="success">{savedMsg}</Alert>}

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-7">
          <CardHeader className="font-bold text-[#0F2744]">Add or Update Tracked Scheme</CardHeader>
          <CardContent>
            <form onSubmit={handleAdd} className="space-y-3">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Scheme</label>
                <Select value={newSchemeId} onChange={(e) => setNewSchemeId(e.target.value)}>
                  {schemes.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </Select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Status</label>
                <Select
                  value={newStatus}
                  onChange={(e) => setNewStatus(e.target.value as ProgressStatus)}
                >
                  {STATUS_OPTIONS.map((st) => (
                    <option key={st} value={st}>
                      {st}
                    </option>
                  ))}
                </Select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Citizen Notes</label>
                <Input
                  value={newNotes}
                  onChange={(e) => setNewNotes(e.target.value)}
                  placeholder="e.g., Applied on scholarships.gov.in; awaiting institute verification"
                />
              </div>
              <Button type="submit">
                <Plus className="h-4 w-4" /> Save Progress Entry
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card className="lg:col-span-5">
          <CardHeader className="font-bold text-[#0F2744]">Status Breakdown</CardHeader>
          <CardContent className="h-56">
            {statusDistribution.length === 0 ? (
              <div className="flex h-full items-center justify-center text-xs text-slate-500">
                Add a scheme on the left to visualize your progress.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={statusDistribution}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    outerRadius={72}
                    label
                  >
                    {statusDistribution.map((_, index) => (
                      <Cell key={index} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Tracked Items */}
      <div className="space-y-3">
        {items.map((item) => (
          <TrackerRow key={item.id} item={item} onSave={handleUpdate} />
        ))}
      </div>
    </AppShell>
  );
};

const TrackerRow: React.FC<{
  item: ProgressItem;
  onSave: (id: string, status: ProgressStatus, notes: string) => Promise<void>;
}> = ({ item, onSave }) => {
  const [statusVal, setStatusVal] = useState<ProgressStatus>(item.status);
  const [notesVal, setNotesVal] = useState(item.notes || "");

  return (
    <Card>
      <CardContent className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div className="space-y-1 md:max-w-sm">
          <div className="flex items-center gap-2">
            <Link to={`/schemes/${item.scheme_id}`} className="font-bold text-[#0F2744] hover:underline">
              {item.scheme_name}
            </Link>
            <Badge variant="default">{item.category}</Badge>
          </div>
          <a
            href={item.application_url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 text-xs font-semibold text-teal-700 hover:underline"
          >
            Official Portal <ExternalLink className="h-3 w-3" />
          </a>
        </div>

        <div className="flex flex-1 flex-wrap items-center gap-2 md:justify-end">
          <Select
            value={statusVal}
            onChange={(e) => setStatusVal(e.target.value as ProgressStatus)}
            className="w-full sm:w-64"
          >
            {STATUS_OPTIONS.map((st) => (
              <option key={st} value={st}>
                {st}
              </option>
            ))}
          </Select>
          <Input
            value={notesVal}
            onChange={(e) => setNotesVal(e.target.value)}
            placeholder="Notes..."
            className="w-full sm:w-56"
          />
          <Button size="sm" onClick={() => onSave(item.id, statusVal, notesVal)}>
            <Save className="h-3.5 w-3.5" /> Update
          </Button>
        </div>
      </CardContent>
    </Card>
  );
};
