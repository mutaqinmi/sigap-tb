import { message, setError, superValidate, type Infer } from 'sveltekit-superforms';
import { zod4 } from 'sveltekit-superforms/adapters';
import { forgotSchema, type ForgotMessage } from '#lib/schemas/auth.ts';
import { createResetToken, RESET_REQUESTS } from '#lib/server/dummy/passwordReset.ts';
import { findAccount } from '#lib/server/dummy/session.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async () => ({
	form: await superValidate<Infer<typeof forgotSchema>, ForgotMessage>(zod4(forgotSchema))
});

export const actions: Actions = {
	default: async ({ request }) => {
		const form = await superValidate<Infer<typeof forgotSchema>, ForgotMessage>(
			request,
			zod4(forgotSchema)
		);
		if (!form.valid) return message(form, undefined, { status: 400 });

		const account = findAccount(form.data.username);

		if (form.data.method === 'programer') {
			if (account?.role === 'programer_tb') {
				return setError(form, 'username', 'Akun Programer TB direset lewat email.');
			}
			if (account) RESET_REQUESTS.add(account.username);
			return message(form, { method: 'programer' as const, token: '' });
		}

		// A real backend would email this link instead of showing it on screen
		const token = account ? createResetToken(account.username) : '';
		return message(form, { method: 'email' as const, token });
	}
};
