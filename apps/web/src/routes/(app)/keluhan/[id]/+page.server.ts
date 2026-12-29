import { error, fail } from '@sveltejs/kit';
import { decideComplaint, findComplaint } from '#lib/server/dummy/complaints.ts';
import { getSessionUser } from '#lib/server/dummy/session.ts';
import { requireStaff } from '#lib/server/staff.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ params, parent }) => {
	requireStaff((await parent()).user);

	const complaint = findComplaint(params.id);
	if (!complaint) error(404, 'Keluhan tidak ditemukan');

	return { complaint };
};

export const actions: Actions = {
	decide: async ({ cookies, params, request }) => {
		requireStaff(getSessionUser(cookies));

		const decision = (await request.formData()).get('decision');
		if (decision !== 'periksa' && decision !== 'darurat') return fail(400);
		if (!decideComplaint(params.id, decision)) return fail(409);

		return { decided: true };
	}
};
