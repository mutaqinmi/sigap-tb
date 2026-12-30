import { error } from '@sveltejs/kit';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const { user } = await parent();
	if (user.role !== 'pasien') error(404, 'Halaman tidak ditemukan');

	return {
		//! Hardcoded, should be fetched from the database.
		nextVisit: { title: 'Evaluasi Pengobatan TB', date: '5 Januari 2027', done: false }
	};
};
