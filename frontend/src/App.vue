<script setup lang="ts">
import { FirebaseError } from 'firebase/app';
import { onAuthStateChanged, signInWithPopup, signOut, type User } from 'firebase/auth';
import { computed, onMounted, onUnmounted, shallowRef } from 'vue';
import { warmUpAiCategoryService } from './api/warmup';
import watercolorMascotUrl from './assets/watercolor-mascot.png';
import watercolorMascotPinkUrl from './assets/watercolor-mascot-pink.png';
import AppTopBar from './components/AppTopBar.vue';
import DeleteTransactionDialog from './components/DeleteTransactionDialog.vue';
import EditTransactionDialog from './components/EditTransactionDialog.vue';
import QuickAddDialog from './components/QuickAddDialog.vue';
import { provideCategoryOptions } from './composables/useCategoryOptions';
import { provideMessage } from './composables/useMessage';
import { firebaseAuth, googleProvider } from './firebase';
import type { TransactionResponse } from './types';
import { formatDateInputValue } from './utils/format';
import HistoryView from './views/HistoryView.vue';
import HomeView from './views/HomeView.vue';

const { message, showMessage } = provideMessage();
const { loadCategories, resetCategories } = provideCategoryOptions();
const todayDate = new Date();
const today = formatDateInputValue(todayDate);
const defaultMonthStartDate = formatDateInputValue(new Date(todayDate.getFullYear(), todayDate.getMonth(), 1));
const currentView = shallowRef<'home' | 'history'>('home');
const editingTransaction = shallowRef<TransactionResponse | null>(null);
const deletingTransaction = shallowRef<TransactionResponse | null>(null);
const quickAddDialogOpen = shallowRef(false);
const currentUser = shallowRef<User | null>(null);
const userName = computed(() => {
  const user = currentUser.value;
  return user ? user.displayName || user.email || '已登入' : null;
});

// KeepAlive 停用頁面時會清空範本 ref，仍須保留兩頁的重載與登出清除方法。
let homeView: InstanceType<typeof HomeView> | undefined;
let historyView: InstanceType<typeof HistoryView> | undefined;
let unsubscribe: (() => void) | undefined;

onMounted(() => {
  if (firebaseAuth) {
    unsubscribe = onAuthStateChanged(firebaseAuth, (user) => {
      currentUser.value = user;
      if (user) {
        warmUpAiCategoryService();
        void refreshAfterMutation();
        return;
      }
      resetProtectedData();
    });
  }
});
onUnmounted(() => unsubscribe?.());

async function signInWithGoogle() {
  if (!firebaseAuth) {
    showMessage('Firebase 尚未設定');
    return;
  }

  try {
    await signInWithPopup(firebaseAuth, googleProvider);
  } catch (error) {
    showMessage(getSignInErrorMessage(error));
    return;
  }

  try {
    const refreshed = await refreshAfterMutation();
    showMessage(refreshed ? '登入完成' : '登入完成，部分資料載入失敗');
  } catch {
    showMessage('登入完成，資料重新載入失敗');
  }
}

async function signOutUser() {
  if (!firebaseAuth) {
    return;
  }

  await signOut(firebaseAuth);
  currentUser.value = null;
  resetProtectedData();
  showMessage('已登出');
}

function getSignInErrorMessage(error: unknown) {
  if (error instanceof FirebaseError) {
    if (error.code === 'auth/unauthorized-domain') {
      return '登入失敗：本機請使用 http://localhost:5173/，並確認 Firebase 已允許 localhost';
    }
    return `登入失敗：${error.code}`;
  }
  return '登入失敗，請稍後再試';
}

function resetProtectedData() {
  homeView?.reset();
  historyView?.reset();
  resetCategories();
}

function showHistory() {
  if (!currentUser.value) {
    showMessage('請先登入');
    return;
  }
  currentView.value = 'history';
  // 首次進入由 HistoryView 掛載時載入。
  void historyView?.refresh();
}

function openQuickAddDialog() {
  if (!currentUser.value) {
    showMessage('請先登入');
    return;
  }
  warmUpAiCategoryService();
  quickAddDialogOpen.value = true;
}

async function refreshHome() {
  const results = await Promise.all([homeView?.refresh(), loadCategories()]);
  return results.every(Boolean);
}

async function refreshAfterMutation() {
  if (currentView.value === 'history' && historyView) {
    const results = await Promise.all([historyView.refresh(), refreshHome()]);
    return results.every(Boolean);
  }
  return refreshHome();
}

async function onBatchCreated(finish: () => void) {
  try {
    const loaded = await refreshHome();
    showMessage(loaded ? '新增完成' : '新增完成，部分資料重新載入失敗');
  } finally {
    finish();
  }
}

async function onQuickAddCreated() {
  const loaded = await refreshHome();
  quickAddDialogOpen.value = false;
  showMessage(loaded ? '快速新增完成' : '快速新增完成，部分資料重新載入失敗');
}

async function onSaved() {
  editingTransaction.value = null;
  await refreshAfterMutation();
  showMessage('更新完成');
}

async function onDeleted() {
  deletingTransaction.value = null;
  if (currentView.value === 'history') {
    historyView?.afterDelete();
  }
  await refreshAfterMutation();
  showMessage('刪除完成');
}
</script>

<template>
  <main class="app-shell">
    <AppTopBar
      :current-view="currentView"
      :user-name="userName"
      @home="currentView = 'home'"
      @history="showHistory"
      @sign-in="signInWithGoogle"
      @sign-out="signOutUser"
    />

    <KeepAlive :max="2">
      <HomeView
        v-if="currentView === 'home'"
        :ref="view => { if (view) homeView = view as InstanceType<typeof HomeView> }"
        :today="today"
        :month-start="defaultMonthStartDate"
        @quick-add="openQuickAddDialog"
        @created="onBatchCreated"
        @history="showHistory"
      />
      <HistoryView
        v-else
        :ref="view => { if (view) historyView = view as InstanceType<typeof HistoryView> }"
        :today="today"
        :month-start="defaultMonthStartDate"
        @edit="editingTransaction = $event"
        @delete="deletingTransaction = $event"
      />
    </KeepAlive>

    <QuickAddDialog v-if="quickAddDialogOpen" @close="quickAddDialogOpen = false" @created="onQuickAddCreated" />
    <EditTransactionDialog
      v-if="editingTransaction"
      :transaction="editingTransaction"
      @close="editingTransaction = null"
      @saved="onSaved"
    />
    <DeleteTransactionDialog
      v-if="deletingTransaction"
      :transaction="deletingTransaction"
      @close="deletingTransaction = null"
      @deleted="onDeleted"
    />

    <div class="watercolor-mascot watercolor-mascot-blue" aria-hidden="true">
      <img :src="watercolorMascotUrl" alt="" class="mascot-image" />
    </div>
    <div class="watercolor-mascot watercolor-mascot-pink" aria-hidden="true">
      <img :src="watercolorMascotPinkUrl" alt="" class="mascot-image" />
    </div>

    <p v-if="message" class="message" role="status">{{ message }}</p>
  </main>
</template>
