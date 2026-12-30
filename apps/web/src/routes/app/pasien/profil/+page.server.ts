import { error, redirect } from '@sveltejs/kit';
import { endSession, getSessionUser } from '#lib/server/dummy/session.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = ({ locals }) => {
	if (!locals.user) redirect(303, '/auth/login');
	if (locals.user.role !== 'pasien') error(404, 'Halaman tidak ditemukan');

	return {
		//! Hardcoded, should be fetched from the database.
		profile: {
			name: locals.user.full_name,
			subtitle: 'TB Paru',
			rows: [
				{ label: 'ID Pengguna', value: 'PSN-001' },
				{ label: 'NIK', value: '0000000000000000' },
				{ label: 'Jenis Kelamin', value: 'Laki-laki' },
				{ label: 'Tanggal Lahir', value: '18 Februari 1994' },
				{ label: 'No HP', value: '081234567890' },
				{ label: 'Email', value: locals.user.email }
			]
		}
	};
};

export const actions: Actions = {
	logout: ({ cookies }) => {
		if (getSessionUser(cookies)?.role !== 'pasien') error(404, 'Halaman tidak ditemukan');
		endSession(cookies);
		redirect(303, '/auth/login');
	}
};
