<script setup lang="ts">
defineProps<{
  currentView: 'home' | 'history';
  userName: string | null;
}>();

const emit = defineEmits<{
  home: [];
  history: [];
  signIn: [];
  signOut: [];
}>();
</script>

<template>
  <nav class="top-bar" aria-label="主導覽">
    <strong class="brand-mark">
      <svg class="brand-icon" viewBox="0 0 24 24" aria-hidden="true">
        <path d="M7 4h10a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z" />
        <path d="M8.5 8h7M8.5 12h3M14.5 12h1M8.5 16h2M13.5 16h2" />
      </svg>
      個人記帳
    </strong>
    <div class="nav-links">
      <button type="button" :class="{ active: currentView === 'home' }" @click="emit('home')">
        <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M4 11.5 12 5l8 6.5V20h-5v-5H9v5H4v-8.5z" />
        </svg>
        首頁
      </button>
      <button type="button" :class="{ active: currentView === 'history' }" @click="emit('history')">
        <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M7 4h10a2 2 0 0 1 2 2v14l-3-1.5L13 20l-3-1.5L7 20l-2-1V6a2 2 0 0 1 2-2z" />
          <path d="M8.5 9h7M8.5 13h5" />
        </svg>
        歷史查看
      </button>
      <span v-if="userName" class="user-pill">{{ userName }}</span>
      <button v-if="userName" type="button" @click="emit('signOut')">
        <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M10 5H6v14h4" />
          <path d="M14 8l4 4-4 4M18 12H9" />
        </svg>
        登出
      </button>
      <button v-else type="button" @click="emit('signIn')">
        <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M12 5a7 7 0 1 0 6.4 9.8" />
          <path d="M12 12h7" />
        </svg>
        Google 登入
      </button>
    </div>
  </nav>
</template>
