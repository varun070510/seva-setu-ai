import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, ShieldCheck, UserPlus, LogIn } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { tr } from "../i18n/translations";
import { SupportedLanguage } from "../types";
import { Alert, Button, Card, CardContent, Input, Select } from "../components/ui/primitives";

export const AuthPage: React.FC = () => {
  const { login, register, language } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState<"login" | "register">("login");

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [preferredLanguage, setPreferredLanguage] = useState<SupportedLanguage>(language);
  const [consentGiven, setConsentGiven] = useState(false);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (mode === "register" && !consentGiven) {
      setError(
        tr(
          language,
          "Please confirm explicit consent to store your citizen profile and scheme tracking data.",
          "ನಿಮ್ಮ ನಾಗರಿಕ ಪ್ರೊಫೈಲ್ ಮತ್ತು ಯೋಜನೆ ಮಾಹಿತಿಯನ್ನು ಸಂಗ್ರಹಿಸಲು ದಯವಿಟ್ಟು ಒಪ್ಪಿಗೆ ನೀಡಿ.",
          "अपनी नागरिक प्रोफ़ाइल और योजना डेटा सहेजने हेतु कृपया सहमति की पुष्टि करें।"
        )
      );
      return;
    }

    setLoading(true);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await register({
          name,
          email,
          password,
          preferred_language: preferredLanguage,
          consent_given: consentGiven,
        });
      }
      navigate("/dashboard");
    } catch (err: any) {
      const detail = err?.response?.data?.detail;
      if (typeof detail === "string") {
        setError(detail);
      } else if (Array.isArray(detail) && detail.length > 0) {
        setError(detail.map((d: any) => d?.msg || "Invalid input").join("; "));
      } else if (err?.response?.status >= 500 && !err?.response?.data?.detail) {
        setError(
          tr(
            language,
            "Cannot reach the backend API at port 8000. Please verify the FastAPI server is running.",
            "ಪೋರ್ಟ್ 8000 ರಲ್ಲಿ ಬ್ಯಾಕೆಂಡ್ API ಸಂಪರ್ಕ ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. FastAPI ಸರ್ವರ್ ಚಾಲನೆಯಲ್ಲಿದೆಯೇ ಪರಿಶೀಲಿಸಿ.",
            "पोर्ट 8000 पर बैकएंड API से संपर्क नहीं हो सका। कृपया FastAPI सर्वर चालू होने की जांच करें।"
          )
        );
      } else if (err?.response?.status >= 500) {
        setError(`Backend server error (HTTP ${err.response.status}).`);
      } else if (err?.request && !err?.response) {
        setError(
          tr(
            language,
            "Cannot reach the backend API at port 8000. Please verify the FastAPI server is running.",
            "ಪೋರ್ಟ್ 8000 ರಲ್ಲಿ ಬ್ಯಾಕೆಂಡ್ API ಸಂಪರ್ಕ ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. FastAPI ಸರ್ವರ್ ಚಾಲನೆಯಲ್ಲಿದೆಯೇ ಪರಿಶೀಲಿಸಿ.",
            "पोर्ट 8000 पर बैकएंड API से संपर्क नहीं हो सका। कृपया FastAPI सर्वर चालू होने की जांच करें।"
          )
        );
      } else {
        setError(
          tr(
            language,
            "Authentication failed. Please check your details.",
            "ದೃಢೀಕರಣ ವಿಫಲವಾಗಿದೆ. ದಯವಿಟ್ಟು ನಿಮ್ಮ ವಿವರಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
            "प्रमाणीकरण विफल रहा। कृपया अपना विवरण जांचें।"
          )
        );
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col justify-center px-4 py-12">
      <div className="mx-auto w-full max-w-md space-y-6">
        <div className="flex items-center justify-between">
          <Link to="/" className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-[#0F2744]">
            <ArrowLeft className="h-4 w-4" />
            {tr(language, "Back to Home", "ಮುಖಪುಟಕ್ಕೆ ಹಿಂತಿರುಗಿ", "होम पेज पर लौटें")}
          </Link>
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-teal-600" />
            <span className="font-extrabold text-[#0F2744]">
              {tr(language, "SEVA SETU AI", "ಸೇವಾ ಸೇತು AI", "सेवा सेतु AI")}
            </span>
          </div>
        </div>

        <Card>
          <CardContent className="space-y-6 p-7">
            <div className="grid grid-cols-2 gap-2 rounded-xl bg-slate-100 p-1">
              <button
                type="button"
                onClick={() => {
                  setMode("login");
                  setError(null);
                }}
                className={`flex items-center justify-center gap-2 rounded-lg py-2 text-sm font-semibold transition-all ${
                  mode === "login" ? "bg-white text-[#0F2744] shadow-sm" : "text-slate-600"
                }`}
              >
                <LogIn className="h-4 w-4" />
                {tr(language, "Sign In", "ಸೈನ್ ಇನ್", "लॉग इन")}
              </button>
              <button
                type="button"
                onClick={() => {
                  setMode("register");
                  setError(null);
                }}
                className={`flex items-center justify-center gap-2 rounded-lg py-2 text-sm font-semibold transition-all ${
                  mode === "register" ? "bg-white text-[#0F2744] shadow-sm" : "text-slate-600"
                }`}
              >
                <UserPlus className="h-4 w-4" />
                {tr(language, "Register", "ನೋಂದಣಿ", "पंजीकरण")}
              </button>
            </div>

            {error && <Alert variant="danger">{error}</Alert>}

            <form onSubmit={handleSubmit} className="space-y-4">
              {mode === "register" && (
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    {tr(language, "Full Name", "ಪೂರ್ಣ ಹೆಸರು", "पूरा नाम")}
                  </label>
                  <Input
                    required
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder={tr(language, "e.g., Aarav Kumar", "ಉದಾ: ಆರವ್ ಕುಮಾರ್", "उदा: आरव कुमार")}
                  />
                </div>
              )}

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  {tr(language, "Email Address", "ಇಮೇಲ್ ವಿಳಾಸ", "ईमेल पता")}
                </label>
                <Input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="citizen@example.com"
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">
                  {tr(language, "Password", "ಪಾಸ್‌ವರ್ಡ್", "पासवर्ड")}
                </label>
                <Input
                  type="password"
                  required
                  minLength={6}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={tr(language, "Minimum 6 characters", "ಕನಿಷ್ಠ 6 ಅಕ್ಷರಗಳು", "न्यूनतम 6 अक्षर")}
                />
              </div>

              {mode === "register" && (
                <>
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-slate-700">
                      {tr(language, "Preferred Language", "ಆದ್ಯತೆಯ ಭಾಷೆ", "पसंदीदा भाषा")}
                    </label>
                    <Select
                      value={preferredLanguage}
                      onChange={(e) => setPreferredLanguage(e.target.value as SupportedLanguage)}
                    >
                      <option value="en">English</option>
                      <option value="kn">ಕನ್ನಡ (Kannada)</option>
                      <option value="hi">हिन्दी (Hindi)</option>
                    </Select>
                  </div>

                  <label className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
                    <input
                      type="checkbox"
                      checked={consentGiven}
                      onChange={(e) => setConsentGiven(e.target.checked)}
                      className="mt-0.5 h-4 w-4 rounded border-slate-300 text-teal-600"
                    />
                    <span>
                      {tr(
                        language,
                        "I consent to SEVA SETU AI storing my non-sensitive profile, scheme recommendations, and self-tracked progress. No Aadhaar or bank numbers are required, and I can delete my data at any time.",
                        "ನನ್ನ ಪ್ರೊಫೈಲ್, ಯೋಜನೆ ಶಿಫಾರಸುಗಳು ಮತ್ತು ಸ್ವಯಂ-ಟ್ರ್ಯಾಕ್ ಮಾಡಿದ ಪ್ರಗತಿಯನ್ನು ಸಂಗ್ರಹಿಸಲು ಸೇವಾ ಸೇತು AI ಗೆ ನಾನು ಒಪ್ಪಿಗೆ ನೀಡುತ್ತೇನೆ. ಆಧಾರ್ ಅಥವಾ ಬ್ಯಾಂಕ್ ಸಂಖ್ಯೆಗಳು ಬೇಕಾಗಿಲ್ಲ ಮತ್ತು ಯಾವುದೇ ಸಮಯದಲ್ಲಿ ಡೇಟಾವನ್ನು ಅಳಿಸಬಹುದು.",
                        "मैं सेवा सेतु AI को अपनी प्रोफ़ाइल, योजना अनुशंसाएँ और स्व-ट्रैक की गई प्रगति सहेजने की सहमति देता हूँ। आधार या बैंक संख्या की आवश्यकता नहीं है, और मैं कभी भी डेटा हटा सकता हूँ।"
                      )}
                    </span>
                  </label>
                </>
              )}

              <Button type="submit" className="w-full" size="lg" disabled={loading}>
                {loading
                  ? tr(language, "Processing...", "ಪ್ರಕ್ರಿಯೆ ನಡೆಯುತ್ತಿದೆ...", "प्रक्रिया जारी है...")
                  : mode === "login"
                  ? tr(language, "Sign In to Platform", "ಪ್ಲಾಟ್‌ಫಾರ್ಮ್‌ಗೆ ಸೈನ್ ಇನ್ ಮಾಡಿ", "प्लेटफ़ॉर्म में लॉग इन करें")
                  : tr(language, "Create Citizen Account", "ನಾಗರಿಕ ಖಾತೆ ರಚಿಸಿ", "नागरिक खाता बनाएँ")}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};
