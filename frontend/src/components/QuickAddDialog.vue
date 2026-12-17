<script setup lang="ts">
import { computed, ref, shallowRef } from 'vue';
import { apiFetch, getErrorMessage, getQuickAddParseErrorMessage } from '../api/client';
import { useCategoryOptions } from '../composables/useCategoryOptions';
import { useMessage } from '../composables/useMessage';
import type { AiSuggestionMetadata, QuickAddParseResponse, QuickAddSuggestion } from '../types';
import { CUSTOM_CATEGORY_VALUE, getCategoryName } from '../utils/entry';
import CategorySelect from './CategorySelect.vue';

const emit = defineEmits<{
  close: [];
  created: [];
}>();
const { showMessage } = useMessage();
const { categoriesByType } = useCategoryOptions();

const quickAddText = shallowRef('');
const quickAddSuggestions = ref<QuickAddSuggestion[]>([]);
const quickAddUnparsedItems = ref<string[]>([]);
const isParsingQuickAdd = shallowRef(false);
const isSubmittingQuickAdd = shallowRef(false);
const canApplyQuickAddSuggestions = computed(() => quickAddSuggestions.value.length > 0
  && quickAddSuggestions.value.every((suggestion) => {
    const amount = Number(suggestion.amount);
    return Boolean(suggestion.type)
      && Boolean(suggestion.transactionDate)
      && amount > 0
      && Boolean(getCategoryName(suggestion));
  }));

function closeQuickAddDialog() {
  if (isParsingQuickAdd.value || isSubmittingQuickAdd.value) {
    return;
  }
  emit('close');
}

async function parseQuickAdd() {
  if (!quickAddText.value || isParsingQuickAdd.value) {
    return;
  }

  isParsingQuickAdd.value = true;
  try {
    const response = await apiFetch('/api/ai/quick-add/parse', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ text: quickAddText.value })
    });
    if (!response.ok) {
      throw new Error(await getQuickAddParseErrorMessage(response));
    }
    const data = await response.json() as QuickAddParseResponse;
    quickAddSuggestions.value = data.suggestions;
    quickAddUnparsedItems.value = data.unparsedItems;
    if (data.suggestions.length === 0 && data.unparsedItems.length === 0) {
      showMessage('沒有可代入的項目');
    }
  } catch (error) {
    showMessage(error instanceof Error ? error.message : '快速新增解析失敗');
  } finally {
    isParsingQuickAdd.value = false;
  }
}

async function applyQuickAddSuggestions() {
  if (isSubmittingQuickAdd.value) {
    return;
  }
  if (!canApplyQuickAddSuggestions.value) {
    showMessage('請先確認解析結果');
    return;
  }

  isSubmittingQuickAdd.value = true;
  try {
    const response = await apiFetch('/api/transactions/batch', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(buildQuickAddBatchPayload())
    });

    if (!response.ok) {
      throw new Error(await getErrorMessage(response, '快速新增送出失敗，請確認解析結果'));
    }

    emit('created');
  } catch (error) {
    showMessage(error instanceof Error ? error.message : '快速新增送出失敗');
    isSubmittingQuickAdd.value = false;
  }
}

