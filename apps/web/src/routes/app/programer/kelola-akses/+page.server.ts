import { managedAccounts } from '#lib/server/dummy/staffAccounts.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = () => {
	return { accounts: managedAccounts() };
};
