import type { LayoutServerLoad } from './$types';

export const load: LayoutServerLoad = () => {
	//! Hardcoded, should be fetched from the database.
	return { companion: false };
};
