import { patientProfile } from '#lib/server/dummy/patientProfile.ts';
import type { LayoutServerLoad } from './$types';

// Kept apart from the page loader, which serves the staff profile
export const load: LayoutServerLoad = async ({ parent }) => {
	const { user } = await parent();

	return { patient: user.role === 'pasien' ? patientProfile(user.username) : null };
};
