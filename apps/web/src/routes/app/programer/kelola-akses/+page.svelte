<script lang="ts">
	import { ChevronRight, Plus, Search } from '@lucide/svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import PageHeader from '#lib/components/staff/PageHeader.svelte';
	import Tabs from '#lib/components/staff/Tabs.svelte';
	import type { PageProps } from './$types';

	import { createQuery } from '@tanstack/svelte-query';
	import { allPages, readApi } from '#lib/queries/read.ts';
	import QueryState from '#lib/components/QueryState.svelte';
	import PatientAccess from './PatientAccess.svelte';

	const TABS = [
		{ value: 'pasien', label: 'Pasien' },
		{ value: 'laboran', label: 'Laboran' }
	];

	let { data }: PageProps = $props();

	const query = createQuery(() => ({
		queryKey: ['users', data.user.id],
		staleTime: 0,
		queryFn: ({ signal }) => allPages((q) => readApi(signal, '/api/v1/users', q))
	}));
	let tab = $state(page.url.searchParams.get('tab') === 'laboran' ? 'laboran' : 'pasien');
	let search = $state('');

	const label = $derived(TABS.find((item) => item.value === tab)?.label);
	const found = $derived.by(() => {
		const text = search.trim().toLowerCase();
		return (query.data ?? []).filter(
			(item) =>
				item.role === tab &&
				[item.full_name, item.username, item.id].some((value) => value.toLowerCase().includes(text))
		);
	});

	// Coming back from a detail page opens the same tab again
	function changed(next: string) {
		const query = next === 'pasien' ? '' : `?tab=${next}`;
		// eslint-disable-next-line svelte/no-navigation-without-resolve -- the path comes from resolve()
		void goto(`${resolve('/app/programer/kelola-akses')}${query}`, {
			replace: true,
			reset: false
		});
	}
</script>

<svelte:head><title>Kelola Akun Akses · Sigap-TB</title></svelte:head>

<div class="mx-auto max-w-md md:max-w-2xl">
	<PageHeader title="Kelola Akun Akses" back={resolve('/app/programer/profil')} />

	<div class="mt-4">
		<Tabs label="Jenis akun" tabs={TABS} bind:value={tab} onchange={changed} />
	</div>

	<div class="relative mt-5">
		<input
			type="search"
			bind:value={search}
			aria-label="Cari nama atau ID"
			placeholder="Cari nama atau ID"
			class="h-12 w-full rounded-field border border-line bg-white pr-11 pl-4 text-sm focus:border-primary focus:outline-none"
		/>
		<Search size={18} class="pointer-events-none absolute top-3.75 right-4 text-primary" />
	</div>

	<div class="mt-5 flex min-h-11 items-center justify-between gap-3">
		<h2 class="font-semibold">Akun {label}</h2>
		<a
			href={tab === 'pasien'
				? resolve('/app/programer/pasien/baru')
				: resolve('/app/programer/kelola-akses/baru')}
			class="flex h-11 shrink-0 items-center gap-1 rounded-full bg-primary px-4 text-sm font-semibold text-white transition active:scale-95"
		>
			<Plus size={16} />
			{label}
		</a>
	</div>

	{#if tab === 'pasien'}<PatientAccess user={data.user} />{/if}
	{#if query.isError || !query.data}<QueryState {query} />{:else}
		<ul class="mt-3 grid gap-4">
			{#each found as item, index (item.id)}
				<li class="rise" style:animation-delay="{Math.min(index, 6) * 0.05}s">
					<a
						href={resolve('/app/programer/kelola-akses/[id]', { id: item.id })}
						class="flex min-h-18 items-center gap-3 rounded-lg border border-line bg-white px-4 py-3 transition active:scale-[0.98] active:bg-primary-soft"
					>
						<span class="min-w-0 flex-1">
							<span class="block text-xs text-muted">{item.username}</span>
							<span class="block truncate font-semibold text-primary" title={item.full_name}>
								{item.full_name}
							</span>
						</span>
						{#if !item.is_active}
							<span
								class="shrink-0 rounded-full bg-amber-50 px-2 py-0.5 text-xs font-semibold text-amber-800"
							>
								Nonaktif
							</span>
						{/if}
						<ChevronRight size={18} class="shrink-0 text-primary" />
					</a>
				</li>
			{:else}
				<li
					class="rounded-lg border border-dashed border-line px-3.5 py-6 text-center text-sm text-muted"
				>
					Akun tidak ditemukan.
				</li>
			{/each}
		</ul>{/if}
</div>

<style>
	@media (prefers-reduced-motion: no-preference) {
		.rise {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>
