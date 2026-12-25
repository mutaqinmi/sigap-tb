<script lang="ts">
	import { ArrowLeft } from '@lucide/svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { fade, slide } from 'svelte/transition';
	import { enhance } from '$app/forms';
	import { resolve } from '$app/paths';
	import Button from '#lib/components/Button.svelte';
	import ResultForm from '#lib/components/ResultForm.svelte';
	import SampleSummary from '#lib/components/SampleSummary.svelte';
	import type { SpecimenStatus } from '#lib/specimens.ts';
	import type { PageProps } from './$types';

	let { data, form }: PageProps = $props();

	let pending = $state(false);

	const green = 'border-primary/60 text-primary';
	const BADGES: Partial<Record<SpecimenStatus, [string, string]>> = {
		layak: ['Menunggu Pemeriksaan', 'border-amber-400 text-amber-600'],
		proses_uji: ['Proses Pemeriksaan', 'border-blue-400 text-blue-600'],
		diuji: ['Pemeriksaan Selesai', green],
		selesai: ['Hasil Keluar', green],
		tidak_layak: ['Tidak Layak', 'border-red-400 text-red-700']
	};

	const badge = $derived(BADGES[data.specimen.status]!);
	const next = $derived(
		data.specimen.status === 'layak'
			? { action: '?/process', label: 'Proses Pemeriksaan' }
			: data.specimen.status === 'proses_uji'
				? { action: '?/finish', label: 'Pemeriksaan Selesai' }
				: null
	);
	const duration = $derived(prefersReducedMotion.current ? 0 : 250);
</script>

<svelte:head><title>Detail Sampel · Sigap-TB</title></svelte:head>

<div class="mx-auto max-w-md">
	<header class="relative flex h-11 items-center justify-center">
		<a
			href={resolve('/(app)/sampel')}
			aria-label="Kembali"
			class="absolute left-0 flex size-11 items-center justify-center text-primary"
		>
			<ArrowLeft size={22} />
		</a>
		<h1 class="text-xl font-semibold">Detail Sampel</h1>
	</header>

	<div class="mt-2 mb-5 h-7" aria-live="polite">
		{#key data.specimen.status}
			<span
				in:fade={{ duration }}
				class={['inline-block rounded-full border px-3 py-1 text-xs font-semibold', badge[1]]}
			>
				{badge[0]}
			</span>
		{/key}
	</div>

	{#if form && 'saved' in form}
		<p
			role="status"
			in:slide={{ duration }}
			class="mb-4 rounded-field bg-primary-soft p-3 text-sm font-semibold text-primary"
		>
			Hasil pemeriksaan tersimpan.
		</p>
	{/if}

	{#if data.specimen.status === 'diuji'}
		<ResultForm
			patientCode={data.specimen.patientCode}
			supervisors={data.supervisors}
			defaults={data.examDefaults}
			message={form && 'message' in form ? form.message : undefined}
		/>
	{:else}
		<SampleSummary specimen={data.specimen} />
	{/if}

	{#if data.specimen.status !== 'diuji' && form && 'message' in form}
		<p role="alert" class="mt-4 text-sm text-red-700">{form.message}</p>
	{/if}

	{#if next}
		<form
			method="POST"
			action={next.action}
			class="mt-5"
			use:enhance={() => {
				pending = true;
				return async ({ update }) => {
					await update();
					pending = false;
				};
			}}
		>
			<Button type="submit" disabled={pending}>{next.label}</Button>
		</form>
	{/if}
</div>