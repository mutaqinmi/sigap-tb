import type { Specimen } from '#lib/specimens.ts';

// Synthetic data only
export const DUMMY_SPECIMENS: Specimen[] = [
	{ id: '1', patientCode: 'P-0712A', category: 'sewaktu', status: 'dikumpulkan' },
	{ id: '2', patientCode: 'P-0711A', category: 'pagi', status: 'proses_uji' },
	{ id: '3', patientCode: 'P-0711A', category: 'sewaktu', status: 'selesai' },
	{ id: '4', patientCode: 'P-0710B', category: 'pagi', status: 'diuji' },
	{ id: '5', patientCode: 'P-0710B', category: 'sewaktu', status: 'tidak_layak' }
];