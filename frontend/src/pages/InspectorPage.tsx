import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Clock,
  Cpu,
  Play,
} from "lucide-react";
import { api } from "../api/client";
import { AppShell } from "../components/layout/AppShell";
import { Alert, Badge, Button, Card, CardContent, CardHeader, Input } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { tr } from "../i18n/translations";
import { AgentRunResponse, AgentStepTrace } from "../types";

interface RunListItem {
  run_id: string;
  created_at: string;
  steps_count: number;
  total_time_ms: number;
  status: string;
  agents: string[];
}

const EXPECTED_PIPELINE = [
  "Intent Agent",
  "Scheme Discovery Agent",
  "Eligibility Agent",
  "Document Agent",
  "Verification Agent",
  "Guidance Agent",
];

export const InspectorPage: React.FC = () => {
  const { language } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const [recentRuns, setRecentRuns] = useState<RunListItem[]>([]);
  const [selectedRunId, setSelectedRunId] = useState(
    searchParams.get("runId") || searchParams.get("run") || ""
  );
  const [traces, setTraces] = useState<AgentStepTrace[]>([]);
  const [totalMs, setTotalMs] = useState<number>(0);

  const [testPrompt, setTestPrompt] = useState(
    "I am a 20-year-old engineering student from Karnataka. My family's annual income is ₹1.5 lakh. I need financial assistance for my education."
  );
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadRuns = async () => {
    try {
      const res = await api.get<RunListItem[]>("/api/agents/runs");
      setRecentRuns(res.data);
      if (!selectedRunId && res.data.length > 0) {
        setSelectedRunId(res.data[0].run_id);
      }
    } catch {
      // ignore if none yet
    }
  };

  const loadRunTrace = async (runId: string) => {
    if (!runId) return;
    try {
      const res = await api.get(`/api/agents/${runId}`);
      setTraces(res.data.traces || []);
      setTotalMs(res.data.total_execution_time_ms || 0);
    } catch {
      setError(
        tr(
          language,
          "Could not load execution trace for the selected run.",
          "ಆಯ್ದ ರನ್‌ಗಾಗಿ ಏಜೆಂಟ್ ಟ್ರೇಸ್ ಲೋಡ್ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.",
          "चयनित रन का निष्पादन ट्रेस लोड नहीं हो सका।"
        )
      );
    }
  };

  useEffect(() => {
    loadRuns();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (selectedRunId) {
      loadRunTrace(selectedRunId);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedRunId]);

  const handleRunLiveDemo = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!testPrompt.trim()) return;
    setRunning(true);
    setError(null);
    try {
      const res = await api.post<AgentRunResponse>("/api/agents/run", {
        message: testPrompt,
        language,
        save_recommendations: false,
      });
      setSelectedRunId(res.data.run_id);
      setSearchParams({ runId: res.data.run_id });
      setTraces(res.data.traces);
      setTotalMs(res.data.total_execution_time_ms);
      await loadRuns();
    } catch {
      setError(
        tr(
          language,
          "Agent workflow execution failed.",
          "ಏಜೆಂಟ್ ವರ್ಕ್‌ಫ್ಲೋ ವಿಫಲವಾಗಿದೆ.",
          "एजेंट वर्कफ़्लो निष्पादन विफल रहा।"
        )
      );
    } finally {
      setRunning(false);
    }
  };

  const traceByName = new Map(traces.map((step) => [step.agent_name, step]));

  return (
    <AppShell>
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#0F2744] flex items-center gap-2">
            <Activity className="h-6 w-6 text-teal-600" />
            {tr(language, "Agent Inspector Mode", "ಏಜೆಂಟ್ ಇನ್ಸ್‌ಪೆಕ್ಟರ್ ಮೋಡ್", "एजेंट इंस्पेक्टर मोड")}
          </h1>
          <p className="text-sm text-slate-600">
            {tr(
              language,
              "Live LangGraph multi-agent execution trace, structured handoffs, official citations, and timing telemetry.",
              "ಲೈವ್ LangGraph ಬಹು-ಏಜೆಂಟ್ ಟ್ರೇಸ್, ಅಧಿಕೃತ ಮೂಲಗಳು ಮತ್ತು ಸಮಯದ ವಿವರಗಳು.",
              "लाइव LangGraph मल्टी-एजेंट निष्पादन ट्रेस, आधिकारिक स्रोत और समय विवरण।"
            )}
          </p>
        </div>
        {selectedRunId && (
          <Badge variant="teal">
            {tr(language, "Run", "ರನ್", "रन")} {selectedRunId.slice(0, 8)} • {totalMs} ms
          </Badge>
        )}
      </div>

      {/* Live Trigger Bar */}
      <Card>
        <CardHeader className="font-bold text-[#0F2744] flex items-center gap-2">
          <Cpu className="h-4 w-4 text-teal-600" />
          {tr(language, "Trigger & Inspect Live Multi-Agent Execution", "ಲೈವ್ ಬಹು-ಏಜೆಂಟ್ ಪರಿಶೀಲನೆ ನಡೆಸಿ", "लाइव मल्टी-एजेंट निष्पादन चलाएँ और जांचें")}
        </CardHeader>
        <CardContent className="space-y-3">
          <form onSubmit={handleRunLiveDemo} className="flex flex-col gap-2 sm:flex-row">
            <Input
              value={testPrompt}
              onChange={(e) => setTestPrompt(e.target.value)}
              placeholder={tr(
                language,
                "Enter any citizen query to trace all 6 LangGraph agents...",
                "ಎಲ್ಲಾ 6 ಏಜೆಂಟ್‌ಗಳನ್ನು ಪರಿಶೀಲಿಸಲು ಪ್ರಶ್ನೆ ನಮೂದಿಸಿ...",
                "सभी 6 एजेंटों को ट्रेस करने के लिए प्रश्न दर्ज करें..."
              )}
            />
            <Button type="submit" disabled={running} className="shrink-0">
              <Play className="h-4 w-4" />
              {running
                ? tr(language, "Executing...", "ನಡೆಯುತ್ತಿದೆ...", "चल रहा है...")
                : tr(language, "Run & Trace", "ರನ್ ಮತ್ತು ಟ್ರೇಸ್", "चलाएँ व ट्रेस करें")}
            </Button>
          </form>

          {recentRuns.length > 0 && (
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="font-semibold text-slate-500">
                {tr(language, "Recent Runs", "ಇತ್ತೀಚಿನ ರನ್‌ಗಳು", "हाल के रन")}:
              </span>
              {recentRuns.slice(0, 6).map((r) => (
                <button
                  key={r.run_id}
                  type="button"
                  onClick={() => {
                    setSelectedRunId(r.run_id);
                    setSearchParams({ runId: r.run_id });
                  }}
                  className={`rounded-full px-3 py-1 font-mono transition-colors ${
                    selectedRunId === r.run_id
                      ? "bg-[#0F2744] text-white"
                      : "border border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100"
                  }`}
                >
                  {r.run_id.slice(0, 8)} ({r.steps_count}, {r.total_time_ms}ms)
                </button>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {error && <Alert variant="danger">{error}</Alert>}

      {/* Visual Supervisor Pipeline Graph */}
      <Card>
        <CardHeader className="font-bold text-[#0F2744]">
          {tr(language, "LangGraph Supervisor Workflow Visualization", "LangGraph ಮೇಲ್ವಿಚಾರಕ ಹಂತಗಳು", "LangGraph सुपरवाइज़र वर्कफ़्लो")}
        </CardHeader>
        <CardContent>
          <div className="flex flex-wrap items-center gap-2">
            {EXPECTED_PIPELINE.map((name, idx) => {
              const step = traceByName.get(name);
              const isExecuted = Boolean(step);
              const badgeColor = !isExecuted
                ? "border-slate-200 bg-slate-50 text-slate-400"
                : step?.status === "warning"
                ? "border-amber-300 bg-amber-50 text-amber-900"
                : step?.status === "failed"
                ? "border-rose-300 bg-rose-50 text-rose-900"
                : "border-teal-300 bg-teal-50 text-teal-950";

              return (
                <React.Fragment key={name}>
                  <div className={`rounded-xl border px-3.5 py-2.5 text-xs ${badgeColor}`}>
                    <div className="font-bold flex items-center gap-1.5">
                      {isExecuted ? (
                        step?.status === "warning" ? (
                          <AlertTriangle className="h-3.5 w-3.5 text-amber-600" />
                        ) : (
                          <CheckCircle2 className="h-3.5 w-3.5 text-teal-600" />
                        )
                      ) : (
                        <Clock className="h-3.5 w-3.5" />
                      )}
                      {name}
                    </div>
                    <div className="mt-0.5 text-[11px] opacity-80">
                      {isExecuted
                        ? `${step?.execution_time_ms} ms • ${step?.status}`
                        : tr(language, "Conditional Skip / Pending", "ಷರತ್ತುಬದ್ಧ ಸ್ಕಿಪ್ / ಬಾಕಿ", "सशर्त स्किप / लंबित")}
                    </div>
                  </div>
                  {idx < EXPECTED_PIPELINE.length - 1 && (
                    <ArrowRight className="h-4 w-4 text-slate-400 hidden sm:block" />
                  )}
                </React.Fragment>
              );
            })}
          </div>
        </CardContent>
      </Card>

      {traces.length === 0 ? (
        <Card>
          <CardContent className="py-10 text-center text-sm text-slate-500">
            {tr(
              language,
              "Trigger a run above (or send a message in AI Citizen Assistant) to inspect detailed agent traces.",
              "ವಿವರವಾದ ಏಜೆಂಟ್ ಟ್ರೇಸ್ ನೋಡಲು ಮೇಲಿನ ರನ್ ಪ್ರಾರಂಭಿಸಿ ಅಥವಾ AI ಸಹಾಯಕದಲ್ಲಿ ಪ್ರಶ್ನೆ ಕೇಳಿ.",
              "विस्तृत एजेंट ट्रेस देखने के लिए ऊपर रन चलाएँ या AI सहायक में प्रश्न पूछें।"
            )}
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {traces.map((step) => (
            <Card key={`${step.step_order}-${step.agent_name}`}>
              <CardHeader className="flex flex-wrap items-center justify-between gap-2 py-3">
                <div className="flex items-center gap-2">
                  <span className="flex h-6 w-6 items-center justify-center rounded-full bg-[#0F2744] text-xs font-bold text-white">
                    {step.step_order}
                  </span>
                  <span className="font-bold text-[#0F2744]">{step.agent_name}</span>
                  <Badge
                    variant={
                      step.status === "completed"
                        ? "success"
                        : step.status === "warning"
                        ? "warning"
                        : "danger"
                    }
                  >
                    {step.status}
                  </Badge>
                </div>
                <span className="font-mono text-xs text-slate-500">{step.execution_time_ms} ms</span>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="grid gap-3 lg:grid-cols-2 text-xs">
                  <div>
                    <div className="mb-1 font-semibold text-slate-500 uppercase">
                      {tr(language, "Input Summary", "ಇನ್‌ಪುಟ್ ಸಾರಾಂಶ", "इनपुट सारांश")}
                    </div>
                    <pre className="overflow-x-auto rounded-xl bg-slate-50 border border-slate-200 p-3 text-slate-700">
                      {JSON.stringify(step.input_summary, null, 2)}
                    </pre>
                  </div>
                  <div>
                    <div className="mb-1 font-semibold text-slate-500 uppercase">
                      {tr(language, "Output Summary", "ಔಟ್‌ಪುಟ್ ಸಾರಾಂಶ", "आउटपुट सारांश")}
                    </div>
                    <pre className="overflow-x-auto rounded-xl bg-slate-50 border border-slate-200 p-3 text-slate-700">
                      {JSON.stringify(step.output_summary, null, 2)}
                    </pre>
                  </div>
                </div>

                {step.warnings && step.warnings.length > 0 && (
                  <Alert variant="warning">
                    {step.warnings.map((w, idx) => (
                      <div key={idx}>• {w}</div>
                    ))}
                  </Alert>
                )}

                {step.citations && step.citations.length > 0 && (
                  <div className="text-xs">
                    <div className="mb-1 font-semibold text-slate-600">
                      {tr(language, "Retrieved Source References", "ಪಡೆದ ಅಧಿಕೃತ ಮೂಲಗಳು", "प्राप्त स्रोत संदर्भ")} ({step.citations.length})
                    </div>
                    <div className="grid gap-2 md:grid-cols-2">
                      {step.citations.map((c, idx) => (
                        <div key={idx} className="rounded-lg border border-slate-200 bg-slate-50 p-2.5">
                          <div className="font-semibold text-[#0F2744]">{c.document_title}</div>
                          <div className="text-slate-500">
                            {c.department} • {tr(language, "Verified", "ಪರಿಶೀಲಿತ", "सत्यापित")} {c.last_verified_at}
                          </div>
                          <a
                            href={c.source_url}
                            target="_blank"
                            rel="noreferrer"
                            className="text-teal-700 hover:underline break-all"
                          >
                            {c.source_url}
                          </a>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </AppShell>
  );
};
