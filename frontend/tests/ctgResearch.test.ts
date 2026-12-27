import { describe, expect, it } from 'vitest';
import { engineeringFeatures, movingAverage, parseResearchCtgDocument } from '../src/research/ctgVisualization';

const documentText = JSON.stringify({
  format: 'maternasense-ctg-research-json/v1',
  synthetic: true,
  record_id: 'synthetic-ctg',
  sampling_hz: 4,
  channels: [{ id: 'fhr', name: 'Synthetic FHR', unit: 'engineering-bpm', role: 'engineering_signal' }],
  samples: [
    { time_s: 0, values: { fhr: 140 } },
    { time_s: 0.25, values: { fhr: 142 } },
    { time_s: 0.5, values: { fhr: null } },
    { time_s: 0.75, values: { fhr: 146 } },
  ],
});

describe('isolated CTG research visualizer', () => {
  it('accepts only the documented synthetic JSON format', () => {
    const document = parseResearchCtgDocument(documentText);
    expect(document.record_id).toBe('synthetic-ctg');
  });

  it('rejects non-synthetic JSON', () => {
    const parsed = JSON.parse(documentText);
    parsed.synthetic = false;
    expect(() => parseResearchCtgDocument(JSON.stringify(parsed))).toThrow('synthetic');
  });

  it('rejects non-monotonic time', () => {
    const parsed = JSON.parse(documentText);
    parsed.samples[2].time_s = 0.25;
    expect(() => parseResearchCtgDocument(JSON.stringify(parsed))).toThrow('monotonic');
  });

  it('computes known engineering features and preserves missing fraction', () => {
    const document = parseResearchCtgDocument(documentText);
    const features = engineeringFeatures(document, 'fhr');
    expect(features.count).toBe(3);
    expect(features.missing_fraction).toBe(0.25);
    expect(features.mean).toBe(142.66666666666666);
  });

  it('moving average preserves missing values', () => {
    const document = parseResearchCtgDocument(documentText);
    expect(movingAverage(document, 'fhr', 3)).toEqual([141, 141, null, 146]);
  });

  it('rejects unsupported units and channel identities', () => {
    const parsed = JSON.parse(documentText);
    parsed.channels[0].unit = 'millivolt';
    expect(() => parseResearchCtgDocument(JSON.stringify(parsed))).toThrow('Unsupported unit');
  });

  it('rejects non-finite sample values', () => {
    const parsed = JSON.parse(documentText);
    parsed.samples[0].values.fhr = 'NaN';
    expect(() => parseResearchCtgDocument(JSON.stringify(parsed))).toThrow('Non-finite value');
  });

  it('rejects sampling metadata inconsistent with timestamps', () => {
    const parsed = JSON.parse(documentText);
    parsed.samples[2].time_s = 0.6;
    expect(() => parseResearchCtgDocument(JSON.stringify(parsed))).toThrow('sampling_hz');
  });
});
