import { redirect } from '@sveltejs/kit';
import type { PageServerLoad } from './$types';

// There is no splash screen in the design: go straight to the login page
export const load: PageServerLoad = () => {
	redirect(307, '/auth/login');
};