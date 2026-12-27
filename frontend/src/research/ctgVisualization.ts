export type CtgPoint = { time_s: number; values: Record<string, number | null> };
export type CtgDocument = {
  format: string;
  synthetic: boolean;
  record_id: string;
  sampling_hz: number;
  channels: Array<{ id: string; name: string; unit: string; role: string }>;
  samples: CtgPoint[];
};

export function parseResearchCtgDocument(text: string): CtgDocument {
  const value = JSON.parse(text) as CtgDocument;
  if (value.format !== 'maternasense-ctg-research-json/v1') throw new Error('Unsupported CTG research format');
  if (value.synthetic !== true) throw new Error('Only synthetic research JSON is accepted by this isolated visualizer');
  if (!Number.isFinite(value.sampling_hz) || value.sampling_hz <= 0) throw new Error('Invalid sampling_hz');
  if (!Array.isArray(value.channels) || value.channels.length === 0) throw new Error('Missing channels');
  const channelIds = new Set<string>();
  for (const channel of value.channels) {
    if (!channel.id || !channel.name || channel.role !== 'engineering_signal') throw new Error('Invalid channel metadata');
    if (channelIds.has(channel.id)) throw new Error('Duplicate channel id');
    channelIds.add(channel.id);
    const allowedUnit = channel.id.toUpperCase() === 'FHR'
      ? ['bpm', 'engineering-bpm'].includes(channel.unit)
      : channel.id.toUpperCase() === 'UC'
        ? channel.unit === 'normalized-index'
        : false;
    if (!allowedUnit) throw new Error(`Unsupported unit or channel identity: ${channel.id} / ${channel.unit}`);
  }
  if (!Array.isArray(value.samples) || value.samples.length === 0) throw new Error('Missing samples');
  let previous = -Infinity;
  const expectedStep = 1 / value.sampling_hz;
  for (let index = 0; index < value.samples.length; index += 1) {
    const sample = value.samples[index];
    if (!Number.isFinite(sample.time_s) || (index === 0 && sample.time_s !== 0) || sample.time_s <= previous) throw new Error('Time-axis must begin at zero and be strictly monotonic');
    if (index > 0 && Math.abs(sample.time_s - previous - expectedStep) > 1e-9 * Math.max(1, Math.abs(sample.time_s - previous), expectedStep)) {
      throw new Error('Time-axis spacing is inconsistent with sampling_hz');
    }
    for (const channelId of channelIds) {
      const sampleValue = sample.values[channelId];
      if (sampleValue != null && (typeof sampleValue !== 'number' || !Number.isFinite(sampleValue))) throw new Error(`Non-finite value for channel ${channelId}`);
      if (!(channelId in sample.values)) throw new Error(`Missing value object entry for channel ${channelId}`);
    }
    previous = sample.time_s;
  }
  return value;
}

export function movingAverage(document: CtgDocument, channelId: string, windowSamples = 3): Array<number | null> {
  const radius = Math.max(0, Math.floor(windowSamples / 2));
  return document.samples.map((sample, index) => {
    if (sample.values[channelId] == null) return null;
    const window = document.samples
      .slice(Math.max(0, index - radius), Math.min(document.samples.length, index + radius + 1))
      .map((s) => s.values[channelId])
      .filter((v): v is number => v != null);
    return window.length ? window.reduce((sum, v) => sum + v, 0) / window.length : null;
  });
}

export function engineeringFeatures(document: CtgDocument, channelId: string) {
  const values = document.samples.map((s) => s.values[channelId]).filter((v): v is number => v != null);
  if (!values.length) return { count: 0, missing_count: document.samples.length, missing_fraction: 1, mean: null, minimum: null, maximum: null };
  const mean = values.reduce((sum, v) => sum + v, 0) / values.length;
  return {
    count: values.length,
    missing_count: document.samples.length - values.length,
    missing_fraction: (document.samples.length - values.length) / document.samples.length,
    mean,
    minimum: Math.min(...values),
    maximum: Math.max(...values),
  };
}
