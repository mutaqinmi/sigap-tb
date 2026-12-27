<script lang="ts">
	import { FileClock } from '@lucide/svelte';

	let { onremove }: { onremove: () => void } = $props();
</script>

<div
	role="status"
	class="mt-3 flex items-center gap-2 rounded-field border border-primary bg-primary-soft pl-3 text-xs text-primary"
>
	<FileClock size={16} class="shrink-0" />
	<span class="min-w-0 flex-1">Draf sebelumnya dipulihkan.</span>
	<button type="button" onclick={onremove} class="h-10 shrink-0 cursor-pointer px-3 font-bold">
		Hapus Draf
	</button>
</div>
