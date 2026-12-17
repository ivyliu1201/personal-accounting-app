import { expect, test } from 'vitest';
import { formatDateTime } from '../src/dateFormat';

test('formatDateTime uses the same created-time format across dates', () => {
  expect(formatDateTime('2026-05-01T01:05:00+08:00')).toBe('2026/5/1 01:05');
  expect(formatDateTime('2026-04-30T23:10:00+08:00')).toBe('2026/4/30 23:10');
});
