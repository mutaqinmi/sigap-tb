import axios from 'axios';
import type { components } from './api.generated';

export type Schema = components['schemas'];
export const api = axios.create({ baseURL: '/api/v1', withCredentials: true });

api.interceptors.response.use(undefined, (cause: unknown) => {
	if (
		typeof window !== 'undefined' &&
		axios.isAxiosError(cause) &&
		cause.response?.status === 401 &&
		cause.config?.url !== '/auth/login'
	) {
		window.location.replace('/auth/login');
	}
	return Promise.reject(cause instanceof Error ? cause : new Error('Permintaan gagal.'));
});
