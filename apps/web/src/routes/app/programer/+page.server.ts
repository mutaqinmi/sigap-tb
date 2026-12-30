import { redirect } from '@sveltejs/kit';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = ({ locals }) => {
	if (!locals.user) redirect(303, '/auth/login');

	return {
		//! Hardcoded, should be fetched from the database.
		staff: {
			header: {
				name: locals.user.full_name,
				facility: 'Puskesmas Kecamatan',
				hasUnread: true
			},
			patientCount: 24,
			complaintCount: 3,
			appointments: [
				{
					patientCode: 'P-0711A',
					name: 'Siti Aminah',
					time: '09.00',
					purpose: 'Evaluasi',
					done: false
				},
				{
					patientCode: 'P-0722B',
					name: 'Budi Santoso',
					time: '10.30',
					purpose: 'Kontrol',
					done: false
				}
			]
		}
	};
};
