<script lang="ts">
	import { resolve } from '$app/paths';
	import Panel from '#lib/components/patient/Panel.svelte';
	import PageHeader from '#lib/components/staff/PageHeader.svelte';
	import type { PageProps } from './$types';
	import { createQuery } from '@tanstack/svelte-query';
	import QueryState from '#lib/components/QueryState.svelte';
	import { report } from '#lib/queries/report.ts';
	let { data: route, params }: PageProps = $props();
	const query = createQuery(() => report(route.user, params));
	const data = $derived(query.data!);
</script>

<svelte:head><title>Hasil Pemeriksaan · Sigap-TB</title></svelte:head>
{#if query.isError || !query.data}<QueryState {query} />{:else}
	<div class="mx-auto max-w-md space-y-4 md:max-w-xl lg:max-w-2xl">
		<PageHeader
			title="Hasil Pemeriksaan"
			back={resolve('/app/programer/pasien/[code]', { code: data.code })}
		/>
		<Panel title={data.method + ' · ' + data.date}>
			<p class="break-words whitespace-pre-wrap">{data.content ?? 'Hasil belum tersedia.'}</p>
		</Panel>
	</div>
{/if}
