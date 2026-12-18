import type { SummaryMode, TransactionType } from '../types';

export function formatTrendMonth(label: string) {
  const month = Number(label.slice(5, 7));
  return Number.isNaN(month) ? label : String(month);
}

export function summaryModeLabel(mode: SummaryMode) {
  if (mode === 'EXPENSE') {
    return '總支出';
  }
  if (mode === 'INCOME') {
    return '總收入';
  }
  return '總現金流';
}

export function formatRangeLabel(startDate: string, endDate: string) {
  const start = new Date(`${startDate}T00:00:00`);
  const end = new Date(`${endDate}T00:00:00`);
  const startMonth = start.getMonth() + 1;
  const endMonth = end.getMonth() + 1;
  if (start.getFullYear() === end.getFullYear() && startMonth === endMonth) {
    return `${startMonth}月`;
  }
  if (start.getFullYear() === end.getFullYear()) {
    return `${startMonth}-${endMonth}月`;
  }
  return `${start.getFullYear()}/${startMonth}-${end.getFullYear()}/${endMonth}`;
}

export function formatDateTime(value: string) {
  const date = new Date(value);
  const year = date.getFullYear();
  const month = date.getMonth() + 1;
  const day = date.getDate();
  const hours = String(date.getHours()).padStart(2, '0');
  const minutes = String(date.getMinutes()).padStart(2, '0');
  return `${year}/${month}/${day} ${hours}:${minutes}`;
}

export function formatDateInputValue(date: Date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

export function typeLabel(type: TransactionType) {
  return type === 'EXPENSE' ? '支出' : '收入';
}

export function formatAmount(amount: number) {
  return new Intl.NumberFormat('zh-TW').format(amount);
}

export function formatSignedCurrency(amount: number) {
  const prefix = amount < 0 ? '-' : '';
  return `${prefix}$${formatAmount(Math.abs(amount))}`;
}

export function formatPercentage(percentage: number) {
  return `${new Intl.NumberFormat('zh-TW', {
    maximumFractionDigits: 2,
    minimumFractionDigits: 0
  }).format(percentage)}%`;
}

export function truncateNote(note: string | null) {
  if (!note) {
    return '';
  }
  return note.length > 20 ? `${note.slice(0, 20)}...` : note;
}
