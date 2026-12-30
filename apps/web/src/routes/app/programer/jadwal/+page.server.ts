import { staffSchedule } from '#lib/server/staffSchedule.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent, url }) => {
	const { user } = await parent();

	return {
		staff: {
			//! Hardcoded, should be fetched from the database.
			header: {
				name: user.full_name,
				facility: 'Puskesmas Kecamatan',
				hasUnread: true
			},
			...staffSchedule(url.searchParams.get('tanggal'))
		}
	};
};
