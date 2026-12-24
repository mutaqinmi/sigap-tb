<script lang="ts">
	type Props = { deadline: number; class?: string };

	let { deadline, class: className }: Props = $props();

	let now = $state(Date.now());

	$effect(() => {
		now = Date.now();
		const timer = setInterval(() => (now = Date.now()), 1000);
		return () => clearInterval(timer);
	});

	const clock = $derived.by(() => {
		const left = Math.max(0, Math.round((deadline - now) / 1000));
		return [Math.floor(left / 3600), Math.floor(left / 60) % 60, left % 60]
			.map((part) => String(part).padStart(2, '0'))
			.join(' : ');
	});
</script>

<p class={['tabular-nums', className]} role="timer">{clock}</p>