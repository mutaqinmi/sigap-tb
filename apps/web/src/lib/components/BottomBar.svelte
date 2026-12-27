<script lang="ts">
	import type { Snippet } from 'svelte';

	let { children }: { children: Snippet } = $props();
</script>

<!--
	Stays at the bottom of the screen like the menu bar. It must be a direct child of an element
	that spans the whole page content, otherwise "sticky" has no room to work.
-->
<div
	class="sticky bottom-0 z-20 -mx-5 mt-auto -mb-6 flex gap-3 rounded-t-card border-t border-line bg-white px-5 pt-3 pb-[calc(1rem+env(safe-area-inset-bottom))] shadow-nav lg:-mx-8 lg:px-8 print:hidden"
>
	{@render children()}
</div>
