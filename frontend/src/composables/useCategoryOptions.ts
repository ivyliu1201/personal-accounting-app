import { inject, provide, shallowRef, type InjectionKey } from 'vue';
import { apiFetch } from '../api/client';
import type { CategoryOptionResponse, TransactionType } from '../types';
import { mergeCategories } from '../utils/categorySummary';

const defaultExpenseCategories = ['飲食', '交通', '投資', '繳費', '自我成長', '娛樂', '治裝費', '運動'];
const defaultIncomeCategories = ['投資', '薪資'];
const defaults = {
  EXPENSE: defaultExpenseCategories,
  INCOME: defaultIncomeCategories
};
const categoriesKey: InjectionKey<(type: TransactionType | '') => string[]> = Symbol('categoriesByType');

export function provideCategoryOptions() {
  const categoryOptions = shallowRef(defaults);

  function categoriesByType(type: TransactionType | '') {
    return type ? categoryOptions.value[type] : [];
  }

  function resetCategories() {
    categoryOptions.value = defaults;
  }

  async function loadCategories() {
    try {
      const [expenseResponse, incomeResponse] = await Promise.all([
        apiFetch('/api/transactions/categories?type=EXPENSE'),
        apiFetch('/api/transactions/categories?type=INCOME')
      ]);
      if (!expenseResponse.ok || !incomeResponse.ok) {
        return false;
      }

      const [expenseOptions, incomeOptions] = await Promise.all([
        expenseResponse.json() as Promise<CategoryOptionResponse[]>,
        incomeResponse.json() as Promise<CategoryOptionResponse[]>
      ]);
      categoryOptions.value = {
        EXPENSE: mergeCategories(defaultExpenseCategories, expenseOptions.map((category) => category.name)),
        INCOME: mergeCategories(defaultIncomeCategories, incomeOptions.map((category) => category.name))
      };
      return true;
    } catch {
      return false;
    }
  }

  provide(categoriesKey, categoriesByType);
  return { loadCategories, resetCategories };
}

export function useCategoryOptions() {
  const categoriesByType = inject(categoriesKey);
  if (!categoriesByType) {
    throw new Error('缺少共用類別選項提供者');
  }
  return { categoriesByType };
}
