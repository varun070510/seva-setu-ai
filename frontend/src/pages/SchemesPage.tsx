import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { CheckCircle2, Compass, ExternalLink, Search } from "lucide-react";
import { api } from "../api/client";
import { AppShell } from "../components/layout/AppShell";
import { Alert, Badge, Button, Card, CardContent, Input, Select } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { localizeCategory, localizeLevel, localizeSchemeDisplay } from "../i18n/schemeTranslations";
import { tr } from "../i18n/translations";
import { SchemeSummary } from "../types";

const CATEGORIES = [
  "All",
  "Education",
  "Agriculture",
  "Employment",
  "Skill development",
  "Healthcare",
  "Housing",
  "Women and child welfare",
  "Financial assistance",
  "Social welfare",
];

export const SchemesPage: React.FC = () => {
  const { language } = useAuth();
  const [searchParams] = useSearchParams();
  const [schemes, setSchemes] = useState<SchemeSummary[]>([]);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState(searchParams.get("category") || "All");
  const [level, setLevel] = useState("All");
  const [stateFilter, setStateFilter] = useState("All");
  const [ragEvidence, setRagEvidence] = useState<Array<Record<string, any>>>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchSchemes = async (searchQuery?: string) => {
    setLoading(true);
    setError(null);
    try {
      const qVal = (searchQuery ?? query).trim();
      if (qVal.length >= 2) {
        const res = await api.get("/api/schemes/search", {
          params: {
            q: qVal,
            category: category !== "All" ? category : undefined,
            government_level: level !== "All" ? level : undefined,
            state: stateFilter !== "All" ? stateFilter : undefined,
          },
        });
        setSchemes(res.data.schemes || []);
        setRagEvidence(res.data.rag_evidence || []);
      } else {
        const res = await api.get<SchemeSummary[]>("/api/schemes", {
          params: {
            category: category !== "All" ? category : undefined,
            government_level: level !== "All" ? level : undefined,
            state: stateFilter !== "All" ? stateFilter : undefined,
          },
        });
        setSchemes(res.data);
        setRagEvidence([]);
      }
    } catch {
      setError(tr(language, "Failed to fetch government schemes.", "ಸರ್ಕಾರಿ ಯೋಜನೆಗಳನ್ನು ಪಡೆಯಲು ವಿಫಲವಾಗಿದೆ.", "सरकारी योजनाएँ प्राप्त करने में विफल।"));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSchemes();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [category, level, stateFilter]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    fetchSchemes(query);
  };

  return (
    <AppShell>
      <div className="space-y-1">
        <h1 className="text-2xl font-bold text-[#0F2744] flex items-center gap-2">
          <Compass className="h-6 w-6 text-teal-600" />
          {tr(language, "Government Scheme Explorer", "ಸರ್ಕಾರಿ ಯೋಜನೆ ಅನ್ವೇಷಕ", "सरकारी योजना खोजकर्ता")}
        </h1>
        <p className="text-sm text-slate-600">
          {tr(
            language,
            "Verified Central & State government schemes indexed in database and Qdrant RAG.",
            "ಡೇಟಾಬೇಸ್ ಮತ್ತು Qdrant RAG ನಲ್ಲಿ ಪರಿಶೀಲಿಸಿದ ಕೇಂದ್ರ ಮತ್ತು ರಾಜ್ಯ ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು.",
            "डेटाबेस व Qdrant RAG में सत्यापित केंद्र और राज्य सरकारी योजनाएँ।"
          )}
        </p>
      </div>

      {/* Filters & Hybrid Search */}
      <Card>
        <CardContent className="space-y-4">
          <form onSubmit={handleSearchSubmit} className="grid gap-3 md:grid-cols-12">
            <div className="md:col-span-6 relative">
              <Search className="absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
              <Input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder={tr(
                  language,
                  "Search schemes (e.g., engineering scholarship, crop insurance, pension)...",
                  "ಯೋಜನೆಗಳನ್ನು ಹುಡುಕಿ (ಉದಾ: ವಿದ್ಯಾರ್ಥಿವೇತನ, ಬೆಳೆ ವಿಮೆ, ಪಿಂಚಣಿ)...",
                  "योजनाएँ खोजें (उदा: छात्रवृत्ति, फसल बीमा, पेंशन)..."
                )}
                className="pl-10"
              />
            </div>
            <div className="md:col-span-2">
              <Select value={level} onChange={(e) => setLevel(e.target.value)}>
                <option value="All">{tr(language, "All Levels", "ಎಲ್ಲಾ ಹಂತಗಳು", "सभी स्तर")}</option>
                <option value="Central">{localizeLevel("Central", language)}</option>
                <option value="State">{localizeLevel("State", language)}</option>
              </Select>
            </div>
            <div className="md:col-span-2">
              <Select value={stateFilter} onChange={(e) => setStateFilter(e.target.value)}>
                <option value="All">{tr(language, "All States", "ಎಲ್ಲಾ ರಾಜ್ಯಗಳು", "सभी राज्य")}</option>
                <option value="Karnataka">{tr(language, "Karnataka", "ಕರ್ನಾಟಕ", "कर्नाटक")}</option>
              </Select>
            </div>
            <div className="md:col-span-2">
              <Button type="submit" className="w-full">
                {tr(language, "Search", "ಹುಡುಕಿ", "खोजें")}
              </Button>
            </div>
          </form>

          <div className="flex flex-wrap gap-2">
            {CATEGORIES.map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setCategory(cat)}
                className={`rounded-full px-3 py-1 text-xs font-semibold transition-colors ${
                  category === cat
                    ? "bg-[#0F2744] text-white"
                    : "border border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100"
                }`}
              >
                {localizeCategory(cat, language)}
              </button>
            ))}
          </div>
        </CardContent>
      </Card>

      {error && <Alert variant="danger">{error}</Alert>}

      {ragEvidence.length > 0 && (
        <Alert variant="info" title={tr(language, "Qdrant Semantic Evidence Chunks Retrieved", "Qdrant ನಿಂದ ಪಡೆದ ಅಧಿಕೃತ ಆಧಾರಗಳು", "Qdrant से प्राप्त सत्यापित साक्ष्य")}>
          <div className="grid gap-2 mt-1 md:grid-cols-2">
            {ragEvidence.slice(0, 4).map((ev, i) => (
              <div key={i} className="rounded-lg bg-white/80 p-2.5 text-xs border border-blue-100">
                <div className="font-semibold text-[#0F2744]">{ev.document_title}</div>
                <div className="text-slate-600 line-clamp-2">{ev.excerpt}</div>
                <div className="mt-1 text-[11px] text-blue-700">
                  Score: {ev.score} • {ev.source_url}
                </div>
              </div>
            ))}
          </div>
        </Alert>
      )}

      {loading ? (
        <div className="grid gap-4 md:grid-cols-2">
          {[1, 2, 3, 4].map((i) => (
            <Card key={i}>
              <CardContent className="h-44 animate-pulse bg-slate-100/80" />
            </Card>
          ))}
        </div>
      ) : schemes.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center text-sm text-slate-500">
            {tr(
              language,
              'No schemes matched your filters. Try clearing your query or selecting "All" categories.',
              'ಯಾವುದೇ ಯೋಜನೆಗಳು ಕಂಡುಬಂದಿಲ್ಲ. ದಯವಿಟ್ಟು ಫಿಲ್ಟರ್ ತೆರವುಗೊಳಿಸಿ ಅಥವಾ "ಎಲ್ಲಾ" ಆಯ್ಕೆಮಾಡಿ.',
              'कोई योजना मेल नहीं खाई। कृपया फ़िल्टर साफ़ करें या "सभी" चुनें।'
            )}
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-5 md:grid-cols-2">
          {schemes.map((s) => {
            const loc = localizeSchemeDisplay(s.id, language, s.name, s.benefits);
            return (
              <Card key={s.id} className="flex flex-col justify-between">
                <CardContent className="space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex gap-1.5">
                      <Badge variant={s.government_level === "Central" ? "info" : "teal"}>
                        {localizeLevel(s.government_level, language)}
                      </Badge>
                      <Badge variant="default">{localizeCategory(s.category, language)}</Badge>
                    </div>
                    <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-700">
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      {tr(language, "Verified", "ಪರಿಶೀಲಿತ", "सत्यापित")} {s.last_verified_at}
                    </span>
                  </div>

                  <Link to={`/schemes/${s.id}`} className="block">
                    <h3 className="text-base font-bold text-[#0F2744] hover:text-blue-700">
                      {loc.name}
                    </h3>
                  </Link>
                  <p className="text-xs font-medium text-slate-500">{s.department}</p>
                  <p className="text-sm text-slate-600 line-clamp-2">{s.description}</p>
                  <div className="rounded-xl bg-slate-50 p-3 text-xs text-slate-700">
                    <span className="font-semibold text-[#0F2744]">
                      {tr(language, "Benefits", "ಪ್ರಯೋಜನಗಳು", "लाभ")}:{" "}
                    </span>
                    {loc.benefits}
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-100 text-xs">
                    <span className="text-slate-500">
                      {tr(language, "States", "ರಾಜ್ಯಗಳು", "राज्य")}: {s.state_applicability.join(", ")}
                    </span>
                    <div className="flex items-center gap-3">
                      <Link to={`/schemes/${s.id}`} className="font-semibold text-blue-700 hover:underline">
                        {tr(language, "View Details", "ವಿವರ ನೋಡಿ", "विवरण देखें")}
                      </Link>
                      <a
                        href={s.application_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 font-semibold text-teal-700 hover:underline"
                      >
                        {tr(language, "Official Site", "ಅಧಿಕೃತ ತಾಣ", "आधिकारिक साइट")} <ExternalLink className="h-3 w-3" />
                      </a>
                    </div>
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
