<script setup lang="ts">
import { computed, shallowRef, useTemplateRef } from 'vue';
import { CUSTOM_CATEGORY_VALUE } from '../utils/entry';

const { options, placeholder = '類別', allowCustom = false } = defineProps<{
  options: string[];
  placeholder?: string;
  label: string;
  allowCustom?: boolean;
}>();
const model = defineModel<string>({ required: true });
const emit = defineEmits<{
  change: [];
  focus: [event: FocusEvent];
}>();

const open = shallowRef(false);
const root = useTemplateRef<HTMLElement>('root');
const optionItems = computed(() => [
  { value: '', label: placeholder },
  ...options.map((option) => ({ value: option, label: option })),
  ...(allowCustom ? [{ value: CUSTOM_CATEGORY_VALUE, label: '自訂類別' }] : [])
]);
const buttonText = computed(() => model.value === CUSTOM_CATEGORY_VALUE
  ? '自訂類別'
  : model.value || placeholder);

function selectValue(value: string) {
  model.value = value;
  emit('change');
  open.value = false;
}

function handleFocusout(event: FocusEvent) {
  if (!(event.relatedTarget instanceof Node && root.value?.contains(event.relatedTarget))) {
    open.value = false;
  }
}

function handleFocus(event: FocusEvent) {
  emit('focus', event);
  const target = event.target;
  if (!(target instanceof HTMLElement)) {
    return;
  }
  window.setTimeout(() => {
    target.scrollIntoView({
      behavior: 'smooth',
      block: 'center',
      inline: 'nearest'
    });
  }, 80);
}
</script>

<template>
  <div ref="root" class="category-select" :class="{ open }" @focusout="handleFocusout" @keydown.esc="open = false">
    <button
      type="button"
      class="category-select-trigger"
      :class="{ placeholder: !model }"
      :aria-label="label"
      aria-haspopup="listbox"
      :aria-expanded="open"
      @click="open = !open"
      @focus="handleFocus"
    >
      <span>{{ buttonText }}</span>
      <svg class="category-select-icon" viewBox="0 0 24 24" aria-hidden="true">
        <path d="M7 10l5 5 5-5" />
      </svg>
    </button>
    <div v-if="open" class="category-select-menu" role="listbox">
      <button
        v-for="option in optionItems"
        :key="option.value"
        type="button"
        role="option"
        class="category-select-option"
        :class="{ active: model === option.value }"
        :aria-selected="model === option.value"
        @click="selectValue(option.value)"
      >
        {{ option.label }}
      </button>
    </div>
  </div>
</template>
