import { error, redirect } from '@sveltejs/kit';
import type { SpecimenDetail } from '#lib/specimens.ts';
import type { PageServerLoad } from './$types';

const minutesAgo = (minutes: number) => Date.now() - minutes * 60 * 1000;
const daysAgo = (days: number) => Date.now() - days * 24 * 60 * 60 * 1000;

export const load: PageServerLoad = ({ locals }) => {
	if (!locals.user) redirect(302, '/auth/login');
	if (locals.user.role !== 'laboran') error(404, 'Halaman tidak ditemukan');

	//! Hardcoded, should be fetched from the database.
	const specimens: SpecimenDetail[] = [
		{
			id: '1',
			code: 'SW-7K3Q9D',
			period: 'awal',
			patientCode: 'P-0712A',
			nik: '9901011503940001',
			category: 'sewaktu',
			status: 'dikumpulkan',
			testMethod: 'TCM',
			collectedAt: minutesAgo(19.5 * 60),
			storage: 'suhu_ruangan',
			originFacility: 'Puskesmas Mangkubumi',
			examiningFacility: 'Puskesmas Cihideung'
		},
		{
			id: '2',
			code: 'PG-4M8T2X',
			period: 'bulan_2',
			patientCode: 'P-0711A',
			nik: '9901012208810002',
			category: 'pagi',
			status: 'proses_uji',
			testMethod: 'Mikroskopis',
			collectedAt: minutesAgo(8 * 60),
			storage: 'suhu_ruangan',
			originFacility: 'Puskesmas Mangkubumi',
			examiningFacility: 'Puskesmas Cihideung'
		},
		{
			id: '3',
			code: 'SW-9RHF6C',
			period: 'bulan_2',
			patientCode: 'P-0711A',
			nik: '9901012208810002',
			category: 'sewaktu',
			status: 'selesai',
			testMethod: 'Mikroskopis',
			collectedAt: minutesAgo(30 * 60),
			storage: 'suhu_ruangan',
			originFacility: 'Puskesmas Mangkubumi',
			examiningFacility: 'Puskesmas Cihideung',
			result: {
				examinedAt: minutesAgo(26 * 60),
				supervisor: 'dr. Contoh Dua',
				fileName: 'hasil_alat.pdf',
				approvedAt: minutesAgo(25 * 60)
			}
		},
		{
			id: '4',
			code: 'PG-3BNW5Y',
			period: 'awal',
			patientCode: 'P-0710B',
			nik: '9901020507990003',
			category: 'pagi',
			status: 'diuji',
			testMethod: 'TCM',
			collectedAt: minutesAgo(12 * 60),
			storage: 'suhu_ruangan',
			originFacility: 'Puskesmas Mangkubumi',
			examiningFacility: 'Puskesmas Cihideung'
		},
		{
			id: '5',
			code: 'SW-6CXD2V',
			period: 'awal',
			patientCode: 'P-0710B',
			nik: '9901020507990003',
			category: 'sewaktu',
			status: 'tidak_layak',
			testMethod: 'TCM',
			collectedAt: minutesAgo(26 * 60),
			storage: 'suhu_ruangan',
			originFacility: 'Puskesmas Mangkubumi',
			examiningFacility: 'Puskesmas Cihideung'
		},
		{
			id: '6',
			code: 'PG-7HQK4R',
			period: 'awal',
			patientCode: 'P-0711A',
			nik: '9901012208810002',
			category: 'pagi',
			status: 'selesai',
			testMethod: 'TCM',
			collectedAt: daysAgo(60),
			storage: 'suhu_ruangan',
			originFacility: 'Puskesmas Mangkubumi',
			examiningFacility: 'Puskesmas Cihideung',
			result: {
				examinedAt: daysAgo(60) + 3 * 60 * 60 * 1000,
				supervisor: 'dr. Contoh Dua',
				fileName: 'hasil_alat.pdf',
				approvedAt: daysAgo(60) + 4 * 60 * 60 * 1000
			}
		},
		{
			id: '7',
			code: 'SW-2MVD8J',
			period: 'awal',
			patientCode: 'P-0711A',
			nik: '9901012208810002',
			category: 'sewaktu',
			status: 'selesai',
			testMethod: 'TCM',
			collectedAt: daysAgo(60),
			storage: 'suhu_ruangan',
			originFacility: 'Puskesmas Mangkubumi',
			examiningFacility: 'Puskesmas Cihideung',
			result: {
				examinedAt: daysAgo(60) + 3 * 60 * 60 * 1000,
				supervisor: 'dr. Contoh Dua',
				fileName: 'hasil_alat.pdf',
				approvedAt: daysAgo(60) + 4 * 60 * 60 * 1000
			}
		}
	];

	return {
		specimens: specimens.toSorted((a, b) => b.collectedAt - a.collectedAt),
		//! Hardcoded, should be fetched from the database.
		labUnread: true
	};
};
