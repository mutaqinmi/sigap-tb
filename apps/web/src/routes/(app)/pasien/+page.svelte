<script lang="ts">
	import { ChevronRight, Plus, Search } from '@lucide/svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import StaffHeader from '#lib/components/staff/StaffHeader.svelte';
	import Tabs from '#lib/components/staff/Tabs.svelte';
	import type { PageProps } from './$types';

	const TABS = [
		{ value: 'terduga', label: 'Terduga' },
		{ value: 'terindikasi', label: 'Terindikasi' }
	];
	const FIRST = 5;

	let { data }: PageProps = $props();

	let tab = $state(page.url.searchParams.get('tab') === 'terindikasi' ? 'terindikasi' : 'terduga');
	// The search text can be a NIK, so it never goes into the address
	let search = $state('');
	let all = $state(false);

	const label = $derived(TABS.find((item) => item.value === tab)?.label);
	const inTab = $derived(data.patients.filter((item) => item.stage === tab));
	const found = $derived.by(() => {
		const text = search.trim().toLowerCase();
		if (!text) return inTab;
		return inTab.filter((item) =>
			[item.name, item.nik, item.code].some((value) => value.toLowerCase().includes(text))
		);
	});
	const visible = $derived(all ? found : found.slice(0, FIRST));

	// Coming back from a detail page opens the same tab again
	function changed(next: string) {
		all = false;
		const query = next === 'terduga' ? '' : `?tab=${next}`;
		// eslint-disable-next-line svelte/no-navigation-without-resolve -- the path comes from resolve()
		void goto(`${resolve('/(app)/pasien')}${query}`, { replace: true, reset: false });
	}
</script>

<svelte:head><title>Pasien · Sigap-TB</title></svelte:head>

<div class="mx-auto max-w-md md:max-w-2xl lg:max-w-4xl">
	<StaffHeader {...data.header} />

	<div class="mt-5">
		<Tabs label="Status pasien" tabs={TABS} bind:value={tab} onchange={changed} />
	</div>

	<div class="relative mt-5">
		<input
			type="search"
			bind:value={search}
			aria-label="Cari pasien"
			placeholder="Cari pasien"
			class="h-12 w-full rounded-field border border-line bg-white pr-11 pl-4 text-sm focus:border-primary focus:outline-none"
		/>
		<Search size={18} class="pointer-events-none absolute top-3.75 right-4 text-primary" />
	</div>

	<div class="mt-4 flex min-h-11 items-center justify-between gap-3">
		<h1 class="min-w-0 font-semibold">Pasien {label} ({inTab.length})</h1>
		{#if tab === 'terduga'}
			<button
				type="button"
				onclick={() => goto(resolve('/(app)/pasien/baru'))}
				class="flex h-11 shrink-0 cursor-pointer items-center gap-2 rounded-full bg-primary px-5 text-sm font-semibold text-white hover:bg-primary-hover"
			>
				<Plus size={18} /> Pasien
			</button>
		{/if}
	</div>

	{#key tab}
		<ul class="mt-4 grid gap-3 md:grid-cols-2">
			{#each visible as patient, index (patient.code)}
				<li class="item" style:animation-delay="{Math.min(index, 8) * 40}ms">
					<a
						href={resolve('/(app)/pasien/[code]', { code: patient.code })}
						class="flex min-h-18 items-center gap-3 rounded-field border border-line px-4 py-3 transition hover:border-primary active:scale-[0.99]"
					>
						<span class="min-w-0 flex-1">
							<span class="block truncate text-xs text-muted">{patient.nik}</span>
							<span class="block truncate font-semibold text-primary" title={patient.name}>
								{patient.name}
							</span>
						</span>
						<ChevronRight size={18} class="shrink-0 text-primary" />
					</a>
				</li>
			{:else}
				<li class="col-span-full text-center text-sm text-muted">
					{search.trim() ? 'Pasien tidak ditemukan.' : 'Belum ada pasien.'}
				</li>
			{/each}
		</ul>
	{/key}

	{#if found.length > FIRST}
		<button
			type="button"
			onclick={() => (all = !all)}
			class="mx-auto mt-4 flex h-11 cursor-pointer items-center px-4 text-sm font-semibold text-primary"
		>
			{all ? 'Lihat Lebih Sedikit' : 'Lihat Semua'}
		</button>
	{/if}
</div>

<style>
	@media (prefers-reduced-motion: no-preference) {
		.item {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>
