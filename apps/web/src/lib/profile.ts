import { ROLE_LABELS, type SessionUser } from '#lib/roles.ts';
export function profileView(user: SessionUser) {
	return {
		name: user.full_name,
		subtitle: ROLE_LABELS[user.role],
		rows: [
			{ label: 'ID Pengguna', value: user.username },
			{ label: 'No HP', value: user.phone_number ?? '—' },
			{ label: 'Faskes', value: user.facility_name ?? '—' },
			{ label: 'Email', value: user.email ?? '—' }
		]
	};
}
