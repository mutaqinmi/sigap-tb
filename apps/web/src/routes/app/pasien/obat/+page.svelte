<script lang="ts">
	import { Stethoscope } from '@lucide/svelte';
	import MedicationCard from '#lib/components/patient/MedicationCard.svelte';
	import PageTitle from '#lib/components/patient/PageTitle.svelte';
	import Panel from '#lib/components/patient/Panel.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<svelte:head><title>Obat · Sigap-TB</title></svelte:head>

<div class="mx-auto max-w-md pb-16">
	<PageTitle title="Daftar Obat dan Jadwal Minum" />

	<div class="rise">
		<Panel title={data.companion ? 'Jadwal Minum Obat Pasien' : 'Jadwal Minum Obat'}>
			<MedicationCard {...data.medication} />
		</Panel>
	</div>

	<!-- Dosing guidance comes from the doctor, never from the AI agent -->
	<section
		class="rise mt-5 rounded-2xl border border-[#dbe3fb] bg-[#e9eeff] p-4"
		style:animation-delay="0.08s"
	>
		<p class="flex items-center gap-1.5 px-2 text-xs font-semibold text-[#2f4bb8]">
			<Stethoscope size={14} /> Arahan dokter
		</p>
		<h2 class="pt-3 text-base font-semibold">Perhatian</h2>
		<p class="pt-1 text-sm leading-[22px]">
			OAT Combo diminum 3 tablet dalam satu waktu di hari yang sama
		</p>
		<p class="pt-3 text-sm text-[#3a55c0]">Sumber: Pustaka dokter, Interaksi obat</p>
	</section>
</div>

<style>
	@media (prefers-reduced-motion: no-preference) {
		.rise {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>
