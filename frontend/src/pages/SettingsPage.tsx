import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Globe, Server, Settings, Trash2 } from "lucide-react";
import { api } from "../api/client";
import { AppShell } from "../components/layout/AppShell";
import { Alert, Badge, Button, Card, CardContent, CardHeader, Select } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { SupportedLanguage } from "../types";

export const SettingsPage: React.FC = () => {
  const { user, language, setLanguage, logout } = useAuth();
  const navigate = useNavigate();
  const [health, setHealth] = useState<Record<string, any> | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.get("/api/health").then((res) => setHealth(res.data)).catch(() => {});
  }, []);

  const handleLanguageChange = async (lang: SupportedLanguage) => {
    setLanguage(lang);
    if (user) {
      try {
        await api.put("/api/citizen/profile", { preferred_language: lang });
        setMsg("Preferred language saved.");
      } catch {
        setError("Updated locally, but failed to persist preference on server.");
      }
    }
  };

  const handleDeleteAccount = async () => {
    if (!user) return;
    const confirmed = window.confirm(
      "Permanently delete your account, profile, documents, and tracking history? This cannot be undone."
    );
    if (!confirmed) return;
    try {
      await api.delete("/api/citizen/account");
      logout();
      navigate("/");
    } catch {
      setError("Failed to delete citizen account.");
    }
  };

  return (
    <AppShell>
      <div>
        <h1 className="text-2xl font-bold text-[#0F2744] flex items-center gap-2">
          <Settings className="h-6 w-6 text-teal-600" />
          Settings, Language & System Diagnostics
        </h1>
        <p className="text-sm text-slate-600">
          Configure multilingual text experience, inspect live backend AI/RAG/OCR components, and manage data consent.
        </p>
      </div>

      {msg && <Alert variant="success">{msg}</Alert>}
      {error && <Alert variant="danger">{error}</Alert>}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader className="font-bold text-[#0F2744] flex items-center gap-2">
            <Globe className="h-4 w-4 text-teal-600" />
            Multilingual Preferences (English / Kannada / Hindi)
          </CardHeader>
          <CardContent className="space-y-4 text-sm">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Interface & Assistant Language
              </label>
              <Select
                value={language}
                onChange={(e) => handleLanguageChange(e.target.value as SupportedLanguage)}
              >
                <option value="en">English</option>
                <option value="kn">ಕನ್ನಡ (Kannada)</option>
                <option value="hi">हिन्दी (Hindi)</option>
              </Select>
            </div>
            {health?.bhashini && (
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-[#0F2744]">{health.bhashini.provider}</span>
                  <Badge variant={health.bhashini.configured ? "success" : "warning"}>
                    {health.bhashini.configured ? "Configured" : "Not Configured"}
                  </Badge>
                </div>
                <p className="text-slate-600">{health.bhashini.message}</p>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="font-bold text-[#0F2744] flex items-center gap-2">
            <Server className="h-4 w-4 text-teal-600" />
            Live Platform & AI Engine Status
          </CardHeader>
          <CardContent className="space-y-2.5 text-xs">
            {!health ? (
              <p className="text-slate-500">Connecting to backend health telemetry...</p>
            ) : (
              <div className="grid grid-cols-2 gap-2.5">
                <div className="rounded-lg bg-slate-50 p-3">
                  <div className="text-slate-500">Database Backend</div>
                  <div className="font-bold text-[#0F2744] uppercase">{health.database_backend}</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3">
                  <div className="text-slate-500">Verified Schemes</div>
                  <div className="font-bold text-[#0F2744]">{health.schemes_indexed}</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3">
                  <div className="text-slate-500">Qdrant Vector Store</div>
                  <div className="font-bold text-[#0F2744]">
                    {health.qdrant_mode} ({health.qdrant_points} chunks)
                  </div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3">
                  <div className="text-slate-500">OCR Engine</div>
                  <div className="font-bold text-[#0F2744]">{health.ocr_backend}</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 col-span-2">
                  <div className="text-slate-500">Embeddings & LLM Config</div>
                  <div className="font-bold text-[#0F2744]">
                    Embedder: {health.embedding_provider} • Gemini API:{" "}
                    {health.gemini_configured ? "Configured" : "Unset (Using Ollama / Deterministic Fallback)"}
                  </div>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {user && (
        <Card>
          <CardHeader className="font-bold text-rose-700">Privacy & Consent Revocation</CardHeader>
          <CardContent className="flex flex-wrap items-center justify-between gap-4 text-sm">
            <p className="text-slate-600 max-w-2xl">
              Permanently erase your citizen account, stored profile, chat logs, uploaded documents, and progress history from SEVA SETU AI.
            </p>
            <Button variant="danger" onClick={handleDeleteAccount}>
              <Trash2 className="h-4 w-4" /> Delete My Data & Account
            </Button>
          </CardContent>
        </Card>
      )}
    </AppShell>
  );
};
