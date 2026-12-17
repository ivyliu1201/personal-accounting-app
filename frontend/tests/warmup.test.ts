import { afterEach, expect, test, vi } from 'vitest';
import { apiFetch } from '../src/api/client';
import { warmUpAiCategoryService } from '../src/api/warmup';

vi.mock('../src/api/client', () => ({ apiFetch: vi.fn() }));

afterEach(() => {
  vi.useRealTimers();
});

test('預熱失敗仍保留節流時間，滿五分鐘才再次預熱', async () => {
  vi.useFakeTimers();
  vi.mocked(apiFetch)
    .mockRejectedValueOnce(new Error('預熱失敗'))
    .mockResolvedValueOnce(new Response());

  warmUpAiCategoryService();
  await vi.advanceTimersByTimeAsync(299_999);
  warmUpAiCategoryService();
  expect(apiFetch).toHaveBeenCalledTimes(1);
  expect(apiFetch).toHaveBeenCalledWith('/api/ai/warmup', { method: 'POST' });

  await vi.advanceTimersByTimeAsync(1);
  warmUpAiCategoryService();
  expect(apiFetch).toHaveBeenCalledTimes(2);
});
