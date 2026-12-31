<script lang="ts">
	import { ChevronRight, Plus, Search, SlidersHorizontal } from '@lucide/svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import Button from '#lib/components/Button.svelte';
	import RadioList from '#lib/components/patient/RadioList.svelte';
	import Sheet from '#lib/components/Sheet.svelte';
	import StaffHeader from '#lib/components/staff/StaffHeader.svelte';
	import Tabs from '#lib/components/staff/Tabs.svelte';
	import type { PageProps } from './$types';

	const TABS = [
		{ value: 'terduga', label: 'Terduga' },
		{ value: 'terindikasi', label: 'Terindikasi' }
	];
	const FIRST = 5;
	const SEX = ['Semua', 'Laki-laki', 'Perempuan'] as const;
	const LAB = ['Semua', 'Hasil sudah keluar', 'Hasil belum keluar'] as const;
	const ORDER = ['Terbaru', 'Nama A–Z'] as const;

	import { createQuery } from '@tanstack/svelte-query';
	import QueryState from '#lib/components/QueryState.svelte';
	import { patients } from '#lib/queries/patients.ts';
	let { data: route }: PageProps = $props();
	const query = createQuery(() => patients(route.user));
	const data = $derived(query.data!);

	let tab = $state(page.url.searchParams.get('tab') === 'terindikasi' ? 'terindikasi' : 'terduga');
	// Patient search text is private, so it never goes into the address
	let search = $state('');
	let all = $state(false);
	let filtering = $state(false);
	let sex = $state<string>(SEX[0]);
	let lab = $state<string>(LAB[0]);
	let order = $state<string>(ORDER[0]);

	const applied = $derived(
		[sex !== SEX[0], lab !== LAB[0], order !== ORDER[0]].filter(Boolean).length
	);

	function reset() {
		sex = SEX[0];
		lab = LAB[0];
		order = ORDER[0];
	}

	const label = $derived(TABS.find((item) => item.value === tab)?.label);
	const inTab = $derived(data.patients.filter((item) => item.stage === tab));
	const found = $derived.by(() => {
		const text = search.trim().toLowerCase();
		const matches = inTab.filter(
			(item) =>
				(sex === SEX[0] || item.sex === sex) &&
				(lab === LAB[0] || item.hasResult === (lab === LAB[1])) &&
				[item.name, item.record, item.code].some((value) => value.toLowerCase().includes(text))
		);
		return order === ORDER[0]
			? matches
			: matches.toSorted((a, b) => a.name.localeCompare(b.name, 'id'));
	});
	const visible = $derived(all ? found : found.slice(0, FIRST));

	// Coming back from a detail page opens the same tab again
	function changed(next: string) {
		all = false;
		const query = next === 'terduga' ? '' : `?tab=${next}`;
		// eslint-disable-next-line svelte/no-navigation-without-resolve -- the path comes from resolve()
		void goto(`${resolve('/app/programer/pasien')}${query}`, { replace: true, reset: false });
	}
</script>

<svelte:head><title>Pasien · Sigap-TB</title></svelte:head>
{#if query.isError || !query.data}<QueryState {query} />{:else}
	<div class="mx-auto max-w-md md:max-w-2xl lg:max-w-4xl">
		<StaffHeader {...data.header} />

		<div class="mt-5">
			<Tabs label="Status pasien" tabs={TABS} bind:value={tab} onchange={changed} />
		</div>

		<div class="mt-5 flex gap-2">
			<div class="relative min-w-0 flex-1">
				<input
					type="search"
					bind:value={search}
					aria-label="Cari pasien"
					placeholder="Cari pasien"
					class="h-12 w-full rounded-field border border-line bg-white pr-11 pl-4 text-sm focus:border-primary focus:outline-none"
				/>
				<Search size={18} class="pointer-events-none absolute top-3.75 right-4 text-primary" />
			</div>
			<button
				type="button"
				onclick={() => (filtering = true)}
				aria-label={applied ? `Filter, ${applied} dipakai` : 'Filter'}
				class={[
					'relative flex size-12 shrink-0 cursor-pointer items-center justify-center rounded-field border text-primary transition active:scale-95',
					applied ? 'border-primary bg-primary-soft' : 'border-line'
				]}
			>
				<SlidersHorizontal size={18} />
				{#if applied}
					<span
						class="absolute -top-1.5 -right-1.5 flex size-5 items-center justify-center rounded-full bg-primary text-xs font-bold text-white"
					>
						{applied}
					</span>
				{/if}
			</button>
		</div>

		<div class="mt-4 flex min-h-11 items-center justify-between gap-3">
			<h1 class="min-w-0 font-semibold">Pasien {label} ({inTab.length})</h1>
			{#if tab === 'terduga'}
				<button
					type="button"
					onclick={() => goto(resolve('/app/programer/pasien/baru'))}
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
							href={resolve('/app/programer/pasien/[code]', { code: patient.id })}
							class="flex min-h-18 items-center gap-3 rounded-field border border-line px-4 py-3 transition hover:border-primary active:scale-[0.99]"
						>
							<span class="min-w-0 flex-1">
								<span class="block truncate text-xs text-muted">{patient.record}</span>
								<span class="block truncate font-semibold text-primary" title={patient.name}>
									{patient.name}
								</span>
							</span>
							<ChevronRight size={18} class="shrink-0 text-primary" />
						</a>
					</li>
				{:else}
					<li class="col-span-full text-center text-sm text-muted">
						{search.trim() || applied ? 'Pasien tidak ditemukan.' : 'Belum ada pasien.'}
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

	<Sheet bind:open={filtering} label="Filter pasien">
		<h2 class="text-lg font-bold">Filter</h2>
		<div class="mt-4 grid gap-5">
			<RadioList name="sex" legend="Jenis Kelamin" options={SEX} bind:value={sex} />
			<RadioList name="lab" legend="Status Lab" options={LAB} bind:value={lab} />
			<RadioList name="order" legend="Urutkan" options={ORDER} bind:value={order} />
		</div>
		<Button class="mt-6" onclick={() => (filtering = false)}>Terapkan</Button>
		<Button variant="outline" class="mt-3" onclick={reset}>Atur Ulang</Button>
	</Sheet>
{/if}

<style>
	@media (prefers-reduced-motion: no-preference) {
		.item {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>
