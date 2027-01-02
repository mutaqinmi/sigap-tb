import { expect, it, vi } from 'vitest';
import type { RequestEvent } from '@sveltejs/kit';
import { handle } from './hooks.server.ts';
import { requestApi } from '#lib/server/api.ts';

vi.mock('#lib/server/api.ts', () => ({ requestApi: vi.fn() }));

const confirmation = '/auth/konfirmasi-pengguna';
function open(path: string, role: string, companion: boolean | null, change = false) {
	vi.mocked(requestApi).mockResolvedValueOnce(
		Response.json({ user: { role, is_companion: companion, must_change_password: change } })
	);
	const event = {
		url: new URL(path, 'https://example.org'),
		locals: {},
		cookies: { get: () => 'session' }
	} as unknown as RequestEvent;
	return handle({ event, resolve: () => Promise.resolve(new Response('ok')) });
}
it('requires confirmation once, including for a direct patient link', async () => {
	await expect(open('/app/pasien/obat', 'pasien', null)).rejects.toMatchObject({
		location: confirmation
	});
	await expect(open(confirmation, 'pasien', null)).resolves.toHaveProperty('ok', true);
	for (const companion of [true, false]) {
		await expect(open(confirmation, 'pasien', companion)).rejects.toMatchObject({
			location: '/app/pasien'
		});
		await expect(open('/app/pasien/obat', 'pasien', companion)).resolves.toHaveProperty('ok', true);
	}
});
it('prioritizes required password changes and protects password settings', async () => {
	await expect(open('/app', 'pasien', null, true)).rejects.toMatchObject({
		location: '/auth/password'
	});
	await expect(open('/auth/password', 'pasien', true)).rejects.toMatchObject({
		location: '/app/pasien'
	});
	await expect(open('/auth/password', 'pasien', false)).resolves.toHaveProperty('ok', true);
});
it.each(['laboran', 'programer'])('skips confirmation for %s', async (role) => {
	await expect(open('/app', role, null)).rejects.toMatchObject({ location: '/app/' + role });
});
