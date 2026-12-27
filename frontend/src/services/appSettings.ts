/** Small per-device preferences (not clinical data): operator name, optional access token, device id. */
const K = { operator: 'maternasense_operator', token: 'maternasense_token', device: 'maternasense_device_id', language: 'maternasense_language' };

function get(k: string): string {
  try {
    return localStorage.getItem(k) ?? '';
  } catch {
    return '';
  }
}
function set(k: string, v: string) {
  try {
    if (v) localStorage.setItem(k, v);
    else localStorage.removeItem(k);
  } catch {
    /* ignore */
  }
  window.dispatchEvent(new CustomEvent('maternasense:settings-changed'));
}

export const getOperator = () => get(K.operator) || 'demo_clinician';
export const hasOperator = () => !!get(K.operator);
export const setOperator = (v: string) => set(K.operator, v.trim().slice(0, 64));
export const getToken = () => get(K.token);
export const setToken = (v: string) => set(K.token, v.trim());
export type InterfaceLanguage = 'en' | 'hi' | 'gu';
export const getLanguage = (): InterfaceLanguage => {
  const language = get(K.language);
  return language === 'hi' || language === 'gu' ? language : 'en';
};
export const setLanguage = (language: InterfaceLanguage) => set(K.language, language);

export function newId(prefix = 'op'): string {
  const rnd = (crypto as Crypto & { randomUUID?: () => string }).randomUUID?.() ?? `${Date.now()}-${Math.random().toString(36).slice(2)}`;
  return `${prefix}-${rnd}`;
}
export function getDeviceId(): string {
  let id = get(K.device);
  if (!id) {
    id = newId('device');
    set(K.device, id);
  }
  return id;
}
