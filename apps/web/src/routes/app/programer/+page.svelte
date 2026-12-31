<script lang="ts">
	import type { PageProps } from './$types';
	import { ChevronRight } from '@lucide/svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { slide } from 'svelte/transition';
	import { resolve } from '$app/paths';
	import StaffHeader from '#lib/components/staff/StaffHeader.svelte';

	const FIRST = 5;

	import { createQuery } from '@tanstack/svelte-query';
	import QueryState from '#lib/components/QueryState.svelte';
	import { staffHome } from '#lib/queries/staffHome.ts';
	let { data: route }: PageProps = $props();
	const query = createQuery(() => staffHome(route.user));
	const data = $derived(query.data!);

	let all = $state(false);

	const visible = $derived(all ? data.appointments : data.appointments.slice(0, FIRST));
	const duration = $derived(prefersReducedMotion.current ? 0 : 220);
	const summaries = $derived([
		{ title: 'Pasien', count: data.patientCount, href: resolve('/app/programer/pasien') },
		{
			title: 'Keluhan Baru',
			count: data.complaintCount,
			href: resolve('/app/programer/keluhan')
		}
	]);
</script>

{#if query.isError || !query.data}<QueryState {query} />{:else}
	<div class="mx-auto max-w-md md:max-w-2xl lg:max-w-4xl">
		<StaffHeader {...data.header} />

		<div class="mt-6 grid grid-cols-2 gap-4">
			{#each summaries as item, index (item.title)}
				<section
					class="rise rounded-lg border border-[#eaeaea] bg-[#f6f6f6] p-0.75"
					style:animation-delay="{index * 0.06}s"
				>
					<h2 class="truncate px-2.5 py-1.5 text-sm leading-6 font-semibold">{item.title}</h2>
					<!-- Every address above comes from resolve() -->
					<!-- eslint-disable svelte/no-navigation-without-resolve -->
					<a
						href={item.href}
						class="block rounded-[5px] border border-[#eaeaea] bg-white px-2.5 py-2 transition active:scale-[0.98]"
					>
						<span class="block text-2xl font-semibold text-primary">{item.count}</span>
						<span class="flex min-h-6 items-center gap-1 text-xs text-muted">
							Lihat Detail <ChevronRight size={14} />
						</span>
					</a>
					<!-- eslint-enable svelte/no-navigation-without-resolve -->
				</section>
			{/each}
		</div>

		<section
			class="rise mt-4 rounded-lg border border-[#eaeaea] bg-[#f6f6f6] p-0.75"
			style:animation-delay="0.12s"
		>
			<div class="flex items-center justify-between gap-2 px-2.5">
				<h2 class="min-w-0 py-1.5 text-sm leading-6 font-semibold">Jadwal Temu Pasien</h2>
				<button
					type="button"
					aria-expanded={all}
					onclick={() => (all = !all)}
					class="h-11 shrink-0 cursor-pointer text-sm text-primary"
				>
					{all ? 'Ringkas' : `Antrean (${data.appointments.length})`}
				</button>
			</div>
			<ul
				class="divide-y divide-[#eeeeee] overflow-hidden rounded-[5px] border border-[#eaeaea] bg-white"
			>
				{#each visible as item (item.id)}
					<li transition:slide={{ duration }}>
						<a
							href={resolve('/app/programer/pasien/[code]', { code: item.patientId })}
							class={[
								'block px-2.5 py-2.5 transition-colors active:bg-primary-soft',
								item.done && 'bg-[#f6f6f6]'
							]}
						>
							<span class="flex items-center justify-between gap-2">
								<span class="font-semibold text-primary">ID {item.patientCode}</span>
								{#if item.done}
									<span
										class="rounded-full bg-primary-soft px-2 py-0.5 text-xs font-semibold text-primary"
									>
										Selesai
									</span>
								{/if}
							</span>
							<span class="flex items-end justify-between gap-3 text-xs text-muted">
								<span class="min-w-0 truncate" title={item.name}>{item.time} {item.name}</span>
								<span class="shrink-0">{item.purpose}</span>
							</span>
						</a>
					</li>
				{:else}
					<li class="px-2.5 py-4 text-center text-sm text-muted">Belum ada jadwal hari ini.</li>
				{/each}
			</ul>
		</section>
	</div>
{/if}

<style>
	@media (prefers-reduced-motion: no-preference) {
		.rise {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>
