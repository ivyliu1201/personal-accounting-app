<script setup lang="ts">
import { shallowRef } from 'vue';
import { apiFetch, getErrorMessage } from '../api/client';
import { useMessage } from '../composables/useMessage';
import type { TransactionResponse } from '../types';
import { formatAmount } from '../utils/format';

const { transaction } = defineProps<{ transaction: TransactionResponse }>();
const emit = defineEmits<{
  close: [];
  deleted: [];
}>();
const { showMessage } = useMessage();
const isDeleting = shallowRef(false);

function closeDeleteDialog() {
  if (isDeleting.value) {
    return;
  }
  emit('close');
}

async function confirmDelete() {
  if (isDeleting.value) {
    return;
  }

  isDeleting.value = true;
  try {
    const response = await apiFetch(`/api/transactions/${transaction.id}`, {
      method: 'DELETE'
    });

    if (!response.ok) {
      throw new Error(await getErrorMessage(response, '刪除失敗，請稍後再試'));
    }

    emit('deleted');
  } catch (error) {
    showMessage(error instanceof Error ? error.message : '刪除失敗');
  } finally {
    isDeleting.value = false;
  }
}
</script>

<template>
  <div class="modal-backdrop" role="presentation">
    <section class="modal" role="dialog" aria-modal="true" aria-label="確認刪除">
      <h2>確認刪除</h2>
      <dl class="delete-summary">
        <div>
          <dt>日期</dt>
          <dd>{{ transaction.transactionDate }}</dd>
        </div>
        <div>
          <dt>類別</dt>
          <dd>{{ transaction.categoryName }}</dd>
        </div>
        <div>
          <dt>金額</dt>
          <dd>{{ formatAmount(transaction.amount) }}</dd>
        </div>
      </dl>
      <p class="delete-message">確定要刪除此筆資料嗎？</p>
      <div class="modal-actions">
        <button type="button" @click="closeDeleteDialog">取消</button>
        <button type="button" class="danger-button" :disabled="isDeleting" @click="confirmDelete">
          <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M8 9h8M10 9v8M14 9v8" />
            <path d="M7 9l1 11h8l1-11M9 6h6l1 3H8l1-3z" />
          </svg>
          {{ isDeleting ? '刪除中' : '確認刪除' }}
        </button>
      </div>
    </section>
  </div>
</template>
