<script lang="ts">
	import pot from '#lib/assets/icon-sampel.png';

	let { class: className = 'size-24' }: { class?: string } = $props();
</script>

<img src={pot} alt="" width="94" height="94" class={['shrink-0 object-contain', className]} />
