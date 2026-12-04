import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Bell, Globe, Server, Settings, Trash2 } from "lucide-react";
import { api } from "../api/client";
import { AppShell } from "../components/layout/AppShell";
import { Alert, Badge, Button, Card, CardContent, CardHeader, Select } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { tr } from "../i18n/translations";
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
        setMsg(tr(lang, "Preferred language saved.", "ಆದ್ಯತೆಯ ಭಾಷೆಯನ್ನು ಉಳಿಸಲಾಗಿದೆ.", "पसंदीदा भाषा सहेजी गई।"));
      } catch {
        setError(
          tr(
            lang,
            "Updated locally, but failed to persist preference on server.",
            "ಸ್ಥಳೀಯವಾಗಿ ಬದಲಾಗಿದೆ, ಆದರೆ ಸರ್ವರ್‌ನಲ್ಲಿ ಉಳಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.",
            "स्थानीय रूप से अपडेट हुआ, लेकिन सर्वर पर सहेजने में विफल।"
          )
        );
      }
    }
  };

  const handleDeleteAccount = async () => {
    if (!user) return;
    const confirmed = window.confirm(
      tr(
        language,
        "Permanently delete your account, profile, documents, and tracking history? This cannot be undone.",
        "ನಿಮ್ಮ ಖಾತೆ, ಪ್ರೊಫೈಲ್, ದಾಖಲೆಗಳು ಮತ್ತು ಇತಿಹಾಸವನ್ನು ಶಾಶ್ವತವಾಗಿ ಅಳಿಸಬೇಕೇ?",
        "क्या आप अपना खाता, प्रोफ़ाइल, दस्तावेज़ और इतिहास स्थायी रूप से हटाना चाहते हैं?"
      )
    );
    if (!confirmed) return;
    try {
      await api.delete("/api/citizen/account");
      logout();
      navigate("/");
    } catch {
      setError(tr(language, "Failed to delete citizen account.", "ಖಾತೆ ಅಳಿಸಲು ವಿಫಲವಾಗಿದೆ.", "खाता हटाने में विफल।"));
    }
  };

  return (
    <AppShell>
      <div>
        <h1 className="text-2xl font-bold text-[#0F2744] flex items-center gap-2">
          <Settings className="h-6 w-6 text-teal-600" />
          {tr(language, "Settings, Language & System Diagnostics", "ಸೆಟ್ಟಿಂಗ್‌ಗಳು, ಭಾಷೆ ಮತ್ತು ಸಿಸ್ಟಮ್ ಸ್ಥಿತಿ", "सेटिंग्स, भाषा और सिस्टम स्थिति")}
        </h1>
        <p className="text-sm text-slate-600">
          {tr(
            language,
            "Configure multilingual experience, inspect backend AI/RAG/OCR status, and manage consent.",
            "ಭಾಷಾ ಆಯ್ಕೆ, ಬ್ಯಾಕೆಂಡ್ AI/RAG/OCR ಸ್ಥಿತಿ ಮತ್ತು ಡೇಟಾ ಸಮ್ಮತಿಯನ್ನು ನಿರ್ವಹಿಸಿ.",
            "बहुभाषी अनुभव, बैकएंड AI/RAG/OCR स्थिति और डेटा सहमति प्रबंधित करें।"
          )}
        </p>
      </div>

      {msg && <Alert variant="success">{msg}</Alert>}
      {error && <Alert variant="danger">{error}</Alert>}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader className="font-bold text-[#0F2744] flex items-center gap-2">
            <Globe className="h-4 w-4 text-teal-600" />
            {tr(language, "Multilingual Preferences (English / Kannada / Hindi)", "ಭಾಷಾ ಆದ್ಯತೆಗಳು (English / ಕನ್ನಡ / हिन्दी)", "भाषा प्राथमिकताएँ (English / ಕನ್ನಡ / हिन्दी)")}
          </CardHeader>
          <CardContent className="space-y-4 text-sm">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                {tr(language, "Interface & Assistant Language", "ಇಂಟರ್‌ಫೇಸ್ ಮತ್ತು ಸಹಾಯಕ ಭಾಷೆ", "इंटरफ़ेस और सहायक भाषा")}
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
                    {health.bhashini.configured
                      ? tr(language, "Configured", "ಕಾನ್ಫಿಗರ್ ಆಗಿದೆ", "कॉन्फ़िगर किया गया")
                      : tr(language, "Not Configured", "ಕಾನ್ಫಿಗರ್ ಆಗಿಲ್ಲ", "कॉन्फ़िगर नहीं")}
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
            {tr(language, "Live Platform & AI Engine Status", "ಲೈವ್ ಪ್ಲಾಟ್‌ಫಾರ್ಮ್ ಮತ್ತು AI ಎಂಜಿನ್ ಸ್ಥಿತಿ", "लाइव प्लेटफ़ॉर्म और AI इंजन स्थिति")}
          </CardHeader>
          <CardContent className="space-y-2.5 text-xs">
            {!health ? (
              <p className="text-slate-500">
                {tr(language, "Connecting to backend health telemetry...", "ಬ್ಯಾಕೆಂಡ್ ಸ್ಥಿತಿ ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ...", "बैकएंड स्थिति जोड़ी जा रही है...")}
              </p>
            ) : (
              <div className="grid grid-cols-2 gap-2.5">
                <div className="rounded-lg bg-slate-50 p-3">
                  <div className="text-slate-500">{tr(language, "Database Backend", "ಡೇಟಾಬೇಸ್ ಬ್ಯಾಕೆಂಡ್", "डेटाबेस बैकएंड")}</div>
                  <div className="font-bold text-[#0F2744] uppercase">{health.database_backend}</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3">
                  <div className="text-slate-500">{tr(language, "Verified Schemes", "ಪರಿಶೀಲಿತ ಯೋಜನೆಗಳು", "सत्यापित योजनाएँ")}</div>
                  <div className="font-bold text-[#0F2744]">{health.schemes_indexed}</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3">
                  <div className="text-slate-500">{tr(language, "Qdrant Vector Store", "Qdrant ವೆಕ್ಟರ್ ಸಂಗ್ರಹ", "Qdrant वेक्टर स्टोर")}</div>
                  <div className="font-bold text-[#0F2744]">
                    {health.qdrant_mode} ({health.qdrant_points})
                  </div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3">
                  <div className="text-slate-500">{tr(language, "OCR Engine", "OCR ಎಂಜಿನ್", "OCR इंजन")}</div>
                  <div className="font-bold text-[#0F2744]">{health.ocr_backend}</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 col-span-2">
                  <div className="text-slate-500">{tr(language, "Embeddings & LLM Config", "ಎಂಬೆಡಿಂಗ್ ಮತ್ತು LLM ಸೆಟ್ಟಿಂಗ್", "एम्बेडिंग व LLM स्थिति")}</div>
                  <div className="font-bold text-[#0F2744]">
                    {health.embedding_provider} •{" "}
                    {health.groq_configured
                      ? `Groq (${health.groq_model || "qwen/qwen3.8-27b"}): ${tr(language, "Configured", "ಸಕ್ರಿಯ", "सक्रिय")}`
                      : health.gemini_configured
                        ? `Gemini: ${tr(language, "Configured", "ಸಕ್ರಿಯ", "सक्रिय")}`
                        : `Groq (${health.groq_model || "qwen/qwen3.8-27b"}): ${tr(language, "Unset (Deterministic Fallback)", "ಅನ್‌ಸೆಟ್ (ನಿರ್ಧಾರಾತ್ಮಕ ಮೋಡ್)", "सेट नहीं (डिटरमिनिस्टिक मोड)")}`}
                  </div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 col-span-2 flex items-center justify-between gap-2">
                  <div>
                    <div className="text-slate-500">{tr(language, "Email Notification Provider", "ಇಮೇಲ್ ಅಧಿಸೂಚನೆ ಪೂರೈಕೆದಾರ", "ईमेल सूचना प्रदाता")}</div>
                    <div className="font-bold text-[#0F2744]">
                      {health.email_configured
                        ? `${health.email_provider}: ${tr(language, "Configured", "ಸಕ್ರಿಯ", "सक्रिय")}`
                        : tr(language, "Unset (In-App Center Active)", "ಸೆಟ್ ಆಗಿಲ್ಲ (ಇನ್-ಆ್ಯಪ್ ಕೇಂದ್ರ ಸಕ್ರಿಯ)", "सेट नहीं (इन-ऐप केंद्र सक्रिय)")}
                    </div>
                  </div>
                  <Link to="/notifications/settings" className="inline-flex items-center gap-1 font-semibold text-teal-700 hover:underline">
                    <Bell className="h-3.5 w-3.5" />
                    {tr(language, "Notification Settings", "ಅಧಿಸೂಚನೆ ಸೆಟ್ಟಿಂಗ್‌ಗಳು", "सूचना सेटिंग्स")}
                  </Link>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {user && (
        <Card>
          <CardHeader className="font-bold text-rose-700">
            {tr(language, "Privacy & Consent Revocation", "ಗೌಪ್ಯತೆ ಮತ್ತು ಡೇಟಾ ಅಳಿಸುವಿಕೆ", "गोपनीयता और डेटा हटाना")}
          </CardHeader>
          <CardContent className="flex flex-wrap items-center justify-between gap-4 text-sm">
            <p className="text-slate-600 max-w-2xl">
              {tr(
                language,
                "Permanently erase your citizen account, stored profile, chat logs, uploaded documents, and progress history from SEVA SETU AI.",
                "ಸೇವಾ ಸೇತು AI ನಿಂದ ನಿಮ್ಮ ಖಾತೆ, ಪ್ರೊಫೈಲ್, ಚಾಟ್ ಇತಿಹಾಸ, ದಾಖಲೆಗಳು ಮತ್ತು ಪ್ರಗತಿ ವಿವರಗಳನ್ನು ಶಾಶ್ವತವಾಗಿ ಅಳಿಸಿ.",
                "सेवा सेतु AI से अपना खाता, प्रोफ़ाइल, चैट लॉग, अपलोड दस्तावेज़ और प्रगति इतिहास स्थायी रूप से हटाएँ।"
              )}
            </p>
            <Button variant="danger" onClick={handleDeleteAccount}>
              <Trash2 className="h-4 w-4" /> {tr(language, "Delete My Data & Account", "ನನ್ನ ಡೇಟಾ ಮತ್ತು ಖಾತೆ ಅಳಿಸಿ", "मेरा डेटा और खाता हटाएँ")}
            </Button>
          </CardContent>
        </Card>
      )}
    </AppShell>
  );
};
