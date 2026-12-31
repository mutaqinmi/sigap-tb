import { redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import { message, superValidate } from 'sveltekit-superforms';
import { zod4 } from 'sveltekit-superforms/adapters';
import { resetSchema } from '#lib/schemas/auth.ts';
import { accountForToken, resetPassword } from '#lib/server/dummy/passwordReset.ts';
import { endSession } from '#lib/server/dummy/session.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ url }) => ({
	username: accountForToken(url.searchParams.get('token') ?? '')?.username,
	form: await superValidate(zod4(resetSchema))
});

export const actions: Actions = {
	save: async ({ request, url, cookies }) => {
		const form = await superValidate(request, zod4(resetSchema));
		const { password } = form.data;
		const valid = form.valid;
		// Never send passwords back to the browser
		form.data.password = '';
		form.data.confirm = '';

		if (!valid) return message(form, '', { status: 400 });
		if (!resetPassword(url.searchParams.get('token') ?? '', password)) {
			return message(form, 'Tautan sudah tidak berlaku. Ajukan reset lagi.', { status: 400 });
		}

		endSession(cookies);
		redirect(303, `${resolve('/auth/login')}?reset=1`);
	}
};
