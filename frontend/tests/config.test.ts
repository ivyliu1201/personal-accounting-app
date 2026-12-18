import { afterEach, expect, test, vi } from 'vitest';
import viteConfig from '../vite.config';
import { resolveConfiguredApiBaseUrl } from '../src/api/config';

test('resolveConfiguredApiBaseUrl ignores production API URL in dev mode', () => {
  const apiBaseUrl = resolveConfiguredApiBaseUrl('https://deployed-api.example.test', false);

  expect(apiBaseUrl).toBe('');
});

test('resolveConfiguredApiBaseUrl keeps normalized production API URL in production mode', () => {
  const apiBaseUrl = resolveConfiguredApiBaseUrl('https://deployed-api.example.test/', true);

  expect(apiBaseUrl).toBe('https://deployed-api.example.test');
});

afterEach(() => {
  vi.unstubAllEnvs();
});

test.each([
  ['', 'http://localhost:8787'],
  ['   ', 'http://localhost:8787'],
  [' http://localhost:9000 ', 'http://localhost:9000']
])('Vite resolves the API proxy target %j to %s', (target, expected) => {
  vi.stubEnv('VITE_API_PROXY_TARGET', target);
  const config = viteConfig({ command: 'serve', mode: 'development' });
  expect(config.server?.proxy?.['/api']).toBe(expected);
});
