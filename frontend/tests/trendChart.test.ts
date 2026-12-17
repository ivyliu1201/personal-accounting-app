import { expect, test } from 'vitest';
import {
  TREND_CHART_BOTTOM,
  TREND_CHART_TOP,
  buildCumulativeLinePoints,
  buildTrendBars,
  buildTrendYAxisTicks,
  getTrendRange,
  scaleTrendValue
} from '../src/utils/trendChart';

test.each([
  { values: [100, 4500], min: -4000, max: 8000 },
  { values: [-100, -4500], min: -8000, max: 4000 },
  { values: [0, 0], min: -4000, max: 4000 }
])('趨勢圖依 $values 取整刻度並保留零線兩側的空間', ({ values, min, max }) => {
  expect(getTrendRange(values)).toEqual({ min, max });
});

test('最小值對應圖底，最大值對應圖頂', () => {
  const range = { min: -4000, max: 8000 };
  expect(scaleTrendValue(range.min, range)).toBe(TREND_CHART_BOTTOM);
  expect(scaleTrendValue(range.max, range)).toBe(TREND_CHART_TOP);
});

test('負值長條從零線往下延伸，高度至少為 2', () => {
  const range = { min: -8000, max: 4000 };
  const zeroY = scaleTrendValue(0, range);
  const [small, large] = buildTrendBars([
    { label: '2026-01', amount: -1, cumulativeAmount: -1 },
    { label: '2026-02', amount: -4000, cumulativeAmount: -4001 }
  ], range);

  expect(small.y).toBe(zeroY);
  expect(small.height).toBe(2);
  expect(large.y).toBe(zeroY);
  expect(large.y + large.height).toBe(scaleTrendValue(-4000, range));
});

test('累積折線以累積金額對齊同一範圍的縱軸刻度', () => {
  const range = { min: -4000, max: 8000 };
  const ticks = buildTrendYAxisTicks(range);
  const [point] = buildCumulativeLinePoints([
    { label: '2026-03', amount: -1000, cumulativeAmount: 4000 }
  ], range);

  expect(ticks.map((tick) => tick.value)).toEqual([8000, 4000, 0, -4000]);
  expect(point.y).toBe(ticks[1].y);
  expect(point.axisLabel).toBe('3');
});
