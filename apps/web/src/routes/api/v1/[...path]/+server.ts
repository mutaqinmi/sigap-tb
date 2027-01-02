import { error } from '@sveltejs/kit';
import { requestApi } from '#lib/server/api.ts';

import { SPECIMEN_CODE } from '#lib/specimenCode.ts';
import type { RequestHandler } from './$types';

const uuid = /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i;
const routes: Record<string, string[]> = {
	GET: [
		'users',
		'users/:id',
		'facilities',
		'sample-batches',
		'specimens',
		'specimens/:id/eligibility',
		'specimens/:id/qrcode',
		'specimens/:id/timeline',
		'test-results',
		'test-results/:id/attachments',
		'test-results/:id/attachments/:id',
		'clinic-sessions',
		'dashboard',
		'notifications',
		'patients',
		'patients/:id',
		'patients/:id/screenings',
		'reports',
		'reports/:id',
		'complaints',
		'complaints/:id',
		'agent/complaint-history',
		'schedules/me',
		'schedules/patients/:id',
		'reminders/me',
		'specimens/:id',
		'specimens/:code'
	],
	PUT: ['reports/:id'],
	POST: [
		'patients/:id/indicate',
		'users',
		'users/:id/reset-password',
		'agent/threads',
		'agent/threads/:id/close',
		'agent/chat',
		'agent/resume',
		'sample-batches/proposals',
		'sample-batches/:id/approval',
		'sample-batches/:id/dispatch',
		'specimens/registration',
		'specimens/:id/eligibility',
		'specimens/:id/recollection',
		'specimens/:id/start-testing',
		'test-results',
		'test-results/:id/attachments',
		'reports/drafts',
		'reports/:id/submit',
		'reports/:id/approval',
		'clinic-sessions',
		'auth/logout',
		'auth/confirm-user',
		'patients',
		'screenings',
		'complaints/:id/triage',
		'complaints/:id/decision',
		'medication-adherence/confirmations',
		'specimens/:id/receive'
	],
	PATCH: ['auth/password', 'notifications/:id']
};

const proxy: RequestHandler = async ({ request, cookies, params, url }) => {
	const parts = params.path.split('/');
	const allowed = routes[request.method]?.some((route) => {
		const pattern = route.split('/');
		return (
			pattern.length === parts.length &&
			pattern.every((key, i) =>
				key === ':id'
					? uuid.test(parts[i])
					: key === ':code'
						? SPECIMEN_CODE.test(parts[i])
						: key === parts[i]
			)
		);
	});
	if (!allowed) error(404);
	let body: unknown;
	if (request.method !== 'GET') {
		if (request.headers.get('origin') !== url.origin) error(403);
		if (request.body && /^test-results\/[^/]+\/attachments$/.test(params.path)) {
			const form = await request.formData();
			const file = form.get('file');
			if (
				!(file instanceof File) ||
				file.type !== 'application/pdf' ||
				file.size > 10 * 1024 * 1024
			)
				error(400);
			body = new FormData();
			(body as FormData).append('file', file, 'result.pdf');
		} else if (request.body) {
			if (request.headers.get('content-type')?.split(';')[0] !== 'application/json') error(415);
			body = await request.json().catch(() => error(400));
		}
	}
	const response = await requestApi(
		cookies,
		'/' + params.path + url.search,
		request.method,
		body,
		request.headers.get('idempotency-key')
	);
	if (
		(params.path === 'auth/logout' && (response.ok || response.status === 401)) ||
		(params.path === 'auth/password' && response.ok)
	) {
		cookies.delete('access_token', { path: '/' });
		cookies.delete('demo_session', { path: '/' });
		cookies.delete('demo_companion', { path: '/' });
	}
	return response;
};
export { proxy as GET, proxy as POST, proxy as PUT, proxy as PATCH };
