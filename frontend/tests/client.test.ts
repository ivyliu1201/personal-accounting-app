import { afterEach, expect, test, vi } from 'vitest';
import {
  apiFetch,
  getErrorMessage,
  getQuickAddParseErrorMessage,
  readJsonErrorMessage,
  resolveApiInput
} from '../src/api/client';

const { getIdToken } = vi.hoisted(() => ({ getIdToken: vi.fn() }));
vi.mock('../src/firebase', () => ({ firebaseAuth: { currentUser: { getIdToken } } }));
vi.mock('../src/api/config', () => ({ resolveConfiguredApiBaseUrl: () => 'https://api.example.test' }));

afterEach(() => {
  vi.unstubAllGlobals();
});

test('只在 /api/ 開頭的字串路徑加上 API 網址', () => {
  expect(resolveApiInput('/api/items?limit=5')).toBe('https://api.example.test/api/items?limit=5');
  expect(resolveApiInput('/api')).toBe('/api');
  expect(resolveApiInput('/assets/icon.svg')).toBe('/assets/icon.svg');
  expect(resolveApiInput('https://example.test/api/items')).toBe('https://example.test/api/items');
  const url = new URL('https://example.test/api/items');
  expect(resolveApiInput(url)).toBe(url);
});

test('apiFetch 保留請求設定並附上目前使用者的 token', async () => {
  getIdToken.mockResolvedValueOnce('test-token');
  const fetch = vi.fn().mockResolvedValue(new Response());
  vi.stubGlobal('fetch', fetch);

  await apiFetch('/api/items', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });

  const [url, init] = fetch.mock.calls[0];
  expect(url).toBe('https://api.example.test/api/items');
  expect(init.method).toBe('POST');
  expect(init.body).toBe('{}');
  expect(init.headers.get('Content-Type')).toBe('application/json');
  expect(init.headers.get('Authorization')).toBe('Bearer test-token');
});

test('取得 token 失敗時傳遞錯誤並停止請求', async () => {
  const error = new Error('token unavailable');
  getIdToken.mockRejectedValueOnce(error);
  const fetch = vi.fn();
  vi.stubGlobal('fetch', fetch);

  await expect(apiFetch('/api/items')).rejects.toBe(error);
  expect(fetch).not.toHaveBeenCalled();
});

test('收到 4xx 時顯示操作提示', async () => {
  const response = Response.json({ message: 'Invalid amount' }, { status: 400 });
  await expect(getErrorMessage(response, '請確認欄位內容')).resolves.toBe('請確認欄位內容');
});

test('收到 500 時顯示固定提示並略過伺服器回應本文', async () => {
  const response = Response.json({ message: 'Batch create failed' }, { status: 500 });
  await expect(getErrorMessage(response, '新增失敗')).resolves.toBe('伺服器暫時無法處理，請稍後再試');
  expect(response.bodyUsed).toBe(false);
});

test('錯誤內容無法解析為 JSON 時回傳預設訊息', async () => {
  await expect(readJsonErrorMessage(new Response('invalid'), '預設訊息')).resolves.toBe('預設訊息');
});

test('快速新增收到 503 時優先顯示服務訊息，缺少訊息時提示重試', async () => {
  const response = Response.json({ message: '請稍候' }, { status: 503 });
  await expect(getQuickAddParseErrorMessage(response)).resolves.toBe('請稍候');
  await expect(getQuickAddParseErrorMessage(new Response('', { status: 503 })))
    .resolves.toBe('服務載入中，請再試一次!');
});
