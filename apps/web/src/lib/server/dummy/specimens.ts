import { error } from '@sveltejs/kit';
import type { Cookies } from '@sveltejs/kit';
import { createSpecimenCode } from '#lib/specimenCode.ts';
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
		code: 'SW-7K3Q9D',
		period: 'awal',
		patientCode: 'P-0712A',
		nik: '9901011503940001',
		category: 'sewaktu',
		status: 'dikumpulkan',
		collectedAt: minutesAgo(19.5 * 60)
	},
	{
		...facilities,
		id: '2',
		code: 'PG-4M8T2X',
		period: 'bulan_2',
		testMethod: 'Mikroskopis',
		patientCode: 'P-0711A',
		nik: '9901012208810002',
		category: 'pagi',
		status: 'proses_uji',
		collectedAt: minutesAgo(8 * 60),
		receivedAt: minutesAgo(6 * 60),
		startedAt: minutesAgo(5 * 60)
	},
	{
		...facilities,
		id: '3',
		code: 'SW-9RHF6C',
		period: 'bulan_2',
		testMethod: 'Mikroskopis',
		patientCode: 'P-0711A',
		nik: '9901012208810002',
		category: 'sewaktu',
		status: 'selesai',
		collectedAt: minutesAgo(30 * 60),
		receivedAt: minutesAgo(28 * 60),
		startedAt: minutesAgo(27 * 60),
		result: {
			examinedAt: minutesAgo(26 * 60),
			supervisor: 'dr. Contoh Dua',
			fileName: 'hasil_alat.pdf',
			approvedAt: minutesAgo(25 * 60)
		}
	},
	{
		...facilities,
		id: '4',
		code: 'PG-3BNW5Y',
		period: 'awal',
		patientCode: 'P-0710B',
		nik: '9901020507990003',
		category: 'pagi',
		status: 'diuji',
		collectedAt: minutesAgo(12 * 60),
		receivedAt: minutesAgo(11 * 60),
		startedAt: minutesAgo(10 * 60)
	},
	{
		...facilities,
		id: '5',
		code: 'SW-6CXD2V',
		period: 'awal',
		patientCode: 'P-0710B',
		nik: '9901020507990003',
		category: 'sewaktu',
		status: 'tidak_layak',
		collectedAt: minutesAgo(26 * 60),
		receivedAt: minutesAgo(25 * 60)
	},
	{
		...facilities,
		id: '6',
		code: 'PG-7HQK4R',
		period: 'awal',
		patientCode: 'P-0711A',
		nik: '9901012208810002',
		category: 'pagi',
		status: 'selesai',
		collectedAt: minutesAgo(60 * 24 * 60),
		receivedAt: minutesAgo(60 * 24 * 60 - 60),
		startedAt: minutesAgo(60 * 24 * 60 - 120),
		result: {
			examinedAt: minutesAgo(60 * 24 * 60 - 180),
			supervisor: 'dr. Contoh Dua',
			fileName: 'hasil_alat.pdf',
			approvedAt: minutesAgo(60 * 24 * 60 - 240)
		}
	},
	{
		...facilities,
		id: '7',
		code: 'SW-2MVD8J',
		period: 'awal',
		patientCode: 'P-0711A',
		nik: '9901012208810002',
		category: 'sewaktu',
		status: 'selesai',
		collectedAt: minutesAgo(60 * 24 * 60),
		receivedAt: minutesAgo(60 * 24 * 60 - 60),
		startedAt: minutesAgo(60 * 24 * 60 - 120),
		result: {
			examinedAt: minutesAgo(60 * 24 * 60 - 180),
			supervisor: 'dr. Contoh Dua',
			fileName: 'hasil_alat.pdf',
			approvedAt: minutesAgo(60 * 24 * 60 - 240)
		}
	}
];

export const findByCode = (code: string) => DUMMY_SPECIMENS.find((item) => item.code === code);

export function specimenTiming(specimen: SpecimenDetail) {
	return {
		deadline: deadlineOf(specimen),
		status: specimen.status,
		examiningFacility: specimen.examiningFacility,
		// Same order as the four timeline steps
		moments: [
			specimen.collectedAt,
			specimen.receivedAt,
			specimen.startedAt,
			specimen.result?.approvedAt
		]
	};
}

// Form actions skip layout guards, so the role is checked here as well
export function requireSpecimen(cookies: Cookies, code: string) {
	const specimen = findByCode(code);
	if (getSessionUser(cookies)?.role !== 'laboran' || !specimen) {
		error(404, 'Halaman tidak ditemukan');
	}
	return specimen;
}

// One morning and one spot sample per period. A rejected sample stays as history and can be
// taken again under a new code.
export function addSpecimen(data: Omit<SpecimenDetail, 'id' | 'code' | 'status'>) {
	const taken = DUMMY_SPECIMENS.some(
		(item) =>
			item.status !== 'tidak_layak' &&
			item.patientCode === data.patientCode &&
			item.category === data.category &&
			item.period === data.period &&
			item.evaluationMonth === data.evaluationMonth
	);
	if (taken) return;

	const specimen: SpecimenDetail = {
		...data,
		id: crypto.randomUUID(),
		code: createSpecimenCode(data.category),
		status: 'dikumpulkan'
	};
	DUMMY_SPECIMENS.unshift(specimen);
	return specimen;
}
