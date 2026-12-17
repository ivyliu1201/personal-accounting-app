<script setup lang="ts">
import { computed } from 'vue';
import type { HistoryTrendPointResponse } from '../types';
import { formatSignedCurrency } from '../utils/format';
import {
  TREND_CHART_BOTTOM,
  TREND_CHART_LEFT,
  TREND_CHART_RIGHT,
  TREND_CHART_TOP,
  buildCumulativeLinePoints,
  buildTrendBars,
  buildTrendYAxisTicks,
  getTrendRange,
  scaleTrendValue,
  trendAxisPoints,
  type AxisTick,
  type CumulativeLinePoint,
  type TrendBar
} from '../utils/trendChart';

const { points, year } = defineProps<{
  points: HistoryTrendPointResponse[];
  year: number;
  loading: boolean;
}>();

const historyTrendLabel = computed(() => `${year} 年每月總現金流與累積總現金流`);
const trendValues = computed(() => points.flatMap((point) => [
  point.amount,
  point.cumulativeAmount
]));
const trendRange = computed(() => getTrendRange(trendValues.value));
const trendZeroY = computed(() => scaleTrendValue(0, trendRange.value));
const trendYAxisTicks = computed<AxisTick[]>(() => buildTrendYAxisTicks(trendRange.value));
const trendBarDetails = computed<TrendBar[]>(() => buildTrendBars(points, trendRange.value));
const cumulativeLinePointDetails = computed<CumulativeLinePoint[]>(() => buildCumulativeLinePoints(points, trendRange.value));
const cumulativeLinePoints = computed(() => cumulativeLinePointDetails.value
  .map((point) => `${point.x},${point.y}`)
  .join(' '));
</script>

<template>
  <section class="chart-panel history-trend-panel">
    <div class="panel-header trend-header">
      <div>
        <h2>現金流趨勢圖</h2>
        <p class="chart-title">{{ historyTrendLabel }}</p>
      </div>
    </div>

    <div v-if="loading" class="trend-chart empty">載入中</div>
    <div v-else-if="points.length === 0" class="trend-chart empty">查詢年度沒有資料</div>
    <div v-else class="trend-chart" aria-label="年度每月總現金流與累積現金流">
      <div class="trend-legend" aria-hidden="true">
        <span><i class="legend-bar"></i>每月總現金流</span>
        <span><i class="legend-bar negative"></i>每月負現金流</span>
        <span><i class="legend-line"></i>累積總現金流</span>
      </div>
      <svg viewBox="0 0 380 240" role="img">
        <polyline class="trend-axis" :points="trendAxisPoints" />
        <g v-for="tick in trendYAxisTicks" :key="tick.value">
          <line class="trend-grid-line" :x1="TREND_CHART_LEFT" :x2="TREND_CHART_RIGHT" :y1="tick.y" :y2="tick.y" />
          <text class="trend-axis-tick trend-axis-tick-y" :x="TREND_CHART_LEFT - 8" :y="tick.y + 4" text-anchor="end">
            {{ formatSignedCurrency(tick.value) }}
          </text>
        </g>
        <line
          class="trend-zero"
          :x1="TREND_CHART_LEFT"
          :x2="TREND_CHART_RIGHT"
          :y1="trendZeroY"
          :y2="trendZeroY"
        />
        <g v-for="bar in trendBarDetails" :key="bar.label" class="trend-bar-group">
          <rect
            class="trend-bar"
            :class="{ negative: bar.value < 0 }"
            :x="bar.x"
            :y="bar.y"
            :width="bar.width"
            :height="bar.height"
          >
            <title>{{ bar.label }} 每月總現金流 {{ formatSignedCurrency(bar.value) }}</title>
          </rect>
          <line class="trend-guide" :x1="bar.centerX" :x2="bar.centerX" :y1="TREND_CHART_TOP" :y2="TREND_CHART_BOTTOM" />
          <text class="trend-axis-tick trend-axis-tick-x" :x="bar.centerX" :y="TREND_CHART_BOTTOM + 18" text-anchor="middle">
            {{ bar.axisLabel }}
          </text>
          <text class="trend-bar-value" :x="bar.centerX" :y="bar.valueLabelY" text-anchor="middle">
            {{ formatSignedCurrency(bar.value) }}
          </text>
        </g>
        <polyline class="trend-line-path" :points="cumulativeLinePoints" />
        <g v-for="point in cumulativeLinePointDetails" :key="point.label" class="trend-line-point">
          <circle class="trend-point" :cx="point.x" :cy="point.y" r="4">
            <title>{{ point.label }} 累積總現金流 {{ formatSignedCurrency(point.value) }}</title>
          </circle>
          <text class="trend-point-value" :x="point.x" :y="point.valueLabelY" text-anchor="middle">
            {{ formatSignedCurrency(point.value) }}
          </text>
        </g>
        <text class="trend-axis-corner trend-axis-corner-y" :x="TREND_CHART_LEFT - 38" :y="TREND_CHART_TOP - 8">金額</text>
        <text class="trend-axis-corner trend-axis-corner-x" :x="TREND_CHART_RIGHT" :y="TREND_CHART_BOTTOM + 38" text-anchor="end">
          月份
        </text>
      </svg>
    </div>
  </section>
</template>
