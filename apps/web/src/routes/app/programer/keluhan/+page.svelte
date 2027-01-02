<script lang="ts">
	import { ChevronRight } from '@lucide/svelte';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import Panel from '#lib/components/patient/Panel.svelte';
	import StaffHeader from '#lib/components/staff/StaffHeader.svelte';
	import { complaintStatus, isUrgent } from '#lib/complaints.ts';
	import type { PageProps } from './$types';

	import { createQuery } from '@tanstack/svelte-query';
	import QueryState from '#lib/components/QueryState.svelte';
	import { complaints } from '#lib/queries/complaints.ts';
	let { data: route }: PageProps = $props();
	const query = createQuery(() => complaints(route.user));
	const data = $derived(query.data!);

	const open = $derived(data.complaints.filter((item) => !item.decision));
	const urgent = $derived(data.complaints.filter(isUrgent));
	const filters = $derived([
		{ value: '', label: 'Semua', items: data.complaints },
		{ value: 'dinilai', label: 'Perlu Dinilai', items: open },
		{ value: 'darurat', label: 'Darurat', items: urgent }
	]);
	const active = $derived(
		filters.find((filter) => filter.value === page.url.searchParams.get('filter')) ?? filters[0]
	);
</script>

<svelte:head><title>Keluhan · Sigap-TB</title></svelte:head>
{#if query.isError || !query.data}<QueryState {query} />{:else}
	<!-- Every address below comes from resolve() -->
	<!-- eslint-disable svelte/no-navigation-without-resolve -->
	<div class="mx-auto max-w-md md:max-w-2xl">
		<StaffHeader {...data.header} />

		<h1 class="sr-only">Keluhan</h1>

		<nav
			aria-label="Saring keluhan"
			data-sveltekit-replacestate
			data-sveltekit-reset="false"
			class="mt-6 flex flex-wrap gap-2"
		>
			{#each filters as filter (filter.value)}
				<a
					href="{resolve('/app/programer/keluhan')}{filter.value ? `?filter=${filter.value}` : ''}"
					aria-current={filter === active ? 'true' : undefined}
					class={[
						'flex h-11 items-center rounded-full px-3 text-xs font-semibold transition active:scale-95',
						filter === active ? 'bg-primary text-white' : 'bg-surface'
					]}
				>
					{filter.label} ({filter.items.length})
				</a>
			{/each}
		</nav>

		<div class="mt-4">
			<Panel title="Daftar Keluhan">
				<ul class="-m-2.5 divide-y divide-[#eeeeee]">
					{#each active.items as item, index (item.id)}
						{@const status = complaintStatus(item)}
						<li class="rise" style:animation-delay="{index * 0.06}s">
							<a
								href={resolve('/app/programer/keluhan/[id]', { id: item.id })}
								class="block px-2.5 py-3 transition-colors active:bg-primary-soft"
							>
								<span class="flex items-center gap-2">
									<span class="min-w-0 flex-1">
										<span class="block truncate text-xs text-muted" title={item.name}>
											{item.name}
										</span>
										{#if item.byCompanion}<span
												class="inline-block rounded-full bg-primary-soft px-2 py-0.5 text-xs text-primary"
											>
												Pendamping
											</span>{/if}
									</span>
									<span class="shrink-0 text-right">
										<span class={['rounded-full px-2 py-0.5 text-xs font-semibold', status.tone]}>
											{status.label}
										</span>
										<span class="mt-1 block text-xs text-muted">{item.time}</span>
									</span>
									<ChevronRight size={18} class="shrink-0 text-primary" />
								</span>
								<span class="mt-3 flex items-center gap-2">
									<span class="text-xs font-semibold text-neutral-500 uppercase">Keluhan</span>
								</span>
								<span class="mt-0.5 line-clamp-2 text-sm">{item.summary}</span>
							</a>
						</li>
					{:else}
						<li class="px-2.5 py-6 text-center text-sm text-muted">Tidak ada keluhan.</li>
					{/each}
				</ul>
			</Panel>
		</div>
	</div>

	<!-- eslint-enable svelte/no-navigation-without-resolve -->
{/if}

<style>
	@media (prefers-reduced-motion: no-preference) {
		.rise {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>
