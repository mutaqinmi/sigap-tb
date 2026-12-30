import { redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import { fail, setError, superValidate } from 'sveltekit-superforms';
import { zod4 } from 'sveltekit-superforms/adapters';
import { scheduleSchema, todayJakarta } from '#lib/schemas/schedule.ts';
import { addSession } from '#lib/server/dummy/clinicSchedules.ts';
import { getSessionUser } from '#lib/server/dummy/session.ts';
import { requireStaff } from '#lib/server/staff.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent, url }) => {
	requireStaff((await parent()).user);

	const today = todayJakarta();
	const requested = url.searchParams.get('tanggal') ?? '';
	const date = /^\d{4}-\d{2}-\d{2}$/.test(requested) && requested >= today ? requested : '';

	return {
		form: await superValidate({ date }, zod4(scheduleSchema), { errors: false }),
		today
	};
};

export const actions: Actions = {
	default: async ({ cookies, request }) => {
		requireStaff(getSessionUser(cookies));

		const form = await superValidate(request, zod4(scheduleSchema));
		if (!form.valid) return fail(400, { form });

		const { date, start, end, quota } = form.data;
		if (!addSession({ date, start, end, quota: Number(quota) })) {
			return setError(form, 'start', 'Bentrok dengan sesi lain di tanggal ini.', { status: 409 });
		}

		redirect(303, `${resolve('/app/programer/jadwal')}?tanggal=${date}&baru=1`);
	}
};
