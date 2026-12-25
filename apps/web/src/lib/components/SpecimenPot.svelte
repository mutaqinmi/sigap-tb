<script lang="ts">
	let { class: className = 'size-24' }: { class?: string } = $props();
</script>

<!-- Temporary drawing of the specimen pot until the Figma image is exported -->
<svg viewBox="0 0 96 96" class={['shrink-0', className]} aria-hidden="true">
	<ellipse cx="48" cy="86" rx="28" ry="6" fill="#d5ebe8" />
	<rect x="28" y="24" width="40" height="62" rx="8" fill="#eef6fa" stroke="#a9c6d3" />
	<path d="M29 70q10-5 19 0t19 0v8q0 7-7 7H36q-7 0-7-7z" fill="#e9d48a" />
	<rect x="35" y="42" width="26" height="22" rx="2" fill="#fff" />
	<path d="M40 49h16M40 55h11" stroke="#a9c6d3" stroke-width="2" />
	<rect x="24" y="12" width="48" height="15" rx="5" fill="#4f98a6" />
	<path d="M32 15v9m8-9v9m8-9v9m8-9v9m8-9v9" stroke="#3b7d8b" stroke-width="2" />
</svg>