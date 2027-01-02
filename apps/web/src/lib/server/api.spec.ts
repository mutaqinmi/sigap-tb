import { afterEach, expect, it, vi } from 'vitest';
import type { Cookies } from '@sveltejs/kit';
import axios from 'axios';
import { requestApi } from './api.ts';
import { readApi } from '../queries/read.ts';
import { api } from '../api.ts';

vi.mock('$app/env/private', () => ({ API_URL: 'http://api:8000/api/v1/' }));
const cookies = (token: string) =>
	({ get: (key: string) => (key === 'access_token' ? token : 'unrelated') }) as Cookies;
afterEach(() => vi.restoreAllMocks());

it('isolates concurrent Axios sessions and omits the old token on login', async () => {
	const request = vi.spyOn(axios, 'request').mockResolvedValue({
		data: '{}',
		status: 200,
		headers: { 'set-cookie': ['access_token=new; HttpOnly'] }
	});
	const responses = await Promise.all([
		requestApi(cookies('one'), '/auth/me'),
		requestApi(cookies('two'), '/auth/me'),
		requestApi(cookies('old'), '/auth/login', 'POST', {}),
		requestApi(cookies('pending'), '/auth/confirm-user', 'POST', { is_companion: true })
	]);
	expect(request.mock.calls.map(([opts]) => opts.headers?.cookie as unknown)).toEqual([
		'access_token=one',
		'access_token=two',
		undefined,
		'access_token=pending'
	]);
	expect(request.mock.calls[0][0]).toMatchObject({
		url: 'http://api:8000/api/v1/auth/me',
		maxRedirects: 0
	});
	expect(responses.map((r) => r.headers.get('set-cookie'))).toEqual([
		null,
		null,
		'access_token=new; HttpOnly',
		'access_token=new; HttpOnly'
	]);
});
it('rejects invalid patient paths before sending credentials', async () => {
	const get = vi.spyOn(api, 'get');
	await expect(
		readApi(new AbortController().signal, '/api/v1/patients/{patient_id}', '', {
			patient_id: '../auth/me'
		})
	).rejects.toMatchObject({ status: 404 });
	expect(get).not.toHaveBeenCalled();
});

it('passes retry keys only for registration and agent chat', async () => {
	const request = vi
		.spyOn(axios, 'request')
		.mockResolvedValue({ data: '{}', status: 200, headers: {} });
	for (const path of ['/specimens/registration', '/agent/chat', '/users']) {
		await requestApi(cookies('abc'), path, 'POST', {}, 'retry-123');
	}
	expect(
		request.mock.calls.map(([options]) => options.headers?.['Idempotency-Key'] as unknown)
	).toEqual(['retry-123', 'retry-123', undefined]);
});

it.each(['image/png', 'application/pdf'])('relays private %s bytes unchanged', async (mime) => {
	const bytes = new Uint8Array([0, 137, 255, 13, 10]);
	vi.spyOn(axios, 'request').mockResolvedValue({
		data: bytes.buffer,
		status: 200,
		headers: { 'content-type': mime }
	});
	const response = await requestApi(cookies('user'), '/file');
	expect(response.headers.get('content-type')).toBe(mime);
	expect(response.headers.get('cache-control')).toBe('no-store');
	expect(new Uint8Array(await response.arrayBuffer())).toEqual(bytes);
});
