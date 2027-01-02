import { afterEach, expect, it, vi } from 'vitest';
import { QueryClient } from '@tanstack/svelte-query';
import { api } from '../api.ts';
import type { SessionUser } from '../roles.ts';
import { tracking } from './lab.ts';

afterEach(() => vi.restoreAllMocks());

it('restores the pending shipment only for the sending facility', async () => {
	const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
	const item = {
		id: '00000000-0000-0000-0000-000000000001',
		status: 'dikumpulkan',
		origin_cluster_id: 'a',
		examining_cluster_id: 'b'
	};
	const batch = { id: 'transfer', status: 'disetujui', specimen_ids: [item.id] };
	function response(path: string) {
		if (path === '/specimens/SW-123ABC') return { data: item };
		if (path.startsWith('/facilities'))
			return {
				data: [
					{ id: 'a', name: 'Harapan' },
					{ id: 'b', name: 'Mentari' }
				]
			};
		if (path.endsWith('status=disetujui')) return { data: [batch] };
		return { data: [] };
	}
	const get = vi.spyOn(api, 'get').mockImplementation((path) => Promise.resolve(response(path)));
	const lookup = (id: string) =>
		client.query(tracking({ id, cluster_id: id } as SessionUser, 'SW-123ABC'));
	expect(await lookup('a')).toMatchObject({
		outgoing: true,
		pending: batch,
		sender: 'Harapan',
		facility: 'Mentari'
	});
	get.mockClear();
	expect(await lookup('b')).toMatchObject({ outgoing: false, pending: undefined });
	expect(get.mock.calls.some(([path]) => path.startsWith('/sample-batches'))).toBe(false);
	client.clear();
});
