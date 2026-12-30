import { listPatients } from '#lib/server/dummy/patientRecords.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const { user } = await parent();

	return {
		//! Hardcoded, should be fetched from the database.
		header: { name: user.full_name, facility: 'Puskesmas Kecamatan', hasUnread: true },
		patients: listPatients()
	};
};
