<script lang="ts">
	import { ArrowLeft, Check } from '@lucide/svelte';
	import { onMount, untrack } from 'svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { slide } from 'svelte/transition';
	import { enhance } from '$app/forms';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import BottomBar from '#lib/components/BottomBar.svelte';
	import Button from '#lib/components/Button.svelte';
	import DraftNotice from '#lib/components/DraftNotice.svelte';
	import LeaveGuard from '#lib/components/LeaveGuard.svelte';
	import SampleSummary from '#lib/components/SampleSummary.svelte';
	import Sheet from '#lib/components/Sheet.svelte';
	import { dropDraft, readDraft, saveDraft } from '#lib/drafts.ts';
	import { ELIGIBILITY_CHECKS } from '#lib/specimens.ts';
	import type { PageProps, SubmitFunction } from './$types';

	let { data, form }: PageProps = $props();

	let sheet = $state(false);
	let pending = $state(false);
	let checked = $state<string[]>([]);
	// Kept here so closing the sheet does not throw away what was typed
	let reason = $state('');
	let restored = $state(false);
	let sent = false;

	const draftKey = untrack(() => `${data.user.username}:check:${page.url.pathname}`);
	type Draft = { checked: string[]; reason: string };

	onMount(() => {
		const draft = readDraft<Draft>(draftKey);
		if (!draft) return;
		({ checked, reason } = draft);
		restored = true;
	});

	function clear() {
		dropDraft(draftKey);
		checked = [];
		reason = '';
		restored = false;
	}

	const duration = $derived(prefersReducedMotion.current ? 0 : 250);

	// Keeps the ticked boxes after an error and blocks double taps
	const submit: SubmitFunction = () => {
		pending = true;
		return async ({ result, update }) => {
			if (result.type === 'redirect') {
				sent = true;
				dropDraft(draftKey);
			}
			await update({ reset: false });
			pending = false;
		};
	};
</script>

<svelte:head><title>Cek Kelayakan · Sigap-TB</title></svelte:head>

<div class="mx-auto flex min-h-[calc(100dvh-3rem)] max-w-md flex-col md:max-w-xl lg:max-w-2xl">
	<header class="relative mb-4 flex h-11 items-center justify-center">
		<a
			href={resolve('/app/laboran/sampel')}
			aria-label="Kembali"
			class="absolute left-0 flex size-11 items-center justify-center text-primary"
		>
			<ArrowLeft size={22} />
		</a>
		<h1 class="text-xl font-semibold">Pindai QR Sampel</h1>
	</header>

	{#if restored}
		<div class="mb-3"><DraftNotice onremove={clear} /></div>
	{/if}

	<SampleSummary specimen={data.specimen} />

	<form id="accept" method="POST" action="?/accept" use:enhance={submit} class="mt-5 pb-6">
		<fieldset>
			<legend class="mb-2 text-sm text-muted">Centang berdasarkan pemeriksaan Anda.</legend>
			<div class="grid gap-2">
				{#each ELIGIBILITY_CHECKS as item (item)}
					<label
						class="flex min-h-11 cursor-pointer items-center gap-3 rounded-field border border-[#e6ece9] px-4 py-3 text-sm font-medium shadow-[0_2px_7px_rgb(41_104_132/0.1)] transition active:scale-[0.98] has-checked:border-primary has-checked:bg-primary-soft"
					>
						<span class="relative flex size-5 shrink-0">
							<input
								type="checkbox"
								name="check"
								value={item}
								bind:group={checked}
								class="peer size-5 cursor-pointer appearance-none rounded-xs border border-[#767676] bg-white transition-colors checked:border-primary checked:bg-primary focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
							/>
							<span
								class="pointer-events-none absolute inset-0 flex scale-0 items-center justify-center text-white transition-transform peer-checked:scale-100 motion-reduce:transition-none"
							>
								<Check size={14} strokeWidth={3} />
							</span>
						</span>
						{item}
					</label>
				{/each}
			</div>
		</fieldset>

		{#if form?.message}
			<p role="alert" transition:slide={{ duration }} class="pt-3 text-sm text-red-700">
				{form.message}
			</p>
		{/if}
	</form>

	<BottomBar>
		<Button
			type="button"
			variant="outline"
			class="w-2/5! shrink-0 border-2"
			disabled={pending}
			onclick={() => (sheet = true)}
		>
			Tidak Layak
		</Button>
		<Button type="submit" form="accept" disabled={pending}>Layak, Lanjut</Button>
	</BottomBar>
</div>

<Sheet bind:open={sheet} label="Alasan tidak layak">
	<h2 class="text-xl font-bold">Alasan tidak layak</h2>
	<form method="POST" action="?/reject" use:enhance={submit} class="mt-4">
		<label class="block text-sm">
			Alasan
			<textarea
				name="reason"
				rows="4"
				maxlength="300"
				bind:value={reason}
				placeholder="Tulis alasan ketidaklayakan pemeriksaan."
				class="mt-1.5 w-full resize-none rounded-field border border-line p-3 focus:border-primary focus:outline-none"
			></textarea>
		</label>
		{#if form?.reasonMessage}
			<p role="alert" class="text-sm text-red-700">{form.reasonMessage}</p>
		{/if}
		<Button type="submit" class="mt-3" disabled={pending}>Minta Sampel Ulang</Button>
		<button
			type="button"
			onclick={() => (sheet = false)}
			class="mt-3 h-11 w-full cursor-pointer text-sm font-semibold text-primary"
		>
			Batal
		</button>
	</form>
</Sheet>

<LeaveGuard
	active={() => !sent && (checked.length > 0 || reason.trim() !== '')}
	onsave={() => saveDraft<Draft>(draftKey, { checked: [...checked], reason })}
	ondiscard={() => dropDraft(draftKey)}
/>
