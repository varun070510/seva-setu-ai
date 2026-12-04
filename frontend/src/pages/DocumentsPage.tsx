import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  CheckCircle2,
  FileSearch,
  Loader2,
  ShieldAlert,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { api } from "../api/client";
import { AppShell } from "../components/layout/AppShell";
import { Alert, Badge, Button, Card, CardContent, CardHeader, Input, Select } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { DocumentAnalyzeResponse, SchemeSummary, UploadedDocument } from "../types";

export const DocumentsPage: React.FC = () => {
  const { user } = useAuth();
  const [docs, setDocs] = useState<UploadedDocument[]>([]);
  const [schemes, setSchemes] = useState<SchemeSummary[]>([]);
  const [selectedDocId, setSelectedDocId] = useState<string>("");
  const [selectedSchemeId, setSelectedSchemeId] = useState<string>("csss-pm-usp");

  const [docTypeEdit, setDocTypeEdit] = useState("");
  const [incomeEdit, setIncomeEdit] = useState("");
  const [stateEdit, setStateEdit] = useState("");
  const [issueDateEdit, setIssueDateEdit] = useState("");

  const [uploading, setUploading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [analysis, setAnalysis] = useState<DocumentAnalyzeResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadDocs = async () => {
    if (!user) return;
    const res = await api.get<UploadedDocument[]>("/api/documents");
    setDocs(res.data);
    if (res.data.length > 0 && !selectedDocId) {
      selectDocForEdit(res.data[0]);
    }
  };

  useEffect(() => {
    api.get<SchemeSummary[]>("/api/schemes").then((res) => setSchemes(res.data)).catch(() => {});
    loadDocs().catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  const selectDocForEdit = (doc: UploadedDocument) => {
    setSelectedDocId(doc.id);
    setDocTypeEdit(doc.document_type || "general_document");
    setIncomeEdit(
      doc.extracted_fields?.annual_income != null ? String(doc.extracted_fields.annual_income) : ""
    );
    setStateEdit(String(doc.extracted_fields?.state || ""));
    setIssueDateEdit(String(doc.extracted_fields?.issue_date || ""));
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const res = await api.post<UploadedDocument>("/api/documents/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setDocs((prev) => [res.data, ...prev]);
      selectDocForEdit(res.data);
      setAnalysis(null);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Document upload or OCR extraction failed.");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedSchemeId) return;
    setAnalyzing(true);
    setError(null);
    try {
      const res = await api.post<DocumentAnalyzeResponse>("/api/documents/analyze", {
        document_id: selectedDocId || null,
        scheme_id: selectedSchemeId,
        corrected_fields: {
          document_type: docTypeEdit || "general_document",
          annual_income: incomeEdit ? Number(incomeEdit) : undefined,
          state: stateEdit || undefined,
          issue_date: issueDateEdit || undefined,
        },
      });
      setAnalysis(res.data);
      await loadDocs();
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to analyze document against scheme checklist.");
    } finally {
      setAnalyzing(false);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await api.delete(`/api/documents/${id}`);
      setDocs((prev) => prev.filter((d) => d.id !== id));
      if (selectedDocId === id) {
        setSelectedDocId("");
        setAnalysis(null);
      }
    } catch {
      setError("Could not delete document.");
    }
  };

  if (!user) {
    return (
      <AppShell>
        <Card>
          <CardContent className="py-12 text-center space-y-4">
            <FileSearch className="mx-auto h-10 w-10 text-teal-600" />
            <h2 className="text-xl font-bold text-[#0F2744]">Sign In to Use Document Intelligence (OCR)</h2>
            <p className="text-sm text-slate-600 max-w-md mx-auto">
              Upload PDF, JPG, JPEG, or PNG documents into isolated temporary storage with instant deletion controls.
            </p>
            <Link to="/auth">
              <Button>Sign In / Register</Button>
            </Link>
          </CardContent>
        </Card>
      </AppShell>
    );
  }

  const activeDoc = docs.find((d) => d.id === selectedDocId) || null;

  return (
    <AppShell>
      <div>
        <h1 className="text-2xl font-bold text-[#0F2744] flex items-center gap-2">
          <FileSearch className="h-6 w-6 text-teal-600" />
          Document Intelligence & OCR Readiness
        </h1>
        <p className="text-sm text-slate-600">
          Extract text from PDF, JPG, JPEG, or PNG files, correct parsed fields, and verify scheme checklist completeness.
        </p>
      </div>

      <Alert variant="warning" title="Important Verification Notice">
        OCR extracts text strictly for citizen convenience and checklist comparison. It does NOT authenticate, validate, or officially verify any government document.
      </Alert>

      {error && <Alert variant="danger">{error}</Alert>}

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Upload + Uploaded Docs List */}
        <div className="space-y-5 lg:col-span-5">
          <Card>
            <CardHeader className="font-bold text-[#0F2744]">Upload Document (Max 10 MB)</CardHeader>
            <CardContent>
              <label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 bg-slate-50 p-6 text-center transition-colors hover:border-teal-500 hover:bg-teal-50/40">
                {uploading ? (
                  <Loader2 className="h-8 w-8 animate-spin text-teal-600" />
                ) : (
                  <UploadCloud className="h-8 w-8 text-teal-600" />
                )}
                <span className="mt-2 text-sm font-semibold text-[#0F2744]">
                  {uploading ? "Extracting text via OCR..." : "Click to upload PDF, JPG, JPEG, or PNG"}
                </span>
                <span className="mt-1 text-xs text-slate-500">
                  Do not upload sensitive Aadhaar/bank documents in prototype testing.
                </span>
                <input
                  type="file"
                  accept=".pdf,.jpg,.jpeg,.png"
                  onChange={handleFileUpload}
                  className="hidden"
                  disabled={uploading}
                />
              </label>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="font-bold text-[#0F2744]">Uploaded Documents ({docs.length})</CardHeader>
            <CardContent className="space-y-2.5">
              {docs.length === 0 ? (
                <p className="text-xs text-slate-500">No documents uploaded yet.</p>
              ) : (
                docs.map((d) => (
                  <div
                    key={d.id}
                    onClick={() => selectDocForEdit(d)}
                    className={`cursor-pointer rounded-xl border p-3 transition-all ${
                      selectedDocId === d.id
                        ? "border-teal-500 bg-teal-50/40"
                        : "border-slate-200 bg-white hover:bg-slate-50"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="text-sm font-semibold text-[#0F2744]">{d.filename}</div>
                        <div className="mt-0.5 flex flex-wrap gap-1.5 text-[11px]">
                          <Badge variant="info">{d.document_type}</Badge>
                          <Badge variant="default">{d.ocr_engine}</Badge>
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={(ev) => {
                          ev.stopPropagation();
                          handleDelete(d.id);
                        }}
                        className="rounded-lg p-1.5 text-rose-600 hover:bg-rose-50"
                        title="Delete document and purge temporary file"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>

        {/* Extracted Fields Editor + Scheme Completeness Check */}
        <div className="space-y-5 lg:col-span-7">
          <Card>
            <CardHeader className="font-bold text-[#0F2744]">
              Review Extracted Text, Correct Fields & Compare Against Scheme
            </CardHeader>
            <CardContent className="space-y-4">
              {activeDoc ? (
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Raw OCR Extracted Text ({activeDoc.ocr_engine})
                  </label>
                  <pre className="max-h-36 overflow-y-auto whitespace-pre-wrap rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
                    {activeDoc.extracted_text || "(No readable text detected in document)"}
                  </pre>
                </div>
              ) : (
                <p className="text-xs text-slate-500">
                  Upload or select a document on the left to review OCR output, or run a manual completeness check against any scheme below.
                </p>
              )}

              <form onSubmit={handleAnalyze} className="grid gap-3 sm:grid-cols-2">
                <div className="sm:col-span-2">
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Compare Against Target Government Scheme
                  </label>
                  <Select value={selectedSchemeId} onChange={(e) => setSelectedSchemeId(e.target.value)}>
                    {schemes.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.name}
                      </option>
                    ))}
                  </Select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Detected / Corrected Document Type
                  </label>
                  <Select value={docTypeEdit} onChange={(e) => setDocTypeEdit(e.target.value)}>
                    <option value="income_certificate">Income Certificate</option>
                    <option value="caste_certificate">Caste Certificate</option>
                    <option value="marksheet">Academic Marksheet</option>
                    <option value="ration_card">Ration / BPL Card</option>
                    <option value="land_record">Land Ownership Record</option>
                    <option value="bank_passbook">Bank Passbook</option>
                    <option value="age_or_id_proof">Age / Identity Proof</option>
                    <option value="general_document">General Document</option>
                  </Select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Annual Income (₹) (Editable)
                  </label>
                  <Input
                    type="number"
                    value={incomeEdit}
                    onChange={(e) => setIncomeEdit(e.target.value)}
                    placeholder="e.g., 150000"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    State (Editable)
                  </label>
                  <Input value={stateEdit} onChange={(e) => setStateEdit(e.target.value)} placeholder="e.g., Karnataka" />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Issue Date (Editable)
                  </label>
                  <Input value={issueDateEdit} onChange={(e) => setIssueDateEdit(e.target.value)} placeholder="DD/MM/YYYY" />
                </div>
                <div className="sm:col-span-2 flex justify-end">
                  <Button type="submit" disabled={analyzing}>
                    {analyzing ? "Analyzing..." : "Save Corrections & Check Completeness"}
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          {analysis && (
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <span className="font-bold text-[#0F2744]">Checklist Readiness: {analysis.scheme_name}</span>
                <Badge variant={analysis.completeness_percentage >= 80 ? "success" : "warning"}>
                  {analysis.completeness_percentage}% Covered
                </Badge>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <p className="text-slate-700">{analysis.feedback}</p>

                {analysis.warnings.length > 0 && (
                  <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900 space-y-1">
                    <div className="font-bold flex items-center gap-1.5">
                      <AlertTriangle className="h-4 w-4" /> Potential Issues / Expiry Flags
                    </div>
                    {analysis.warnings.map((w, i) => (
                      <div key={i}>• {w}</div>
                    ))}
                  </div>
                )}

                <div className="grid gap-3 sm:grid-cols-2 text-xs">
                  <div className="rounded-xl bg-emerald-50 p-3">
                    <div className="font-bold text-emerald-800 mb-1 flex items-center gap-1">
                      <CheckCircle2 className="h-3.5 w-3.5" /> Matched Requirements
                    </div>
                    {analysis.matched_requirements.length ? (
                      analysis.matched_requirements.map((m, i) => <div key={i}>• {m}</div>)
                    ) : (
                      <div className="text-slate-500">None matched yet</div>
                    )}
                  </div>
                  <div className="rounded-xl bg-slate-50 p-3">
                    <div className="font-bold text-slate-800 mb-1 flex items-center gap-1">
                      <ShieldAlert className="h-3.5 w-3.5 text-amber-600" /> Still Needed
                    </div>
                    {analysis.missing_requirements.map((m, i) => (
                      <div key={i}>• {m}</div>
                    ))}
                  </div>
                </div>
                <p className="text-[11px] text-slate-500">{analysis.verification_disclaimer}</p>
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </AppShell>
  );
};
