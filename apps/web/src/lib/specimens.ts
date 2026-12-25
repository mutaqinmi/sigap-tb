export type SpecimenCategory = 'pagi' | 'sewaktu';

export type SpecimenStatus =
	| 'dikumpulkan'
	| 'dalam_perjalanan'
	| 'diterima'
	| 'layak'
	| 'tidak_layak'
	| 'proses_uji' // UI only for now, the backend has no matching status
	| 'diuji'
	| 'selesai';

export type Specimen = {
	id: string;
	patientCode: string;
	category: SpecimenCategory;
	status: SpecimenStatus;
};

export type PatientSpecimens = {
	patientCode: string;
	samples: Partial<Record<SpecimenCategory, Specimen>>;
};

export const CATEGORIES: { value: SpecimenCategory; label: string }[] = [
	{ value: 'pagi', label: 'Sampel Pagi' },
	{ value: 'sewaktu', label: 'Sampel Sewaktu' }
];

const waiting = { label: 'Menunggu Pemeriksaan', color: 'text-amber-700' };

const STATUS: Record<SpecimenStatus, { label: string; color: string }> = {
	dikumpulkan: waiting,
	dalam_perjalanan: waiting,
	diterima: waiting,
	layak: waiting,
	tidak_layak: { label: 'Tidak Layak', color: 'text-red-700' },
	proses_uji: { label: 'Proses Uji', color: 'text-indigo-600' },
	diuji: { label: 'Pemeriksaan Selesai', color: 'text-primary' },
	selesai: { label: 'Hasil Keluar', color: 'text-primary' }
};

export const statusOf = (specimen?: Specimen) =>
	specimen ? STATUS[specimen.status] : { label: 'Belum diambil', color: 'text-muted' };

// The API returns one row per specimen, the list shows one card per patient
export function groupByPatient(specimens: Specimen[]): PatientSpecimens[] {
	const patients: Record<string, PatientSpecimens> = {};
	for (const specimen of specimens) {
		const { patientCode, category } = specimen;
		patients[patientCode] ??= { patientCode, samples: {} };
		patients[patientCode].samples[category] = specimen;
	}
	return Object.values(patients);
}