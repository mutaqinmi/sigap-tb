<script lang="ts">
	import { Bell } from '@lucide/svelte';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import avatar from '#lib/assets/patient/avatar.png';
	import HealthBanner from '#lib/components/patient/HealthBanner.svelte';
	import MedicationCard from '#lib/components/patient/MedicationCard.svelte';
	import Panel from '#lib/components/patient/Panel.svelte';
	import VisitCard from '#lib/components/patient/VisitCard.svelte';
	import type { patientHome } from '#lib/server/dummy/patientHome.ts';

	type Props = { data: ReturnType<typeof patientHome> };

	let { data }: Props = $props();

	const companion = $derived(page.data.companion === true);
</script>

<!-- The bottom padding keeps the last card clear of the floating button -->
<div class="mx-auto max-w-md pb-16">
	<header class="rise flex items-center gap-3">
		<div class="relative size-11 shrink-0 overflow-hidden rounded-full">
			<img src={avatar} alt="" class="absolute -top-px -left-1 h-11.25 w-13 max-w-none" />
		</div>
		<div class="min-w-0 flex-1">
			<div class="flex items-center gap-2">
				<h1 class="truncate text-base leading-6 font-semibold">{data.name}</h1>
				{#if companion}
					<span
						class="shrink-0 rounded-full border border-[#f5c26b] px-2 text-[10px] leading-4 font-medium text-[#b7791f]"
					>
						Pendamping
					</span>
				{/if}
			</div>
			<p class="text-xs font-medium text-muted">{data.diagnosis}</p>
		</div>
		<a
			href={resolve('/(app)/[section]', { section: 'notifikasi' })}
			aria-label={data.hasUnread ? 'Notifikasi, ada yang baru' : 'Notifikasi'}
			class="relative flex size-10 shrink-0 items-center justify-center rounded-full bg-[#f3f5f4] transition active:scale-90"
		>
			<Bell size={20} />
			{#if data.hasUnread}
				<span class="absolute top-2 right-2 size-2.5 rounded-full bg-[#eb5a36]"></span>
			{/if}
		</a>
	</header>

	{#if !data.hasHealthData}
		<div class="rise mt-6" style:animation-delay="0.06s">
			<HealthBanner />
		</div>
	{/if}

	<div class="rise mt-5" style:animation-delay="0.12s">
		<Panel title={companion ? 'Jadwal Minum Obat Pasien' : 'Jadwal Minum Obat'}>
			<MedicationCard {...data.medication} />
		</Panel>
		<p class="pt-2 text-xs text-muted">Hubungi puskesmas bila ada kendala minum obat.</p>
	</div>

	<div class="rise mt-5" style:animation-delay="0.18s">
		<Panel title={companion ? 'Jadwal Pasien ke Faskes' : 'Jadwal ke Faskes'}>
			<ul class="grid gap-4">
				{#each data.visits as visit (visit.title)}
					<li><VisitCard {...visit} /></li>
				{/each}
			</ul>
		</Panel>
	</div>
</div>

<style>
	@media (prefers-reduced-motion: no-preference) {
		.rise {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>
