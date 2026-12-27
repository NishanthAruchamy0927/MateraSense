import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  compareTimestampInstants,
  formatDateTime,
  formatTimeShort,
  oldestAndNewestTimestamp,
  resolveEditedLocalDateTime,
  parseOffsetAwareTimestamp,
  preserveOffsetAwareTimestamp,
  toLocalDateTimeInput,
  toUtcIsoFromLocalDateTime,
} from '../src/utils/formatters';

describe('timestamp contract utilities', () => {
  it('treats Z, +00:00, and +05:30 values as the same instant', () => {
    const equivalents = [
      '2024-01-01T00:00:00Z',
      '2024-01-01T00:00:00+00:00',
      '2024-01-01T05:30:00+05:30',
    ];

    expect(equivalents.map(parseOffsetAwareTimestamp)).toEqual([1704067200000, 1704067200000, 1704067200000]);
    expect(equivalents.map((value) => formatDateTime(value, 'Asia/Kolkata'))).toEqual([
      formatDateTime(equivalents[0], 'Asia/Kolkata'),
      formatDateTime(equivalents[0], 'Asia/Kolkata'),
      formatDateTime(equivalents[0], 'Asia/Kolkata'),
    ]);
  });

  it('displays the specified local timezone and identifies it in the formatted value', () => {
    const kolkata = formatDateTime('2024-01-01T00:00:00Z', 'Asia/Kolkata');
    const utc = formatDateTime('2024-01-01T00:00:00Z', 'UTC');
    const browserTimeZone = Intl.DateTimeFormat().resolvedOptions().timeZone;

    expect(kolkata).toContain('(Asia/Kolkata)');
    expect(kolkata).toMatch(/GMT\+5:30|GMT\+05:30/);
    expect(utc).toContain('(UTC)');
    expect(formatDateTime('2024-01-01T00:00:00Z')).toContain(`(${browserTimeZone})`);
    expect(formatTimeShort('2024-01-01T00:00:00Z', 'Asia/Kolkata')).toContain('(Asia/Kolkata)');
  });

  it.each(['UTC', 'Asia/Kolkata'])('round-trips datetime-local values in %s', (timeZone) => {
    const localInput = timeZone === 'UTC' ? '2024-01-01T00:00' : '2024-01-01T05:30';
    const utc = toUtcIsoFromLocalDateTime(localInput, timeZone);

    expect(utc).toBe('2024-01-01T00:00:00.000Z');
    expect(toLocalDateTimeInput(utc, timeZone)).toBe(localInput);
  });

  it('preserves browser-compatible forward adjustment for a daylight-saving gap', () => {
    expect(toUtcIsoFromLocalDateTime('2024-03-10T02:30', 'America/New_York')).toBe(
      '2024-03-10T07:30:00.000Z'
    );
  });

  it('rejects invalid and timezone-less timestamp strings instead of treating them as local or UTC', () => {
    expect(() => parseOffsetAwareTimestamp('2024-01-01T00:00:00')).toThrow(/explicit UTC offset/);
    expect(() => parseOffsetAwareTimestamp('not-a-timestamp')).toThrow(/Invalid timestamp/);
    expect(formatDateTime('2024-01-01T00:00:00')).toBe('Timezone required');
    expect(formatDateTime('not-a-timestamp')).toBe('Invalid timestamp');
    expect(() => toUtcIsoFromLocalDateTime('2024-02-30T12:00', 'UTC')).toThrow(/invalid date or time/);
  });

  it('sorts timestamps by instant even when their offsets differ', () => {
    const timestamps = [
      '2024-01-01T05:30:00+05:30',
      '2024-01-01T00:30:00Z',
      '2023-12-31T23:00:00Z',
    ];

    expect(timestamps.sort(compareTimestampInstants)).toEqual([
      '2023-12-31T23:00:00Z',
      '2024-01-01T05:30:00+05:30',
      '2024-01-01T00:30:00Z',
    ]);
    expect(() => compareTimestampInstants('2024-01-01T00:00:00', '2024-01-01T01:00:00Z')).toThrow(
      /explicit UTC offset/
    );
  });

  it('preserves an existing correction timestamp byte-for-byte', () => {
    const original = '2024-01-01T05:30:00+05:30';
    expect(preserveOffsetAwareTimestamp(original)).toBe(original);
  });

  it('keeps the original observation timestamp on the correction submission path', () => {
    const source = readFileSync(new URL('../src/pages/LabourCareGuide.tsx', import.meta.url), 'utf8');

    expect(source).toContain('recorded_at: preserveOffsetAwareTimestamp(correctingObs.recorded_at)');
  });

  it.each([
    ['../src/layouts/AppLayout.tsx', 'AppLayout'],
    ['../src/pages/ShiftHandover.tsx', 'ShiftHandover'],
    ['../src/services/api.ts', 'offline API summaries'],
  ])('routes %s timestamp output through the shared formatter', (relativePath, label) => {
    const source = readFileSync(new URL(relativePath, import.meta.url), 'utf8');

    expect(source, label).toContain('formatDateTime(');
    expect(source, label).not.toContain('.toLocaleString(');
  });
});

