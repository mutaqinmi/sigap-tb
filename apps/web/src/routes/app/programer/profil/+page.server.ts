import { redirect } from '@sveltejs/kit';
import { endSession, getSessionUser } from '#lib/server/dummy/session.ts';
import { requireStaff } from '#lib/server/staff.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const { user } = await parent();
	
	return {
		//! Hardcoded, should be fetched from the database.
		profile: {
			name: user.full_name,
			subtitle: 'Programer',
			rows: [
				{ label: 'ID Pengguna', value: 'PRG-001' },
				{ label: 'No HP', value: '081234567890' },
				{ label: 'Faskes', value: 'Puskesmas Kecamatan' },
				{ label: 'Email', value: user.email }
			]
		}
	};
};

export const actions: Actions = {
	logout: ({ cookies }) => {
		requireStaff(getSessionUser(cookies));
		endSession(cookies);
		redirect(303, '/auth/login');
	}
};
