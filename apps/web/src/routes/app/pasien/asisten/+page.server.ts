import type { PageServerLoad } from './$types';

export const load: PageServerLoad = () => {
	return {
		//! Hardcoded, should be fetched from the database.
		nextVisit: { title: 'Evaluasi Pengobatan TB', date: '5 Januari 2027', done: false }
	};
};