describe('admission edit precision and DST policy (Stage 1)', () => {
  const NY = 'America/New_York';

  it('keeps seconds and milliseconds when the datetime-local control is untouched', () => {
    const stored = '2026-03-05T10:15:42.123Z';
    const shown = toLocalDateTimeInput(stored, 'UTC');
    expect(shown).toBe('2026-03-05T10:15');
    expect(toUtcIsoFromLocalDateTime(shown, 'UTC')).toBe('2026-03-05T10:15:00.000Z'); // the old lossy behaviour
    expect(resolveEditedLocalDateTime(shown, stored, 'UTC')).toBe(stored);
  });

  it('keeps the stored offset string byte-for-byte when untouched', () => {
    const stored = '2026-03-05T15:45:30+05:30';
    const shown = toLocalDateTimeInput(stored, 'Asia/Kolkata');
    expect(resolveEditedLocalDateTime(shown, stored, 'Asia/Kolkata')).toBe(stored);
  });

  it('converts a deliberate edit normally', () => {
    const stored = '2026-03-05T10:15:42.123Z';
    expect(resolveEditedLocalDateTime('2026-03-05T11:00', stored, 'UTC')).toBe('2026-03-05T11:00:00.000Z');
  });

  it('treats a one-minute change as an edit', () => {
    const stored = '2026-03-05T10:15:42Z';
    expect(resolveEditedLocalDateTime('2026-03-05T10:16', stored, 'UTC')).toBe('2026-03-05T10:16:00.000Z');
  });

  it('converts normally when there is no stored value', () => {
    expect(resolveEditedLocalDateTime('2026-03-05T10:15', null, 'UTC')).toBe('2026-03-05T10:15:00.000Z');
    expect(resolveEditedLocalDateTime('2026-03-05T10:15', undefined, 'UTC')).toBe('2026-03-05T10:15:00.000Z');
  });

  it('treats an unreadable stored value as a deliberate edit rather than failing', () => {
    expect(resolveEditedLocalDateTime('2026-03-05T10:15', 'garbage', 'UTC')).toBe('2026-03-05T10:15:00.000Z');
  });

  it('still rejects an invalid control value', () => {
    expect(() => resolveEditedLocalDateTime('2026-02-30T10:15', null, 'UTC')).toThrow(/invalid date or time/);
  });

  describe('DST fall-back 2026-11-01 01:30 America/New_York (occurs twice)', () => {
    const earlier = '2026-11-01T05:30:00Z'; // 01:30 EDT
    const later = '2026-11-01T06:30:00Z'; // 01:30 EST

    it('documented policy: a newly typed ambiguous time resolves to the EARLIER instant', () => {
      expect(toUtcIsoFromLocalDateTime('2026-11-01T01:30', NY)).toBe('2026-11-01T05:30:00.000Z');
    });

    it('both occurrences display identically at minute precision', () => {
      expect(toLocalDateTimeInput(earlier, NY)).toBe('2026-11-01T01:30');
      expect(toLocalDateTimeInput(later, NY)).toBe('2026-11-01T01:30');
    });

    it('an untouched LATER occurrence is no longer shifted one hour earlier on save', () => {
      expect(toUtcIsoFromLocalDateTime('2026-11-01T01:30', NY)).not.toBe(later); // old behaviour
      expect(resolveEditedLocalDateTime('2026-11-01T01:30', later, NY)).toBe(later);
    });

    it('an untouched EARLIER occurrence is preserved', () => {
      expect(resolveEditedLocalDateTime('2026-11-01T01:30', earlier, NY)).toBe(earlier);
    });

    it('known limitation: deliberately re-typing the same text over a later occurrence keeps it (cannot be told apart)', () => {
      expect(resolveEditedLocalDateTime('2026-11-01T01:30', later, NY)).toBe(later);
    });
  });
});

describe('oldestAndNewestTimestamp (offline cache summary)', () => {
  it('orders by instant, not string, across offsets', () => {
    const values = ['2024-01-01T05:30:00+05:30', '2024-01-01T00:30:00Z', '2023-12-31T23:00:00Z'];
    // 05:30+05:30 is 00:00Z, so 00:30Z is newest by instant; a plain string sort would wrongly pick '2024-01-01T05:30:00+05:30'
    expect(oldestAndNewestTimestamp(values)).toEqual({ oldest: '2023-12-31T23:00:00Z', newest: '2024-01-01T00:30:00Z' });
  });

  it('skips unparseable and timezone-less values and handles empty input', () => {
    expect(oldestAndNewestTimestamp(['bad', '2024-01-01T00:00:00', '2024-01-02T00:00:00Z'])).toEqual({
      oldest: '2024-01-02T00:00:00Z',
      newest: '2024-01-02T00:00:00Z',
    });
    expect(oldestAndNewestTimestamp([])).toEqual({ oldest: null, newest: null });
  });
});
