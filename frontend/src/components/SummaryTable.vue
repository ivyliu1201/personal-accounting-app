<script setup lang="ts">
import type { CategorySummaryResponse } from '../types';
import { formatPercentage, formatSignedCurrency } from '../utils/format';

defineProps<{
  summaries: CategorySummaryResponse[];
  loading: boolean;
  emptyLabel: string;
}>();
</script>

<template>
  <table class="summary-table">
    <thead>
      <tr>
        <th>項目</th>
        <th>金額</th>
        <th>比例</th>
      </tr>
    </thead>
    <tbody>
      <tr v-if="loading || !summaries.length">
        <td colspan="3">{{ loading ? '載入中' : emptyLabel }}</td>
      </tr>
      <template v-else>
        <tr v-for="summary in summaries" :key="summary.categoryName">
          <td>{{ summary.categoryName }}</td>
          <td>{{ formatSignedCurrency(summary.amount) }}</td>
          <td>{{ formatPercentage(summary.percentage) }}</td>
        </tr>
      </template>
    </tbody>
  </table>
</template>
