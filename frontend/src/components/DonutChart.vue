<script setup lang="ts">
import { DONUT_RADIUS, donutCircumference, type DonutSegment } from '../utils/categorySummary';
import { formatPercentage, formatSignedCurrency } from '../utils/format';

defineProps<{
  segments: DonutSegment[];
  totalLabel: string;
  totalAmount: number;
  loading: boolean;
  emptyLabel: string;
}>();
</script>

<template>
  <div class="donut-block" :class="{ empty: loading || !segments.length }" aria-label="圓餅圖">
    <template v-if="loading || !segments.length">{{ loading ? '載入中' : emptyLabel }}</template>
    <div v-else class="donut-content">
      <div class="donut-chart">
        <svg viewBox="0 0 120 120" role="img">
          <circle class="donut-bg" cx="60" cy="60" :r="DONUT_RADIUS" />
          <circle
            v-for="segment in segments"
            :key="segment.categoryName"
            class="donut-segment"
            cx="60"
            cy="60"
            :r="DONUT_RADIUS"
            :stroke="segment.color"
            :stroke-dasharray="`${segment.length} ${donutCircumference - segment.length}`"
            :stroke-dashoffset="segment.offset"
          >
            <title>{{ segment.categoryName }} {{ formatSignedCurrency(segment.amount) }} {{ formatPercentage(segment.percentage) }}</title>
          </circle>
        </svg>
        <div class="donut-center">
          <span>{{ totalLabel }}</span>
          <strong>{{ formatSignedCurrency(totalAmount) }}</strong>
        </div>
      </div>
      <ul class="donut-legend" aria-label="圓餅圖圖例">
        <li v-for="segment in segments" :key="segment.categoryName">
          <i :style="{ backgroundColor: segment.color }"></i>
          <span>{{ segment.categoryName }}</span>
        </li>
      </ul>
    </div>
  </div>
</template>
