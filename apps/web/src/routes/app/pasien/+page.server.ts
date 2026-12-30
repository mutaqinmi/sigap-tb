import { error, redirect } from '@sveltejs/kit';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = ({ locals }) => {
	if (!locals.user) redirect(302, '/auth/login');
	if (locals.user.role !== 'pasien') error(404, 'Halaman tidak ditemukan');

	return {
		user: locals.user,
		//! Hardcoded, should be fetched from the database.
		diagnosis: 'TB Paru',
		hasUnread: true,
		hasHealthData: false,
		medication: {
			name: 'OAT Combo 3 Tablet',
			time: '07.00',
			taken: true,
			companionTime: '07.15'
		},
		visits: [
			{ title: 'Ambil obat TBC', date: '5 Desember 2026', done: true },
			{ title: 'Evaluasi Pengobatan TB', date: '5 Januari 2027', done: false }
		]
	};
};
