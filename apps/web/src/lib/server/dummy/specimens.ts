import { error } from '@sveltejs/kit';
import type { Cookies } from '@sveltejs/kit';
import { deadlineOf, type SpecimenDetail } from '#lib/specimens.ts';
import { EXAMINING_FACILITY, ORIGIN_FACILITY } from './facilities.ts';
import { getSessionUser } from './session.ts';

// Synthetic data only. Changes made by the form actions live in memory until the server restarts.
const minutesAgo = (minutes: number) => Date.now() - minutes * 60 * 1000;

const facilities = {
	testMethod: 'TCM',
	storage: 'suhu_ruangan',
	originFacility: ORIGIN_FACILITY,
	examiningFacility: EXAMINING_FACILITY
} as const;

export const DUMMY_SPECIMENS: SpecimenDetail[] = [
	{
		...facilities,
		id: '1',
		patientCode: 'P-0712A',
		category: 'sewaktu',
		status: 'dikumpulkan',
		collectedAt: minutesAgo(19.5 * 60)
	},
	{
		...facilities,
		id: '2',
		patientCode: 'P-0711A',
		category: 'pagi',
		status: 'proses_uji',
		collectedAt: minutesAgo(8 * 60),
		receivedAt: minutesAgo(6 * 60),
		startedAt: minutesAgo(5 * 60)
	},
	{
		...facilities,
		id: '3',
		patientCode: 'P-0711A',
		category: 'sewaktu',
		status: 'selesai',
		collectedAt: minutesAgo(30 * 60),
		receivedAt: minutesAgo(28 * 60),
		startedAt: minutesAgo(27 * 60),
		result: {
			examinedAt: minutesAgo(26 * 60),
			supervisor: 'dr. Contoh Dua',
			mtb: 'tidak terdeteksi',
			approvedAt: minutesAgo(25 * 60)
		}
	},
	{
		...facilities,
		id: '4',
		patientCode: 'P-0710B',
		category: 'pagi',
		status: 'diuji',
		collectedAt: minutesAgo(12 * 60),
		receivedAt: minutesAgo(11 * 60),
		startedAt: minutesAgo(10 * 60)
	},
	{
		...facilities,
		id: '5',
		patientCode: 'P-0710B',
		category: 'sewaktu',
		status: 'tidak_layak',
		collectedAt: minutesAgo(26 * 60),
		receivedAt: minutesAgo(25 * 60)
	}
];

export const findSpecimen = (patient: string, category: string) =>
	DUMMY_SPECIMENS.find((item) => item.patientCode === patient && item.category === category);

// A sample that was just registered is not stored yet, so it gets a full day
export function specimenTiming(patient: string, category: string) {
	const specimen = findSpecimen(patient, category);
	return {
		deadline: specimen ? deadlineOf(specimen) : Date.now() + 24 * 60 * 60 * 1000,
		status: specimen?.status ?? 'dikumpulkan',
		examiningFacility: specimen?.examiningFacility ?? EXAMINING_FACILITY,
		// Same order as the four timeline steps
		moments: [
			specimen?.collectedAt,
			specimen?.receivedAt,
			specimen?.startedAt,
			specimen?.result?.approvedAt
		]
	};
}

// Form actions skip layout guards, so the role is checked here as well
export function requireSpecimen(cookies: Cookies, patient: string, category: string) {
	const specimen = findSpecimen(patient, category);
	if (getSessionUser(cookies)?.role !== 'laboran' || !specimen) {
		error(404, 'Halaman tidak ditemukan');
	}
	return specimen;
}

// A rejected sample is replaced by the new one, any other existing sample is kept
export function addSpecimen(specimen: Omit<SpecimenDetail, 'id' | 'status'>) {
	const existing = findSpecimen(specimen.patientCode, specimen.category);
	if (existing && existing.status !== 'tidak_layak') return false;
	if (existing) DUMMY_SPECIMENS.splice(DUMMY_SPECIMENS.indexOf(existing), 1);
	DUMMY_SPECIMENS.unshift({ ...specimen, id: crypto.randomUUID(), status: 'dikumpulkan' });
	return true;
}
