import { error, fail } from '@sveltejs/kit';
import { accountDetail, createRandomPassword } from '#lib/server/dummy/staffAccounts.ts';
import { getSessionUser } from '#lib/server/dummy/session.ts';
import { requireStaff } from '#lib/server/staff.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ params, parent }) => {
	requireStaff((await parent()).user);

	const account = accountDetail(params.id);
	if (!account) error(404, 'Akun tidak ditemukan');

	return { account };
};

export const actions: Actions = {
	password: ({ cookies, params }) => {
		requireStaff(getSessionUser(cookies));

		const password = createRandomPassword(params.id);
		if (!password) return fail(404);

		// Sent back once to be shown; it is never put in the address
		return { password };
	}
};
