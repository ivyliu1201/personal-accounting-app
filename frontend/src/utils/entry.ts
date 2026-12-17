import type { EntryRow, EditForm, QuickAddSuggestion } from '../types';

export const CUSTOM_CATEGORY_VALUE = '__CUSTOM__';

export function getCategoryName(row: EntryRow | EditForm | QuickAddSuggestion) {
  if (row.categoryName === CUSTOM_CATEGORY_VALUE) {
    return row.customCategoryName?.trim() ?? '';
  }
  return row.categoryName.trim();
}

export function normalizeAmount(row: EntryRow | EditForm) {
  row.amount = row.amount.replace(/[^\d.]/g, '').replace(/(\..*)\./g, '$1');
}
