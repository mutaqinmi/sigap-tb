import type { HealthData } from '#lib/schemas/healthData.ts';

// Synthetic data only. Changes live in memory until the server restarts.
const saved = new Map<string, HealthData>();

export const getHealthData = (username: string) => saved.get(username) ?? null;

export function saveHealthData(username: string, data: HealthData): void {
	saved.set(username, data);
}
