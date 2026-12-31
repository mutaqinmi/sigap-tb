<script lang="ts">
	import { ArrowLeft, Send } from '@lucide/svelte';
	import { tick } from 'svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { fly } from 'svelte/transition';
	import { resolve } from '$app/paths';
	import BotMessage from '#lib/components/patient/BotMessage.svelte';
	import VisitCard from '#lib/components/patient/VisitCard.svelte';
	import { createQuery, createMutation } from '@tanstack/svelte-query';
	import { api, type Schema } from '#lib/api.ts';
	import { patientHome } from '#lib/queries/patientHome.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const home = createQuery(() => patientHome(data.user));
	const next = $derived(home.data?.visits[0]);
	let messages = $state<{ id: number; text: string; reply?: boolean }[]>([]);
	let draft = $state('');
	let thread: string | undefined;
	let attempt: { text: string; key: string } | undefined;
	const submit = createMutation(() => ({
		mutationFn: async (text: string) => {
			const id =
				home.data?.linked && data.user.patient_ids.length === 1 ? data.user.patient_ids[0] : null;
			if (!id) throw new Error('Akun belum terhubung.');
			if (!thread) {
				const res = await api.post<Schema['ThreadRead']>('/agent/threads', {
					purpose: 'complaint',
					patient_id: id,
					simulation: false
				} satisfies Schema['ThreadCreate']);
				thread = res.data.id;
			}
			if (!attempt || attempt.text !== text) attempt = { text, key: crypto.randomUUID() };
			const { data: reply } = await api.post<Schema['Reply']>(
				'/agent/chat',
				{ thread_id: thread, message: text } satisfies Schema['ChatRequest'],
				{ headers: { 'Idempotency-Key': attempt.key } }
			);
			if (reply.simulation || !reply.complaint_id || !reply.reply)
				throw new Error('Belum ada konfirmasi.');
			return reply.reply;
		},
		onSuccess: (reply, text) => {
			messages.push(
				{ id: messages.length, text },
				{ id: messages.length + 1, text: reply, reply: true }
			);
			attempt = undefined;
			draft = '';
			void showLatest();
		}
	}));
	const typing = $derived(submit.isPending);
	const motion = $derived({ y: 12, duration: prefersReducedMotion.current ? 0 : 220 });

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

		submit.mutate(text);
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
			Setiap pesan akan dicatat sebagai keluhan dan dikirim ke petugas untuk ditinjau. Dalam keadaan
			darurat, segera ke IGD atau hubungi 119.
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
				{/if}
			</div>
		{/each}
		{#if next}<a
				class="block rounded-field border border-line p-3"
				href={resolve('/app/pasien/jadwal')}
			>
				<VisitCard {...next} />
			</a>{/if}
		{#if submit.isError}<p role="alert">
				Pengiriman belum terkonfirmasi. Periksa koneksi atau hubungi petugas.
			</p>{/if}
		{#if home.isError || (home.data && !home.data.linked)}<p role="alert">
				Data pasien tidak tersedia. Hubungi fasilitas kesehatan.
			</p>{/if}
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
			disabled={typing}
			bind:value={draft}
			class="h-10 min-w-0 flex-1 bg-transparent px-3 text-sm focus:outline-none"
		/>
		<button
			type="submit"
			aria-label="Kirim"
			disabled={!draft.trim() || typing || !home.data?.linked}
			class="flex size-11 shrink-0 cursor-pointer items-center justify-center rounded-full bg-primary text-white transition active:scale-90 disabled:cursor-default disabled:opacity-50"
		>
			<Send size={20} />
		</button>
	</form>
	<p class="pt-1.5 text-center text-xs text-neutral-500">
		Pesan dikirim ke petugas fasilitas kesehatan Anda.
	</p>
</div>
