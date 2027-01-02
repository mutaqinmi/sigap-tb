import type { PageServerLoad } from './$types';

// Run the server session guard even for client-side navigation.
export const load: PageServerLoad = ({ locals }) => ({ name: locals.user?.full_name });
