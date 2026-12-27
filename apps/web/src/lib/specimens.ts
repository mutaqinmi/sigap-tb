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

// Same values as the backend storage_method
export type StorageMethod = 'suhu_ruangan' | 'refrigerator';

// Choices as drawn in the design, the backend enums still differ
const options = (...labels: string[]) =>
	labels.map((label) => ({ value: label.toLowerCase(), label }));

export const MTB_OPTIONS = options(
	'Terdeteksi',
	'Tidak Terdeteksi',
	'Invalid',
	'Error',
	'No Result'
);

export const QUANTITY_OPTIONS = options('Trace', 'Sangat Rendah', 'Rendah', 'Sedang', 'Tinggi');

export const RIFAMPICIN_OPTIONS = options('Sensitif', 'Resisten', 'Indeterminate');

export const RESULT_FILE = { types: ['application/pdf', 'image/png', 'image/jpeg'], maxMb: 5 };

export type LabResult = {
	examinedAt: number;
	supervisor: string;
	mtb: string;
	quantity?: string;
	rifampicin?: string;
	fileName?: string;
	notes?: string;
	// Set when the laboran signs the draft and sends it to the reviewer
	approvedAt?: number;
};

export type SpecimenDetail = Specimen & {
	// Printed on the pot and stored in its QR
	code: string;
	testMethod: 'TCM' | 'Mikroskopis';
	collectedAt: number;
	storage: StorageMethod;
	originFacility: string;
	examiningFacility: string;
	notes?: string;
	rejectionReason?: string;
	result?: LabResult;
	// Moments shown on the status timeline
	receivedAt?: number;
	startedAt?: number;
};

export const STORAGE: Record<StorageMethod, { label: string; hours: number }> = {
	suhu_ruangan: { label: 'Disimpan di suhu ruang', hours: 24 },
	refrigerator: { label: 'Disimpan di refrigerator', hours: 7 * 24 }
};

export const deadlineOf = (specimen: SpecimenDetail) =>
	specimen.collectedAt + STORAGE[specimen.storage].hours * 60 * 60 * 1000;

export const ELIGIBILITY_CHECKS = [
	'Wadah utuh',
	'Label cocok',
	'Volume cukup',
	'Sisa waktu dan suhu sesuai SOP'
];

// Statuses that still have to pass the eligibility check
export const needsCheck = (status: SpecimenStatus) =>
	status === 'dikumpulkan' || status === 'dalam_perjalanan' || status === 'diterima';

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

export const statusOf = (specimen: Specimen) => STATUS[specimen.status];
