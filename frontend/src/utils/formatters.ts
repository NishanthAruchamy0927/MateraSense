const OFFSET_AWARE_ISO_PATTERN =
  /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2})(?:\.\d{1,9})?)?(?:Z|[+-]\d{2}:\d{2})$/;
const TIMEZONELESS_DATETIME_PATTERN =
  /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?$/;
const LOCAL_DATETIME_PATTERN =
  /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2})(?:\.(\d{1,3}))?)?$/;

type DateTimeParts = {
  year: number;
  month: number;
  day: number;
  hour: number;
  minute: number;
  second: number;
};

function resolveTimeZone(timeZone?: string): string {
  const resolved = timeZone ?? Intl.DateTimeFormat().resolvedOptions().timeZone;
  if (!resolved) throw new RangeError('The browser timezone could not be determined.');
  return resolved;
}

export function getBrowserTimeZone(): string {
  return resolveTimeZone();
}

function parseLocalDateTime(value: string): { parts: DateTimeParts; milliseconds: number } {
  const match = LOCAL_DATETIME_PATTERN.exec(value);
  if (!match) throw new RangeError('Expected a valid datetime-local value.');
  const [, yearText, monthText, dayText, hourText, minuteText, secondText = '0', fraction = '0'] = match;
  const parts = {
    year: Number(yearText),
    month: Number(monthText),
    day: Number(dayText),
    hour: Number(hourText),
    minute: Number(minuteText),
    second: Number(secondText),
  };
  const milliseconds = Number(fraction.padEnd(3, '0'));
  const check = new Date(Date.UTC(parts.year, parts.month - 1, parts.day, parts.hour, parts.minute, parts.second, milliseconds));
  if (
    check.getUTCFullYear() !== parts.year ||
    check.getUTCMonth() + 1 !== parts.month ||
    check.getUTCDate() !== parts.day ||
    check.getUTCHours() !== parts.hour ||
    check.getUTCMinutes() !== parts.minute ||
    check.getUTCSeconds() !== parts.second
  ) {
    throw new RangeError('The datetime-local value contains an invalid date or time.');
  }
  return { parts, milliseconds };
}

function zonedParts(date: Date, timeZone: string): DateTimeParts {
  const values = new Map(
    new Intl.DateTimeFormat('en-US', {
      timeZone,
      calendar: 'iso8601',
      numberingSystem: 'latn',
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
      hourCycle: 'h23',
    })
      .formatToParts(date)
      .map((part) => [part.type, part.value])
  );
  return {
    year: Number(values.get('year')),
    month: Number(values.get('month')),
    day: Number(values.get('day')),
    hour: Number(values.get('hour')),
    minute: Number(values.get('minute')),
    second: Number(values.get('second')),
  };
}

function sameDateTime(a: DateTimeParts, b: DateTimeParts): boolean {
  return (
    a.year === b.year &&
    a.month === b.month &&
    a.day === b.day &&
    a.hour === b.hour &&
    a.minute === b.minute &&
    a.second === b.second
  );
}

function offsetAt(instantMs: number, timeZone: string): number {
  const instant = new Date(instantMs);
  const local = zonedParts(instant, timeZone);
  return (
    Date.UTC(local.year, local.month - 1, local.day, local.hour, local.minute, local.second) -
    Math.floor(instantMs / 1000) * 1000
  );
}

