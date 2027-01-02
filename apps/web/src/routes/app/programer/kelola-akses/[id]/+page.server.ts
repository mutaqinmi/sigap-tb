import { error, fail } from '@sveltejs/kit';
import type { Schema } from '#lib/api.ts';
import { requestApi } from '#lib/server/api.ts';
import type { Actions, PageServerLoad } from './$types';

function accountPath(id: string) {
	if (!/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(id)) error(404);
	return '/users/' + id;
}

export const load: PageServerLoad = async ({ cookies, params, locals }) => {
	const response = await requestApi(cookies, accountPath(params.id));
	if (!response.ok) error(response.status, 'Akun tidak dapat dimuat.');
	const user = (await response.json()) as Schema['UserDetail'];
	return {
		account: {
			name: user.full_name,
			kind: user.role,
			rows: [
				{ label: 'Username', value: user.username },
				{ label: 'Email', value: user.email ?? '—' },
				{ label: 'Nomor telepon', value: user.phone_number ?? '—' },
				{ label: 'Faskes', value: user.facility_name ?? locals.user?.facility_name ?? '—' },
				{ label: 'Status', value: user.is_active ? 'Aktif' : 'Nonaktif' }
			]
		}
	};
};

export const actions: Actions = {
	password: async ({ cookies, params }) => {
		const response = await requestApi(
			cookies,
			accountPath(params.id) + '/reset-password',
			'POST',
			{}
		);
		if (!response.ok) return fail(response.status, { failed: true });
		const result = (await response.json()) as Schema['PasswordResetResponse'];
		return { password: result.temporary_password };
	}
};
