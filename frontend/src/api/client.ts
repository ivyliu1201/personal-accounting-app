import { resolveConfiguredApiBaseUrl } from './config';
import { firebaseAuth } from '../firebase';

export const QUICK_ADD_SERVICE_LOADING_MESSAGE = '服務載入中，請再試一次!';
const SERVER_ERROR_MESSAGE = '伺服器暫時無法處理，請稍後再試';
const apiBaseUrl = resolveConfiguredApiBaseUrl(import.meta.env.VITE_API_BASE_URL, import.meta.env.PROD);

export async function apiFetch(input: RequestInfo | URL, init: RequestInit = {}) {
  const headers = new Headers(init.headers);
  if (firebaseAuth?.currentUser) {
    const token = await firebaseAuth.currentUser.getIdToken();
    headers.set('Authorization', `Bearer ${token}`);
  }
  return fetch(resolveApiInput(input), {
    ...init,
    headers
  });
}

export function resolveApiInput(input: RequestInfo | URL): RequestInfo | URL {
  if (!apiBaseUrl || typeof input !== 'string' || !input.startsWith('/api/')) {
    return input;
  }
  return `${apiBaseUrl}${input}`;
}

export async function getErrorMessage(response: Response, fallbackMessage: string) {
  if (response.status >= 400 && response.status < 500) {
    return fallbackMessage;
  }
  return SERVER_ERROR_MESSAGE;
}

export async function getQuickAddParseErrorMessage(response: Response) {
  if (response.status === 503) {
    return await readJsonErrorMessage(response, QUICK_ADD_SERVICE_LOADING_MESSAGE);
  }
  return getErrorMessage(response, '快速新增解析失敗');
}

export async function readJsonErrorMessage(response: Response, fallbackMessage: string) {
  const text = await response.text();
  if (!text) {
    return fallbackMessage;
  }
  try {
    const data = JSON.parse(text) as { message?: unknown };
    return typeof data.message === 'string' && data.message.trim()
      ? data.message
      : fallbackMessage;
  } catch {
    return fallbackMessage;
  }
}
