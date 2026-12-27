export type ConnectionState =
  | 'syncing'
  | 'online'
  | 'browser-offline'
  | 'backend-unavailable';

export function deriveConnectionState(input: {
  syncing: boolean;
  browserOnline: boolean;
  apiReachable: boolean;
}): ConnectionState {
  if (input.syncing) return 'syncing';
  if (!input.browserOnline) return 'browser-offline';
  if (!input.apiReachable) return 'backend-unavailable';
  return 'online';
}

export const SUPPORTED_STATIC_ROUTES = [
  '/',
  '/dashboard',
  '/patients',
  '/labour-care-guide',
  '/alerts',
  '/tasks',
  '/handover',
  '/signals',
  '/ctg-research',
  '/settings',
] as const;

export function isSupportedStaticRoute(pathname: string): boolean {
  if ((SUPPORTED_STATIC_ROUTES as readonly string[]).includes(pathname)) return true;
  return /^\/patients\/[^/]+(?:\/.*)?$/.test(pathname);
}
