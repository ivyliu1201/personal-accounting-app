import { apiFetch } from './client';

const AI_WARMUP_INTERVAL_MS = 5 * 60 * 1000;
let lastAiWarmupAt: number | undefined;

export function warmUpAiCategoryService() {
  const now = Date.now();
  if (lastAiWarmupAt !== undefined && now - lastAiWarmupAt < AI_WARMUP_INTERVAL_MS) {
    return;
  }
  lastAiWarmupAt = now;
  void apiFetch('/api/ai/warmup', { method: 'POST' }).catch(() => {});
}
