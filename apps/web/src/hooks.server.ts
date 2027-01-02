import type { Role } from '#lib/roles.ts';
import type { Schema } from '#lib/api.ts';
import { requestApi } from '#lib/server/api.ts';
import { error, redirect } from '@sveltejs/kit';
import type { Handle } from '@sveltejs/kit/hooks';

const home: Record<Role, string> = {
	programer: '/app/programer',
	laboran: '/app/laboran',
	pasien: '/app/pasien'
};
function supported(role: string): role is Role {
	return Object.hasOwn(home, role);
}

export const handle: Handle = async ({ event, resolve }) => {
	event.locals.user = null;
	const {
		cookies,
		url: { pathname: path }
	} = event;
	const inside = (prefix: string) => path === prefix || path.startsWith(prefix + '/');
	if (inside('/api/v1')) return resolve(event);
	if (cookies.get('access_token')) {
		const res = await requestApi(cookies, '/auth/me');
		if (res.status === 401) cookies.delete('access_token', { path: '/' });
		else if (!res.ok) error(res.status, 'Sesi gagal diperiksa.');
		else {
			const { user } = (await res.json()) as Schema['MeResponse'];
			if (!supported(user.role)) {
				cookies.delete('access_token', { path: '/' });
				error(403, 'Peran ini belum tersedia di aplikasi web.');
			}
			event.locals.user = { ...user, role: user.role };
		}
	}
	const user = event.locals.user;
	const confirmation = '/auth/konfirmasi-pengguna';
	if (user?.must_change_password) {
		if (path !== '/auth/password') redirect(303, '/auth/password');
	} else if (user?.role === 'pasien' && user.is_companion == null) {
		if (path !== confirmation) redirect(303, confirmation);
	} else if (path === confirmation) {
		redirect(303, user ? home[user.role] : '/auth/login');
	} else if (path === '/auth/password') {
		if (!user) redirect(303, '/auth/login');
		if (user.is_companion) redirect(303, home[user.role]);
	} else if (inside('/app')) {
		if (!user) redirect(303, '/auth/login');
		if (!inside(home[user.role])) redirect(303, home[user.role]);
	} else if (inside('/auth') && user) redirect(303, home[user.role]);
	return resolve(event);
};
