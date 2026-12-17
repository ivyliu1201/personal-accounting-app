import type { CategorySummaryResponse, SummaryMode } from '../types';

export interface DonutSegment extends CategorySummaryResponse {
  color: string;
  length: number;
  offset: number;
}

export const DONUT_RADIUS = 42;
export const donutCircumference = 2 * Math.PI * DONUT_RADIUS;
export const chartColors = ['#73C8DF', '#9DDCF0', '#BDECD7', '#FFE58F', '#F7A7A0', '#BBD6FF', '#82B9D6', '#C8EFFF'];

export function mergeCategories(defaultCategories: string[], loadedCategories: string[]) {
  return Array.from(new Set([...defaultCategories, ...loadedCategories]));
}

export function getSummaryRows(
  mode: SummaryMode,
  expenseSummaries: CategorySummaryResponse[],
  incomeSummaries: CategorySummaryResponse[]
) {
  if (mode === 'EXPENSE') {
    return expenseSummaries;
  }
  if (mode === 'INCOME') {
    return incomeSummaries;
  }
  return buildCashFlowRows(sumSummaries(incomeSummaries), sumSummaries(expenseSummaries));
}

export function buildCashFlowRows(incomeTotal: number, expenseTotal: number): CategorySummaryResponse[] {
  const total = incomeTotal + expenseTotal;
  if (total <= 0) {
    return [];
  }
  return [
    {
      categoryName: '總收入',
      amount: incomeTotal,
      percentage: calculatePercentage(incomeTotal, total)
    },
    {
      categoryName: '總支出',
      amount: expenseTotal,
      percentage: calculatePercentage(expenseTotal, total)
    }
  ];
}

export function getCenterAmount(mode: SummaryMode, expenseTotal: number, incomeTotal: number) {
  if (mode === 'EXPENSE') {
    return expenseTotal;
  }
  if (mode === 'INCOME') {
    return incomeTotal;
  }
  return incomeTotal - expenseTotal;
}

export function buildDonutSegments(summaries: CategorySummaryResponse[]) {
  let usedLength = 0;
  return summaries.map((summary, index) => {
    const length = donutCircumference * (summary.percentage / 100);
    const segment = {
      ...summary,
      color: chartColors[index % chartColors.length],
      length,
      offset: -usedLength
    };
    usedLength += length;
    return segment;
  });
}

export function sumSummaries(summaries: CategorySummaryResponse[]) {
  return summaries.reduce((total, summary) => total + summary.amount, 0);
}

export function calculatePercentage(amount: number, total: number) {
  if (total === 0) {
    return 0;
  }
  return Number(((amount / total) * 100).toFixed(2));
}
