export type TransactionType = 'INCOME' | 'EXPENSE';
export type SummaryMode = TransactionType | 'CASH_FLOW';

export interface EntryRow {
  id: number;
  type: TransactionType | '';
  transactionDate: string;
  amount: string;
  categoryName: string;
  customCategoryName: string;
  note: string;
}

export interface EditForm {
  type: TransactionType;
  transactionDate: string;
  amount: string;
  categoryName: string;
  customCategoryName: string;
  note: string;
}

export interface TransactionResponse {
  id: string;
  type: TransactionType;
  transactionDate: string;
  amount: number;
  categoryName: string;
  note: string | null;
  createdAt: string;
}

export interface CategorySummaryResponse {
  categoryName: string;
  amount: number;
  percentage: number;
}

export interface CategoryOptionResponse {
  name: string;
}

export interface HistoryTransactionsResponse {
  transactions: TransactionResponse[];
  page: number;
  size: number;
  hasNext: boolean;
}

export interface HistoryTrendPointResponse {
  label: string;
  amount: number;
  cumulativeAmount: number;
}

export interface AiSuggestionMetadata {
  suggestionId: string;
  sourceText: string;
  itemText: string;
  modelLabel: string;
  modelType: TransactionType;
  modelCategory: string;
  mappedType: TransactionType;
  mappedCategoryName: string;
  suggestedTransactionDate: string;
  suggestedAmount: number;
  suggestedNote: string | null;
  confidence: number;
  needsReview: boolean;
  dateSource: string;
  mappingSource: string;
}

export interface QuickAddSuggestion extends AiSuggestionMetadata {
  type: TransactionType;
  transactionDate: string;
  amount: number;
  categoryName: string;
  customCategoryName: string | null;
}

export interface QuickAddParseResponse {
  suggestions: QuickAddSuggestion[];
  unparsedItems: string[];
}
