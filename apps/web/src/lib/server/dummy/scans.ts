import type { SpecimenDetail } from '#lib/specimens.ts';
import { findByCode } from './specimens.ts';

// Newest first. Stands in for the scan log of today, kept in memory until the server restarts.
const scanned = ['SW-7K3Q9D', 'SW-9RHF6C', 'PG-4M8T2X'];

export const scannedToday = () => scanned.map((code) => ({ ...findByCode(code)! }));

export function recordScan(specimen: SpecimenDetail) {
	// Scanning a sample at the examining facility means it has arrived
	if (specimen.status === 'dikumpulkan' || specimen.status === 'dalam_perjalanan') {
		specimen.status = 'diterima';
		specimen.receivedAt = Date.now();
	}

	const index = scanned.indexOf(specimen.code);
	if (index >= 0) scanned.splice(index, 1);
	scanned.unshift(specimen.code);
}
