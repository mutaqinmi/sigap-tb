import { error, redirect } from '@sveltejs/kit';
import { endSession, getSessionUser } from '#lib/server/dummy/session.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = ({ locals }) => {
	const user = locals.user;
	if (!user) redirect(303, '/auth/login');
	if (user.role !== 'laboran') error(404, 'Halaman tidak ditemukan');

	return {
		//! Hardcoded, should be fetched from the database.
		profile: {
			name: user.full_name,
			subtitle: 'Laboran',
			rows: [
				{ label: 'ID Pengguna', value: 'LAB-001' },
				{ label: 'Email', value: user.email },
				{ label: 'No HP', value: '081234567890' },
				{ label: 'Faskes', value: 'Puskesmas Mangkubumi' }
			]
		}
	};
};

export const actions: Actions = {
	logout: ({ cookies }) => {
		if (getSessionUser(cookies)?.role !== 'laboran') error(404, 'Halaman tidak ditemukan');
		endSession(cookies);
		redirect(303, '/auth/login');
	}
};
