import { managedAccounts } from '#lib/server/dummy/staffAccounts.ts';
import { requireStaff } from '#lib/server/staff.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	requireStaff((await parent()).user);
	return { accounts: managedAccounts() };
};
