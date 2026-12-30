import { listComplaints } from '#lib/server/dummy/complaints.ts';
import { redirect } from '@sveltejs/kit';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = ({ locals }) => {
	if(!locals.user) redirect(302, '/auth/login');

	return {
		//! Hardcoded, should be fetched from the database.
		header: { name: locals.user.full_name, facility: 'Puskesmas Kecamatan', hasUnread: true },
		complaints: listComplaints()
	};
};
