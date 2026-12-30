import { listComplaints } from '#lib/server/dummy/complaints.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const { user } = await parent();

	return {
		//! Hardcoded, should be fetched from the database.
		header: { name: user.full_name, facility: 'Puskesmas Kecamatan', hasUnread: true },
		complaints: listComplaints()
	};
};
