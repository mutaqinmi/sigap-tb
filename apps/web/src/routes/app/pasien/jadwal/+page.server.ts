import type { PageServerLoad } from './$types';

export const load: PageServerLoad = () => {
	return {
		//! Hardcoded, should be fetched from the database.
		visits: [
			{ title: 'Ambil obat TBC', date: '5 Desember 2026', done: true },
			{ title: 'Evaluasi Pengobatan TB', date: '5 Januari 2027', done: false }
		]
	};
};
