import { error } from '@sveltejs/kit';
import {
	insightOf,
	patientDetail,
	periodKey,
	releasedResults
} from '#lib/server/dummy/patientRecords.ts';
import { requireStaff } from '#lib/server/staff.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ params, parent }) => {
	requireStaff((await parent()).user);
	const patient = patientDetail(params.code);
	// Newest first, so a period with two samples shows the latest examination
	const specimen = releasedResults(params.code).find(
		(item) => periodKey(item.period, item.evaluationMonth) === params.period
	);
	if (!patient || !specimen) error(404, 'Hasil belum tersedia');

	return {
		code: patient.code,
		result: {
			method: specimen.testMethod === 'TCM' ? 'Tes Cepat Molekuler (TCM)' : 'Mikroskopis',
			examinedAt: specimen.result.examinedAt,
			facility: specimen.examiningFacility,
			supervisor: specimen.result.supervisor,
			fileName: specimen.result.fileName
		},
		// The dummy summary belongs to the first examination
		insight: params.period === 'awal' ? insightOf(patient.code) : null
	};
};
