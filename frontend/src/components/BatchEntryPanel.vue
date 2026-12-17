<script setup lang="ts">
import { computed, ref, shallowRef } from 'vue';
import { apiFetch, getErrorMessage } from '../api/client';
import { useCategoryOptions } from '../composables/useCategoryOptions';
import { useMessage } from '../composables/useMessage';
import type { EntryRow, TransactionType } from '../types';
import { CUSTOM_CATEGORY_VALUE, getCategoryName, normalizeAmount } from '../utils/entry';
import CategorySelect from './CategorySelect.vue';

const { today } = defineProps<{ today: string }>();
const emit = defineEmits<{
  quickAdd: [];
  created: [finish: () => void];
}>();
const { showMessage } = useMessage();
const { categoriesByType } = useCategoryOptions();

let rowId = 1;

const rows = ref<EntryRow[]>([createRow()]);
const focusedDateRowId = shallowRef<number | null>(null);
const isSubmitting = shallowRef(false);
const canSubmit = computed(() => rows.value.every((row) => {
  const amount = Number(row.amount);
  return row.type && row.transactionDate && amount > 0 && getCategoryName(row);
}));

function createRow(): EntryRow {
  return {
    id: rowId++,
    type: 'EXPENSE',
    transactionDate: today,
    amount: '',
    categoryName: '',
    customCategoryName: '',
    note: ''
  };
}

function addRow() {
  rows.value.push(createRow());
}

function removeRow(index: number) {
  rows.value.splice(index, 1);
}

function resetCategoryForType(row: EntryRow) {
  row.categoryName = '';
  row.customCategoryName = '';
}

function handleDateInput(row: EntryRow) {
  if (!row.transactionDate) {
    focusedDateRowId.value = null;
  }
}

function resetCustomCategory(row: EntryRow) {
  if (row.categoryName !== CUSTOM_CATEGORY_VALUE) {
    row.customCategoryName = '';
  }
}

async function submitBatch() {
  if (isSubmitting.value) {
    return;
  }

  if (!canSubmit.value) {
    showMessage('請完成每筆資料');
    return;
  }

  isSubmitting.value = true;
  try {
    const response = await apiFetch('/api/transactions/batch', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        transactions: rows.value.map((row) => ({
          type: row.type as TransactionType,
          transactionDate: row.transactionDate,
          amount: Number(row.amount),
          categoryName: getCategoryName(row),
          note: row.note.trim() || null
        }))
      })
    });

    if (!response.ok) {
      throw new Error(await getErrorMessage(response, '新增失敗，請確認欄位內容'));
    }

    rows.value = [createRow()];
    emit('created', () => {
      isSubmitting.value = false;
    });
  } catch (error) {
    showMessage(error instanceof Error ? error.message : '新增失敗');
    isSubmitting.value = false;
  }
}
</script>

<template>
  <section class="entry-panel" aria-label="批次新增">
    <h1>批次新增</h1>

    <div class="entry-list">
      <div v-for="(row, index) in rows" :key="row.id" class="entry-card">
        <select v-model="row.type" aria-label="收入或支出" @change="resetCategoryForType(row)">
          <option value="">類型</option>
          <option value="EXPENSE">支出</option>
          <option value="INCOME">收入</option>
        </select>
        <div class="date-field">
          <input
            v-model="row.transactionDate"
            type="date"
            :class="{ empty: !row.transactionDate }"
            aria-label="日期"
            @blur="focusedDateRowId = null"
            @focus="focusedDateRowId = row.id"
            @input="handleDateInput(row)"
          />
          <span v-if="!row.transactionDate && focusedDateRowId !== row.id" class="date-placeholder">日期</span>
        </div>
        <input
          v-model.trim="row.amount"
          type="text"
          inputmode="decimal"
          pattern="[0-9]*\\.?[0-9]*"
          placeholder="金額"
          aria-label="金額"
          @input="normalizeAmount(row)"
        />
        <div class="category-field">
          <CategorySelect
            v-model="row.categoryName"
            :allow-custom="Boolean(row.type)"
            label="類別"
            placeholder="類別"
            :options="categoriesByType(row.type)"
            @change="resetCustomCategory(row)"
          />
          <input
            v-if="row.categoryName === CUSTOM_CATEGORY_VALUE"
            v-model.trim="row.customCategoryName"
            type="text"
            maxlength="64"
            placeholder="輸入自訂類別"
            aria-label="自訂類別"
          />
        </div>
        <input v-model.trim="row.note" type="text" maxlength="255" placeholder="備註" aria-label="備註" />

        <button
          v-if="rows.length > 1"
          type="button"
          class="icon-button"
          aria-label="移除這筆"
          @click="removeRow(index)"
        >
          <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M7 7l10 10M17 7 7 17" />
          </svg>
        </button>
      </div>
    </div>

    <div class="actions">
      <button type="button" @click="addRow">
        <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M12 5v14M5 12h14" />
        </svg>
        新增一列
      </button>
      <button type="button" @click="emit('quickAdd')">
        <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M12 3l1.6 5.2L19 10l-5.4 1.8L12 17l-1.6-5.2L5 10l5.4-1.8L12 3z" />
        </svg>
        快速新增
      </button>
      <button type="button" :disabled="!canSubmit || isSubmitting" @click="submitBatch">
        <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M5 12.5 10 17 19 7" />
        </svg>
        {{ isSubmitting ? '送出中' : '送出' }}
      </button>
    </div>
  </section>
</template>
