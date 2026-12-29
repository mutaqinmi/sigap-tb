import { error, fail } from '@sveltejs/kit';
import { superValidate } from 'sveltekit-superforms';
import { zod4 } from 'sveltekit-superforms/adapters';
import { cleanHealthData, healthDataSchema } from '#lib/schemas/healthData.ts';
import {
	filledByCompanion,
	getHealthData,
	saveHealthData
} from '#lib/server/dummy/patientHealth.ts';
import { getCompanion, getSessionUser } from '#lib/server/dummy/session.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const { user } = await parent();
	if (user.role !== 'pasien') error(404, 'Halaman tidak ditemukan');

	const saved = getHealthData(user.username);

	// An empty form on the first visit should not show errors yet
	return {
		saved,
		byCompanion: filledByCompanion(user.username),
		form: await superValidate(saved ?? {}, zod4(healthDataSchema), { errors: false })
	};
};

export const actions: Actions = {
	default: async ({ cookies, request }) => {
		const user = getSessionUser(cookies);
		if (user?.role !== 'pasien') error(404, 'Halaman tidak ditemukan');

		const form = await superValidate(request, zod4(healthDataSchema));
		if (!form.valid) return fail(400, { form });

		saveHealthData(user.username, cleanHealthData(form.data), getCompanion(cookies) === true);
		return { form };
	}
};
