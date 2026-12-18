import { expect, test } from 'vitest';
import {
  formatAmount,
  formatDateTime,
  formatPercentage,
  formatRangeLabel,
  formatSignedCurrency,
  truncateNote
} from '../src/utils/format';

test('負數金額保留千分位，負號位於貨幣符號前', () => {
  expect(formatAmount(-12345)).toBe('-12,345');
  expect(formatSignedCurrency(-12345)).toBe('-$12,345');
});

test('百分比最多保留兩位小數，不補尾零', () => {
  expect(formatPercentage(12.346)).toBe('12.35%');
  expect(formatPercentage(12.5)).toBe('12.5%');
});

test('備註超過 20 字才截斷並加上省略號', () => {
  const note = '字'.repeat(20);
  expect(truncateNote(note)).toBe(note);
  expect(truncateNote(note + '末')).toBe(note + '...');
  expect(truncateNote(null)).toBe('');
});

test.each([
  ['2026-03-01', '2026-03-31', '3月'],
  ['2026-03-01', '2026-11-30', '3-11月'],
  ['2025-12-01', '2026-01-31', '2025/12-2026/1']
])('日期區間 %s 至 %s 顯示為 %s', (start, end, expected) => {
  expect(formatRangeLabel(start, end)).toBe(expected);
});

test('formatDateTime uses the same created-time format across dates', () => {
  expect(formatDateTime('2026-05-01T01:05:00+08:00')).toBe('2026/5/1 01:05');
  expect(formatDateTime('2026-04-30T23:10:00+08:00')).toBe('2026/4/30 23:10');
});
