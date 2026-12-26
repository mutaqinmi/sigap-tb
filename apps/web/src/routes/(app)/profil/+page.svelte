<script lang="ts">
	import { enhance } from '$app/forms';
	import Button from '#lib/components/Button.svelte';
	import Card from '#lib/components/Card.svelte';
	import { ROLE_LABELS } from '#lib/roles.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<svelte:head><title>Profil · Sigap-TB</title></svelte:head>

<h1 class="text-xl font-bold">Profil</h1>
<Card class="mt-4 max-w-md">
	<p class="font-bold">{data.user.name}</p>
	<p class="text-sm text-muted">{ROLE_LABELS[data.user.role]} · {data.user.username}</p>
	<form method="POST" action="?/logout" class="mt-4" use:enhance>
		<Button type="submit" variant="outline">Keluar</Button>
	</form>
</Card>
