<script lang="ts">
	import Countdown from '#lib/components/Countdown.svelte';
	import SpecimenPot from '#lib/components/SpecimenPot.svelte';
	import {
		CATEGORIES,
		deadlineOf,
		periodLabel,
		STORAGE,
		type SpecimenDetail
	} from '#lib/specimens.ts';

	type Props = { specimen: SpecimenDetail };

	let { specimen }: Props = $props();

	// Fixed time zone so the server and the browser render the same text
	const timeZone = 'Asia/Jakarta';
	const date = new Intl.DateTimeFormat('id-ID', { dateStyle: 'long', timeZone });
	const time = new Intl.DateTimeFormat('en-GB', { timeStyle: 'short', timeZone });

	const fields = $derived([
		['ID Pasien', specimen.nik],
		['Metode Uji', specimen.testMethod],
		['Kategori Sampel', CATEGORIES.find((item) => item.value === specimen.category)!.label],
		['Periode Pemeriksaan', periodLabel(specimen)],
		['Tanggal Pengambilan Sampel', date.format(specimen.collectedAt)],
		['Waktu Pengambilan Sampel', time.format(specimen.collectedAt).replace(':', ' : ')],
		['Faskes Asal', specimen.originFacility],
		['Faskes Pemeriksa', specimen.examiningFacility]
	]);
</script>

<div
	class="summary flex items-center justify-between rounded-field bg-[#f6f8ff] p-4 shadow-[1px_2px_8px_rgb(0_0_0/0.12)]"
>
	<div>
		<p class="text-xs font-semibold text-primary uppercase">Sisa waktu simpan</p>
		<Countdown deadline={deadlineOf(specimen)} class="mt-3.5 text-[28px] leading-9 font-semibold" />
		<p class="text-xs font-semibold text-neutral-500">{STORAGE[specimen.storage].label}</p>
	</div>
	<SpecimenPot />
</div>

<section class="summary mt-5 rounded-lg border border-[#eaeaea] bg-[#f6f6f6] p-[3px]">
	<h2 class="px-2.5 py-1.5 text-sm font-semibold">Data Sampel</h2>
	<dl
		class="grid grid-cols-2 gap-x-3 gap-y-2.5 rounded-[5px] border border-[#eaeaea] bg-white p-2.5"
	>
		{#each fields as [label, value], index (label)}
			<!-- Only the patient ID and the test method share a row -->
			<div class={[index > 1 && 'col-span-2']}>
				<dt class="text-xs font-semibold text-neutral-500 uppercase">{label}</dt>
				<dd class="text-sm leading-[22px]">{value}</dd>
			</div>
		{/each}
		<div class="col-span-2">
			<dt class="text-xs font-semibold text-neutral-500 uppercase">Catatan</dt>
			<dd class={['text-sm leading-[22px]', !specimen.notes && 'text-neutral-400 italic']}>
				{specimen.notes || 'Tidak ada catatan tambahan'}
			</dd>
		</div>
	</dl>
</section>

<style>
	@media (prefers-reduced-motion: no-preference) {
		.summary {
			animation: rise 0.35s ease-out backwards;
		}

		section.summary {
			animation-delay: 0.08s;
		}
	}
</style>
