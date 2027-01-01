<script lang="ts">
	import type { LayoutProps } from './$types';
	let { children }: LayoutProps = $props();
</script>

<div class="specimen-pages">
	{@render children()}
</div>

<style>
	.specimen-pages {
		display: contents;
		--color-primary: #2f7791;
		--color-line: #eaeaea;
		--color-surface: #f6f6f6;
		--color-muted: #737373;
	}
	.specimen-pages :global(button.rounded-full) {
		height: 46px;
		box-shadow: none;
		font-weight: 600;
	}
	.specimen-pages :global(button.rounded-lg) {
		box-shadow: none;
	}
</style>
