import type { SpecimenDetail } from '#lib/specimens.ts';
import { DUMMY_SPECIMENS, findSpecimen } from './specimens.ts';

// Newest first. Stands in for the scan log of today, kept in memory until the server restarts.
const scanned = [
	['P-0712A', 'sewaktu'],
	['P-0711A', 'sewaktu'],
	['P-0711A', 'pagi']
];

export const scannedToday = () =>
	scanned.map(([patient, category]) => ({ ...findSpecimen(patient, category)! }));

export const specimensOf = (patient: string) =>
	DUMMY_SPECIMENS.filter((item) => item.patientCode === patient);

export function recordScan(specimen: SpecimenDetail) {
	// Scanning a sample at the examining facility means it has arrived
	if (specimen.status === 'dikumpulkan' || specimen.status === 'dalam_perjalanan') {
		specimen.status = 'diterima';
		specimen.receivedAt = Date.now();
	}

	const index = scanned.findIndex(
		([patient, category]) => patient === specimen.patientCode && category === specimen.category
	);
	if (index >= 0) scanned.splice(index, 1);
	scanned.unshift([specimen.patientCode, specimen.category]);
}
