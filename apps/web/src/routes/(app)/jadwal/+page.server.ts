import { error } from '@sveltejs/kit';
import { patientHome } from '#lib/server/dummy/patientHome.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const { user } = await parent();
	if (user.role === 'pasien') return { visits: patientHome(user.username).visits };
	// Programer TB also has this menu; their screen is not built yet
	if (user.role !== 'programer_tb') error(404, 'Halaman tidak ditemukan');

	return { visits: null };
};
