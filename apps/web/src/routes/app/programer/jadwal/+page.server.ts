import { staffSchedule } from '#lib/server/staffSchedule.ts';
import { redirect } from '@sveltejs/kit';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = ({ locals, url }) => {
	if (!locals.user) redirect(303, '/auth/login');

	return {
		staff: {
			//! Hardcoded, should be fetched from the database.
			header: {
				name: locals.user.full_name,
				facility: 'Puskesmas Kecamatan',
				hasUnread: true
			},
			...staffSchedule(url.searchParams.get('tanggal'))
		}
	};
};
