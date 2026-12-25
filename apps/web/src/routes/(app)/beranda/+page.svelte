<script lang="ts">
	import { ChevronRight, Plus } from '@lucide/svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { slide } from 'svelte/transition';
	import { enhance } from '$app/forms';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import Card from '#lib/components/Card.svelte';
	import Button from '#lib/components/Button.svelte';
	import Sheet from '#lib/components/Sheet.svelte';
	import SpecimenPot from '#lib/components/SpecimenPot.svelte';
	import { CATEGORIES, needsCheck, statusOf } from '#lib/specimens.ts';
	import type { PageProps, SubmitFunction } from './$types';

	let { data, form }: PageProps = $props();

	let sheet = $state(false);
	let pending = $state(false);

	const duration = $derived(prefersReducedMotion.current ? 0 : 250);
	const choices = $derived(form && 'choices' in form ? form.choices! : []);

	const submit: SubmitFunction = () => {
		pending = true;
		return async ({ result, update }) => {
			await update({ reset: false });
			pending = false;
			sheet = result.type === 'success';
		};
	};

	const panel = 'mt-4 rounded-lg border border-[#eaeaea] bg-[#f6f6f6] p-[3px]';
	const heading = 'px-2.5 py-1.5 text-sm font-semibold';
	const inner = 'rounded-[5px] border border-[#eaeaea] bg-white p-2.5';
</script>

<svelte:head><title>Beranda · Sigap-TB</title></svelte:head>

{#if data.scans}
	<div class="mx-auto max-w-md">
		<h1 class="text-center text-xl font-semibold">Pindai QR Spesimen</h1>

		<div
			class="rise mt-5 flex flex-col items-center rounded-xl border border-dashed border-primary bg-[#f6fbfd] p-4"
		>
			<div class="relative my-7 flex size-28 items-center justify-center">
				{#each ['top-0 left-0 border-t-4 border-l-4 rounded-tl-2xl', 'top-0 right-0 border-t-4 border-r-4 rounded-tr-2xl', 'bottom-0 left-0 border-b-4 border-l-4 rounded-bl-2xl', 'bottom-0 right-0 border-b-4 border-r-4 rounded-br-2xl'] as corner (corner)}
					<span class={['absolute size-8 border-primary', corner]}></span>
				{/each}
				<SpecimenPot class="size-20" />
			</div>
			<Button class="mt-4" onclick={() => goto(resolve('/(app)/pindai'))}>Pindai QR Code</Button>
			<a
				href={resolve('/(app)/sampel/baru')}
				class="mt-4 flex h-12 w-full items-center justify-center gap-2 rounded-full border-2 border-primary text-sm font-bold text-primary transition hover:bg-primary-soft active:scale-[0.98]"
			>
				<Plus size={18} /> Ajukan Sampel Baru
			</a>
		</div>

		<section class={['rise', panel]}>
			<h2 class={heading}>Masukkan ID Manual</h2>
			<div class={inner}>
				<p class="text-sm text-muted">
					Masukkan ID pasien secara manual jika QR susah terbaca atau rusak.
				</p>
				<form method="POST" action="?/check" use:enhance={submit} class="mt-3">
					<div
						class="flex items-center rounded-full border-2 border-[#e8e8e8] p-1 transition-colors focus-within:border-primary"
					>
						<input
							name="patient"
							aria-label="ID Pasien"
							placeholder="ID Pasien"
							autocomplete="off"
							maxlength="20"
							class="min-w-0 flex-1 bg-transparent px-3 text-sm uppercase placeholder:normal-case focus:outline-none"
						/>
						<button
							type="submit"
							disabled={pending}
							class="h-9 shrink-0 cursor-pointer rounded-full bg-primary px-4 text-sm font-bold text-white transition hover:bg-primary-hover active:scale-95 disabled:opacity-60"
						>
							Cek ID
						</button>
					</div>
				</form>
				{#if form && 'message' in form}
					<p role="alert" transition:slide={{ duration }} class="pt-2 text-sm text-red-700">
						{form.message}
					</p>
				{/if}
			</div>
		</section>

		<section class={['rise', panel]}>
			<h2 class={heading}>Dipindai Hari Ini</h2>
			<ul class={['grid gap-2', inner]}>
				{#each data.scans as item (item.id)}
					{@const status = statusOf(item)}
					<li>
						<a
							href={resolve(
								needsCheck(item.status)
									? '/(app)/sampel/[patient]/[category]/kelayakan'
									: '/(app)/sampel/[patient]/[category]',
								{ patient: item.patientCode, category: item.category }
							)}
							class="flex items-center gap-3 rounded-[10px] border-2 border-[#e8e8e8] p-3 text-sm transition hover:border-primary active:scale-[0.98]"
						>
							<span class="flex size-11 items-center justify-center rounded-lg bg-[#f6fbfd]">
								<SpecimenPot class="size-10" />
							</span>
							<span class="flex-1">
								<span class="block font-medium">{item.patientCode}</span>
								<span class={['text-xs', status.color]}>{status.label}</span>
							</span>
							<ChevronRight size={20} class="text-primary" />
						</a>
					</li>
				{/each}
			</ul>
		</section>
	</div>

	<Sheet bind:open={sheet} label="Pilih sampel">
		{#if choices.length}
			<h2 class="text-lg font-bold">Sampel pasien {choices[0].patientCode}</h2>
			<form method="POST" action="?/open" use:enhance={submit} class="mt-3 grid gap-2">
				<input type="hidden" name="patient" value={choices[0].patientCode} />
				{#each choices as item (item.id)}
					<button
						type="submit"
						name="category"
						value={item.category}
						class="flex cursor-pointer items-center gap-3 rounded-field border border-line p-3 text-left text-sm transition hover:border-primary hover:bg-primary-soft active:scale-[0.98]"
					>
						<span class="flex-1">
							<span class="block font-bold">
								{CATEGORIES.find((category) => category.value === item.category)?.label}
							</span>
							<span class={statusOf(item).color}>{statusOf(item).label}</span>
						</span>
						<ChevronRight size={20} class="text-primary" />
					</button>
				{/each}
			</form>
		{/if}
		<Button type="button" variant="outline" class="mt-4" onclick={() => (sheet = false)}>
			Batal
		</Button>
	</Sheet>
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