function createQuickAddSessionId() {
  return crypto.randomUUID?.() ?? `quick-add-${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

function buildQuickAddBatchPayload() {
  return {
    quickAddSessionId: createQuickAddSessionId(),
    quickAddInputText: quickAddText.value,
    transactions: quickAddSuggestions.value.map((suggestion) => ({
      type: suggestion.type,
      transactionDate: suggestion.transactionDate,
      amount: Number(suggestion.amount),
      categoryName: getCategoryName(suggestion),
      note: suggestion.itemText.trim() || null,
      aiSuggestion: buildQuickAddAiSuggestionMetadata(suggestion)
    }))
  };
}

function buildQuickAddAiSuggestionMetadata(suggestion: QuickAddSuggestion): AiSuggestionMetadata {
  return {
    suggestionId: suggestion.suggestionId,
    sourceText: suggestion.sourceText,
    itemText: suggestion.suggestedNote?.trim() || suggestion.sourceText.trim() || suggestion.itemText.trim(),
    modelLabel: suggestion.modelLabel,
    modelType: suggestion.modelType,
    modelCategory: suggestion.modelCategory,
    mappedType: suggestion.mappedType,
    mappedCategoryName: suggestion.mappedCategoryName,
    suggestedTransactionDate: suggestion.suggestedTransactionDate,
    suggestedAmount: suggestion.suggestedAmount,
    suggestedNote: suggestion.suggestedNote,
    confidence: suggestion.confidence,
    needsReview: suggestion.needsReview,
    dateSource: suggestion.dateSource,
    mappingSource: suggestion.mappingSource
  };
}

function resetQuickAddSuggestionCategory(suggestion: QuickAddSuggestion) {
  suggestion.categoryName = '';
  suggestion.customCategoryName = null;
}

function resetQuickAddSuggestionCustomCategory(suggestion: QuickAddSuggestion) {
  if (suggestion.categoryName !== CUSTOM_CATEGORY_VALUE) {
    suggestion.customCategoryName = null;
  }
}
</script>

<template>
  <div class="modal-backdrop" role="presentation">
    <section class="modal quick-add-modal" role="dialog" aria-modal="true" aria-label="快速新增">
      <h2>快速新增</h2>
      <div class="modal-form quick-add-form">
        <div class="quick-add-input-row" :class="{ compact: quickAddSuggestions.length > 0 }">
          <label>
            <span>輸入內容</span>
            <textarea
              v-model.trim="quickAddText"
              maxlength="1000"
              placeholder="例如：昨天早餐100 6/18 捷運30"
              aria-label="快速新增輸入內容"
            ></textarea>
          </label>
          <button type="button" :disabled="!quickAddText || isParsingQuickAdd || isSubmittingQuickAdd" @click="parseQuickAdd">
            {{ isParsingQuickAdd ? '解析中' : '解析' }}
          </button>
        </div>

        <section v-if="quickAddSuggestions.length > 0" class="quick-add-preview" aria-label="解析預覽">
          <h3>解析預覽</h3>
          <ul>
            <li v-for="suggestion in quickAddSuggestions" :key="suggestion.suggestionId" class="quick-add-suggestion-card">
              <div class="quick-add-suggestion-head">
                <span>來源：{{ suggestion.sourceText }}</span>
                <mark v-if="suggestion.needsReview">需確認</mark>
              </div>
              <label class="quick-add-field">
                <span>日期</span>
                <input v-model="suggestion.transactionDate" type="date" aria-label="快速新增日期" />
              </label>
              <label class="quick-add-field">
                <span>類型</span>
                <select
                  v-model="suggestion.type"
                  aria-label="快速新增收入或支出"
                  @change="resetQuickAddSuggestionCategory(suggestion)"
                >
                  <option value="EXPENSE">支出</option>
                  <option value="INCOME">收入</option>
                </select>
              </label>
              <label class="quick-add-field">
                <span>金額</span>
                <input
                  v-model.number="suggestion.amount"
                  type="number"
                  min="0"
                  step="1"
                  inputmode="decimal"
                  aria-label="快速新增金額"
                />
              </label>
              <div class="quick-add-field quick-add-field-category">
                <label>
                  <span>類別</span>
                  <CategorySelect
                    v-model="suggestion.categoryName"
                    allow-custom
                    label="快速新增類別"
                    placeholder="類別"
                    :options="categoriesByType(suggestion.type)"
                    @change="resetQuickAddSuggestionCustomCategory(suggestion)"
                  />
                </label>
                <input
                  v-if="suggestion.categoryName === CUSTOM_CATEGORY_VALUE"
                  v-model.trim="suggestion.customCategoryName"
                  type="text"
                  maxlength="64"
                  placeholder="輸入自訂類別"
                  aria-label="快速新增自訂類別"
                />
              </div>
              <label class="quick-add-field quick-add-field-note">
                <span>備註</span>
                <input v-model.trim="suggestion.itemText" type="text" maxlength="255" aria-label="快速新增備註" />
              </label>
            </li>
          </ul>
        </section>

        <section v-if="quickAddUnparsedItems.length > 0" class="quick-add-unparsed" aria-label="未代入項目">
          <h3>未代入項目</h3>
          <ul>
            <li v-for="item in quickAddUnparsedItems" :key="item">{{ item }}</li>
          </ul>
        </section>
      </div>
      <div class="modal-actions">
        <button type="button" @click="closeQuickAddDialog">取消</button>
        <button type="button" :disabled="!canApplyQuickAddSuggestions || isSubmittingQuickAdd" @click="applyQuickAddSuggestions">
          {{ isSubmittingQuickAdd ? '送出中' : '代入' }}
        </button>
      </div>
    </section>
  </div>
</template>
