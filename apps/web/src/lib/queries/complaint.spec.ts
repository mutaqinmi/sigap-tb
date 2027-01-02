import { afterEach, expect, it, vi } from 'vitest';
import { QueryClient } from '@tanstack/svelte-query';
import { api } from '../api.ts';
import type { SessionUser } from '../roles.ts';
import { complaint } from './complaint.ts';

afterEach(() => vi.restoreAllMocks());

it('keeps locally matched guidelines separate from the submitted summary and quotes', async () => {
	const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
	const ref = { chunk_id: 'chunk', citation: 'Fixture p3', version: '1', page: 3 };
	const intake = { summary: 'Batuk', generated: true, evidence: [] };
	vi.spyOn(api, 'get').mockResolvedValue({
		data: {
			content: 'Saya batuk',
			reported_role: 'pendamping',
			patient_stage: 'terindikasi',
			intake,
			guideline_status: 'available',
			related_guidelines: [ref]
		}
	});
	const result = await client.query(
		complaint({ id: 'programer' } as SessionUser, { id: '00000000-0000-0000-0000-000000000001' })
	);
	expect(result).toMatchObject({
		stage: 'terindikasi',
		guidelineStatus: 'available',
		related: [ref],
		complaint: { byCompanion: true, detail: 'Saya batuk', intake }
	});
	client.clear();
});
