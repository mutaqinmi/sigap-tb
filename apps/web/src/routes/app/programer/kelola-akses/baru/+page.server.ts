import { fail, message, setError, superValidate } from 'sveltekit-superforms';
import { zod4 } from 'sveltekit-superforms/adapters';
import { laboranSchema } from '#lib/schemas/account.ts';
import { addLaboran } from '#lib/server/dummy/laboranAccounts.ts';
import { PROFILES } from '#lib/server/dummy/profiles.ts';
import { getSessionUser } from '#lib/server/dummy/session.ts';
import { requireStaff } from '#lib/server/staff.ts';
import type { Actions, PageServerLoad } from './$types';

type Created = { name: string; password: string };

export const load: PageServerLoad = async ({ parent }) => {
	requireStaff((await parent()).user);
	return { form: await superValidate<typeof laboranSchema._output, Created>(zod4(laboranSchema)) };
};

export const actions: Actions = {
	default: async ({ cookies, request }) => {
		const user = requireStaff(getSessionUser(cookies));

		const form = await superValidate<typeof laboranSchema._output, Created>(
			request,
			zod4(laboranSchema)
		);
		if (!form.valid) return fail(400, { form });

		// A new laboran works at the same facility as the officer who adds them
		const created = addLaboran(form.data, PROFILES[user.username]?.facility ?? '-');
		if (!created) return setError(form, 'username', 'Username sudah dipakai.', { status: 409 });

		return message(form, { name: form.data.name, password: created.password });
	}
};
