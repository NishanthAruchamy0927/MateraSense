import { useMemo, useRef, useState } from 'react';
import { Activity, AlertTriangle, Upload } from 'lucide-react';
import {
  engineeringFeatures,
  movingAverage,
  parseResearchCtgDocument,
  type CtgDocument,
} from '../research/ctgVisualization';

const SYNTHETIC_DEMO: CtgDocument = {
  format: 'maternasense-ctg-research-json/v1',
  synthetic: true,
  record_id: 'synthetic-demo-record',
  sampling_hz: 4,
  channels: [
    { id: 'fhr', name: 'Synthetic FHR', unit: 'engineering-bpm', role: 'engineering_signal' },
    { id: 'uc', name: 'Synthetic UC', unit: 'normalized-index', role: 'engineering_signal' },
  ],
  samples: Array.from({ length: 40 }, (_, index) => {
    const missing = index === 18;
    return {
      time_s: index / 4,
      values: {
        fhr: missing ? null : 140 + 3 * Math.sin(index / 5) + (index > 30 ? 4 : 0),
        uc: 10 + 5 * Math.sin(index / 3) ** 2,
      },
    };
  }),
};

function polyline(document: CtgDocument, channelId: string, processed: boolean) {
  const width = 720;
  const height = 180;
  const values = processed
    ? movingAverage(document, channelId, 3)
    : document.samples.map((sample) => sample.values[channelId] ?? null);
  const present = values.filter((value): value is number => value != null);
  if (!present.length) return '';
  const minimum = Math.min(...present);
  const maximum = Math.max(...present);
  const range = maximum - minimum || 1;
  return values
    .map((value, index) => {
      if (value == null) return null;
      const x = document.samples.length <= 1 ? 0 : (index / (document.samples.length - 1)) * width;
      const y = height - ((value - minimum) / range) * (height - 20) - 10;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .filter((point): point is string => point != null)
    .join(' ');
}

export function CtgResearch() {
  const [document, setDocument] = useState<CtgDocument>(SYNTHETIC_DEMO);
  const [selectedChannel, setSelectedChannel] = useState('fhr');
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const rawLine = useMemo(() => polyline(document, selectedChannel, false), [document, selectedChannel]);
  const processedLine = useMemo(() => polyline(document, selectedChannel, true), [document, selectedChannel]);
  const features = useMemo(() => engineeringFeatures(document, selectedChannel), [document, selectedChannel]);
  const missingRanges = useMemo(() => document.samples.reduce<Array<{ start: number; end: number }>>((ranges, sample, index) => {
    if (sample.values[selectedChannel] == null) {
      const previous = ranges[ranges.length - 1];
      if (previous && previous.end === index - 1) previous.end = index;
      else ranges.push({ start: index, end: index });
    }
    return ranges;
  }, []), [document, selectedChannel]);
  const discontinuities = useMemo(() => {
    let previous: number | null = null;
    const found: Array<{ index: number; step: number }> = [];
    document.samples.forEach((sample, index) => {
      const value = sample.values[selectedChannel];
      if (value == null) return;
      if (previous != null && Math.abs(value - previous) > 3) found.push({ index, step: Math.abs(value - previous) });
      previous = value;
    });
    return found;
  }, [document, selectedChannel]);
  const duration = document.samples.length
    ? document.samples[document.samples.length - 1].time_s - document.samples[0].time_s
    : 0;

  const loadFile = async (file: File) => {
    setError(null);
    try {
      const parsed = parseResearchCtgDocument(await file.text());
      setDocument(parsed);
      if (!parsed.channels.some((channel) => channel.id === selectedChannel)) setSelectedChannel(parsed.channels[0].id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load CTG research JSON');
    }
  };

  return (
    <div className="space-y-4">
      <section className="rounded-lg border border-amber-300 bg-amber-50 p-4 text-amber-950 dark:border-amber-800 dark:bg-amber-950/40 dark:text-amber-100">
        <div className="flex items-center gap-2 font-semibold"><AlertTriangle className="h-4 w-4" /> RESEARCH ONLY — NOT FOR CLINICAL DECISION-MAKING</div>
        <p className="mt-1 text-xs">This isolated visualizer processes synthetic or explicitly approved engineering data only. It does not interpret fetal condition and does not write to patient records.</p>
      </section>

      <section className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-lg font-semibold">CTG signal research workspace</h1>
            <p className="text-xs text-slate-500">Record: {document.record_id} · Sampling: {document.sampling_hz} Hz · Duration: {duration.toFixed(3)} s</p>
          </div>
          <button type="button" onClick={() => inputRef.current?.click()} className="inline-flex items-center gap-2 rounded bg-slate-900 px-3 py-2 text-xs font-semibold text-white dark:bg-sky-600">
            <Upload className="h-4 w-4" /> Load research JSON
          </button>
          <input ref={inputRef} type="file" accept="application/json,.json" className="hidden" onChange={(event) => event.target.files?.[0] && void loadFile(event.target.files[0])} />
        </div>
        {error && <p className="mt-3 rounded border border-rose-300 bg-rose-50 p-2 text-xs text-rose-800">{error}</p>}
        <div className="mt-4 flex flex-wrap gap-2">
          {document.channels.map((channel) => (
            <button key={channel.id} type="button" onClick={() => setSelectedChannel(channel.id)} className={`rounded px-3 py-1 text-xs font-medium ${selectedChannel === channel.id ? 'bg-sky-600 text-white' : 'border border-slate-300'}`}>
              {channel.name} ({channel.unit})
            </button>
          ))}
        </div>
      </section>

      <section className="grid gap-4 lg:grid-cols-[1fr_260px]">
        <div className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
          <div className="mb-2 flex items-center gap-2 text-sm font-semibold"><Activity className="h-4 w-4" /> Original and processed engineering signals</div>
          <svg viewBox="0 0 720 180" className="h-48 w-full" role="img" aria-label="Research signal plot">
            <rect x="0" y="0" width="720" height="180" fill="transparent" />
            {rawLine && <polyline points={rawLine} fill="none" stroke="#64748b" strokeWidth="2" />}
            {processedLine && <polyline points={processedLine} fill="none" stroke="#0284c7" strokeWidth="2" strokeDasharray="6 3" />}
            {missingRanges.map((range) => {
              const x = document.samples.length <= 1 ? 0 : (range.start / (document.samples.length - 1)) * 720;
              const width = document.samples.length <= 1 ? 0 : ((range.end - range.start + 1) / document.samples.length) * 720;
              return <rect key={`${range.start}-${range.end}`} x={x} y="0" width={width} height="180" fill="#f97316" opacity="0.18" />;
            })}
            {discontinuities.map((item) => {
              const x = document.samples.length <= 1 ? 0 : (item.index / (document.samples.length - 1)) * 720;
              return <line key={`${item.index}-${item.step}`} x1={x} x2={x} y1="0" y2="180" stroke="#dc2626" strokeWidth="2" strokeDasharray="3 3" />;
            })}
          </svg>
          <div className="mt-2 flex flex-wrap gap-4 text-xs"><span className="text-slate-600">— Original</span><span className="text-sky-700">- - Processed 3-sample moving average</span><span className="text-orange-700">■ Missing region</span><span className="text-red-700">┆ Engineering discontinuity</span></div>
        </div>
        <aside className="rounded-lg border border-slate-200 bg-white p-4 text-xs dark:border-slate-800 dark:bg-slate-900">
          <h2 className="mb-2 font-semibold">Engineering features</h2>
          <dl className="space-y-1">
            <div><dt className="text-slate-500">Count</dt><dd>{features.count}</dd></div>
            <div><dt className="text-slate-500">Missing fraction</dt><dd>{features.missing_fraction.toFixed(3)}</dd></div>
            <div><dt className="text-slate-500">Mean</dt><dd>{features.mean == null ? '–' : features.mean.toFixed(3)}</dd></div>
            <div><dt className="text-slate-500">Minimum</dt><dd>{features.minimum == null ? '–' : features.minimum.toFixed(3)}</dd></div>
            <div><dt className="text-slate-500">Maximum</dt><dd>{features.maximum == null ? '–' : features.maximum.toFixed(3)}</dd></div>
          </dl>
          <p className="mt-3 text-[11px] text-slate-500">These are mathematical summaries only, not clinical indicators.</p>
          <p className="mt-2 text-[11px] text-slate-500">Dataset/source: {document.synthetic ? 'Synthetic engineering fixture' : 'User-loaded source (approval required)'}</p>
          <p className="mt-1 text-[11px] text-slate-500">Processing: centered 3-sample moving average; missing values are not interpolated.</p>
        </aside>
      </section>
    </div>
  );
}
