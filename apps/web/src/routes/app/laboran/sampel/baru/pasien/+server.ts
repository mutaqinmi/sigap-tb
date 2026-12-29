import { error, json } from '@sveltejs/kit';
import { searchPatients } from '#lib/server/dummy/patients.ts';
import { PATIENT_SCREENING } from '#lib/server/dummy/screening.ts';
import { getSessionUser } from '#lib/server/dummy/session.ts';
import type { RequestHandler } from './$types';

// Suggestions while the NIK is typed. POST keeps the NIK out of addresses and server logs.
export const POST: RequestHandler = async ({ cookies, request }) => {
	if (getSessionUser(cookies)?.role !== 'laboran') error(404, 'Halaman tidak ditemukan');

	const body = (await request.json().catch(() => null)) as { nik?: unknown } | null;
	const nik = typeof body?.nik === 'string' ? body.nik : '';
	if (!/^\d{1,16}$/.test(nik)) return json({ matches: [], patient: null });

	const found = searchPatients(nik);
	// The details are only sent once the whole NIK is known
	const patient = found.find((item) => item.nik === nik);

	return json({
		matches: found.map((item) => ({ nik: item.nik, name: item.name })),
		patient: patient
			? {
					name: patient.name,
					sex: patient.sex,
					birthDate: patient.birthDate,
					phone: patient.phone ?? '',
					experience: PATIENT_SCREENING[patient.code] ?? null
				}
			: null
	});
};
