import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ClipboardList, ExternalLink, Plus, Save } from "lucide-react";
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { api } from "../api/client";
import { AppShell } from "../components/layout/AppShell";
import { Alert, Badge, Button, Card, CardContent, CardHeader, Input, Select } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { localizeCategory, localizeSchemeDisplay } from "../i18n/schemeTranslations";
import { tr } from "../i18n/translations";
import { ProgressItem, ProgressStatus, SchemeSummary, SupportedLanguage } from "../types";

const STATUS_OPTIONS: ProgressStatus[] = [
  "Not Started",
  "Documents Pending",
  "Ready to Apply",
  "Application Submitted (citizen-confirmed)",
  "Under Review (citizen-confirmed)",
  "Approved (citizen-confirmed)",
  "Rejected (citizen-confirmed)",
];

const STATUS_LABELS: Record<ProgressStatus, Record<SupportedLanguage, string>> = {
  "Not Started": { en: "Not Started", kn: "ಪ್ರಾರಂಭಿಸಿಲ್ಲ", hi: "शुरू नहीं हुआ" },
  "Documents Pending": { en: "Documents Pending", kn: "ದಾಖಲೆಗಳು ಬಾಕಿ ಇವೆ", hi: "दस्तावेज़ लंबित" },
  "Ready to Apply": { en: "Ready to Apply", kn: "ಅರ್ಜಿ ಸಲ್ಲಿಸಲು ಸಿದ್ಧ", hi: "आवेदन के लिए तैयार" },
  "Application Submitted (citizen-confirmed)": {
    en: "Application Submitted (citizen-confirmed)",
    kn: "ಅರ್ಜಿ ಸಲ್ಲಿಸಲಾಗಿದೆ (ನಾಗರಿಕ ದೃಢೀಕೃತ)",
    hi: "आवेदन जमा किया गया (नागरिक द्वारा पुष्ट)",
  },
  "Under Review (citizen-confirmed)": {
    en: "Under Review (citizen-confirmed)",
    kn: "ಪರಿಶೀಲನೆಯಲ್ಲಿದೆ (ನಾಗರಿಕ ದೃಢೀಕೃತ)",
    hi: "समीक्षाधीन (नागरिक द्वारा पुष्ट)",
  },
  "Approved (citizen-confirmed)": {
    en: "Approved (citizen-confirmed)",
    kn: "ಅನುಮೋದಿಸಲಾಗಿದೆ (ನಾಗರಿಕ ದೃಢೀಕೃತ)",
    hi: "स्वीकृत (नागरिक द्वारा पुष्ट)",
  },
  "Rejected (citizen-confirmed)": {
    en: "Rejected (citizen-confirmed)",
    kn: "ತಿರಸ್ಕರಿಸಲಾಗಿದೆ (ನಾಗರಿಕ ದೃಢೀಕೃತ)",
    hi: "अस्वीकृत (नागरिक द्वारा पुष्ट)",
  },
};

const CHART_COLORS = ["#0F2744", "#0D9488", "#2563EB", "#D97706", "#10B981", "#E11D48", "#64748B"];

