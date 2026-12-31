import { queryOptions } from '@tanstack/svelte-query';
import { api, type Schema } from '#lib/api.ts';
import { SPECIMEN_CODE } from '#lib/specimenCode.ts';

export function specimen(userId: string, code: string) {
	const label = code.trim().toUpperCase();
	return queryOptions({
		queryKey: ['specimens', userId, label],
		queryFn: async ({ signal }) => {
			if (!SPECIMEN_CODE.test(label)) throw new Error('ID QR tidak valid.');
			return (await api.get<Schema['SpecimenRead']>('/specimens/' + label, { signal })).data;
		}
	});
}
