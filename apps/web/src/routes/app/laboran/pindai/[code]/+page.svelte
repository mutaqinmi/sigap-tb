<script lang="ts">
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import type { PageProps } from './$types';
	import { createQuery } from '@tanstack/svelte-query';
	import { specimen } from '#lib/queries/checkSpecimen.ts';
	import { needsCheck } from '#lib/specimens.ts';
	import QueryState from '#lib/components/QueryState.svelte';
	let { data, params }: PageProps = $props();
	const query = createQuery(() => specimen(data.user.id, params.code));
	$effect(() => {
		const item = query.data;
		if (!item || query.isError) return;
		void goto(
			resolve(
				item.examining_cluster_id !== data.user.cluster_id
					? '/app/laboran/sampel/[code]/status'
					: needsCheck(item.status)
						? '/app/laboran/sampel/[code]/kelayakan'
						: '/app/laboran/sampel/[code]',
				{ code: item.qr_code }
			),
			{ replaceState: true }
		);
	});
</script>

{#if query.isError || !query.data}<QueryState {query} />{/if}
