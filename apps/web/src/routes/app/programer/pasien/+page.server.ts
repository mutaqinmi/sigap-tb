import { API_URL } from '$app/env/public';
import { error } from '@sveltejs/kit';
import type { PageServerLoad } from './$types';

type ApiPatient = {
	code: string;
	national_id: string | null;
	medical_record_number: string | null;
	name: string;
	gender: 'L' | 'P' | null;
	stage: 'terduga' | 'terindikasi';
	has_result: boolean;
};

export const load: PageServerLoad = async ({ parent, cookies, fetch }) => {
	const { user } = await parent();
	const token = cookies.get('access_token');
	if (!token) error(401, 'Sesi login tidak ditemukan.');

	const response = await fetch(`${API_URL}/api/v1/patients`, {
		headers: { cookie: `access_token=${token}` }
	});
	if (!response.ok) {
		error(response.status, 'Daftar pasien gagal dimuat.');
	}
	const patients: ApiPatient[] = await response.json();

	return {
		header: { name: user.full_name, facility: 'Puskesmas Kecamatan', hasUnread: true },
		patients: patients.map((patient) => ({
			code: patient.code,
			nik: patient.national_id ?? patient.medical_record_number ?? 'NIK belum tersedia',
			name: patient.name,
			sex:
				patient.gender === 'L'
					? 'Laki-laki'
					: patient.gender === 'P'
						? 'Perempuan'
						: 'Tidak diketahui',
			stage: patient.stage,
			hasResult: patient.has_result
		}))
	};
};
