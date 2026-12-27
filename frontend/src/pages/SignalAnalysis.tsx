import { useCallback, useEffect, useState } from 'react';
import { Activity, AlertCircle, CheckCircle2, Upload } from 'lucide-react';
import { api, ApiError } from '../services/api';
import type { PatientSummaryRow, UploadedSignal } from '../types';
import { formatDateTime } from '../utils/formatters';

function SignalImage({ signal }: { signal: UploadedSignal }) {
  const [src, setSrc] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let url: string | null = null;
    let live = true;
    setSrc(null);
    setFailed(false);
    api
      .fetchSignalImageBlobUrl(signal.image_url)
      .then((u) => {
        url = u;
        if (live) setSrc(u);
      })
      .catch(() => live && setFailed(true));
    return () => {
      live = false;
      if (url) URL.revokeObjectURL(url);
    };
  }, [signal.image_url]);
  if (failed) return <div className="p-6 text-center text-slate-500">The image is not available offline. Open it once while online to keep a copy in this session.</div>;
  if (!src) return <div className="p-6 text-center text-slate-500">Loading image…</div>;
  return <img src={src} alt={signal.original_filename} className="mx-auto max-h-72 object-contain" />;
}

export function SignalAnalysis() {
  const [signals, setSignals] = useState<UploadedSignal[]>([]);
  const [patients, setPatients] = useState<PatientSummaryRow[]>([]);
  const [selectedSignal, setSelectedSignal] = useState<UploadedSignal | null>(null);
  const [uploadPatientId, setUploadPatientId] = useState<string>('');
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saveMsg, setSaveMsg] = useState<string | null>(null);

  // Manual annotation form fields
  const [baselineFhr, setBaselineFhr] = useState<string>('');
  const [variability, setVariability] = useState<string>('');
  const [decelType, setDecelType] = useState<string>('none');
  const [contractions, setContractions] = useState<string>('');
  const [qualityScore, setQualityScore] = useState<string>('');
  const [manualNotes, setManualNotes] = useState<string>('');

  const syncFormFromSignal = (sig: UploadedSignal | null) => {
    if (!sig) return;
    const ev = sig.extracted_values || {};
    setBaselineFhr(ev.baseline_fhr != null ? String(ev.baseline_fhr) : '');
    setVariability(ev.variability_bpm != null ? String(ev.variability_bpm) : '');
    setDecelType(ev.decelerations_type || 'none');
    setContractions(ev.contractions_per_10min != null ? String(ev.contractions_per_10min) : '');
    setQualityScore(sig.signal_quality_score != null ? String(sig.signal_quality_score) : '');
    setManualNotes(ev.manual_notes || '');
  };

  const loadData = useCallback(async () => {
    try {
      const [sigRes, ptRes] = await Promise.all([
        api.listSignals(),
        api.listPatients({ status: 'active' }),
      ]);
      setSignals(sigRes.data);
      setPatients(ptRes.data);
      if (!selectedSignal && sigRes.data.length > 0) {
        setSelectedSignal(sigRes.data[0]);
        syncFormFromSignal(sigRes.data[0]);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to load signal records.');
    }
  }, [selectedSignal]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError('Select a CTG image file (PNG, JPEG, WebP, or SVG) first.');
      return;
    }
    setUploading(true);
    setError(null);
    setSaveMsg(null);
    try {
      const created = await api.uploadSignal(file, uploadPatientId || undefined);
      setSelectedSignal(created);
      syncFormFromSignal(created);
      setFile(null);
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Upload failed.');
    } finally {
      setUploading(false);
    }
  };

  const handleSaveManual = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedSignal) return;
    setError(null);
    setSaveMsg(null);
    try {
      const updated = await api.updateSignalManual(selectedSignal.id, {
        baseline_fhr: baselineFhr !== '' ? Number(baselineFhr) : null,
        variability_bpm: variability !== '' ? Number(variability) : null,
        decelerations_type: decelType,
        contractions_per_10min: contractions !== '' ? Number(contractions) : null,
        signal_quality_score: qualityScore !== '' ? Number(qualityScore) : null,
        manual_notes: manualNotes,
        corrected_by: 'clinician_manual_review',
      });
      setSelectedSignal(updated);
      syncFormFromSignal(updated);
      setSaveMsg('Manual CTG values saved to database.');
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to save manual annotations.');
    }
  };

  return (
    <div className="space-y-4">
      <div className="rounded-lg border border-sky-200 bg-sky-50/70 px-4 py-2.5 text-xs text-sky-900 dark:border-sky-900 dark:bg-sky-950/40 dark:text-sky-200">
        <strong>Phase 1 Signal Pipeline:</strong> Upload CTG strip images for storage, visual
        inspection, and manual annotation. Automated computer-vision extraction is not yet
        implemented — the system never fabricates extracted CTG values.
      </div>

      {/* Upload Form */}
      <form
        onSubmit={handleUpload}
        className="flex flex-wrap items-end gap-3 rounded-lg border border-slate-200 bg-white p-4 text-xs dark:border-slate-800 dark:bg-slate-900"
      >
        <div className="min-w-[200px] flex-1">
          <label className="mb-1 block font-medium" htmlFor="signalanalysis-ctg-image-file-png-jpg-webp-">CTG Image File (PNG, JPG, WebP, SVG)</label>
          <input id="signalanalysis-ctg-image-file-png-jpg-webp-"
            type="file"
            accept="image/png,image/jpeg,image/webp,image/svg+xml"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
            className="w-full rounded border border-slate-300 bg-white px-2 py-1 text-xs dark:border-slate-700 dark:bg-slate-950"
          />
        </div>
        <div className="w-60">
          <label className="mb-1 block font-medium" htmlFor="signalanalysis-link-to-synthetic-patient-op">Link to Synthetic Patient (Optional)</label>
          <select id="signalanalysis-link-to-synthetic-patient-op"
            value={uploadPatientId}
            onChange={(e) => setUploadPatientId(e.target.value)}
            className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 dark:border-slate-700 dark:bg-slate-950"
          >
            <option value="">Unlinked / Ward Demo</option>
            {patients.map((p) => (
              <option key={p.id} value={p.id}>
                {p.patient_identifier} (Bed {p.bed_number})
              </option>
            ))}
          </select>
        </div>
        <button
          type="submit"
          disabled={uploading}
          className="inline-flex items-center gap-1.5 rounded bg-slate-900 px-4 py-2 font-medium text-white hover:bg-slate-800 disabled:opacity-50 dark:bg-sky-600 dark:hover:bg-sky-500"
        >
          <Upload className="h-3.5 w-3.5" />
          {uploading ? 'Uploading...' : 'Upload CTG Image'}
        </button>
      </form>

      {error && (
        <div className="rounded border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 dark:border-rose-900 dark:bg-rose-950/50 dark:text-rose-200">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        {/* Uploaded Signals List */}
        <div className="rounded-lg border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900 lg:col-span-4">
          <div className="border-b border-slate-200 px-4 py-3 dark:border-slate-800">
            <h3 className="text-sm font-semibold">Uploaded CTG Images ({signals.length})</h3>
          </div>
          <div className="divide-y divide-slate-200 dark:divide-slate-800">
            {signals.map((s) => (
              <button
                key={s.id}
                type="button"
                onClick={() => {
                  setSelectedSignal(s);
                  syncFormFromSignal(s);
                  setSaveMsg(null);
                }}
                className={`flex w-full flex-col gap-1 px-4 py-3 text-left text-xs hover:bg-slate-50 dark:hover:bg-slate-800/40 ${
                  selectedSignal?.id === s.id ? 'bg-slate-50 dark:bg-slate-800/70' : ''
                }`}
              >
                <div className="font-medium text-slate-900 dark:text-slate-100">
                  {s.original_filename}
                </div>
                <div className="text-[11px] text-slate-500">{formatDateTime(s.created_at)}</div>
                <span className="inline-block w-fit rounded border border-amber-300 bg-amber-50 px-1.5 py-0.5 text-[10px] font-medium text-amber-800 dark:border-amber-800 dark:bg-amber-950/50 dark:text-amber-300">
                  {s.extraction_status.replace(/_/g, ' ')}
                </span>
              </button>
            ))}
          </div>
        </div>

        {/* Inspector & Manual Correction */}
        <div className="space-y-4 lg:col-span-8">
          {!selectedSignal ? (
            <div className="rounded-lg border border-slate-200 bg-white p-6 text-center text-xs text-slate-500 dark:border-slate-800 dark:bg-slate-900">
              Select or upload a CTG image to inspect.
            </div>
          ) : (
            <>
              <div className="rounded-lg border border-slate-200 bg-white p-4 text-xs dark:border-slate-800 dark:bg-slate-900">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-semibold">{selectedSignal.original_filename}</h3>
                    <div className="mt-1 flex items-center gap-1.5 text-amber-700 dark:text-amber-300">
                      <AlertCircle className="h-3.5 w-3.5" />
                      <span className="font-medium">{selectedSignal.status_message}</span>
                    </div>
                  </div>
                  <div className="text-right text-[11px] text-slate-500">
                    <div>
                      Manual quality entry:{' '}
                      <strong>
                        {selectedSignal.signal_quality_score !== null
                          ? `${Math.round(selectedSignal.signal_quality_score * 100)}% (Manual)`
                          : 'Not assessed'}
                      </strong>
                    </div>
                    <div>
                      Interpretation confidence:{' '}
                      <strong>
                        {selectedSignal.confidence_score !== null
                          ? `${Math.round(selectedSignal.confidence_score * 100)}%`
                          : 'N/A (no automated interpretation)'}
                      </strong>
                    </div>
                  </div>
                </div>

                <div className="overflow-hidden rounded border border-slate-200 bg-slate-50 p-2 dark:border-slate-800 dark:bg-slate-950">
                  <SignalImage signal={selectedSignal} />
                </div>

                <div className="mt-3 rounded border border-slate-200 bg-slate-50 p-2.5 text-[11px] text-slate-600 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-300">
                  <strong>Uncertainty & Limitation:</strong> {selectedSignal.uncertainty_note}
                </div>
              </div>

              <div className="rounded-lg border border-slate-200 bg-white p-4 text-xs dark:border-slate-800 dark:bg-slate-900" data-testid="quality-card">
                <div className="mb-2 flex items-center gap-1.5 font-semibold">
                  <Activity className="h-4 w-4 text-sky-600" />
                  <span>Image-file quality checks</span>
                </div>
                {selectedSignal.extracted_values.image_quality?.assessed ? (
                  <>
                    <ul className="grid gap-2 sm:grid-cols-2">
                      {selectedSignal.extracted_values.image_quality.checks.map((c) => (
                        <li key={c.key} className={`rounded border p-2 ${c.status === 'pass' ? 'border-emerald-300 bg-emerald-50 dark:border-emerald-800 dark:bg-emerald-950/30' : 'border-amber-400 bg-amber-50 dark:border-amber-700 dark:bg-amber-950/30'}`}>
                          <div className="flex justify-between font-semibold"><span>{c.label}</span><span>{c.status === 'pass' ? 'OK' : 'Check'}</span></div>
                          <div className="text-slate-600 dark:text-slate-300">{String(c.value)}</div>
                          <div className="mt-0.5 text-[11px] text-slate-500">{c.note}</div>
                        </li>
                      ))}
                    </ul>
                    <p className="mt-2 text-[11px] text-slate-500">{selectedSignal.extracted_values.image_quality.disclaimer}</p>
                  </>
                ) : (
                  <p className="text-slate-500">{selectedSignal.extracted_values.image_quality?.reason ?? 'No image-quality record for this upload.'}</p>
                )}
                <p className="mt-2 rounded border border-slate-200 bg-slate-50 p-2 text-[11px] dark:border-slate-700 dark:bg-slate-950">
                  <strong>No automated CTG interpretation exists in this prototype.</strong> The trace is not digitised, and no baseline, variability, acceleration or deceleration is computed. Values below are entered manually by an operator.
                </p>
              </div>

              {/* Manual Extraction / Correction Form */}
              <form
                onSubmit={handleSaveManual}
                className="space-y-3 rounded-lg border border-slate-200 bg-white p-4 text-xs dark:border-slate-800 dark:bg-slate-900"
              >
                <h3 className="text-sm font-semibold">Manual CTG Value Entry / Correction</h3>
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                  <div>
                    <label className="mb-1 block font-medium" htmlFor="signalanalysis-baseline-fhr-bpm">Baseline FHR (bpm)</label>
                    <input id="signalanalysis-baseline-fhr-bpm"
                      type="number"
                      min={40}
                      max={240}
                      value={baselineFhr}
                      onChange={(e) => setBaselineFhr(e.target.value)}
                      className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block font-medium" htmlFor="signalanalysis-variability-bpm">Variability (bpm)</label>
                    <input id="signalanalysis-variability-bpm"
                      type="number"
                      min={0}
                      max={60}
                      value={variability}
                      onChange={(e) => setVariability(e.target.value)}
                      className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block font-medium" htmlFor="signalanalysis-decelerations">Decelerations</label>
                    <select id="signalanalysis-decelerations"
                      value={decelType}
                      onChange={(e) => setDecelType(e.target.value)}
                      className="w-full rounded border border-slate-300 bg-white px-2 py-1.5 dark:border-slate-700 dark:bg-slate-950"
                    >
                      <option value="none">None observed</option>
                      <option value="early">Early</option>
                      <option value="variable">Variable</option>
                      <option value="late">Late</option>
                      <option value="prolonged">Prolonged</option>
                    </select>
                  </div>
                  <div>
                    <label className="mb-1 block font-medium" htmlFor="signalanalysis-contractions-10-min">Contractions / 10 min</label>
                    <input id="signalanalysis-contractions-10-min"
                      type="number"
                      min={0}
                      max={12}
                      value={contractions}
                      onChange={(e) => setContractions(e.target.value)}
                      className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block font-medium" htmlFor="signalanalysis-manual-quality-0-0-1-0">Manual Quality (0.0–1.0)</label>
                    <input id="signalanalysis-manual-quality-0-0-1-0"
                      type="number"
                      step="0.05"
                      min={0}
                      max={1}
                      value={qualityScore}
                      onChange={(e) => setQualityScore(e.target.value)}
                      className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 tabular-nums dark:border-slate-700 dark:bg-slate-950"
                    />
                  </div>
                </div>

                <div>
                  <label className="mb-1 block font-medium" htmlFor="signalanalysis-operator-notes">Operator Notes</label>
                  <textarea id="signalanalysis-operator-notes"
                    rows={2}
                    value={manualNotes}
                    onChange={(e) => setManualNotes(e.target.value)}
                    className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 dark:border-slate-700 dark:bg-slate-950"
                  />
                </div>

                {saveMsg && (
                  <div className="flex items-center gap-1.5 text-emerald-700 dark:text-emerald-300">
                    <CheckCircle2 className="h-4 w-4" />
                    <span>{saveMsg}</span>
                  </div>
                )}

                <div className="flex justify-end">
                  <button
                    type="submit"
                    className="rounded bg-slate-900 px-3 py-1.5 font-medium text-white hover:bg-slate-800 dark:bg-sky-600 dark:hover:bg-sky-500"
                  >
                    Save Manual Annotation
                  </button>
                </div>
              </form>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
