import { error, redirect } from '@sveltejs/kit';
import { groupByPatient, type Specimen } from '#lib/specimens.ts';
import type { PageServerLoad } from './$types';

//! Hardcoded, should be fetched from the database.
const specimens: Specimen[] = [
	{
		id: '1',
		code: 'SW-7K3Q9D',
		period: 'awal',
		patientCode: 'P-0712A',
		nik: '9901011503940001',
		category: 'sewaktu',
		status: 'dikumpulkan'
	},
	{
		id: '2',
		code: 'PG-4M8T2X',
		period: 'bulan_2',
		patientCode: 'P-0711A',
		nik: '9901012208810002',
		category: 'pagi',
		status: 'proses_uji'
	},
	{
		id: '3',
		code: 'SW-9RHF6C',
		period: 'bulan_2',
		patientCode: 'P-0711A',
		nik: '9901012208810002',
		category: 'sewaktu',
		status: 'selesai'
	},
	{
		id: '4',
		code: 'PG-3BNW5Y',
		period: 'awal',
		patientCode: 'P-0710B',
		nik: '9901020507990003',
		category: 'pagi',
		status: 'diuji'
	},
	{
		id: '5',
		code: 'SW-6CXD2V',
		period: 'awal',
		patientCode: 'P-0710B',
		nik: '9901020507990003',
		category: 'sewaktu',
		status: 'tidak_layak'
	},
	{
		id: '6',
		code: 'PG-7HQK4R',
		period: 'awal',
		patientCode: 'P-0711A',
		nik: '9901012208810002',
		category: 'pagi',
		status: 'selesai'
	},
	{
		id: '7',
		code: 'SW-2MVD8J',
		period: 'awal',
		patientCode: 'P-0711A',
		nik: '9901012208810002',
		category: 'sewaktu',
		status: 'selesai'
	}
];

//! Hardcoded, should be fetched from the database.
const patientNames: Record<string, string> = {
	'P-0712A': 'Rani Contoh',
	'P-0711A': 'Dimas Contoh',
	'P-0710B': 'Siti Contoh'
};

export const load: PageServerLoad = ({ locals }) => {
	if (!locals.user) redirect(302, '/auth/login');
	if (locals.user.role !== 'laboran') error(404, 'Halaman tidak ditemukan');

	const groups = groupByPatient(specimens);

	return {
		patients: groups.map((group) => ({ ...group, name: patientNames[group.patientCode] })),
		//! Hardcoded, should be fetched from the database.
		labUnread: true
	};
};
