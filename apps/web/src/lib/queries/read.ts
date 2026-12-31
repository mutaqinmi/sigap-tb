import { api } from '#lib/api.ts';
import { error } from '@sveltejs/kit';
import type { paths } from '../api.generated';
type ReadPath = {
	[P in keyof paths]: paths[P]['get'] extends {
		responses: { 200: { content: { 'application/json': unknown } } };
	}
		? P
		: never;
}[keyof paths];
type Result<P extends ReadPath> = paths[P]['get'] extends {
	responses: { 200: { content: { 'application/json': infer T } } };
}
	? T
	: never;

export async function readApi<P extends ReadPath>(
	signal: AbortSignal,
	path: P,
	query = '',
	params: Record<string, string> = {}
): Promise<Result<P>> {
	const target = path.slice('/api/v1'.length).replace(/\{(\w+)\}/g, (_, key: string) => {
		const value = params[key];
		if (!value || !/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(value)) error(404);
		return value;
	});
	return (await api.get<Result<P>>(target + query, { signal })).data;
}

export async function allPages<T>(load: (query: string) => Promise<T[]>) {
	const rows: T[] = [];
	for (;;) {
		const batch = await load('?limit=100&offset=' + rows.length);
		rows.push(...batch);
		if (batch.length < 100) return rows;
	}
}
