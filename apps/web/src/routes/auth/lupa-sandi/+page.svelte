<script lang="ts">
	import { resolve } from '$app/paths';
	import Card from '#lib/components/Card.svelte';
</script>

<svelte:head><title>Lupa kata sandi · Sigap-TB</title></svelte:head>

<main class="flex min-h-dvh items-center justify-center px-5 py-8 md:bg-surface">
	<Card class="w-full max-w-sm space-y-4 md:max-w-md md:p-8">
		<h1 class="text-xl font-bold">Lupa kata sandi</h1>
		<p>Hubungi programer di fasilitas kesehatan Anda untuk meminta kata sandi sementara.</p>
		<a class="font-semibold text-primary" href={resolve('/auth/login')}>Kembali ke halaman masuk</a>
	</Card>
</main>
