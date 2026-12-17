// @vitest-environment happy-dom
import { enableAutoUnmount, mount } from '@vue/test-utils';
import { afterEach, expect, test } from 'vitest';
import TransactionsTable from '../src/components/TransactionsTable.vue';
import type { TransactionResponse } from '../src/types';

enableAutoUnmount(afterEach);

const breakfast: TransactionResponse = {
  id: '1',
  type: 'EXPENSE',
  transactionDate: '2026-06-18',
  amount: 100,
  categoryName: '飲食',
  note: '早餐',
  createdAt: '2026-06-18T00:00:00Z'
};
const metro = { ...breakfast, id: '2', amount: 30, categoryName: '交通', note: '捷運' };

test.each([
  ['編輯', 'edit'],
  ['刪除', 'delete']
])('點擊第二筆帳目的「%s」時送出該筆帳目', async (label, event) => {
  const wrapper = mount(TransactionsTable, {
    props: { transactions: [breakfast, metro], loading: false, emptyLabel: '尚無帳目', showActions: true }
  });

  await wrapper.findAll(`button[aria-label="${label}"]`)[1].trigger('click');
  expect(wrapper.emitted(event)).toEqual([[metro]]);
});

test.each([
  { loading: true, expected: '載入中' },
  { loading: false, expected: '尚無帳目' }
])('沒有帳目且 loading 為 $loading 時顯示「$expected」', ({ loading, expected }) => {
  const wrapper = mount(TransactionsTable, {
    props: { transactions: [], loading, emptyLabel: '尚無帳目' }
  });

  expect(wrapper.get('tbody').text()).toBe(expected);
});
