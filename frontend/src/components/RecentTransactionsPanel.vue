<script setup lang="ts">
import { shallowRef } from 'vue';
import type { TransactionResponse } from '../types';
import TransactionsTable from './TransactionsTable.vue';

defineProps<{
  transactions: TransactionResponse[];
  loading: boolean;
}>();
const recentLimit = defineModel<number>('limit', { required: true });
const emit = defineEmits<{
  reload: [];
  history: [];
}>();
const recentDetailsExpanded = shallowRef(false);
</script>

<template>
  <section class="details-panel">
    <div class="panel-header today-record-header">
      <div class="today-record-title">
        <h2>今日紀錄</h2>
        <select
          v-if="recentDetailsExpanded"
          v-model.number="recentLimit"
          class="recent-limit-select"
          aria-label="今日紀錄筆數"
          @change="emit('reload')"
        >
          <option :value="5">5 筆</option>
          <option :value="10">10 筆</option>
          <option :value="15">15 筆</option>
        </select>
      </div>
      <button
        type="button"
        class="compact-toggle"
        :aria-expanded="recentDetailsExpanded"
        @click="recentDetailsExpanded = !recentDetailsExpanded"
      >
        {{ recentDetailsExpanded ? '收合' : '查看' }}
      </button>
    </div>

    <template v-if="recentDetailsExpanded">
      <TransactionsTable
        :transactions="transactions"
        :loading="loading"
        empty-label="目前沒有資料"
      />
      <button type="button" @click="emit('history')">
        <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M5 12h14M13 6l6 6-6 6" />
        </svg>
        查看全部
      </button>
    </template>
  </section>
</template>
