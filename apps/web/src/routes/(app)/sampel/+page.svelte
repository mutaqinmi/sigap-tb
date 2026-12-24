<script lang="ts">
	import { ArrowLeft, ChevronRight, Plus, TestTube } from '@lucide/svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import Button from '#lib/components/Button.svelte';
	import Sheet from '#lib/components/Sheet.svelte';
	import { CATEGORIES, needsCheck, statusOf, type PatientSpecimens } from '#lib/specimens.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	let sheet = $state(false);
	let selected = $state<PatientSpecimens>();

	function open(patient: PatientSpecimens) {
		selected = patient;
		sheet = true;
	}
</script>

<svelte:head><title>Daftar Spesimen · Sigap-TB</title></svelte:head>

<header class="relative flex h-11 items-center justify-center">
	<a
		href={resolve('/(app)/[section]', { section: 'beranda' })}
		aria-label="Kembali"
		class="absolute left-0 flex size-11 items-center justify-center text-primary"
	>
		<ArrowLeft size={22} />
	</a>
	<h1 class="text-lg font-bold">Daftar Spesimen</h1>
</header>

<Button
	variant="outline"
	class="mt-4 lg:max-w-xs"
	onclick={() => goto(resolve('/(app)/sampel/baru'))}
>
	<Plus size={18} /> Ajukan Sampel Baru
</Button>

<ul class="mt-4 grid gap-4 lg:grid-cols-2">
	{#each data.patients as patient (patient.patientCode)}
		<li>
			<button
				type="button"
				onclick={() => open(patient)}
				class="flex w-full cursor-pointer items-center gap-3 rounded-card border-2 border-surface p-3 text-left hover:border-line"
			>
				<span
					class="flex size-12 shrink-0 items-center justify-center rounded-field bg-primary-soft text-primary"
				>
					<TestTube size={24} />
				</span>
				<span class="min-w-0 flex-1">
					<span class="block font-bold">{patient.patientCode}</span>
					{#each CATEGORIES as category (category.value)}
						{@const status = statusOf(patient.samples[category.value])}
						<span class="block text-xs">
							<span class="text-muted">{category.label}:</span>
							<span class={status.color}>{status.label}</span>
						</span>
					{/each}
				</span>
				<ChevronRight size={20} class="text-primary" />
			</button>
		</li>
	{:else}
		<li class="text-sm text-muted">Belum ada sampel.</li>
	{/each}
</ul>

<Sheet bind:open={sheet} label="Sampel pasien">
	{#if selected}
		<h2 class="font-bold">Sampel pasien {selected.patientCode}</h2>
		<ul class="mt-3 grid gap-2">
			{#each CATEGORIES as category (category.value)}
				{@const status = statusOf(selected.samples[category.value])}
				{@const specimen = selected.samples[category.value]}
				<li>
					{#if specimen}
						<a
							href={resolve(
								needsCheck(specimen.status)
									? '/(app)/sampel/[patient]/[category]/kelayakan'
									: '/(app)/sampel/[patient]/[category]',
								{ patient: selected.patientCode, category: category.value }
							)}
							class="flex items-center gap-3 rounded-field border border-line p-3 text-sm transition hover:border-primary hover:bg-primary-soft active:scale-[0.98]"
						>
							<span class="flex-1">
								<span class="block font-bold">{category.label}</span>
								<span class={status.color}>{status.label}</span>
							</span>
							<ChevronRight size={20} class="text-primary" />
						</a>
					{:else}
						<div class="rounded-field border border-dashed border-line p-3 text-sm">
							<span class="block font-bold">{category.label}</span>
							<span class={status.color}>{status.label}</span>
						</div>
					{/if}
				</li>
			{/each}
		</ul>
		<Button class="mt-4" onclick={() => (sheet = false)}>Tutup</Button>
	{/if}
</Sheet>