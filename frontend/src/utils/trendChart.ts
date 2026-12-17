import type { HistoryTrendPointResponse } from '../types';
import { formatTrendMonth } from './format';

export interface CumulativeLinePoint {
  label: string;
  axisLabel: string;
  value: number;
  x: number;
  y: number;
  valueLabelY: number;
}

export interface TrendBar {
  label: string;
  axisLabel: string;
  value: number;
  x: number;
  y: number;
  centerX: number;
  width: number;
  height: number;
  valueLabelY: number;
}

export interface AxisTick {
  value: number;
  y: number;
}

interface TrendRange {
  min: number;
  max: number;
}

export const TREND_CHART_LEFT = 70;
export const TREND_CHART_RIGHT = 346;
export const TREND_CHART_TOP = 26;
export const TREND_CHART_BOTTOM = 170;
export const TREND_TICK_STEP = 4000;
export const trendAxisPoints = `${TREND_CHART_LEFT},${TREND_CHART_TOP} ${TREND_CHART_LEFT},${TREND_CHART_BOTTOM} ${TREND_CHART_RIGHT},${TREND_CHART_BOTTOM}`;

export function getTrendRange(values: number[]) {
  const rawMin = Math.min(...values, 0);
  const rawMax = Math.max(...values, 0);
  let min = Math.min(0, Math.floor(rawMin / TREND_TICK_STEP) * TREND_TICK_STEP);
  let max = Math.max(0, Math.ceil(rawMax / TREND_TICK_STEP) * TREND_TICK_STEP);

  if (rawMax <= 0) {
    max = TREND_TICK_STEP;
  }
  if (rawMin >= 0) {
    min = -TREND_TICK_STEP;
  }
  if (max === min) {
    max = TREND_TICK_STEP;
  }

  return {
    min,
    max
  };
}

export function scaleTrendValue(value: number, range: TrendRange) {
  const { min: minValue, max: maxValue } = range;
  if (maxValue === minValue) {
    return TREND_CHART_BOTTOM;
  }
  const yRange = TREND_CHART_BOTTOM - TREND_CHART_TOP;
  return TREND_CHART_BOTTOM - ((value - minValue) / (maxValue - minValue) * yRange);
}

export function buildTrendYAxisTicks(range: TrendRange) {
  const ticks: AxisTick[] = [];
  for (let value = range.min; value <= range.max; value += TREND_TICK_STEP) {
    ticks.push({
      value,
      y: scaleTrendValue(value, range)
    });
  }
  return ticks.reverse();
}

export function buildTrendBars(points: HistoryTrendPointResponse[], range: TrendRange) {
  const zeroY = scaleTrendValue(0, range);
  const slotWidth = (TREND_CHART_RIGHT - TREND_CHART_LEFT) / Math.max(points.length, 1);
  const barWidth = Math.min(18, Math.max(10, slotWidth * 0.46));

  return points.map((point, index) => {
    const centerX = TREND_CHART_LEFT + (slotWidth * index) + (slotWidth / 2);
    const valueY = scaleTrendValue(point.amount, range);
    const y = Math.min(valueY, zeroY);
    const height = Math.max(Math.abs(zeroY - valueY), 2);
    const valueLabelY = point.amount >= 0 ? Math.max(y - 7, TREND_CHART_TOP + 8) : y + height + 14;

    return {
      label: point.label,
      axisLabel: formatTrendMonth(point.label),
      value: point.amount,
      x: centerX - (barWidth / 2),
      y,
      centerX,
      width: barWidth,
      height,
      valueLabelY
    };
  });
}

export function buildCumulativeLinePoints(points: HistoryTrendPointResponse[], range: TrendRange) {
  const slotWidth = (TREND_CHART_RIGHT - TREND_CHART_LEFT) / Math.max(points.length, 1);

  return points.map((point, index) => {
    const value = point.cumulativeAmount;
    const x = TREND_CHART_LEFT + (slotWidth * index) + (slotWidth / 2);
    const y = scaleTrendValue(value, range);
    const valueLabelY = y < TREND_CHART_TOP + 18 ? y + 20 : y - 10;

    return {
      label: point.label,
      axisLabel: formatTrendMonth(point.label),
      value,
      x,
      y,
      valueLabelY
    };
  });
}
