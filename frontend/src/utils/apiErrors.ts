/** Message for an API error whose `detail` is an object like {message, errors?: string[]} (e.g. rejected configuration). */
export function detailObjectMessage(detail: object & Record<'message', unknown>): string {
  const base = String(detail.message);
  const errors = (detail as Record<string, unknown>).errors;
  if (Array.isArray(errors) && errors.length > 0 && errors.every((e) => typeof e === 'string')) {
    return `${base}: ${(errors as string[]).join('; ')}`;
  }
  return base;
}
