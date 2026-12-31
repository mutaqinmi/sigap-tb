import { error } from '@sveltejs/kit';
import { requestApi } from '#lib/server/api.ts';
import type { RequestHandler } from './$types';

export const POST: RequestHandler = async ({ request, url, cookies }) => {
	if (request.headers.get('origin') !== url.origin) error(403);
	if (request.headers.get('content-type')?.split(';')[0] !== 'application/json') error(415);
	const payload: unknown = await request.json().catch(() => error(400));
	return requestApi(cookies, '/auth/login', 'POST', payload);
};
