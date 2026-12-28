import type { HealthData } from '#lib/schemas/healthData.ts';

// Synthetic data only. Changes live in memory until the server restarts.
const saved = new Map<string, { data: HealthData; byCompanion: boolean }>();

export const getHealthData = (username: string) => saved.get(username)?.data ?? null;

export const filledByCompanion = (username: string) => saved.get(username)?.byCompanion ?? false;

export function saveHealthData(username: string, data: HealthData, byCompanion: boolean): void {
	saved.set(username, { data, byCompanion });
}
