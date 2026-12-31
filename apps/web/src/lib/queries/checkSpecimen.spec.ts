import { it, expect, vi, afterEach } from 'vitest';
import { QueryClient } from '@tanstack/svelte-query';
import { api } from '../api.ts';
import { specimen } from './checkSpecimen.ts';

afterEach(() => vi.restoreAllMocks());
it('shares a normalized lookup within a session and refetches after receipt', async () => {
	const client = new QueryClient({
		defaultOptions: { queries: { staleTime: Infinity, retry: false } }
	});
	const get = vi.spyOn(api, 'get').mockResolvedValue({ data: { status: 'dikumpulkan' } });
	const first = specimen('first', 'sw-123abc');
	await Promise.all([client.query(first), client.query(specimen('first', 'SW-123ABC'))]);
	expect(get).toHaveBeenCalledTimes(1);
	expect(get.mock.calls[0][0]).toBe('/specimens/SW-123ABC');
	expect(get.mock.calls[0][1]?.signal).toBeInstanceOf(AbortSignal);
	await client.query(specimen('second', 'SW-123ABC'));
	expect(get).toHaveBeenCalledTimes(2);
	await client.invalidateQueries({ queryKey: ['specimens'] });
	get.mockResolvedValue({ data: { status: 'diterima' } });
	expect(await client.query(first)).toMatchObject({ status: 'diterima' });
	expect(get).toHaveBeenCalledTimes(3);
	client.clear();
});
