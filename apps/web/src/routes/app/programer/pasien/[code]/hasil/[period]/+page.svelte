<script lang="ts">
	import { Sparkles } from '@lucide/svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import BottomBar from '#lib/components/BottomBar.svelte';
	import Button from '#lib/components/Button.svelte';
	import Panel from '#lib/components/patient/Panel.svelte';
	import PageHeader from '#lib/components/staff/PageHeader.svelte';
	import type { PageProps } from './$types';

	const LEVELS = [
		{ label: 'Kosong', color: 'bg-[#f1f3f3]' },
		{ label: 'Ringan', color: 'bg-[#e2f3ee]' },
		{ label: 'Sedang', color: 'bg-[#f0a730]' },
		{ label: 'Berat', color: 'bg-[#ec5b35]' }
	];

	let { data }: PageProps = $props();

	const examined = $derived(
		new Intl.DateTimeFormat('id-ID', {
			dateStyle: 'long',
			timeStyle: 'short',
			timeZone: 'Asia/Jakarta'
		}).format(data.result.examinedAt)
	);

	// Line of the result history inside a 300 by 90 box
	const line = $derived.by(() => {
		const points = data.insight?.history.points ?? [];
		return points
			.map((value, index) => {
				const x = 8 + (index * 284) / Math.max(points.length - 1, 1);
				return `${x},${86 - value * 0.8}`;
			})
			.join(' ');
	});
	const last = $derived(line.split(' ').at(-1)?.split(',') ?? []);
</script>

<svelte:head><title>Hasil Pemeriksaan · Sigap-TB</title></svelte:head>

{#snippet agent(title: string)}
	<div class="flex items-center justify-between gap-2 px-2.5 py-1.5">
		<h2 class="min-w-0 text-sm leading-6 font-semibold">{title}</h2>
		<span
			class="flex shrink-0 items-center gap-1 rounded-full bg-[#e8eefe] px-2.5 py-1 text-xs font-semibold text-[#2f49b8]"
		>
			<Sparkles size={12} /> Disusun agent
		</span>
	</div>
{/snippet}

<div class="mx-auto flex min-h-[calc(100dvh-3rem)] max-w-md flex-col md:max-w-xl lg:max-w-2xl">
	<PageHeader
		title="Hasil Pemeriksaan"
		back={resolve('/app/programer/pasien/[code]', { code: data.code })}
	/>

	<div class="cards mt-4 grid gap-4 pb-6">
		<Panel title="Detail Pemeriksaan">
			<dl class="grid grid-cols-2 gap-3 p-1 text-sm">
				<div>
					<dt class="text-xs text-neutral-500 uppercase">ID</dt>
					<dd class="font-semibold">ID {data.code}</dd>
				</div>
				<div>
					<dt class="text-xs text-neutral-500 uppercase">Metode</dt>
					<dd class="font-semibold">{data.result.method}</dd>
				</div>
				<div class="col-span-2">
					<dt class="text-xs text-neutral-500 uppercase">Tanggal dan waktu</dt>
					<dd class="font-semibold">{examined} WIB</dd>
				</div>
				<div class="col-span-2">
					<dt class="text-xs text-neutral-500 uppercase">Faskes pemeriksa</dt>
					<dd class="font-semibold">{data.result.facility}</dd>
				</div>
				<div class="col-span-2">
					<dt class="text-xs text-neutral-500 uppercase">Penanggung jawab</dt>
					<dd class="font-semibold">{data.result.supervisor}</dd>
				</div>
				{#if data.result.fileName}
					<div class="col-span-2">
						<dt class="text-xs text-neutral-500 uppercase">File hasil alat</dt>
						<dd class="font-semibold break-all">{data.result.fileName}</dd>
					</div>
				{/if}
			</dl>
		</Panel>

		{#if data.insight}
			<section class="rounded-lg border border-[#eaeaea] bg-[#f6f6f6] p-0.75">
				{@render agent('Faktor yang Mendasari')}
				<ul class="grid gap-3 rounded-[5px] border border-[#eaeaea] bg-white p-2.5">
					{#each data.insight.factors as factor (factor.label)}
						<li>
							<p class="pb-1 text-sm">{factor.label}</p>
							<div class="h-2.5 overflow-hidden rounded-full bg-[#f1f3f3]">
								<div
									class={[
										'bar h-full rounded-full',
										factor.value > 60 ? 'bg-[#1f536c]' : 'bg-[#7cbfba]'
									]}
									style:width="{factor.value}%"
								></div>
							</div>
						</li>
					{/each}
				</ul>
			</section>

			<section class="rounded-lg border border-[#eaeaea] bg-[#f6f6f6] p-0.75">
				{@render agent('Riwayat Hasil Tes')}
				<div class="rounded-[5px] border border-[#eaeaea] bg-white p-2.5">
					<svg viewBox="0 0 300 90" class="w-full text-primary" role="img" aria-label="Grafik skor">
						<polygon points="8,90 {line} 292,90" class="fill-primary-soft" />
						<polyline points={line} fill="none" stroke="currentColor" stroke-width="2" />
						<circle cx={last[0]} cy={last[1]} r="4" fill="currentColor" />
					</svg>
					<p class="mt-2 inline-block rounded bg-primary-soft px-2 py-1 text-xs text-primary">
						{data.insight.history.caption}
					</p>
				</div>
			</section>

			<section class="rounded-lg border border-[#eaeaea] bg-[#f6f6f6] p-0.75">
				{@render agent('Peta Gejala')}
				<div class="rounded-[5px] border border-[#eaeaea] bg-white p-2.5">
					<ul class="grid gap-1.5">
						{#each data.insight.symptoms as symptom (symptom.label)}
							<li class="flex items-center gap-2">
								<span class="w-24 shrink-0 text-[11px] leading-tight">{symptom.label}</span>
								<span class="grid min-w-0 flex-1 grid-cols-7 gap-1">
									{#each symptom.levels as level, index (index)}
										<span class={['h-4 rounded-sm', LEVELS[level].color]}>
											<span class="sr-only">{LEVELS[level].label}</span>
										</span>
									{/each}
								</span>
							</li>
						{/each}
					</ul>
					<ul class="mt-3 flex flex-wrap gap-3 border-t border-[#eeeeee] pt-2 text-xs text-muted">
						{#each LEVELS as item (item.label)}
							<li class="flex items-center gap-1">
								<span class={['size-3 rounded-sm border border-[#e5e5e5]', item.color]}></span>
								{item.label}
							</li>
						{/each}
					</ul>
				</div>
			</section>
		{:else}
			<p class="text-center text-sm text-muted">Ringkasan agent belum tersedia.</p>
		{/if}
	</div>

	<BottomBar>
		<Button onclick={() => goto(resolve('/app/programer/jadwal'))}>Jadwalkan Pemeriksaan</Button>
	</BottomBar>
</div>

<style>
	@media (prefers-reduced-motion: no-preference) {
		.cards > :global(*) {
			animation: rise 0.35s ease-out backwards;
		}

		.cards > :global(:nth-child(2)) {
			animation-delay: 0.06s;
		}

		.cards > :global(:nth-child(3)) {
			animation-delay: 0.12s;
		}

		.bar {
			animation: grow 0.6s ease-out backwards;
		}
	}

	@keyframes grow {
		from {
			width: 0;
		}
	}
</style>
