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
	import { api, type Schema } from '#lib/api.ts';
	import { useWrite } from '#lib/queries/mutations.ts';
	import Button from '#lib/components/Button.svelte';
	let reason = $state('');
	const review = useWrite(
		async (decision: 'approve' | 'reject') => {
			await api.post('/reports/' + data.report.id + '/approval', {
				expected_version: data.report.version,
				decision,
				reason: decision === 'reject' ? reason.trim() : null,
				final_content: decision === 'approve' ? data.content : null
			} satisfies Schema['ReportApproval']);
		},
		'reports',
		'patients',
		'specimens',
		'dashboard'
	);
</script>

<svelte:head><title>Hasil Pemeriksaan · Sigap-TB</title></svelte:head>
{#if review.isSuccess && review.variables === 'reject'}<a
		href={resolve('/app/programer/pasien/[code]', { code: params.code })}
		class="text-primary"
	>
		Laporan dikembalikan · Kembali ke pasien
	</a>
{:else if query.isError || !query.data}<QueryState {query} />{:else}
	<div class="mx-auto max-w-md space-y-4 md:max-w-xl lg:max-w-2xl">
		<PageHeader
			title="Hasil Pemeriksaan"
			back={resolve('/app/programer/pasien/[code]', { code: data.code })}
		/>
		<Panel title={data.method + ' · ' + data.date}>
			<p class="break-words whitespace-pre-wrap">{data.content ?? 'Hasil belum tersedia.'}</p>
		</Panel>
		{#if data.report.status === 'submitted'}
			<Button disabled={review.isPending || !data.content} onclick={() => review.mutate('approve')}>
				Sahkan hasil
			</Button>
			<label class="block text-sm">
				Alasan pengembalian<textarea
					class="mt-2 w-full rounded-field border border-line p-3"
					bind:value={reason}></textarea>
			</label>
			<Button
				variant="outline"
				disabled={review.isPending || !reason.trim()}
				onclick={() => review.mutate('reject')}
			>
				Kembalikan ke Laboran
			</Button>
			{#if review.isError}<p role="alert">
					Tinjauan gagal. Periksa penugasan dan versi laporan.
				</p>{/if}
		{/if}
	</div>
{/if}
