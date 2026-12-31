<script lang="ts">
	import { ChevronRight, ListFilter } from '@lucide/svelte';
	import { flip } from 'svelte/animate';
	import { prefersReducedMotion } from 'svelte/motion';
	import { fade } from 'svelte/transition';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import Button from '#lib/components/Button.svelte';
	import Sheet from '#lib/components/Sheet.svelte';
	import SpecimenPot from '#lib/components/SpecimenPot.svelte';
	import { CATEGORIES, needsCheck, periodLabel, statusOf } from '#lib/specimens.ts';
	import TitleHeader from '#lib/components/TitleHeader.svelte';
	import type { PageProps } from './$types';

	import { createQuery } from '@tanstack/svelte-query';
	import QueryState from '#lib/components/QueryState.svelte';
	import { labList } from '#lib/queries/lab.ts';
	let { data: route }: PageProps = $props();
	const query = createQuery(() => labList(route.user));
	const data = $derived(query.data!);
	type LabItem = (typeof data.specimens)[number];

	// The tab lives in the address so it survives going back from a sample
	const report = $derived(page.url.searchParams.get('tab') === 'laporan');

	let sheet = $state(false);
	let category = $state('');
	let status = $state('');

	// Reports only hold finished samples, so there is no status filter on that tab
	const items = $derived(
		data.specimens.filter(
			(item) =>
				(!category || item.category === category) &&
				(report ? item.published : !status || statusOf(item).label === status)
		)
	);
	const statuses = $derived([...new Set(data.specimens.map((item) => statusOf(item).label))]);
	const active = $derived(Number(Boolean(category)) + Number(Boolean(status) && !report));
	const duration = $derived(prefersReducedMotion.current ? 0 : 250);

	const date = new Intl.DateTimeFormat('id-ID', { dateStyle: 'long', timeZone: 'Asia/Jakarta' });

	const categoryOf = (item: LabItem) =>
		CATEGORIES.find((option) => option.value === item.category)?.label ?? 'Spesimen';

	const hrefOf = (item: LabItem) =>
		resolve(
			needsCheck(item.status)
				? '/app/laboran/sampel/[code]/kelayakan'
				: '/app/laboran/sampel/[code]',
			{ code: item.code }
		);

	const tabs = $derived([
		{ label: 'Daftar Sampel', href: resolve('/app/laboran/riwayat'), current: !report },
		{
			label: 'Laporan Hasil',
			href: `${resolve('/app/laboran/riwayat')}?tab=laporan`,
			current: report
		}
	]);
</script>

<svelte:head><title>Riwayat Lab · Sigap-TB</title></svelte:head>
{#if query.isError || !query.data}<QueryState {query} />{:else}
	<div class="mx-auto max-w-md md:max-w-2xl lg:max-w-4xl">
		<TitleHeader title="Riwayat Lab" hasUnread={data.labUnread} />

		<nav class="relative mt-3 grid grid-cols-2" aria-label="Jenis riwayat">
			{#each tabs as tab (tab.label)}
				<!-- eslint-disable svelte/no-navigation-without-resolve -- built with resolve() above -->
				<a
					href={tab.href}
					data-sveltekit-replacestate
					data-sveltekit-noscroll
					data-sveltekit-keepfocus
					aria-current={tab.current ? 'page' : undefined}
					class={[
						'flex h-11 items-center justify-center text-sm font-semibold transition-colors',
						tab.current && 'text-primary'
					]}
				>
					{tab.label}
				</a>
				<!-- eslint-enable svelte/no-navigation-without-resolve -->
			{/each}
			<span
				class={[
					'absolute bottom-0 left-0 h-0.5 w-1/2 bg-primary transition-transform duration-300 motion-reduce:transition-none',
					report && 'translate-x-full'
				]}
			></span>
		</nav>

		<button
			type="button"
			onclick={() => (sheet = true)}
			class="mt-5 flex h-9 cursor-pointer items-center gap-1.5 rounded-lg border border-line px-3 text-sm font-semibold text-primary transition hover:border-primary active:scale-95"
		>
			<ListFilter size={18} />
			Filter{active ? ` (${active})` : ''}
		</button>

		{#key report}
			<ul class="mt-4 grid gap-4 md:grid-cols-2" in:fade={{ duration }}>
				{#each items as item (item.id)}
					<li animate:flip={{ duration }} in:fade={{ duration }}>
						<a
							href={hrefOf(item)}
							class="flex items-center gap-3 rounded-[10px] border-2 border-[#e8e8e8] p-3.5 transition hover:border-primary active:scale-[0.98]"
						>
							<span
								class="flex size-12 shrink-0 items-center justify-center rounded-lg bg-[#f6fbfd]"
							>
								<SpecimenPot class="size-11" />
							</span>
							<span class="min-w-0 flex-1">
								<span class="block text-sm font-semibold">{item.patientCode}</span>
								<span class="block text-sm text-muted">
									{date.format(item.collectedAt)} · {item.testMethod}
								</span>
								<span class="block text-xs font-medium text-muted">
									{categoryOf(item)} · {periodLabel(item)}
								</span>
								<span class={['block text-xs', statusOf(item).color]}>{statusOf(item).label}</span>
							</span>
							<ChevronRight size={20} class="shrink-0 text-primary" />
						</a>
					</li>
				{:else}
					<li class="col-span-full py-10 text-center text-sm text-muted">
						Tidak ada sampel yang cocok.
					</li>
				{/each}
			</ul>
		{/key}
	</div>

	{#snippet chip(label: string, selected: boolean, choose: () => void)}
		<button
			type="button"
			aria-pressed={selected}
			onclick={choose}
			class={[
				'min-h-11 cursor-pointer rounded-full border px-4 text-sm transition active:scale-95',
				selected ? 'border-primary bg-primary-soft font-semibold text-primary' : 'border-line'
			]}
		>
			{label}
		</button>
	{/snippet}

	<Sheet bind:open={sheet} label="Filter riwayat">
		<h2 class="text-lg font-bold">Filter</h2>

		<p class="mt-3 mb-2 text-sm font-semibold">Kategori sampel</p>
		<div class="flex flex-wrap gap-2">
			{@render chip('Semua', !category, () => (category = ''))}
			{#each CATEGORIES as option (option.value)}
				{@render chip(option.label, category === option.value, () => (category = option.value))}
			{/each}
		</div>

		{#if !report}
			<p class="mt-4 mb-2 text-sm font-semibold">Status</p>
			<div class="flex flex-wrap gap-2">
				{@render chip('Semua', !status, () => (status = ''))}
				{#each statuses as option (option)}
					{@render chip(option, status === option, () => (status = option))}
				{/each}
			</div>
		{/if}

		<Button class="mt-5" onclick={() => (sheet = false)}>Terapkan</Button>
		<Button
			type="button"
			variant="outline"
			class="mt-3"
			onclick={() => {
				category = status = '';
			}}
		>
			Reset
		</Button>
	</Sheet>
{/if}
