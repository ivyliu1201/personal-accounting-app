<script setup lang="ts">
import { formatDateTime } from '../dateFormat';
import type { TransactionResponse } from '../types';
import { formatAmount, truncateNote, typeLabel } from '../utils/format';

defineProps<{
  transactions: TransactionResponse[];
  loading: boolean;
  emptyLabel: string;
  showActions?: boolean;
}>();
const emit = defineEmits<{
  edit: [transaction: TransactionResponse];
  delete: [transaction: TransactionResponse];
}>();
</script>

<template>
  <table>
    <thead>
      <tr>
        <th>日期</th>
        <th>類型</th>
        <th>類別</th>
        <th>金額</th>
        <th>備註</th>
        <th>建立時間</th>
        <th v-if="showActions">操作</th>
      </tr>
    </thead>
    <tbody>
      <tr v-if="loading || !transactions.length">
        <td :colspan="showActions ? 7 : 6">{{ loading ? '載入中' : emptyLabel }}</td>
      </tr>
      <template v-else>
        <tr v-for="transaction in transactions" :key="transaction.id">
          <td>{{ transaction.transactionDate }}</td>
          <td>{{ typeLabel(transaction.type) }}</td>
          <td>{{ transaction.categoryName }}</td>
          <td>{{ formatAmount(transaction.amount) }}</td>
          <td class="truncate">{{ truncateNote(transaction.note) }}</td>
          <td>{{ formatDateTime(transaction.createdAt) }}</td>
          <td v-if="showActions">
            <div class="row-actions">
              <button type="button" class="square-action edit-action" title="編輯" aria-label="編輯" @click="emit('edit', transaction)">
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M4 17.25V20h2.75L17.81 8.94l-2.75-2.75L4 17.25z" />
                  <path d="M19.71 7.04a1 1 0 0 0 0-1.41l-1.34-1.34a1 1 0 0 0-1.41 0l-1.05 1.05 2.75 2.75 1.05-1.05z" />
                </svg>
              </button>
              <button type="button" class="square-action delete-action" title="刪除" aria-label="刪除" @click="emit('delete', transaction)">
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M7 21c-1.1 0-2-.9-2-2V8h14v11c0 1.1-.9 2-2 2H7z" />
                  <path d="M9 4h6l1 2h4v2H4V6h4l1-2z" />
                </svg>
              </button>
            </div>
          </td>
        </tr>
      </template>
    </tbody>
  </table>
</template>
