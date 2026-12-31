import { error } from '@sveltejs/kit';
import { requestApi } from '#lib/server/api.ts';
import { endSession } from '#lib/server/dummy/session.ts';
import { SPECIMEN_CODE } from '#lib/specimenCode.ts';
import type { RequestHandler } from './$types';

const uuid = /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i;
const routes: Record<string, string[]> = {
	GET: [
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
		'schedules/me',
		'schedules/patients/:id',
		'reminders/me',
		'specimens/:id',
		'specimens/:code'
	],
	POST: [
		'clinic-sessions',
		'auth/logout',
		'patients',
		'screenings',
		'complaints/:id/triage',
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
		if (request.body) {
			if (request.headers.get('content-type')?.split(';')[0] !== 'application/json') error(415);
			body = await request.json().catch(() => error(400));
		}
	}
	const response = await requestApi(cookies, '/' + params.path + url.search, request.method, body);
	if (
		(params.path === 'auth/logout' && (response.ok || response.status === 401)) ||
		(params.path === 'auth/password' && response.ok)
	) {
		cookies.delete('access_token', { path: '/' });
		endSession(cookies);
	}
	return response;
};
export { proxy as GET, proxy as POST, proxy as PATCH };
