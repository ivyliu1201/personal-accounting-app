import type { CategorySummaryResponse, TransactionType } from '../types';
import { apiFetch, getErrorMessage } from './client';

export async function fetchCategorySummary(type: TransactionType, startDate: string, endDate: string) {
  const params = new URLSearchParams({ type });
  if (startDate && endDate) {
    params.set('startDate', startDate);
    params.set('endDate', endDate);
  }
  const response = await apiFetch(`/api/transactions/category-summary?${params.toString()}`);
  if (!response.ok) {
    throw new Error(await getErrorMessage(response, '類別占比載入失敗'));
  }
  return await response.json() as CategorySummaryResponse[];
}
