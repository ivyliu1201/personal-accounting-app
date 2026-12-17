import { expect, test } from 'vitest';
import {
  buildCashFlowRows,
  buildDonutSegments,
  donutCircumference,
  getSummaryRows
} from '../src/utils/categorySummary';

test('現金流模式的收支總額為零時沒有統計列', () => {
  expect(getSummaryRows('CASH_FLOW', [], [])).toEqual([]);
});

test('現金流依收入和支出的合計計算占比，四捨五入至小數點後兩位', () => {
  expect(buildCashFlowRows(1, 2)).toEqual([
    { categoryName: '總收入', amount: 1, percentage: 33.33 },
    { categoryName: '總支出', amount: 2, percentage: 66.67 }
  ]);
});

test('圓餅圖各段的偏移量為前面各段長度總和的負值', () => {
  const segments = buildDonutSegments([
    { categoryName: '飲食', amount: 50, percentage: 50 },
    { categoryName: '交通', amount: 30, percentage: 30 },
    { categoryName: '娛樂', amount: 20, percentage: 20 }
  ]);

  expect(segments[0].offset).toBeCloseTo(0);
  expect(segments[1].offset).toBeCloseTo(-donutCircumference * 0.5);
  expect(segments[2].offset).toBeCloseTo(-donutCircumference * 0.8);
});

test('圓餅圖用完八種顏色後從第一種重新循環', () => {
  const rows = Array.from({ length: 10 }, (_, i) => ({
    categoryName: String(i), amount: 1, percentage: 10
  }));
  const colors = buildDonutSegments(rows).map((segment) => segment.color);

  expect(new Set(colors.slice(0, 8)).size).toBe(8);
  expect(colors.slice(8)).toEqual(colors.slice(0, 2));
});
