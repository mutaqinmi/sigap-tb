import { redirect } from '@sveltejs/kit';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = ({ locals }) => {
	if (!locals.user) redirect(302, '/auth/login');

	return {
		user: locals.user,
		hasUnread: true,						//! Hardcoded, should be fetched from the database
		hasHealthData: false,					//! Hardcoded, should be fetched from the database
		medication: {							//! Hardcoded, should be fetched from the database
			name: 'OAT Combo 3 Tablet',
			time: '07.00',
			taken: true,
			companionTime: '07.15',
		},
		visits: [								//! Hardcoded, should be fetched from the database
			{ title: 'Ambil obat TBC', date: '5 Desember 2026', done: true },
			{ title: 'Evaluasi Pengobatan TB', date: '5 Januari 2027', done: false }
		]
	};
};
