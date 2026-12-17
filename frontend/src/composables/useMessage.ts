import { inject, onUnmounted, provide, shallowRef, type InjectionKey } from 'vue';

const showMessageKey: InjectionKey<(value: string) => void> = Symbol('showMessage');

export function provideMessage() {
  const message = shallowRef('');
  const timers = new Set<number>();

  function showMessage(value: string) {
    message.value = value;
    const timer = window.setTimeout(() => {
      timers.delete(timer);
      if (message.value === value) {
        message.value = '';
      }
    }, 2500);
    timers.add(timer);
  }

  onUnmounted(() => timers.forEach((timer) => window.clearTimeout(timer)));
  provide(showMessageKey, showMessage);
  return { message, showMessage };
}

export function useMessage() {
  const showMessage = inject(showMessageKey);
  if (!showMessage) {
    throw new Error('缺少全域提示訊息提供者');
  }
  return { showMessage };
}
