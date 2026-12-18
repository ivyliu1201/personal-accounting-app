import { expect, test } from 'vitest';
import { resolveConfiguredApiBaseUrl } from '../src/api/config';

test('resolveConfiguredApiBaseUrl ignores production API URL in dev mode', () => {
  const apiBaseUrl = resolveConfiguredApiBaseUrl('https://deployed-api.example.test', false);

  expect(apiBaseUrl).toBe('');
});

test('resolveConfiguredApiBaseUrl keeps normalized production API URL in production mode', () => {
  const apiBaseUrl = resolveConfiguredApiBaseUrl('https://deployed-api.example.test/', true);

  expect(apiBaseUrl).toBe('https://deployed-api.example.test');
});
