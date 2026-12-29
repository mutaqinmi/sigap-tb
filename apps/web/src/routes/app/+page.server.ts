import { redirect } from '@sveltejs/kit';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = ({ locals }) => {
    const role = locals.user?.role;
    if (!role) redirect(302, '/auth/login');

    redirect(302, `/app/${role}`);
};
