import { queryOptions } from '@tanstack/svelte-query';
import type { SessionUser } from '#lib/roles.ts';
import { error } from '@sveltejs/kit';
import { readApi } from './read.ts';

export function report(user: SessionUser, params: { code: string; period: string }) {
	return queryOptions({
		queryKey: ['reports', user.id, params.code, params.period],
		queryFn: async ({ signal }) => {
			const report = await readApi(signal, '/api/v1/reports/{report_id}', '', {
				report_id: params.period
			});
			if (report.patient_id !== params.code || !['submitted', 'final'].includes(report.status))
				error(404);
			return {
				code: params.code,
				method: report.method,
				date: report.exam_date,
				report,
				content: report.final_content ?? report.edited_content ?? report.ai_draft
			};
		}
	});
}