export function parseOffsetAwareTimestamp(value: unknown): number {
  if (typeof value !== 'string') {
    throw new RangeError('Invalid timestamp: expected an ISO-8601 string.');
  }
  const match = OFFSET_AWARE_ISO_PATTERN.exec(value);
  if (!match) {
    if (TIMEZONELESS_DATETIME_PATTERN.test(value)) {
      throw new RangeError('Timezone required: timestamp must include an explicit UTC offset.');
    }
    throw new RangeError('Invalid timestamp: expected an ISO-8601 datetime with an explicit UTC offset.');
  }
  const [, yearText, monthText, dayText, hourText, minuteText, secondText = '0'] = match;
  const year = Number(yearText);
  const month = Number(monthText);
  const day = Number(dayText);
  const hour = Number(hourText);
  const minute = Number(minuteText);
  const second = Number(secondText);
  const calendarCheck = new Date(Date.UTC(year, month - 1, day, hour, minute, second));
  if (
    calendarCheck.getUTCFullYear() !== year ||
    calendarCheck.getUTCMonth() + 1 !== month ||
    calendarCheck.getUTCDate() !== day ||
    hour > 23 ||
    minute > 59 ||
    second > 59
  ) {
    throw new RangeError('Timestamp is not a valid ISO-8601 datetime.');
  }
  const instant = Date.parse(value);
  if (!Number.isFinite(instant)) throw new RangeError('Timestamp is not a valid ISO-8601 datetime.');
  return instant;
}

export function compareTimestampInstants(a: string, b: string): number {
  return parseOffsetAwareTimestamp(a) - parseOffsetAwareTimestamp(b);
}

export function toUtcIsoFromLocalDateTime(value: string, timeZone?: string): string {
  const zone = resolveTimeZone(timeZone);
  const { parts, milliseconds } = parseLocalDateTime(value);
  const localAsUtc = Date.UTC(
    parts.year,
    parts.month - 1,
    parts.day,
    parts.hour,
    parts.minute,
    parts.second,
    milliseconds
  );
  const offsets = new Set(
    [-36, 0, 36].map((hours) => offsetAt(localAsUtc + hours * 60 * 60 * 1000, zone))
  );
  const candidates = [...offsets].map((offset) => localAsUtc - offset);
  const matches = candidates
    .filter((candidate) => {
      const actual = zonedParts(new Date(candidate), zone);
      return sameDateTime(actual, parts) && new Date(candidate).getUTCMilliseconds() === milliseconds;
    })
    .sort((a, b) => a - b);
  if (matches.length > 0) return new Date(matches[0]).toISOString();

  const afterGap = candidates
    .map((candidate) => {
      const actual = zonedParts(new Date(candidate), zone);
      const actualAsUtc =
        Date.UTC(actual.year, actual.month - 1, actual.day, actual.hour, actual.minute, actual.second) +
        new Date(candidate).getUTCMilliseconds();
      return { candidate, wallTimeDifference: actualAsUtc - localAsUtc };
    })
    .filter(({ wallTimeDifference }) => wallTimeDifference > 0)
    .sort((a, b) => a.wallTimeDifference - b.wallTimeDifference || a.candidate - b.candidate);
  if (afterGap.length === 0) throw new RangeError(`The local time could not be resolved in timezone ${zone}.`);
  return new Date(afterGap[0].candidate).toISOString();
}

export function toLocalDateTimeInput(value: string, timeZone?: string): string {
  const instant = parseOffsetAwareTimestamp(value);
  const parts = zonedParts(new Date(instant), resolveTimeZone(timeZone));
  return [
    String(parts.year).padStart(4, '0'),
    '-',
    String(parts.month).padStart(2, '0'),
    '-',
    String(parts.day).padStart(2, '0'),
    'T',
    String(parts.hour).padStart(2, '0'),
    ':',
    String(parts.minute).padStart(2, '0'),
  ].join('');
}

/**
 * Convert a minute-precision datetime-local control value back to a UTC ISO instant when EDITING an
 * existing timestamp.
 *
 * Policy (documented in reports/FRONTEND_COMPLETION_REPORT.md):
 *  - If the control still shows what the stored instant looks like at minute precision, the user did
 *    not change it, so the ORIGINAL stored string is returned byte-for-byte. This preserves seconds,
 *    milliseconds, the original offset, and the correct occurrence of a repeated (DST fall-back) hour.
 *  - Otherwise the value is a deliberate edit and is converted with toUtcIsoFromLocalDateTime
 *    (ambiguous fall-back times resolve to the EARLIER instant; spring-forward gaps move forward).
 */
