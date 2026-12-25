import { redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import { recordScan } from '#lib/server/dummy/scans.ts';
import { needsCheck, type SpecimenDetail } from '#lib/specimens.ts';

// Logs the scan and sends the laboran to the next step for this sample
export function openSpecimen(specimen: SpecimenDetail): never {
	recordScan(specimen);
	redirect(
		303,
		resolve(
			needsCheck(specimen.status)
				? '/(app)/sampel/[patient]/[category]/kelayakan'
				: '/(app)/sampel/[patient]/[category]',
			{ patient: specimen.patientCode, category: specimen.category }
		)
	);
}