import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const { user } = await parent();

	return {
		//! Hardcoded, should be fetched from the database.
		profile: {
			name: user.full_name,
			subtitle: 'Laboran',
			rows: [
				{ label: 'ID Pengguna', value: 'LAB-001' },
				{ label: 'Email', value: user.email },
				{ label: 'No HP', value: '081234567890' },
				{ label: 'Faskes', value: 'Puskesmas Mangkubumi' }
			]
		}
	};
};
