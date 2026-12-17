<script setup lang="ts">
import { shallowRef } from 'vue';
import { fetchCategorySummary } from '../api/categorySummary';
import { apiFetch, getErrorMessage } from '../api/client';
import BatchEntryPanel from '../components/BatchEntryPanel.vue';
import CategorySummaryPanel from '../components/CategorySummaryPanel.vue';
import RecentTransactionsPanel from '../components/RecentTransactionsPanel.vue';
import { useMessage } from '../composables/useMessage';
import type { CategorySummaryResponse, TransactionResponse } from '../types';
import { formatRangeLabel } from '../utils/format';

const { today, monthStart } = defineProps<{ today: string; monthStart: string }>();
const emit = defineEmits<{
  quickAdd: [];
  created: [finish: () => void];
  history: [];
}>();
const { showMessage } = useMessage();

const recentLimit = shallowRef(5);
const recentTransactions = shallowRef<TransactionResponse[]>([]);
const isLoadingRecent = shallowRef(false);
const expenseCategorySummaries = shallowRef<CategorySummaryResponse[]>([]);
const incomeCategorySummaries = shallowRef<CategorySummaryResponse[]>([]);
const isLoadingSummary = shallowRef(false);

async function loadRecent(showError = true) {
  isLoadingRecent.value = true;
  try {
    const response = await apiFetch(`/api/transactions/recent?limit=${recentLimit.value}`);
    if (!response.ok) {
      throw new Error(await getErrorMessage(response, '今日紀錄載入失敗'));
    }
    recentTransactions.value = await response.json() as TransactionResponse[];
    return true;
  } catch (error) {
    if (showError) {
      showMessage(error instanceof Error ? error.message : '今日紀錄載入失敗');
    }
    return false;
  } finally {
    isLoadingRecent.value = false;
  }
}

async function loadCategorySummary() {
  isLoadingSummary.value = true;
  try {
    const [expenseSummaries, incomeSummaries] = await Promise.all([
      fetchCategorySummary('EXPENSE', monthStart, today),
      fetchCategorySummary('INCOME', monthStart, today)
    ]);
    expenseCategorySummaries.value = expenseSummaries;
    incomeCategorySummaries.value = incomeSummaries;
    return true;
  } catch {
    return false;
  } finally {
    isLoadingSummary.value = false;
  }
}

async function refresh() {
  const results = await Promise.all([loadRecent(false), loadCategorySummary()]);
  return results.every(Boolean);
}

function reset() {
  recentTransactions.value = [];
  expenseCategorySummaries.value = [];
  incomeCategorySummaries.value = [];
}

defineExpose({ refresh, reset });
</script>

<template>
  <section class="workspace" aria-label="首頁">
    <BatchEntryPanel :today="today" @quick-add="emit('quickAdd')" @created="emit('created', $event)" />
    <section class="summary-panel" aria-label="統計資訊">
      <CategorySummaryPanel
        :period-label="formatRangeLabel(monthStart, today)"
        :expenses="expenseCategorySummaries"
        :incomes="incomeCategorySummaries"
        :loading="isLoadingSummary"
      />
      <RecentTransactionsPanel
        v-model:limit="recentLimit"
        :transactions="recentTransactions"
        :loading="isLoadingRecent"
        @reload="loadRecent()"
        @history="emit('history')"
      />
    </section>
  </section>
</template>
