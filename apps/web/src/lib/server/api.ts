import { API_URL } from '$app/env/private';
import { error, type Cookies } from '@sveltejs/kit';
import axios from 'axios';

const base =
	(API_URL || 'http://localhost:8000').replace(/\/+$/, '').replace(/\/api\/v1$/, '') + '/api/v1';

// Only the session cookie belongs to FastAPI. Never put credentials on shared Axios defaults.
export async function requestApi(
	cookies: Cookies,
	path: string,
	method = 'GET',
	body?: unknown,
	key?: string | null
) {
	const token = cookies.get('access_token');
	const headers: Record<string, string> =
		token && path !== '/auth/login' ? { cookie: 'access_token=' + encodeURIComponent(token) } : {};
	if (key && (path === '/agent/chat' || path === '/specimens/registration'))
		headers['Idempotency-Key'] = key;
	const response = await axios
		.request<ArrayBuffer>({
			url: base + path,
			method,
			headers,
			data: body,
			timeout: path === '/agent/chat' ? 45000 : 15000,
			maxRedirects: 0,
			responseType: 'arraybuffer',
			validateStatus: () => true
		})
		.catch(() => error(503, 'Layanan tidak tersedia.'));
	if (response.status >= 300 && response.status < 400) error(502);
	const mime = response.headers['content-type'];
	const binary = mime === 'image/png' || mime === 'application/pdf';
	const outgoing = new Headers({
		'content-type': binary ? mime : 'application/json',
		'cache-control': 'no-store'
	});
	if (mime === 'application/pdf')
		outgoing.set('content-disposition', 'attachment; filename="hasil.pdf"');
	if ((path === '/auth/login' || path === '/auth/confirm-user') && response.status === 200) {
		const cookie = response.headers['set-cookie']?.find((value) =>
			value.startsWith('access_token=')
		);
		if (!cookie) error(502);
		outgoing.set('set-cookie', cookie);
	}
	return new Response(response.status === 204 ? null : response.data, {
		status: response.status,
		headers: outgoing
	});
}
