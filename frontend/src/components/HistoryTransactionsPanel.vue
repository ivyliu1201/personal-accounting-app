<script setup lang="ts">
import { computed, shallowRef } from 'vue';
import type { TransactionResponse, TransactionType } from '../types';
import { typeLabel } from '../utils/format';
import TransactionsTable from './TransactionsTable.vue';

defineProps<{
  transactions: TransactionResponse[];
  loading: boolean;
  page: number;
  hasNext: boolean;
}>();
const historyType = defineModel<TransactionType>('type', { required: true });
const historyStartDate = defineModel<string>('startDate', { required: true });
const historyEndDate = defineModel<string>('endDate', { required: true });
const historySize = defineModel<number>('size', { required: true });
const emit = defineEmits<{
  change: [];
  previous: [];
  next: [];
  edit: [transaction: TransactionResponse];
  delete: [transaction: TransactionResponse];
}>();

const historyDetailsExpanded = shallowRef(false);
const historyRecordTitle = computed(() => `${typeLabel(historyType.value)}明細`);
</script>

<template>
  <section class="history-panel">
    <div class="panel-header history-header">
      <h1>歷史查看</h1>
      <div class="history-controls">
        <select v-model="historyType" aria-label="收入或支出" @change="emit('change')">
          <option value="EXPENSE">支出</option>
          <option value="INCOME">收入</option>
        </select>
        <input v-model="historyStartDate" type="date" aria-label="開始日期" @change="emit('change')" />
        <input v-model="historyEndDate" type="date" aria-label="結束日期" @change="emit('change')" />
      </div>
    </div>

    <div class="panel-header history-record-header">
      <div class="history-record-title">
        <h2>{{ historyRecordTitle }}</h2>
        <select
          v-if="historyDetailsExpanded"
          v-model.number="historySize"
          class="recent-limit-select history-size-select"
          aria-label="歷史紀錄筆數"
          @change="emit('change')"
        >
          <option :value="10">10 筆</option>
          <option :value="15">15 筆</option>
          <option :value="20">20 筆</option>
        </select>
      </div>
      <button
        type="button"
        class="compact-toggle"
        :aria-expanded="historyDetailsExpanded"
        @click="historyDetailsExpanded = !historyDetailsExpanded"
      >
        {{ historyDetailsExpanded ? '收合' : '查看' }}
      </button>
    </div>

    <template v-if="historyDetailsExpanded">
      <TransactionsTable
        :transactions="transactions"
        :loading="loading"
        empty-label="查詢區間沒有資料"
        :show-actions="true"
        @delete="emit('delete', $event)"
        @edit="emit('edit', $event)"
      />

      <div class="pager">
        <button type="button" :disabled="page === 0 || loading" @click="emit('previous')">
          <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M15 6 9 12l6 6" />
          </svg>
          上一頁
        </button>
        <span>第 {{ page + 1 }} 頁</span>
        <button type="button" :disabled="!hasNext || loading" @click="emit('next')">
          下一頁
          <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true">
            <path d="m9 6 6 6-6 6" />
          </svg>
        </button>
      </div>
    </template>
  </section>
</template>
