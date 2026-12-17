// @vitest-environment happy-dom
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils';
import { afterEach, expect, test, vi } from 'vitest';
import { apiFetch } from '../src/api/client';
import QuickAddDialog from '../src/components/QuickAddDialog.vue';
import { provideCategoryOptions } from '../src/composables/useCategoryOptions';
import { provideMessage } from '../src/composables/useMessage';

vi.mock('../src/firebase', () => ({ firebaseAuth: null }));
vi.mock(import('../src/api/client'), async importOriginal => ({
  ...await importOriginal(),
  apiFetch: vi.fn()
}));

enableAutoUnmount(afterEach);

async function startParsing() {
  const wrapper = mount({
    components: { QuickAddDialog },
    setup() {
      const { message } = provideMessage();
      provideCategoryOptions();
      return { message };
    },
    template: '<QuickAddDialog /><p v-if="message" role="status">{{ message }}</p>'
  });
  const dialog = wrapper.getComponent(QuickAddDialog);
  await dialog.get('[aria-label="快速新增輸入內容"]').setValue('早餐100');

  function getButton(label: string) {
    const button = dialog.findAll('button').find(button => button.text() === label);
    expect.assert(button, `找不到「${label}」按鈕`);
    return button;
  }

  await getButton('解析').trigger('click');
  return { wrapper, dialog, getButton };
}

test('快速新增解析中按取消不會送出 close 事件', async () => {
  vi.mocked(apiFetch).mockReturnValueOnce(new Promise<Response>(() => {}));
  const { dialog, getButton } = await startParsing();
  expect(dialog.text()).toContain('解析中');

  await getButton('取消').trigger('click');
  expect(dialog.emitted('close')).toBeUndefined();
});

test('解析回傳 HTTP 503 且未附訊息時顯示重試提示，並可取消快速新增', async () => {
  vi.mocked(apiFetch).mockResolvedValueOnce(new Response(null, { status: 503 }));
  const { wrapper, dialog, getButton } = await startParsing();
  await flushPromises();

  expect(wrapper.get('[role="status"]').text()).toBe('服務載入中，請再試一次!');
  await getButton('取消').trigger('click');
  expect(dialog.emitted('close')).toEqual([[]]);
});
