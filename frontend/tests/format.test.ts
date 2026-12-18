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

test.each(['2026-05-01T01:05:00+08:00', '2026-04-30T23:10:00+08:00'])(
  '建立時間 %s 依本機時區顯示日期與兩位數的時、分',
  (value) => {
    // 瀏覽器依本機時區顯示建立時間，預期值也用同一個時間點換算，避免假設執行環境位於臺北。
    const date = new Date(value);
    const day = date.toLocaleDateString('zh-TW');
    const time = date.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });
    expect(formatDateTime(value)).toBe(`${day} ${time}`);
  }
);
