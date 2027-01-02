import { fail, message, setError, superValidate } from 'sveltekit-superforms';
import { zod4 } from 'sveltekit-superforms/adapters';
import { laboranSchema } from '#lib/schemas/account.ts';
import { requestApi } from '#lib/server/api.ts';
import type { Schema } from '#lib/api.ts';
import type { Actions, PageServerLoad } from './$types';

type Created = { name: string; password: string };

export const load: PageServerLoad = async () => {
	return { form: await superValidate<typeof laboranSchema._output, Created>(zod4(laboranSchema)) };
};

export const actions: Actions = {
	default: async ({ cookies, request, locals }) => {
		const cluster_id = locals.user?.cluster_id;

		const form = await superValidate<typeof laboranSchema._output, Created>(
			request,
			zod4(laboranSchema)
		);
		if (!form.valid) return fail(400, { form });

		if (!cluster_id) return setError(form, 'name', 'Faskes belum tersedia.');
		const response = await requestApi(cookies, '/users', 'POST', {
			role: 'laboran',
			cluster_id,
			full_name: form.data.name,
			username: form.data.username,
			email: form.data.email
		} satisfies Schema['UserCreate']);
		if (!response.ok)
			return setError(
				form,
				'username',
				response.status === 409
					? 'Username atau email sudah dipakai.'
					: 'Akun gagal dibuat. Silakan coba lagi.',
				{ status: response.status === 409 ? 409 : 400 }
			);
		const result = (await response.json()) as Schema['PasswordResetResponse'];
		return message(form, { name: form.data.name, password: result.temporary_password });
	}
};
