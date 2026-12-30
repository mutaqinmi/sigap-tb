<script lang="ts">
	import { ArrowLeft, Check, Phone, Send } from '@lucide/svelte';
	import { onDestroy, tick } from 'svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { fly } from 'svelte/transition';
	import { resolve } from '$app/paths';
	import BotMessage from '#lib/components/patient/BotMessage.svelte';
	import VisitCard from '#lib/components/patient/VisitCard.svelte';
	import { replyTo, type Reply } from '#lib/assistant.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	type Message = { id: number; text: string; reply?: Reply };

	// The chat lives in this screen only and is gone after leaving it
	let messages = $state<Message[]>([]);
	let draft = $state('');
	let typing = $state(false);
	let timer: ReturnType<typeof setTimeout>;

	const motion = $derived({ y: 12, duration: prefersReducedMotion.current ? 0 : 220 });

	onDestroy(() => clearTimeout(timer));

	async function showLatest() {
		await tick();
		window.scrollTo({
			top: document.documentElement.scrollHeight,
			behavior: prefersReducedMotion.current ? 'auto' : 'smooth'
		});
	}

	function send(event: SubmitEvent) {
		event.preventDefault();
		const text = draft.trim();
		if (!text || typing) return;

		messages.push({ id: messages.length, text });
		draft = '';
		typing = true;
		void showLatest();

		timer = setTimeout(() => {
			const reply = replyTo(text);
			messages.push({ id: messages.length, text: reply.text, reply });
			typing = false;
			void showLatest();
		}, 700);
	}
</script>

<svelte:head><title>Asisten Keluhan · Sigap-TB</title></svelte:head>

<div class="mx-auto max-w-md pb-28">
	<header class="grid grid-cols-[44px_1fr_44px] items-center pb-6">
		<a
			href={resolve('/app/pasien')}
			aria-label="Kembali"
			class="flex size-11 items-center justify-center rounded-full text-primary transition active:scale-90"
		>
			<ArrowLeft size={24} />
		</a>
		<h1 class="text-center text-xl font-semibold">Asisten Keluhan</h1>
	</header>

	<div class="grid gap-4" role="log" aria-live="polite">
		<BotMessage>
			Halo, ceritakan keluhan yang Anda rasakan. Saya tidak mendiagnosis dan tidak memberi saran
			obat. Dalam keadaan darurat, segera ke IGD atau hubungi 119.
		</BotMessage>

		{#each messages as message (message.id)}
			<div in:fly={motion}>
				{#if !message.reply}
					<p
						class="ml-auto w-fit max-w-[280px] rounded-2xl rounded-br-sm bg-primary px-3 py-2.5 text-sm leading-[21px] break-words text-white"
					>
						{message.text}
					</p>
				{:else}
					<BotMessage>{message.text}</BotMessage>

					<div class="mt-2 ml-9">
						{#if message.reply.kind === 'urgent' || message.reply.kind === 'crisis'}
							<a
								href="tel:119"
								class="flex h-11 items-center justify-center gap-2 rounded-full bg-[#c62828] text-sm font-semibold text-white transition active:scale-95"
							>
								<Phone size={16} /> Hubungi 119
							</a>
						{:else if message.reply.kind === 'schedule' && data.nextVisit}
							<div class="rounded-2xl border border-primary p-3">
								<VisitCard {...data.nextVisit} />
								<a
									href={resolve('/app/pasien/jadwal')}
									class="mt-3 flex h-11 items-center justify-center rounded-full bg-primary text-sm font-semibold text-white transition active:scale-95"
								>
									Lihat di Halaman Jadwal
								</a>
							</div>
						{/if}

						{#if message.reply.kind !== 'schedule'}
							<div class="mt-2 flex gap-3 rounded-2xl border border-primary p-3">
								<Check size={18} class="shrink-0 text-primary" />
								<div>
									<p class="text-sm font-semibold text-primary">
										Ringkasan keluhan disiapkan untuk petugas.
									</p>
									<p class="pt-0.5 text-xs text-neutral-500">Simulasi · Tidak dikirim ke petugas</p>
								</div>
							</div>
						{/if}
					</div>
				{/if}
			</div>
		{/each}

		{#if typing}
			<div class="ml-9 flex gap-1" aria-label="Sedang menulis">
				{#each [0, 1, 2] as dot (dot)}
					<span
						class="size-2 rounded-full bg-[#2f4bb8]/50 motion-safe:animate-bounce"
						style:animation-delay="{dot * 0.12}s"
					></span>
				{/each}
			</div>
		{/if}
	</div>
</div>

<div
	class="fixed inset-x-0 bottom-0 bg-white px-5 pt-3 pb-[calc(0.75rem+env(safe-area-inset-bottom))] shadow-[0_-2px_8px_rgb(0_0_0/0.08)] lg:left-64"
>
	<form
		onsubmit={send}
		class="mx-auto flex max-w-md items-center rounded-full border-2 border-[#e8e8e8] p-1 transition-colors focus-within:border-primary"
	>
		<input
			aria-label="Tulis keluhan Anda"
			placeholder="Tulis keluhan Anda"
			autocomplete="off"
			maxlength="500"
			bind:value={draft}
			class="h-10 min-w-0 flex-1 bg-transparent px-3 text-sm focus:outline-none"
		/>
		<button
			type="submit"
			aria-label="Kirim"
			disabled={!draft.trim() || typing}
			class="flex size-11 shrink-0 cursor-pointer items-center justify-center rounded-full bg-primary text-white transition active:scale-90 disabled:cursor-default disabled:opacity-50"
		>
			<Send size={20} />
		</button>
	</form>
	<p class="pt-1.5 text-center text-xs text-neutral-500">Respon AI bukan diagnosis.</p>
</div>
