import { error } from '@sveltejs/kit';
import { patientHome } from '#lib/server/dummy/patientHome.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const { user } = await parent();
	if (user.role !== 'pasien') error(404, 'Halaman tidak ditemukan');

	return { nextVisit: patientHome(user.username).visits.find((visit) => !visit.done) ?? null };
};
