<script lang="ts">
	import Detail from '../+page.svelte';
	import type { PageProps } from './$types';
	let props: PageProps = $props();
</script>

<Detail {...props} />