export const TrackerPage: React.FC = () => {
  const { user, language } = useAuth();
  const [searchParams] = useSearchParams();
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
    const paramScheme = searchParams.get("scheme");
    if (paramScheme && sRes.data.some((s) => s.id === paramScheme)) {
      setNewSchemeId(paramScheme);
    } else if (!newSchemeId && sRes.data.length > 0) {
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
      setSavedMsg(tr(language, "Application tracking record saved.", "ಅರ್ಜಿ ಪ್ರಗತಿ ದಾಖಲೆಯನ್ನು ಉಳಿಸಲಾಗಿದೆ.", "आवेदन प्रगति रिकॉर्ड सहेजा गया।"));
      await loadData();
    } catch {
      setError(tr(language, "Failed to save progress record.", "ಪ್ರಗತಿ ದಾಖಲೆಯನ್ನು ಉಳಿಸಲು ವಿಫಲವಾಗಿದೆ.", "प्रगति रिकॉर्ड सहेजने में विफल।"));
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
      setSavedMsg(tr(language, "Progress updated.", "ಪ್ರಗತಿಯನ್ನು ನವೀಕರಿಸಲಾಗಿದೆ.", "प्रगति अपडेट की गई।"));
      await loadData();
    } catch {
      setError(tr(language, "Could not update progress status.", "ಪ್ರಗತಿ ಸ್ಥಿತಿಯನ್ನು ನವೀಕರಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.", "प्रगति स्थिति अपडेट नहीं की जा सकी।"));
    }
  };

  if (!user) {
    return (
      <AppShell>
        <Card>
          <CardContent className="py-12 text-center space-y-4">
            <ClipboardList className="mx-auto h-10 w-10 text-teal-600" />
            <h2 className="text-xl font-bold text-[#0F2744]">
              {tr(language, "Sign In to Track Your Applications", "ನಿಮ್ಮ ಅರ್ಜಿಗಳನ್ನು ಟ್ರ್ಯಾಕ್ ಮಾಡಲು ಸೈನ್ ಇನ್ ಮಾಡಿ", "अपने आवेदन ट्रैक करने के लिए लॉग इन करें")}
            </h2>
            <p className="text-sm text-slate-600 max-w-md mx-auto">
              {tr(
                language,
                "Maintain your personal citizen-confirmed application statuses across Central & State schemes.",
                "ಕೇಂದ್ರ ಮತ್ತು ರಾಜ್ಯ ಯೋಜನೆಗಳಲ್ಲಿ ನಿಮ್ಮ ವೈಯಕ್ತಿಕ ಅರ್ಜಿ ಸ್ಥಿತಿಗಳನ್ನು ನಿರ್ವಹಿಸಿ.",
                "केंद्र व राज्य योजनाओं में अपने व्यक्तिगत आवेदन की स्थिति ट्रैक करें।"
              )}
            </p>
            <Link to="/auth">
              <Button>{tr(language, "Sign In / Register", "ಸೈನ್ ಇನ್ / ನೋಂದಣಿ", "लॉग इन / पंजीकरण")}</Button>
            </Link>
          </CardContent>
        </Card>
      </AppShell>
    );
  }

  const statusDistribution = STATUS_OPTIONS.map((st) => ({
    name: STATUS_LABELS[st][language],
    value: items.filter((i) => i.status === st).length,
  })).filter((d) => d.value > 0);

  return (
    <AppShell>
      <div>
        <h1 className="text-2xl font-bold text-[#0F2744] flex items-center gap-2">
          <ClipboardList className="h-6 w-6 text-teal-600" />
          {tr(language, "Citizen Application Progress Tracker", "ನಾಗರಿಕ ಅರ್ಜಿ ಪ್ರಗತಿ ಟ್ರ್ಯಾಕರ್", "नागरिक आवेदन प्रगति ट्रैकर")}
        </h1>
        <p className="text-sm text-slate-600">
          {tr(
            language,
            "Manually track your application journey from preparation through citizen-confirmed submission and outcome.",
            "ದಾಖಲೆ ಸಿದ್ಧತೆಯಿಂದ ಅರ್ಜಿ ಸಲ್ಲಿಕೆ ಮತ್ತು ಫಲಿತಾಂಶದವರೆಗೆ ನಿಮ್ಮ ಅರ್ಜಿಯ ಹಂತಗಳನ್ನು ಟ್ರ್ಯಾಕ್ ಮಾಡಿ.",
            "दस्तावेज़ तैयारी से आवेदन जमा करने और परिणाम तक अपनी यात्रा मैन्युअल रूप से ट्रैक करें।"
          )}
        </p>
      </div>

      <Alert variant="info" title={tr(language, "Transparency Notice", "ಪಾರದರ್ಶಕತೆ ಸೂಚನೆ", "पारदर्शिता सूचना")}>
        {tr(
          language,
          "SEVA SETU AI never invents live government application statuses. Statuses are citizen-confirmed self-tracking logs.",
          "ಸೇವಾ ಸೇತು AI ನಕಲಿ ಸರ್ಕಾರಿ ಅರ್ಜಿ ಸ್ಥಿತಿಗಳನ್ನು ಸೃಷ್ಟಿಸುವುದಿಲ್ಲ. ಇಲ್ಲಿನ ಸ್ಥಿತಿಗಳು ನಾಗರಿಕರೇ ದೃಢೀಕರಿಸಿದ ವೈಯಕ್ತಿಕ ದಾಖಲೆಗಳಾಗಿವೆ.",
          "सेवा सेतु AI कभी भी नकली सरकारी आवेदन स्थिति नहीं बनाता। ये स्थितियाँ नागरिक द्वारा स्वयं दर्ज की गई हैं।"
        )}
      </Alert>

      {error && <Alert variant="danger">{error}</Alert>}
      {savedMsg && <Alert variant="success">{savedMsg}</Alert>}

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-7">
          <CardHeader className="font-bold text-[#0F2744]">
            {tr(language, "Add or Update Tracked Scheme", "ಟ್ರ್ಯಾಕ್ ಮಾಡಿದ ಯೋಜನೆಯನ್ನು ಸೇರಿಸಿ / ನವೀಕರಿಸಿ", "ट्रैक की गई योजना जोड़ें या अपडेट करें")}
          </CardHeader>
          <CardContent>
            <form onSubmit={handleAdd} className="space-y-3">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  {tr(language, "Scheme", "ಯೋಜನೆ", "योजना")}
                </label>
                <Select value={newSchemeId} onChange={(e) => setNewSchemeId(e.target.value)}>
                  {schemes.map((s) => (
                    <option key={s.id} value={s.id}>
                      {localizeSchemeDisplay(s.id, language, s.name, s.benefits).name}
                    </option>
                  ))}
                </Select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  {tr(language, "Status", "ಸ್ಥಿತಿ", "स्थिति")}
                </label>
                <Select
                  value={newStatus}
                  onChange={(e) => setNewStatus(e.target.value as ProgressStatus)}
                >
                  {STATUS_OPTIONS.map((st) => (
                    <option key={st} value={st}>
                      {STATUS_LABELS[st][language]}
                    </option>
                  ))}
                </Select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  {tr(language, "Citizen Notes", "ನಾಗರಿಕ ಟಿಪ್ಪಣಿ", "नागरिक टिप्पणी")}
                </label>
                <Input
                  value={newNotes}
                  onChange={(e) => setNewNotes(e.target.value)}
                  placeholder={tr(language, "e.g., Applied on scholarships.gov.in", "ಉದಾ: scholarships.gov.in ನಲ್ಲಿ ಅರ್ಜಿ ಸಲ್ಲಿಸಲಾಗಿದೆ", "उदा: scholarships.gov.in पर आवेदन किया")}
                />
              </div>
              <Button type="submit">
                <Plus className="h-4 w-4" /> {tr(language, "Save Progress Entry", "ಪ್ರಗತಿ ದಾಖಲಿಸಿ", "प्रगति सहेजें")}
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card className="lg:col-span-5">
          <CardHeader className="font-bold text-[#0F2744]">
            {tr(language, "Status Breakdown", "ಸ್ಥಿತಿ ವಿಂಗಡಣೆ", "स्थिति विवरण")}
          </CardHeader>
          <CardContent className="h-56">
            {statusDistribution.length === 0 ? (
              <div className="flex h-full items-center justify-center text-xs text-slate-500">
                {tr(language, "Add a scheme on the left to visualize your progress.", "ನಿಮ್ಮ ಪ್ರಗತಿಯನ್ನು ನೋಡಲು ಎಡಭಾಗದಲ್ಲಿ ಯೋಜನೆಯನ್ನು ಸೇರಿಸಿ.", "प्रगति देखने के लिए बाईं ओर कोई योजना जोड़ें।")}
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

      <div className="space-y-3">
        {items.map((item) => (
          <TrackerRow key={item.id} item={item} language={language} onSave={handleUpdate} />
        ))}
      </div>
    </AppShell>
  );
};

const TrackerRow: React.FC<{
  item: ProgressItem;
  language: SupportedLanguage;
  onSave: (id: string, status: ProgressStatus, notes: string) => Promise<void>;
}> = ({ item, language, onSave }) => {
  const [statusVal, setStatusVal] = useState<ProgressStatus>(item.status);
  const [notesVal, setNotesVal] = useState(item.notes || "");
  const loc = localizeSchemeDisplay(item.scheme_id, language, item.scheme_name, "");

  return (
    <Card>
      <CardContent className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div className="space-y-1 md:max-w-sm">
          <div className="flex items-center gap-2">
            <Link to={`/schemes/${item.scheme_id}`} className="font-bold text-[#0F2744] hover:underline">
              {loc.name}
            </Link>
            <Badge variant="default">{localizeCategory(item.category, language)}</Badge>
          </div>
          <a
            href={item.application_url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 text-xs font-semibold text-teal-700 hover:underline"
          >
            {tr(language, "Official Portal", "ಅಧಿಕೃತ ಪೋರ್ಟಲ್", "आधिकारिक पोर्टल")} <ExternalLink className="h-3 w-3" />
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
                {STATUS_LABELS[st][language]}
              </option>
            ))}
          </Select>
          <Input
            value={notesVal}
            onChange={(e) => setNotesVal(e.target.value)}
            placeholder={tr(language, "Notes...", "ಟಿಪ್ಪಣಿ...", "टिप्पणी...")}
            className="w-full sm:w-56"
          />
          <Button size="sm" onClick={() => onSave(item.id, statusVal, notesVal)}>
            <Save className="h-3.5 w-3.5" /> {tr(language, "Update", "ನವೀಕರಿಸಿ", "अपडेट करें")}
          </Button>
        </div>
      </CardContent>
    </Card>
  );
};
