// @vitest-environment happy-dom
import { enableAutoUnmount, mount } from '@vue/test-utils';
import { afterEach, expect, test } from 'vitest';
import CategorySelect from '../src/components/CategorySelect.vue';
import { CUSTOM_CATEGORY_VALUE } from '../src/utils/entry';

enableAutoUnmount(afterEach);

async function openCategorySelect(allowCustom: boolean) {
  const wrapper = mount(CategorySelect, {
    props: { modelValue: '', label: '支出類別', options: ['飲食'], allowCustom }
  });
  await wrapper.get('[aria-label="支出類別"]').trigger('click');
  return wrapper;
}

test('選擇自訂類別時送出自訂值與變更事件', async () => {
  const wrapper = await openCategorySelect(true);
  const custom = wrapper.findAll('[role="option"]').find(option => option.text() === '自訂類別');
  expect.assert(custom);
  await custom.trigger('click');

  expect(wrapper.emitted('update:modelValue')).toEqual([[CUSTOM_CATEGORY_VALUE]]);
  expect(wrapper.emitted('change')).toEqual([[]]);
});

test('不允許自訂時，展開選單只顯示提示與既有類別', async () => {
  const wrapper = await openCategorySelect(false);
  expect(wrapper.findAll('[role="option"]').map(option => option.text())).toEqual(['類別', '飲食']);
});
