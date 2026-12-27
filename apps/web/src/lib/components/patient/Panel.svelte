<script lang="ts">
	import type { Snippet } from 'svelte';

	let { title, children }: { title: string; children: Snippet } = $props();
</script>

<section class="rounded-lg border border-[#eaeaea] bg-[#f6f6f6] p-[3px]">
	<h2 class="px-2.5 py-1.5 text-sm leading-6 font-semibold">{title}</h2>
	<div class="rounded-[5px] border border-[#eaeaea] bg-white p-2.5">
		{@render children()}
	</div>
</section>
