<script lang="ts">
	import { ArrowLeft, Send } from '@lucide/svelte';
	import { tick } from 'svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { fly } from 'svelte/transition';
	import { resolve } from '$app/paths';
	import Dialog from '#lib/components/Dialog.svelte';
	import Button from '#lib/components/Button.svelte';
	import BotMessage from '#lib/components/patient/BotMessage.svelte';
	import VisitCard from '#lib/components/patient/VisitCard.svelte';
	import {
		createQuery,
		createInfiniteQuery,
		type InfiniteData,
		createMutation,
		useQueryClient
	} from '@tanstack/svelte-query';
	import { api, type Schema } from '#lib/api.ts';
	import { readApi } from '#lib/queries/read.ts';
	import { patientHome } from '#lib/queries/patientHome.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	const home = createQuery(() => patientHome(data.user));
	const next = $derived(home.data?.visits[0]);
	const client = useQueryClient();
	const patient = $derived(
		home.data?.linked && data.user.patient_ids.length === 1 ? data.user.patient_ids[0] : null
	);
	const key = $derived([
		'complaint-history',
		data.user.id,
		patient,
		data.user.is_companion,
		'active'
	]);
	const history = createInfiniteQuery(() => ({
		queryKey: key,
		enabled: !!patient,
		refetchOnMount: 'always',
		refetchOnWindowFocus: false,
		gcTime: 0,
		initialPageParam: null as number | null,
		getNextPageParam: (page: Schema['ComplaintHistory']) => page.before ?? undefined,
		queryFn: ({ signal, pageParam }) =>
			readApi(
				signal,
				'/api/v1/agent/complaint-history',
				'?active_only=true&patient_id=' + patient + (pageParam ? '&before=' + pageParam : '')
			)
	}));
	let openedFor: string | null = null;
	$effect(() => {
		if (patient && history.data && openedFor !== patient) {
			openedFor = patient;
			void showLatest(true);
		}
	});
	async function loadOlder() {
		if (window.scrollY > 100 || busy || !history.hasNextPage || history.isFetching) return;
		const top = window.scrollY;
		const height = document.documentElement.scrollHeight;
		await history.fetchNextPage();
		await tick();
		window.scrollTo({
			top: top + document.documentElement.scrollHeight - height,
			behavior: 'instant'
		});
	}
	let pendingText = $state('');
	const messages = $derived.by(() => {
		const turns = (
			pendingText && !history.data?.pages[0].thread_id ? [] : (history.data?.pages ?? [])
		)
			.slice()
			.reverse()
			.flatMap((page) => page.turns);
		const items = turns.flatMap((turn) => [
			{ id: turn.id * 2, text: turn.message, reply: false },
			{ id: turn.id * 2 + 1, text: turn.reply, reply: true }
		]);
		if (pendingText) items.push({ id: -1, text: pendingText, reply: false });
		return items;
	});
	let draft = $state('');
	let newThread: string | undefined;
	let attempt: { text: string; key: string } | undefined;
	const submit = createMutation(() => ({
		mutationFn: async (text: string) => {
			const id = patient;
			let thread = history.data?.pages[0].thread_id ?? newThread;
			if (!id) throw new Error('Akun belum terhubung.');
			if (!thread) {
				const res = await api.post<Schema['ThreadRead']>('/agent/threads', {
					purpose: 'complaint',
					patient_id: id,
					simulation: false
				} satisfies Schema['ThreadCreate']);
				thread = res.data.id;
				newThread = thread;
			}
			if (!attempt || attempt.text !== text) attempt = { text, key: crypto.randomUUID() };
			const { data: reply } = await api.post<Schema['Reply']>(
				'/agent/chat',
				{ thread_id: thread, message: text, conversational: true } satisfies Schema['ChatRequest'],
				{ headers: { 'Idempotency-Key': attempt.key } }
			);
			if (reply.simulation || !reply.reply || !reply.thread_id || !reply.turn_id)
				throw new Error('Belum ada konfirmasi.');
			return {
				thread: reply.thread_id,
				reply: reply.reply,
				turnId: reply.turn_id,
				version: reply.version,
				closed: reply.chat_closed,
				isDraft: reply.draft
			};
		},
		onSuccess: ({ thread, reply, turnId, version, closed, isDraft }, text) => {
			client.setQueryData<InfiniteData<Schema['ComplaintHistory']>>(key, (previous) => {
				if (!previous) return previous;
				const [latest, ...older] = previous.pages;
				const same = !closed && latest.thread_id === thread;
				return {
					pageParams: same ? previous.pageParams : [null],
					pages: [
						{
							before: same ? latest.before : null,
							thread_id: closed ? null : thread,
							version: closed ? null : version,
							draft: isDraft,
							turns: [...(same ? latest.turns : []), { id: turnId, message: text, reply }]
						},
						...(same ? older : [])
					]
				};
			});
			newThread = undefined;
			attempt = undefined;
			pendingText = '';
			void showLatest();
		},
		onError: (_, text) => {
			newThread = undefined;
			void history.refetch();
			pendingText = '';
			draft = text;
			void showLatest();
		}
	}));
	let confirming = $state(false);
	const reset = createMutation(() => ({
		mutationFn: async () => {
			const page = history.data?.pages[0];
			if (!page?.thread_id || !page.version) return;
			await api.post('/agent/threads/' + page.thread_id + '/close', {
				expected_version: page.version
			} satisfies Schema['Version']);
		},
		onSuccess: () => {
			client.setQueryData<InfiniteData<Schema['ComplaintHistory']>>(key, {
				pages: [{ thread_id: null, version: null, draft: false, turns: [] }],
				pageParams: [null]
			});
			newThread = undefined;
			attempt = undefined;
			draft = '';
			submit.reset();
			window.scrollTo({ top: 0, behavior: 'instant' });
		},
		onError: () => {
			void history.refetch();
		}
	}));
	const typing = $derived(Boolean(pendingText));
	const busy = $derived(typing || reset.isPending);
	function startFresh() {
		if (busy || !history.data || history.isFetching) return;
		if (history.data.pages[0].draft || draft.trim()) confirming = true;
		else reset.mutate();
	}
	const motion = $derived({ y: 12, duration: prefersReducedMotion.current ? 0 : 220 });

	async function showLatest(initial = false) {
		await tick();
		window.scrollTo({
			top: document.documentElement.scrollHeight,
			behavior: initial || prefersReducedMotion.current ? 'instant' : 'smooth'
		});
	}

	function send(event: SubmitEvent) {
		event.preventDefault();
		const text = draft.trim();
		if (!text || !history.data || history.isFetching || busy) return;

		pendingText = text;
		draft = '';
		submit.mutate(text);
		void showLatest();
	}