export function resolveEditedLocalDateTime(
  inputValue: string,
  originalIso: string | null | undefined,
  timeZone?: string
): string {
  if (originalIso) {
    let unchanged = false;
    try {
      unchanged = toLocalDateTimeInput(originalIso, timeZone) === inputValue;
    } catch {
      unchanged = false; // unreadable stored value: treat the input as a deliberate edit
    }
    if (unchanged) return originalIso;
  }
  return toUtcIsoFromLocalDateTime(inputValue, timeZone);
}

/** Oldest and newest of a list of ISO timestamps by instant. Unparseable values are skipped. */
export function oldestAndNewestTimestamp(values: string[]): { oldest: string | null; newest: string | null } {
  let oldest: { value: string; ms: number } | null = null;
  let newest: { value: string; ms: number } | null = null;
  for (const value of values) {
    let ms: number;
    try {
      ms = parseOffsetAwareTimestamp(value);
    } catch {
      continue;
    }
    if (!oldest || ms < oldest.ms) oldest = { value, ms };
    if (!newest || ms > newest.ms) newest = { value, ms };
  }
  return { oldest: oldest?.value ?? null, newest: newest?.value ?? null };
}

export function preserveOffsetAwareTimestamp(value: string): string {
  parseOffsetAwareTimestamp(value);
  return value;
}

function formatWithTimeZone(value: string, timeZone?: string): string {
  const instant = parseOffsetAwareTimestamp(value);
  const zone = resolveTimeZone(timeZone);
  const formatted = new Intl.DateTimeFormat(undefined, {
    timeZone: zone,
    month: 'short',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    timeZoneName: 'shortOffset',
  }).format(new Date(instant));
  return `${formatted} (${zone})`;
}

export function formatStage(stage: string): string {
  switch (stage) {
    case 'latent':
      return 'Latent Phase';
    case 'active_first':
      return 'Active 1st Stage';
    case 'second_stage':
      return '2nd Stage';
    case 'postpartum':
      return 'Postpartum';
    default:
      return stage;
  }
}

export function formatCategory(category: string): string {
  switch (category) {
    case 'critical_review':
      return 'Critical Review';
    case 'urgent_review':
      return 'Urgent Review';
    case 'observation_overdue':
      return 'Observation Overdue';
    case 'data_quality_warning':
      return 'Data Quality Warning';
    case 'labour_progression_concern':
      return 'Progression Concern';
    default:
      return category.replace(/_/g, ' ');
  }
}

export function formatDateTime(iso: string | null | undefined, timeZone?: string): string {
  if (!iso) return '—';
  try {
    return formatWithTimeZone(iso, timeZone);
  } catch (error) {
    if (error instanceof RangeError && error.message.startsWith('Timezone required')) return 'Timezone required';
    return 'Invalid timestamp';
  }
}

export function formatTimeShort(iso: string | null | undefined, timeZone?: string): string {
  if (!iso) return '—';
  try {
    const instant = parseOffsetAwareTimestamp(iso);
    const zone = resolveTimeZone(timeZone);
    const formatted = new Intl.DateTimeFormat(undefined, {
      timeZone: zone,
      hour: '2-digit',
      minute: '2-digit',
      timeZoneName: 'shortOffset',
    }).format(new Date(instant));
    return `${formatted} (${zone})`;
  } catch (error) {
    if (error instanceof RangeError && error.message.startsWith('Timezone required')) return 'Timezone required';
    return 'Invalid timestamp';
  }
}

export function formatRelativeMinutes(minutes: number | null | undefined): string {
  if (minutes === null || minutes === undefined) return 'No data';
  if (minutes < 1) return 'Just now';
  if (minutes < 60) return `${minutes}m ago`;
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  return `${h}h ${m}m ago`;
}
