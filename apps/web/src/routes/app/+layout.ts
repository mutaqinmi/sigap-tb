import { redirect } from '@sveltejs/kit';
import type { LayoutLoad } from './$types';

// Client-side navigations between query-backed pages may reuse the server layout.
export const load: LayoutLoad = ({ data, url }) => {
	const home = '/app/' + data.user.role;
	if (url.pathname !== home && !url.pathname.startsWith(home + '/')) redirect(303, home);
	return data;
};
