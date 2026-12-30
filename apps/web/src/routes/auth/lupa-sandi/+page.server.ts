import { superValidate, type Infer } from 'sveltekit-superforms';
import { zod4 } from 'sveltekit-superforms/adapters';
import { forgotSchema, type ForgotMessage } from '#lib/schemas/auth.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async () => ({
	form: await superValidate<Infer<typeof forgotSchema>, ForgotMessage>(zod4(forgotSchema))
});