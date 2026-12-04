import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Save, User } from "lucide-react";
import { api } from "../api/client";
import { AppShell } from "../components/layout/AppShell";
import { Alert, Button, Card, CardContent, CardHeader, Input, Select } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { CitizenProfile } from "../types";

export const ProfilePage: React.FC = () => {
  const { user } = useAuth();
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
      .catch(() => setError("Failed to load citizen profile."))
      .finally(() => setLoading(false));
  }, [user]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setMsg(null);
    setError(null);
    try {
      const res = await api.put<CitizenProfile>("/api/citizen/profile", profile);
      setProfile(res.data);
      setMsg("Citizen profile updated successfully.");
    } catch {
      setError("Failed to save citizen profile.");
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
            <h2 className="text-xl font-bold text-[#0F2744]">Sign In to Manage Citizen Profile</h2>
            <Link to="/auth">
              <Button>Sign In / Register</Button>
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
          Citizen Profile
        </h1>
        <p className="text-sm text-slate-600">
          Used automatically by the AI Assistant & Deterministic Eligibility Engine. Aadhaar and bank numbers are never required.
        </p>
      </div>

      {msg && <Alert variant="success">{msg}</Alert>}
      {error && <Alert variant="danger">{error}</Alert>}

      <Card>
        <CardHeader className="font-bold text-[#0F2744]">Demographics & Socio-Economic Attributes</CardHeader>
        <CardContent>
          {loading ? (
            <div className="h-48 animate-pulse bg-slate-100 rounded-xl" />
          ) : (
            <form onSubmit={handleSave} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Age</label>
                <Input
                  type="number"
                  value={profile.age ?? ""}
                  onChange={(e) =>
                    setProfile({ ...profile, age: e.target.value ? Number(e.target.value) : null })
                  }
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">State</label>
                <Input
                  value={profile.state || ""}
                  onChange={(e) => setProfile({ ...profile, state: e.target.value })}
                  placeholder="e.g., Karnataka"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">District</label>
                <Input
                  value={profile.district || ""}
                  onChange={(e) => setProfile({ ...profile, district: e.target.value })}
                  placeholder="e.g., Bengaluru Urban"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Occupation</label>
                <Select
                  value={profile.occupation || ""}
                  onChange={(e) => setProfile({ ...profile, occupation: e.target.value || null })}
                >
                  <option value="">Not specified</option>
                  <option value="student">Student</option>
                  <option value="farmer">Farmer</option>
                  <option value="unemployed">Unemployed</option>
                  <option value="homemaker">Homemaker</option>
                  <option value="retired">Retired / Senior Citizen</option>
                  <option value="worker">Worker</option>
                </Select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Education</label>
                <Select
                  value={profile.education || ""}
                  onChange={(e) => setProfile({ ...profile, education: e.target.value || null })}
                >
                  <option value="">Not specified</option>
                  <option value="engineering">Engineering</option>
                  <option value="undergraduate">Undergraduate</option>
                  <option value="graduate">Graduate</option>
                  <option value="postgraduate">Postgraduate</option>
                  <option value="diploma">Diploma</option>
                  <option value="12th">12th / PUC</option>
                  <option value="10th">10th / SSLC</option>
                  <option value="8th">8th Pass</option>
                </Select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Annual Household Income (₹)</label>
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
                <label className="mb-1 block text-xs font-semibold text-slate-700">Gender</label>
                <Select
                  value={profile.gender || ""}
                  onChange={(e) => setProfile({ ...profile, gender: e.target.value || null })}
                >
                  <option value="">Not specified</option>
                  <option value="female">Female</option>
                  <option value="male">Male</option>
                  <option value="other">Other</option>
                </Select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Social Category</label>
                <Select
                  value={profile.social_category || ""}
                  onChange={(e) => setProfile({ ...profile, social_category: e.target.value || null })}
                >
                  <option value="">Not specified</option>
                  <option value="General">General</option>
                  <option value="OBC">OBC</option>
                  <option value="SC">SC</option>
                  <option value="ST">ST</option>
                  <option value="Category-1">Category-1</option>
                  <option value="2A">2A</option>
                </Select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-700">Area Type</label>
                <Select
                  value={profile.area_type || ""}
                  onChange={(e) => setProfile({ ...profile, area_type: e.target.value || null })}
                >
                  <option value="">Not specified</option>
                  <option value="urban">Urban</option>
                  <option value="rural">Rural</option>
                </Select>
              </div>

              <div className="sm:col-span-2 lg:col-span-3 flex justify-end pt-2">
                <Button type="submit" disabled={saving}>
                  <Save className="h-4 w-4" />
                  {saving ? "Saving..." : "Save Citizen Profile"}
                </Button>
              </div>
            </form>
          )}
        </CardContent>
      </Card>
    </AppShell>
  );
};
