import { fail } from '@sveltejs/kit';
import { answerRequest, listRequests } from '#lib/server/dummy/scheduleRequests.ts';
import { getSessionUser } from '#lib/server/dummy/session.ts';
import { requireStaff } from '#lib/server/staff.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	requireStaff((await parent()).user);
	return { requests: listRequests() };
};

export const actions: Actions = {
	answer: async ({ cookies, request }) => {
		requireStaff(getSessionUser(cookies));

		const data = await request.formData();
		const status = data.get('status');
		if (status !== 'disetujui' && status !== 'ditolak') return fail(400);
		const id = data.get('id');
		if (typeof id !== 'string' || !answerRequest(id, status)) return fail(409);
	}
};