</script>

<svelte:window onscroll={loadOlder} />
<svelte:head><title>Asisten Keluhan · Sigap-TB</title></svelte:head>

<div class="mx-auto max-w-md pb-28">
	<header class="grid grid-cols-[44px_1fr_auto] items-center pb-6">
		<a
			href={resolve('/app/pasien')}
			aria-label="Kembali"
			class="flex size-11 items-center justify-center rounded-full text-primary transition active:scale-90"
		>
			<ArrowLeft size={24} />
		</a>
		<h1 class="text-base font-semibold sm:text-xl">Asisten Keluhan</h1>
		<button
			type="button"
			class="min-h-11 cursor-pointer text-sm font-semibold text-primary disabled:opacity-50"
			disabled={busy || !history.data || history.isFetching || (!messages.length && !draft.trim())}
			onclick={startFresh}
		>
			Keluhan baru
		</button>
	</header>

	<div class="grid gap-4" role="log" aria-live="polite">
		<BotMessage>
			Ceritakan keluhan {data.user.is_companion ? 'pasien' : 'Anda'} tanpa nama atau nomor identitas.
			Gemini membantu merangkum keluhan untuk Programer setelah informasinya cukup. Dalam keadaan darurat,
			segera ke IGD atau hubungi 119.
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
		{#if history.isError}<p role="alert">
				Riwayat percakapan gagal dimuat. Muat ulang halaman.
			</p>{/if}
		{#if reset.isError}<p role="alert">
				Percakapan belum ditutup. Periksa pesan terbaru dan coba lagi.
			</p>{/if}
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
			aria-label={data.user.is_companion ? 'Tulis keluhan pasien' : 'Tulis keluhan Anda'}
			placeholder={data.user.is_companion ? 'Tulis keluhan pasien' : 'Tulis keluhan Anda'}
			autocomplete="off"
			maxlength="500"
			disabled={busy}
			bind:value={draft}
			class="h-10 min-w-0 flex-1 bg-transparent px-3 text-sm focus:outline-none"
		/>
		<button
			type="submit"
			aria-label="Kirim"
			disabled={!draft.trim() || busy || !home.data?.linked || !history.data || history.isFetching}
			class="flex size-11 shrink-0 cursor-pointer items-center justify-center rounded-full bg-primary text-white transition active:scale-90 disabled:cursor-default disabled:opacity-50"
		>
			<Send size={20} />
		</button>
	</form>
	<p class="pt-1.5 text-center text-xs text-neutral-500">
		Pesan dikirim ke petugas fasilitas kesehatan {data.user.is_companion ? 'pasien' : 'Anda'}.
	</p>
</div>

<Dialog open={confirming} label="Mulai keluhan baru" onclose={() => (confirming = false)}>
	<h2 class="text-lg font-bold">Mulai keluhan baru?</h2>
	<p class="mt-2 mb-5 text-sm text-muted">
		Draf keluhan ini belum dikirim ke Programer. Jika dilanjutkan, draf tidak bisa dibuka kembali.
	</p>
	<Button
		onclick={() => {
			confirming = false;
			reset.mutate();
		}}
	>
		Mulai keluhan baru
	</Button>
	<Button class="mt-3" variant="outline" onclick={() => (confirming = false)}>Batal</Button>
</Dialog>
