<script lang="ts">
	import { Plus } from '@lucide/svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import Card from '#lib/components/Card.svelte';
	import Button from '#lib/components/Button.svelte';
	import ManualCodeForm from '#lib/components/ManualCodeForm.svelte';
	import PatientHome from '#lib/components/patient/PatientHome.svelte';
	import SpecimenCard from '#lib/components/SpecimenCard.svelte';
	import SpecimenPot from '#lib/components/SpecimenPot.svelte';
	import StaffHeader from '#lib/components/staff/StaffHeader.svelte';
	import StaffHome from '#lib/components/staff/StaffHome.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const panel = 'mt-4 rounded-lg border border-[#eaeaea] bg-[#f6f6f6] p-[3px]';
	const heading = 'px-2.5 py-1.5 text-sm font-semibold';
	const inner = 'rounded-[5px] border border-[#eaeaea] bg-white p-2.5';
</script>

<svelte:head><title>Beranda · Sigap-TB</title></svelte:head>

{#if data.staff}
	<StaffHome data={data.staff} />
{:else if data.patient}
	<PatientHome data={data.patient} />
{:else if data.scans && data.codeForm}
	<div class="mx-auto max-w-md md:max-w-2xl lg:max-w-4xl">
		{#if data.lab}
			<StaffHeader name={data.lab.name} facility={data.lab.facility} hasUnread={data.labUnread} />
		{/if}
		<h1 class="mt-6 text-base font-semibold">Pindai QR Spesimen</h1>

		<!-- Phone: one column. Tablet: two columns under the scan card. Desktop: list on the right -->
		<div class="mt-3 md:grid md:grid-cols-2 md:items-start md:gap-x-4">
			<div
				class="rise flex flex-col items-center rounded-xl border border-dashed border-primary bg-[#f6fbfd] p-4 md:col-span-2 lg:col-span-1"
			>
				<div class="relative my-7 flex size-28 items-center justify-center">
					{#each ['top-0 left-0 border-t-4 border-l-4 rounded-tl-2xl', 'top-0 right-0 border-t-4 border-r-4 rounded-tr-2xl', 'bottom-0 left-0 border-b-4 border-l-4 rounded-bl-2xl', 'bottom-0 right-0 border-b-4 border-r-4 rounded-br-2xl'] as corner (corner)}
						<span class={['absolute size-8 border-primary', corner]}></span>
					{/each}
					<SpecimenPot class="size-20" />
				</div>
				<div class="mt-4 w-full md:max-w-sm">
					<Button onclick={() => goto(resolve('/(app)/pindai'))}>Pindai QR Code</Button>
					<a
						href={resolve('/(app)/sampel/baru')}
						class="mt-4 flex h-12 w-full items-center justify-center gap-2 rounded-full border-2 border-primary text-sm font-bold text-primary transition hover:bg-primary-soft active:scale-[0.98]"
					>
						<Plus size={18} /> Ajukan Sampel Baru
					</a>
				</div>
			</div>

			<section class={['rise', panel]}>
				<h2 class={heading}>Masukkan ID Manual</h2>
				<div class={inner}>
					<p class="text-sm text-muted">
						Masukkan ID QR spesimen secara manual jika QR susah terbaca atau rusak.
					</p>
					<ManualCodeForm data={data.codeForm} />
				</div>
			</section>

			<section class={['rise', panel, 'lg:col-start-2 lg:row-span-2 lg:row-start-1 lg:mt-0']}>
				<h2 class={heading}>Dipindai Hari Ini</h2>
				<ul class={['grid gap-2', inner]}>
					{#each data.scans as item (item.id)}
						<li>
							<SpecimenCard specimen={item} />
						</li>
					{/each}
				</ul>
			</section>
		</div>
	</div>
{:else}
	<h1 class="text-xl font-bold">Beranda</h1>
	<Card class="mt-4">
		<p class="text-sm text-muted">Halaman ini menunggu desain yang disepakati.</p>
	</Card>
{/if}

<style>
	@media (prefers-reduced-motion: no-preference) {
		.rise {
			animation: rise 0.35s ease-out backwards;
		}

		section.rise:nth-of-type(1) {
			animation-delay: 0.06s;
		}

		section.rise:nth-of-type(2) {
			animation-delay: 0.12s;
		}
	}
</style>
