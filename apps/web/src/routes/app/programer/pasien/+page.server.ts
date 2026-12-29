import { listPatients } from '#lib/server/dummy/patientRecords.ts';
import { requireStaff, staffHeader } from '#lib/server/staff.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const user = requireStaff((await parent()).user);
	return { header: staffHeader(user.username), patients: listPatients() };
};
