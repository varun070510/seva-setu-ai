import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Save, User } from "lucide-react";
import { api } from "../api/client";
import { AppShell } from "../components/layout/AppShell";
import { Alert, Button, Card, CardContent, CardHeader, Input, Select } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { tr } from "../i18n/translations";
import { CitizenProfile } from "../types";

export const ProfilePage: React.FC = () => {
  const { user, language } = useAuth();
  const [profile, setProfile] = useState<CitizenProfile>({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) {
      setLoading(false);
      return;
    }
    api
      .get<CitizenProfile>("/api/citizen/profile")
      .then((res) => setProfile(res.data))
      .catch(() =>
        setError(tr(language, "Failed to load citizen profile.", "ನಾಗರಿಕ ಪ್ರೊಫೈಲ್ ಲೋಡ್ ಮಾಡಲು ವಿಫಲವಾಗಿದೆ.", "नागरिक प्रोफ़ाइल लोड करने में विफल।"))
      )
      .finally(() => setLoading(false));
  }, [user, language]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setMsg(null);
    setError(null);
    try {
      const res = await api.put<CitizenProfile>("/api/citizen/profile", profile);
      setProfile(res.data);
      setMsg(tr(language, "Citizen profile updated successfully.", "ನಾಗರಿಕ ಪ್ರೊಫೈಲ್ ಯಶಸ್ವಿಯಾಗಿ ನವೀಕರಿಸಲಾಗಿದೆ.", "नागरिक प्रोफ़ाइल सफलतापूर्वक अपडेट की गई।"));
    } catch {
      setError(tr(language, "Failed to save citizen profile.", "ಪ್ರೊಫೈಲ್ ಉಳಿಸಲು ವಿಫಲವಾಗಿದೆ.", "प्रोफ़ाइल सहेजने में विफल।"));
    } finally {
      setSaving(false);
    }
  };

  if (!user) {
    return (
      <AppShell>
        <Card>
          <CardContent className="py-12 text-center space-y-4">
            <User className="mx-auto h-10 w-10 text-teal-600" />
            <h2 className="text-xl font-bold text-[#0F2744]">
              {tr(language, "Sign In to Manage Citizen Profile", "ನಾಗರಿಕ ಪ್ರೊಫೈಲ್ ನಿರ್ವಹಿಸಲು ಸೈನ್ ಇನ್ ಮಾಡಿ", "नागरिक प्रोफ़ाइल प्रबंधित करने के लिए लॉग इन करें")}
            </h2>
            <Link to="/auth">
              <Button>{tr(language, "Sign In / Register", "ಸೈನ್ ಇನ್ / ನೋಂದಣಿ", "लॉग इन / पंजीकरण")}</Button>
            </Link>
          </CardContent>
        </Card>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div>
        <h1 className="text-2xl font-bold text-[#0F2744] flex items-center gap-2">
          <User className="h-6 w-6 text-teal-600" />
          {tr(language, "Citizen Profile", "ನಾಗರಿಕ ಪ್ರೊಫೈಲ್", "नागरिक प्रोफ़ाइल")}
        </h1>
        <p className="text-sm text-slate-600">
          {tr(
            language,
            "Used automatically by the AI Assistant & Eligibility Engine. Aadhaar and bank numbers are never required.",
            "AI ಸಹಾಯಕ ಮತ್ತು ಅರ್ಹತಾ ಎಂಜಿನ್‌ನಿಂದ ಸ್ವಯಂಚಾಲಿತವಾಗಿ ಬಳಸಲ್ಪಡುತ್ತದೆ. ಆಧಾರ್ ಅಥವಾ ಬ್ಯಾಂಕ್ ಸಂಖ್ಯೆಗಳು ಬೇಕಾಗಿಲ್ಲ.",
            "AI सहायक व पात्रता जांच द्वारा स्वतः उपयोग किया जाता है। आधार या बैंक नंबर आवश्यक नहीं हैं।"
          )}
        </p>
      </div>

      {msg && <Alert variant="success">{msg}</Alert>}
      {error && <Alert variant="danger">{error}</Alert>}

      <Card>
        <CardHeader className="font-bold text-[#0F2744]">
          {tr(language, "Demographics & Socio-Economic Attributes", "ಜನಸಂಖ್ಯಾ ಮತ್ತು ಆರ್ಥಿಕ ವಿವರಗಳು", "जनसांख्यिकीय व सामाजिक-आर्थिक विवरण")}
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="h-48 animate-pulse bg-slate-100 rounded-xl" />
          ) : (
            <form onSubmit={handleSave} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "Age", "ವಯಸ್ಸು", "आयु")}</label>
                <Input
                  type="number"
                  value={profile.age ?? ""}
                  onChange={(e) =>
                    setProfile({ ...profile, age: e.target.value ? Number(e.target.value) : null })
                  }
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "State", "ರಾಜ್ಯ", "राज्य")}</label>
                <Input
                  value={profile.state || ""}
                  onChange={(e) => setProfile({ ...profile, state: e.target.value })}
                  placeholder="e.g., Karnataka"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "District", "ಜಿಲ್ಲೆ", "जिला")}</label>
                <Input
                  value={profile.district || ""}
                  onChange={(e) => setProfile({ ...profile, district: e.target.value })}
                  placeholder="e.g., Bengaluru Urban"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "Occupation", "ವೃತ್ತಿ", "व्यवसाय")}</label>
                <Select
                  value={profile.occupation || ""}
                  onChange={(e) => setProfile({ ...profile, occupation: e.target.value || null })}
                >
                  <option value="">{tr(language, "Not specified", "ತಿಳಿಸಿಲ್ಲ", "निर्दिष्ट नहीं")}</option>
                  <option value="student">{tr(language, "Student", "ವಿದ್ಯಾರ್ಥಿ", "छात्र")}</option>
                  <option value="farmer">{tr(language, "Farmer", "ರೈತ", "किसान")}</option>
                  <option value="unemployed">{tr(language, "Unemployed", "ನಿರುದ್ಯೋಗಿ", "बेरोज़गार")}</option>
                  <option value="homemaker">{tr(language, "Homemaker", "ಗೃಹಿಣಿ", "गृहिणी")}</option>
                  <option value="retired">{tr(language, "Retired / Senior Citizen", "ನಿವೃತ್ತ / ಹಿರಿಯ ನಾಗರಿಕ", "सेवानिवृत्त / वरिष्ठ नागरिक")}</option>
                  <option value="worker">{tr(language, "Worker", "ಕಾರ್ಮಿಕ", "श्रमिक")}</option>
                </Select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "Education", "ಶಿಕ್ಷಣ", "शिक्षा")}</label>
                <Select
                  value={profile.education || ""}
                  onChange={(e) => setProfile({ ...profile, education: e.target.value || null })}
                >
                  <option value="">{tr(language, "Not specified", "ತಿಳಿಸಿಲ್ಲ", "निर्दिष्ट नहीं")}</option>
                  <option value="engineering">{tr(language, "Engineering", "ಇಂಜಿನಿಯರಿಂಗ್", "इंजीनियरिंग")}</option>
                  <option value="undergraduate">{tr(language, "Undergraduate", "ಪದವಿ", "स्नातक छात्र")}</option>
                  <option value="graduate">{tr(language, "Graduate", "ಪದವೀಧರ", "स्नातक")}</option>
                  <option value="postgraduate">{tr(language, "Postgraduate", "ಸ್ನಾತಕೋತ್ತರ", "स्नातकोत्तर")}</option>
                  <option value="diploma">{tr(language, "Diploma", "ಡಿಪ್ಲೊಮಾ", "डिप्लोमा")}</option>
                  <option value="12th">{tr(language, "12th / PUC", "12ನೇ / ಪಿಯುಸಿ", "12वीं / पीयूसी")}</option>
                  <option value="10th">{tr(language, "10th / SSLC", "10ನೇ / ಎಸ್‌ಎಸ್‌ಎಲ್‌ಸಿ", "10वीं / एसएसएलसी")}</option>
                  <option value="8th">{tr(language, "8th Pass", "8ನೇ ತರಗತಿ", "8वीं पास")}</option>
                </Select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "Annual Household Income (₹)", "ವಾರ್ಷಿಕ ಆದಾಯ (₹)", "वार्षिक पारिवारिक आय (₹)")}</label>
                <Input
                  type="number"
                  value={profile.annual_income ?? ""}
                  onChange={(e) =>
                    setProfile({
                      ...profile,
                      annual_income: e.target.value ? Number(e.target.value) : null,
                    })
                  }
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "Gender", "ಲಿಂಗ", "लिंग")}</label>
                <Select
                  value={profile.gender || ""}
                  onChange={(e) => setProfile({ ...profile, gender: e.target.value || null })}
                >
                  <option value="">{tr(language, "Not specified", "ತಿಳಿಸಿಲ್ಲ", "निर्दिष्ट नहीं")}</option>
                  <option value="female">{tr(language, "Female", "ಮಹಿಳೆ", "महिला")}</option>
                  <option value="male">{tr(language, "Male", "ಪುರುಷ", "पुरुष")}</option>
                  <option value="other">{tr(language, "Other", "ಇತರೆ", "अन्य")}</option>
                </Select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "Social Category", "ಸಾಮಾಜಿಕ ಪ್ರವರ್ಗ", "सामाजिक श्रेणी")}</label>
                <Select
                  value={profile.social_category || ""}
                  onChange={(e) => setProfile({ ...profile, social_category: e.target.value || null })}
                >
                  <option value="">{tr(language, "Not specified", "ತಿಳಿಸಿಲ್ಲ", "निर्दिष्ट नहीं")}</option>
                  <option value="General">General</option>
                  <option value="OBC">OBC</option>
                  <option value="SC">SC</option>
                  <option value="ST">ST</option>
                  <option value="Category-1">Category-1</option>
                  <option value="2A">2A</option>
                </Select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">{tr(language, "Area Type", "ಪ್ರದೇಶ", "क्षेत्र प्रकार")}</label>
                <Select
                  value={profile.area_type || ""}
                  onChange={(e) => setProfile({ ...profile, area_type: e.target.value || null })}
                >
                  <option value="">{tr(language, "Not specified", "ತಿಳಿಸಿಲ್ಲ", "निर्दिष्ट नहीं")}</option>
                  <option value="urban">{tr(language, "Urban", "ನಗರ", "शहरी")}</option>
                  <option value="rural">{tr(language, "Rural", "ಗ್ರಾಮೀಣ", "ग्रामीण")}</option>
                </Select>
              </div>

              <div className="sm:col-span-2 lg:col-span-3 flex justify-end pt-2">
                <Button type="submit" disabled={saving}>
                  <Save className="h-4 w-4" />
                  {saving
                    ? tr(language, "Saving...", "ಉಳಿಸಲಾಗುತ್ತಿದೆ...", "सहेजा जा रहा है...")
                    : tr(language, "Save Citizen Profile", "ಪ್ರೊಫೈಲ್ ಉಳಿಸಿ", "प्रोफ़ाइल सहेजें")}
                </Button>
              </div>
            </form>
          )}
        </CardContent>
      </Card>
    </AppShell>
  );
};
