<script lang="ts">
	import { ArrowLeft } from '@lucide/svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { fade } from 'svelte/transition';
	import { api } from '#lib/api.ts';
	import { useWrite } from '#lib/queries/mutations.ts';
	import { goto } from '$app/navigation';
	import { needsCheck } from '#lib/specimens.ts';
	import { createQuery } from '@tanstack/svelte-query';

	import { labRecord } from '#lib/queries/lab.ts';
	import LabWorkflow from '#lib/components/LabWorkflow.svelte';
	import QueryState from '#lib/components/QueryState.svelte';

	import { resolve } from '$app/paths';

	import Button from '#lib/components/Button.svelte';
	import ResultForm from '#lib/components/ResultForm.svelte';
	import SampleSummary from '#lib/components/SampleSummary.svelte';
	import type { SpecimenStatus } from '#lib/specimens.ts';
	import type { PageProps } from './$types';

	let { data, params }: PageProps = $props();
	const query = createQuery(() => labRecord(data.user, params.code));
	$effect(() => {
		const item = query.data?.item;
		if (!item || query.isError) return;
		if (needsCheck(item.status))
			void goto(resolve('/app/laboran/sampel/[code]/kelayakan', { code: params.code }), {
				replaceState: true
			});
		else if (item.status === 'selesai' && query.data?.report)
			void goto(resolve('/app/laboran/sampel/[code]/draf', { code: params.code }), {
				replaceState: true
			});
	});
	let entering = $state('');
	let failedUpload = $state('');
	const advance = useWrite(
		async (id: string) => {
			await api.post('/specimens/' + id + '/start-testing', {});
		},
		'specimens',
		'dashboard'
	);
	const green = 'border-primary/60 text-primary';
	const BADGES: Record<SpecimenStatus, [string, string]> = {
		dikumpulkan: ['Dikumpulkan', 'border-amber-400 text-amber-600'],
		dalam_perjalanan: ['Dalam Perjalanan', 'border-blue-400 text-blue-600'],
		diterima: ['Diterima', green],
		layak: ['Menunggu Pemeriksaan', 'border-amber-400 text-amber-600'],
		proses_uji: ['Proses Pemeriksaan', 'border-blue-400 text-blue-600'],
		diuji: ['Pemeriksaan Selesai', green],
		selesai: ['Hasil Keluar', green],
		tidak_layak: ['Tidak Layak', 'border-red-400 text-red-700']
	};

	const duration = $derived(prefersReducedMotion.current ? 0 : 250);
</script>

<svelte:head><title>Detail Sampel · Sigap-TB</title></svelte:head>

<div class="mx-auto flex min-h-[calc(100dvh-3rem)] max-w-md flex-col md:max-w-xl lg:max-w-2xl">
	<header class="relative flex h-11 items-center justify-center">
		<a
			href={resolve('/app/laboran/sampel')}
			aria-label="Kembali"
			class="absolute left-0 flex size-11 items-center justify-center text-primary"
		>
			<ArrowLeft size={22} />
		</a>
		<h1 class="text-xl font-semibold">Detail Sampel</h1>
	</header>

	{#if query.isError || !query.data}<QueryState {query} />{:else}
		{@const record = query.data}
		{@const item = record.item}

		{@const editing = item.status === 'diuji' && entering === item.id}
		{@const badge =
			BADGES[
				item.status === 'diuji' && !editing
					? 'proses_uji'
					: item.status === 'selesai' && record.report?.status !== 'final'
						? 'diuji'
						: item.status
			]}
		<div class="mt-2 mb-5 h-7" aria-live="polite">
			{#key badge[0]}
				<span
					in:fade={{ duration }}
					class={['inline-block rounded-full border px-3 py-1 text-xs font-semibold', badge[1]]}
				>
					{badge[0]}
				</span>
			{/key}
		</div>

		{#key item.id}
			{#if editing}
				<ResultForm
					{record}
					username={data.user.username}
					ondone={(failed) => {
						failedUpload = failed ? item.id : '';
						entering = '';
					}}
				/>
			{:else}
				<div class="space-y-4 pb-6">
					<SampleSummary {record} />
					{#if record.check.is_expired && item.status !== 'selesai'}
						<p class="text-sm text-red-700">Batas penyimpanan terlewati.</p>
					{/if}
					{#if advance.isError}<p role="alert" class="text-sm text-red-700">
							Perubahan gagal. Periksa status sampel dan coba lagi.
						</p>{/if}
					{#if failedUpload === item.id && !record.attachments.length}<p
							role="alert"
							class="text-sm text-red-700"
						>
							Hasil tersimpan. Unggah ulang lampiran PDF.
						</p>{/if}
					<LabWorkflow {record} />
				</div>
				{#if item.status === 'layak' || item.status === 'diuji'}
					<div class="pb-6">
						{#if item.status === 'diuji'}
							<Button onclick={() => (entering = item.id)}>Pemeriksaan Selesai</Button>
						{:else}
							<Button
								disabled={advance.isPending || record.check.is_expired}
								onclick={() => advance.mutate(item.id)}
							>
								Proses Pemeriksaan
							</Button>
						{/if}
					</div>
				{/if}
			{/if}
		{/key}
	{/if}
</div>
