<script lang="ts">
	import { createQuery } from '@tanstack/svelte-query';
	import { resolve } from '$app/paths';
	import { labRecord } from '#lib/queries/lab.ts';
	import LabWorkflow from '#lib/components/LabWorkflow.svelte';
	import QueryState from '#lib/components/QueryState.svelte';
	import PageHeader from '#lib/components/staff/PageHeader.svelte';
	import Panel from '#lib/components/patient/Panel.svelte';
	import type { PageProps } from './$types';
	let { data, params }: PageProps = $props();
	const query = createQuery(() => labRecord(data.user, params.code));
	const events: Record<string, string> = {
		collected: 'Spesimen dikumpulkan',
		dispatched: 'Spesimen dikirim',
		received: 'Spesimen diterima',
		eligibility_checked: 'Kelayakan diperiksa',
		recollection_requested: 'Pengambilan ulang diajukan',
		testing_started: 'Pemeriksaan dimulai',
		result_recorded: 'Hasil dicatat'
	};
	const stamp = (value: string) =>
		new Date(value).toLocaleString('id-ID', {
			dateStyle: 'medium',
			timeStyle: 'short',
			timeZone: 'Asia/Jakarta'
		}) + ' WIB';
</script>

<svelte:head><title>Detail Spesimen · Sigap-TB</title></svelte:head>
<div class="mx-auto max-w-xl space-y-4 pb-14">
	<PageHeader title="Detail Spesimen" back={resolve('/app/laboran/sampel')} />
	{#if query.isError || !query.data}<QueryState {query} />{:else}
		{@const item = query.data.item}
		<Panel title={item.qr_code}>
			<div class="grid gap-2 text-sm">
				<p>
					Pasien {query.data.patientCode} · {item.category ?? '—'} · {item.test_method?.toUpperCase() ??
						'—'}
				</p>
				<p class="font-semibold text-primary">{item.status.replaceAll('_', ' ')}</p>
				<p>Diambil {stamp(item.collected_at)}</p>
				{#if item.storage_deadline_at}<p>
						Batas penyimpanan {stamp(item.storage_deadline_at)}
					</p>{/if}
				{#if query.data.check.is_expired && item.status !== 'selesai'}<p class="text-red-700">
						Batas penyimpanan terlewati.
					</p>{/if}
				{#if item.notes}<p>{item.notes}</p>{/if}
			</div>
		</Panel>
		{#key item.id}<LabWorkflow record={query.data} />{/key}
		<Panel title="Riwayat spesimen">
			<ul class="divide-y divide-line">
				{#each query.data.timeline as event, index (index)}<li class="py-2 text-sm">
						<p>{events[event.action] ?? event.action.replaceAll('_', ' ')}</p>
						<p class="text-xs text-muted">{stamp(event.created_at)}</p>
					</li>{:else}<li>Belum ada riwayat.</li>{/each}
			</ul>
		</Panel>
	{/if}
</div>
