import { listComplaints } from '#lib/server/dummy/complaints.ts';
import { requireStaff, staffHeader } from '#lib/server/staff.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const user = requireStaff((await parent()).user);
	return { header: staffHeader(user.username), complaints: listComplaints() };
};
