import { afterEach, expect, it, vi } from 'vitest';
import { QueryClient } from '@tanstack/svelte-query';
import { api } from '../api.ts';
import type { SessionUser } from '../roles.ts';
import { patient } from './patient.ts';

afterEach(() => vi.restoreAllMocks());

it('keeps review available but only loads schedules and history for Terindikasi', async () => {
	const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
	const id = '00000000-0000-0000-0000-000000000001';
	const detail = patient({ id: 'programer' } as SessionUser, { code: id });
	let stage = 'terduga';
	function respond(path: string) {
		if (path === '/patients/' + id) return { data: { id, stage } };
		if (path.startsWith('/reports?'))
			return {
				data: [
					{ id: 'pending', status: 'submitted' },
					{ id: 'published', status: 'final' }
				]
			};
		if (path.startsWith('/schedules/')) return { data: { schedules: [], appointments: [] } };
		throw new Error(path);
	}
	const get = vi.spyOn(api, 'get').mockImplementation((path) => Promise.resolve(respond(path)));
	const before = await client.query(detail);
	expect(before.patient).toMatchObject({ stage: 'terduga', hasResult: true });
	expect(before.examinations.map((r) => r.key)).toEqual(['pending']);
	expect(get.mock.calls.some(([path]) => path.startsWith('/schedules/'))).toBe(false);
	stage = 'terindikasi';
	await client.invalidateQueries({ queryKey: ['patients'] });
	const after = await client.query(detail);
	expect(after.patient.stage).toBe('terindikasi');
	expect(after.examinations.map((r) => r.key)).toEqual(['pending', 'published']);
	expect(get.mock.calls.some(([path]) => path.startsWith('/schedules/'))).toBe(true);
	client.clear();
});
