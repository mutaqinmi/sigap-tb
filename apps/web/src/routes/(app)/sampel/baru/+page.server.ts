import { error } from '@sveltejs/kit';
import { ORIGIN_FACILITY } from '#lib/server/dummy/facilities.ts';
import { PATIENT_SCREENING } from '#lib/server/dummy/screening.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const { user } = await parent();
	if (user.role !== 'laboran') error(404, 'Halaman tidak ditemukan');
	// Date and time in the facility's local time, as the form inputs expect them
	const [today, now] = new Intl.DateTimeFormat('sv-SE', {
		dateStyle: 'short',
		timeStyle: 'short',
		timeZone: 'Asia/Jakarta'
	})
		.format(Date.now())
		.split(' ');

	return { originFacility: ORIGIN_FACILITY, screening: PATIENT_SCREENING, today, now };
};
