<script lang="ts">
	import { TriangleAlert } from '@lucide/svelte';
	import { beforeNavigate, goto } from '$app/navigation';
	import Button from '#lib/components/Button.svelte';
	import Dialog from '#lib/components/Dialog.svelte';

	type Props = {
		// True while there is something that would be lost
		active: () => boolean;
		onsave: () => void;
		ondiscard: () => void;
	};

	let { active, onsave, ondiscard }: Props = $props();

	let target = $state<{ url: URL; delta?: number }>();
	let allowed = false;

	beforeNavigate((navigation) => {
		if (allowed || !active()) return;
		// Closing or reloading the tab: only the browser's own warning is possible
		if (navigation.type === 'leave') return navigation.cancel();
		const url = navigation.to?.url;
		const from = navigation.from?.url;
		// window.location is already the new address when the back button is used
		if (!url || (url.pathname === from?.pathname && url.search === from?.search)) return;

		navigation.cancel();
		target = { url, delta: navigation.type === 'popstate' ? navigation.delta : undefined };
	});

	function leave(keep: boolean) {
		const next = target;
		if (!next) return;
		if (keep) onsave();
		else ondiscard();

		allowed = true;
		target = undefined;
		// The back button must go back in history, not add a new entry
		if (next.delta) history.go(next.delta);
		// eslint-disable-next-line svelte/no-navigation-without-resolve -- the address being visited
		else void goto(next.url);
	}
</script>

<Dialog
	open={Boolean(target)}
	label="Keluar dari halaman ini?"
	onclose={() => (target = undefined)}
>
	<TriangleAlert size={36} class="mx-auto text-amber-600" />
	<h2 class="mt-3 text-lg font-bold">Keluar dari halaman ini?</h2>
	<p class="mt-1 text-sm text-muted">
		Isian belum dikirim. Draf tersimpan selama aplikasi tidak ditutup atau dimuat ulang.
	</p>
	<Button class="mt-5" onclick={() => (target = undefined)}>Lanjutkan Mengisi</Button>
	<Button variant="outline" class="mt-3 border-2" onclick={() => leave(true)}>
		Simpan Draf &amp; Keluar
	</Button>
	<button
		type="button"
		onclick={() => leave(false)}
		class="mt-2 h-11 w-full cursor-pointer text-sm font-semibold text-red-700"
	>
		Buang Isian
	</button>
</Dialog>
