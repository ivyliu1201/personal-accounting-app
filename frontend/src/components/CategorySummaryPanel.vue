<script setup lang="ts">
import { computed, shallowRef } from 'vue';
import type { CategorySummaryResponse, SummaryMode } from '../types';
import { buildDonutSegments, getCenterAmount, getSummaryRows, sumSummaries } from '../utils/categorySummary';
import { summaryModeLabel, typeLabel } from '../utils/format';
import DonutChart from './DonutChart.vue';
import SummaryTable from './SummaryTable.vue';

const { expenses, incomes, periodLabel, history = false } = defineProps<{
  expenses: CategorySummaryResponse[];
  incomes: CategorySummaryResponse[];
  periodLabel: string;
  loading: boolean;
  history?: boolean;
}>();
const mode = defineModel<SummaryMode>('mode', { default: 'EXPENSE' });
const modes: SummaryMode[] = ['EXPENSE', 'INCOME', 'CASH_FLOW'];
const detailsExpanded = shallowRef(false);
const emptyLabel = computed(() => history ? '查詢區間沒有資料' : '本月沒有資料');
const title = computed(() => `${periodLabel}${summaryModeLabel(mode.value)}圓餅圖`);
const centerLabel = computed(() => mode.value === 'CASH_FLOW' ? '現金流' : typeLabel(mode.value));
const centerAmount = computed(() => getCenterAmount(mode.value, sumSummaries(expenses), sumSummaries(incomes)));
const rows = computed(() => getSummaryRows(mode.value, expenses, incomes));
const segments = computed(() => buildDonutSegments(rows.value));
</script>

<template>
  <section class="chart-panel" :class="{ 'history-summary-panel': history }">
    <div class="panel-header" :class="{ 'chart-header': history }">
      <h2>{{ title }}</h2>
      <div class="segmented">
        <button
          v-for="option in modes"
          :key="option"
          type="button"
          :class="{ active: mode === option }"
          @click="mode = option"
        >
          {{ summaryModeLabel(option) }}
        </button>
      </div>
    </div>
    <DonutChart
      :segments="segments"
      :total-label="centerLabel"
      :total-amount="centerAmount"
      :loading="loading"
      :empty-label="emptyLabel"
    />
    <button
      type="button"
      class="summary-toggle"
      :aria-expanded="detailsExpanded"
      @click="detailsExpanded = !detailsExpanded"
    >
      {{ detailsExpanded ? '收合明細' : '查看明細' }}
    </button>
    <SummaryTable v-if="detailsExpanded" :summaries="rows" :loading="loading" :empty-label="emptyLabel" />
  </section>
</template>
