<script lang="ts">
	import { Sparkles } from '@lucide/svelte';
	import type { Snippet } from 'svelte';

	let { children }: { children: Snippet } = $props();
</script>

<div class="flex items-start gap-2">
	<span
		class="flex size-7 shrink-0 items-center justify-center rounded-full bg-[#e9eeff] text-[#2f4bb8]"
		aria-hidden="true"
	>
		<Sparkles size={15} />
	</span>
	<div class="max-w-[280px]">
		<div class="rounded-2xl rounded-bl-sm bg-[#e9eeff] px-3 py-2.5 text-sm leading-[21px]">
			{@render children()}
		</div>
		<p class="pt-1.5 pl-1 text-[11px] font-semibold text-neutral-500">Disusun agent</p>
	</div>
</div>
