<script lang="ts">
	import { Check, Copy } from '@lucide/svelte';
	import Button from '#lib/components/Button.svelte';
	import Dialog from '#lib/components/Dialog.svelte';

	// Shown while there is a password; it cannot be seen again afterwards
	type Props = { password: string; name: string; ondone: () => void };

	let { password, name, ondone }: Props = $props();

	let copied = $state<boolean>();

	async function copy() {
		try {
			await navigator.clipboard.writeText(password);
			copied = true;
		} catch {
			// The clipboard is unavailable outside https and localhost
			copied = false;
		}
	}

	function done() {
		copied = undefined;
		ondone();
	}
</script>

<Dialog open={Boolean(password)} label="Kata sandi baru" onclose={done}>
	<h2 class="text-lg font-bold">Password berhasil dibuat</h2>
	<p class="mt-1 text-sm">Berikan kepada <strong>{name}</strong></p>
	<div class="mt-5 flex items-center gap-2 rounded-field bg-primary-soft py-2 pr-2 pl-4">
		<output class="min-w-0 flex-1 text-xl font-semibold tracking-widest break-all text-primary">
			{password}
		</output>
		<button
			type="button"
			onclick={copy}
			aria-label="Salin kata sandi"
			class="flex size-11 shrink-0 cursor-pointer items-center justify-center text-primary"
		>
			{#if copied}<Check size={20} />{:else}<Copy size={20} />{/if}
		</button>
	</div>
	<p role="status" class="mt-2 min-h-4 text-xs text-muted">
		{#if copied}Tersalin.{:else if copied === false}Tidak bisa menyalin, catat manual.{/if}
	</p>
	<Button class="mt-3" onclick={done}>Selesai</Button>
</Dialog>
