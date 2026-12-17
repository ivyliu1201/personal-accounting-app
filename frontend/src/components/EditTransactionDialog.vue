<script setup lang="ts">
import { computed, reactive, shallowRef } from 'vue';
import { apiFetch, getErrorMessage } from '../api/client';
import { useCategoryOptions } from '../composables/useCategoryOptions';
import { useMessage } from '../composables/useMessage';
import type { EditForm, TransactionResponse } from '../types';
import { CUSTOM_CATEGORY_VALUE, getCategoryName, normalizeAmount } from '../utils/entry';
import CategorySelect from './CategorySelect.vue';

const { transaction } = defineProps<{ transaction: TransactionResponse }>();
const emit = defineEmits<{
  close: [];
  saved: [];
}>();
const { showMessage } = useMessage();
const { categoriesByType } = useCategoryOptions();

const isSavingEdit = shallowRef(false);
const knownCategory = categoriesByType(transaction.type).includes(transaction.categoryName);
const editForm = reactive<EditForm>({
  type: transaction.type,
  transactionDate: transaction.transactionDate,
  amount: String(transaction.amount),
  categoryName: knownCategory ? transaction.categoryName : CUSTOM_CATEGORY_VALUE,
  customCategoryName: knownCategory ? '' : transaction.categoryName,
  note: transaction.note ?? ''
});
const canSubmitEdit = computed(() => {
  const amount = Number(editForm.amount);
  return Boolean(editForm.type)
    && Boolean(editForm.transactionDate)
    && amount > 0
    && Boolean(getCategoryName(editForm));
});

function closeEditDialog() {
  if (isSavingEdit.value) {
    return;
  }
  emit('close');
}

function resetEditCategory() {
  editForm.categoryName = '';
  editForm.customCategoryName = '';
}

function resetEditCustomCategory() {
  if (editForm.categoryName !== CUSTOM_CATEGORY_VALUE) {
    editForm.customCategoryName = '';
  }
}

async function submitEdit() {
  if (isSavingEdit.value || !canSubmitEdit.value) {
    return;
  }

  isSavingEdit.value = true;
  try {
    const response = await apiFetch(`/api/transactions/${transaction.id}`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        type: editForm.type,
        transactionDate: editForm.transactionDate,
        amount: Number(editForm.amount),
        categoryName: getCategoryName(editForm),
        note: editForm.note.trim() || null
      })
    });

    if (!response.ok) {
      throw new Error(await getErrorMessage(response, '更新失敗，請確認欄位內容'));
    }

    emit('saved');
  } catch (error) {
    showMessage(error instanceof Error ? error.message : '更新失敗');
  } finally {
    isSavingEdit.value = false;
  }
}
</script>

<template>
  <div class="modal-backdrop" role="presentation">
    <section class="modal" role="dialog" aria-modal="true" aria-label="編輯帳目">
      <h2>編輯帳目</h2>
      <div class="modal-form">
        <label>
          <span>收入 / 支出</span>
          <select v-model="editForm.type" @change="resetEditCategory">
            <option value="EXPENSE">支出</option>
            <option value="INCOME">收入</option>
          </select>
        </label>
        <label>
          <span>日期</span>
          <input v-model="editForm.transactionDate" type="date" />
        </label>
        <label>
          <span>金額</span>
          <input
            v-model.trim="editForm.amount"
            type="text"
            inputmode="decimal"
            pattern="[0-9]*\\.?[0-9]*"
            @input="normalizeAmount(editForm)"
          />
        </label>
        <label>
          <span>類別</span>
          <CategorySelect
            v-model="editForm.categoryName"
            allow-custom
            label="編輯類別"
            placeholder="類別"
            :options="categoriesByType(editForm.type)"
            @change="resetEditCustomCategory"
          />
        </label>
        <label v-if="editForm.categoryName === CUSTOM_CATEGORY_VALUE">
          <span>自訂類別</span>
          <input v-model.trim="editForm.customCategoryName" type="text" maxlength="64" />
        </label>
        <label>
          <span>備註</span>
          <input v-model.trim="editForm.note" type="text" maxlength="255" />
        </label>
      </div>
      <div class="modal-actions">
        <button type="button" @click="closeEditDialog">取消</button>
        <button type="button" :disabled="!canSubmitEdit || isSavingEdit" @click="submitEdit">
          <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M5 12.5 10 17 19 7" />
          </svg>
          {{ isSavingEdit ? '儲存中' : '確定' }}
        </button>
      </div>
    </section>
  </div>
</template>
