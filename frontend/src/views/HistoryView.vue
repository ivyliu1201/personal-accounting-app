<script setup lang="ts">
import { computed, onMounted, shallowRef } from 'vue';
import { fetchCategorySummary } from '../api/categorySummary';
import { apiFetch, getErrorMessage } from '../api/client';
import CashFlowTrendChart from '../components/CashFlowTrendChart.vue';
import CategorySummaryPanel from '../components/CategorySummaryPanel.vue';
import HistoryTransactionsPanel from '../components/HistoryTransactionsPanel.vue';
import { useMessage } from '../composables/useMessage';
import type {
  CategorySummaryResponse,
  HistoryTransactionsResponse,
  HistoryTrendPointResponse,
  SummaryMode,
  TransactionResponse,
  TransactionType
} from '../types';
import { formatRangeLabel } from '../utils/format';

const { today, monthStart } = defineProps<{ today: string; monthStart: string }>();
const emit = defineEmits<{
  edit: [transaction: TransactionResponse];
  delete: [transaction: TransactionResponse];
}>();
const { showMessage } = useMessage();

const historyType = shallowRef<TransactionType>('EXPENSE');
const historyStartDate = shallowRef(monthStart);
const historyEndDate = shallowRef(today);
const historyPage = shallowRef(0);
const historySize = shallowRef(10);
const historyHasNext = shallowRef(false);
const historyTransactions = shallowRef<TransactionResponse[]>([]);
const isLoadingHistory = shallowRef(false);

const historySummaryMode = shallowRef<SummaryMode>('EXPENSE');
const historyExpenseCategorySummaries = shallowRef<CategorySummaryResponse[]>([]);
const historyIncomeCategorySummaries = shallowRef<CategorySummaryResponse[]>([]);
const isLoadingHistorySummary = shallowRef(false);
const historyPeriodLabel = computed(() => formatRangeLabel(historyStartDate.value, historyEndDate.value));

const historyTrendPoints = shallowRef<HistoryTrendPointResponse[]>([]);
const isLoadingHistoryTrend = shallowRef(false);
const historyTrendYear = computed(() => Number(historyStartDate.value.slice(0, 4)));

async function resetHistoryPageAndLoad() {
  historyPage.value = 0;
  if (historySummaryMode.value !== 'CASH_FLOW') {
    historySummaryMode.value = historyType.value;
  }
  await refresh();
}

async function previousHistoryPage() {
  if (historyPage.value === 0) {
    return;
  }
  historyPage.value -= 1;
  await loadHistory();
}

async function nextHistoryPage() {
  if (!historyHasNext.value) {
    return;
  }
  historyPage.value += 1;
  await loadHistory();
}

async function loadHistory() {
  if (historyStartDate.value > historyEndDate.value) {
    showMessage('開始日期不可晚於結束日期');
    return false;
  }

  isLoadingHistory.value = true;
  try {
    const params = new URLSearchParams({
      type: historyType.value,
      startDate: historyStartDate.value,
      endDate: historyEndDate.value,
      page: String(historyPage.value),
      size: String(historySize.value)
    });
    const response = await apiFetch(`/api/transactions/history?${params.toString()}`);
    if (!response.ok) {
      throw new Error(await getErrorMessage(response, '歷史紀錄載入失敗'));
    }
    const data = await response.json() as HistoryTransactionsResponse;
    historyTransactions.value = data.transactions;
    historyPage.value = data.page;
    historySize.value = data.size;
    historyHasNext.value = data.hasNext;
    return true;
  } catch (error) {
    showMessage(error instanceof Error ? error.message : '歷史紀錄載入失敗');
    return false;
  } finally {
    isLoadingHistory.value = false;
  }
}

async function loadHistoryCategorySummary() {
  if (historyStartDate.value > historyEndDate.value) {
    historyExpenseCategorySummaries.value = [];
    historyIncomeCategorySummaries.value = [];
    return false;
  }

  isLoadingHistorySummary.value = true;
  try {
    const [expenseSummaries, incomeSummaries] = await Promise.all([
      fetchCategorySummary('EXPENSE', historyStartDate.value, historyEndDate.value),
      fetchCategorySummary('INCOME', historyStartDate.value, historyEndDate.value)
    ]);
    historyExpenseCategorySummaries.value = expenseSummaries;
    historyIncomeCategorySummaries.value = incomeSummaries;
    return true;
  } catch (error) {
    showMessage(error instanceof Error ? error.message : '歷史類別占比載入失敗');
    return false;
  } finally {
    isLoadingHistorySummary.value = false;
  }
}

async function loadHistoryTrend() {
  isLoadingHistoryTrend.value = true;
  try {
    const params = new URLSearchParams({
      year: String(historyTrendYear.value)
    });
    const response = await apiFetch(`/api/transactions/cash-flow-trend?${params.toString()}`);
    if (!response.ok) {
      throw new Error(await getErrorMessage(response, '現金流折線圖載入失敗'));
    }
    historyTrendPoints.value = await response.json() as HistoryTrendPointResponse[];
    return true;
  } catch (error) {
    showMessage(error instanceof Error ? error.message : '現金流折線圖載入失敗');
    return false;
  } finally {
    isLoadingHistoryTrend.value = false;
  }
}

async function refresh() {
  const results = await Promise.all([loadHistory(), loadHistoryCategorySummary(), loadHistoryTrend()]);
  return results.every(Boolean);
}

function reset() {
  historyTransactions.value = [];
  historyExpenseCategorySummaries.value = [];
  historyIncomeCategorySummaries.value = [];
  historyTrendPoints.value = [];
}

function afterDelete() {
  if (historyTransactions.value.length === 1 && historyPage.value > 0) {
    historyPage.value -= 1;
  }
}

onMounted(refresh);
defineExpose({ refresh, reset, afterDelete });
</script>

<template>
  <section class="history-workspace" aria-label="歷史查看">
    <HistoryTransactionsPanel
      v-model:type="historyType"
      v-model:start-date="historyStartDate"
      v-model:end-date="historyEndDate"
      v-model:size="historySize"
      :page="historyPage"
      :has-next="historyHasNext"
      :transactions="historyTransactions"
      :loading="isLoadingHistory"
      @change="resetHistoryPageAndLoad"
      @previous="previousHistoryPage"
      @next="nextHistoryPage"
      @edit="emit('edit', $event)"
      @delete="emit('delete', $event)"
    />
    <aside class="history-side-panel">
      <CategorySummaryPanel
        v-model:mode="historySummaryMode"
        history
        :period-label="historyPeriodLabel"
        :expenses="historyExpenseCategorySummaries"
        :incomes="historyIncomeCategorySummaries"
        :loading="isLoadingHistorySummary"
      />
      <CashFlowTrendChart :points="historyTrendPoints" :year="historyTrendYear" :loading="isLoadingHistoryTrend" />
    </aside>
  </section>
</template>
