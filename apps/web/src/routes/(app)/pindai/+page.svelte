<script lang="ts">
	import { ArrowLeft, Upload } from '@lucide/svelte';
	import { onMount, tick } from 'svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { slide } from 'svelte/transition';
	import { enhance } from '$app/forms';
	import { resolve } from '$app/paths';
	import { parseSpecimenQr } from '#lib/qr.ts';

	let video: HTMLVideoElement;
	let box: HTMLDivElement;
	let photoInput: HTMLInputElement;
	let sender: HTMLFormElement;
	let scanner: import('qr-scanner').default | undefined;

	let code = $state('');
	let live = $state(false);
	let busy = false;
	let message = $state('');

	const duration = $derived(prefersReducedMotion.current ? 0 : 250);

	onMount(() => {
		let closed = false;

		const start = async () => {
			const { default: QrScanner } = await import('qr-scanner');
			if (closed) return;
			scanner = new QrScanner(video, (result) => void handle(result.data), {
				preferredCamera: 'environment',
				calculateScanRegion: scanRegion,
				returnDetailedScanResult: true
			});
			try {
				await scanner.start();
				live = true;
			} catch {
				message = 'Kamera tidak bisa dibuka. Tekan Unggah gambar untuk memilih foto QR.';
			}
			// The page may have been left while the camera was still starting
			if (closed) scanner.destroy();
		};
		void start();

		return () => {
			closed = true;
			scanner?.destroy();
		};
	});

	// The camera picture is cropped to fill the screen, so the box on screen is converted
	// to camera pixels. A small margin forgives a QR that is not exactly inside it.
	function scanRegion(source: HTMLVideoElement) {
		const { videoWidth, videoHeight, clientWidth, clientHeight } = source;
		const scale = Math.max(clientWidth / videoWidth, clientHeight / videoHeight);
		const size = Math.round(Math.min((box.offsetWidth / scale) * 1.1, videoWidth, videoHeight));
		return {
			x: Math.round((videoWidth - size) / 2),
			y: Math.round((videoHeight - size) / 2),
			width: size,
			height: size,
			downScaledWidth: Math.min(size, 600),
			downScaledHeight: Math.min(size, 600)
		};
	}

	async function handle(text: string) {
		if (busy) return;
		const found = parseSpecimenQr(text);
		if (!found) {
			message = 'QR ini bukan QR sampel Sigap-TB.';
			return;
		}
		busy = true;
		message = '';
		code = found;
		await tick();
		sender.requestSubmit();
	}

	async function readPhoto() {
		const file = photoInput.files?.[0];
		if (!file) return;
		try {
			const { default: QrScanner } = await import('qr-scanner');
			const result = await QrScanner.scanImage(file, { returnDetailedScanResult: true });
			await handle(result.data);
		} catch {
			message = 'QR tidak terbaca. Pilih gambar lain yang lebih jelas.';
		}
		photoInput.value = '';
	}
</script>

<svelte:head><title>Pindai QR Spesimen · Sigap-TB</title></svelte:head>

<div class="-mx-5 -my-6 flex h-dvh flex-col md:mx-auto md:max-w-2xl lg:my-0 lg:h-[80dvh]">
	<header class="relative flex h-18 shrink-0 items-center justify-center">
		<a
			href={resolve('/(app)/[section]', { section: 'beranda' })}
			aria-label="Kembali"
			class="absolute left-5 flex size-11 items-center justify-center text-primary"
		>
			<ArrowLeft size={22} />
		</a>
		<h1 class="text-xl font-semibold">Pindai QR Spesimen</h1>
	</header>

	<div class="relative min-h-0 flex-1 overflow-hidden bg-black lg:rounded-field">
		<video bind:this={video} class="size-full object-cover" playsinline muted></video>

		<div
			bind:this={box}
			class="pointer-events-none absolute top-1/2 left-1/2 aspect-square w-[min(78%,22rem,48dvh)] -translate-x-1/2 -translate-y-1/2"
			aria-hidden="true"
		>
			{#each ['top-0 left-0 border-t-4 border-l-4 rounded-tl-3xl', 'top-0 right-0 border-t-4 border-r-4 rounded-tr-3xl', 'bottom-0 left-0 border-b-4 border-l-4 rounded-bl-3xl', 'bottom-0 right-0 border-b-4 border-r-4 rounded-br-3xl'] as corner (corner)}
				<span class={['absolute size-12 border-primary', corner]}></span>
			{/each}
			{#if live}<span class="scan-line absolute inset-x-3 h-0.5 bg-primary"></span>{/if}
		</div>

		{#if message}
			<p
				role="alert"
				transition:slide={{ duration }}
				class="absolute inset-x-5 top-5 rounded-field bg-white p-3 text-sm text-red-700"
			>
				{message}
			</p>
		{/if}

		<button
			type="button"
			onclick={() => photoInput.click()}
			class="absolute right-4 bottom-5 flex cursor-pointer flex-col items-center gap-1.5 text-xs font-semibold text-white transition active:scale-90"
		>
			<span
				class="flex size-14 items-center justify-center rounded-full border-2 border-white bg-black/40"
			>
				<Upload size={24} />
			</span>
			Unggah gambar
		</button>
		<input
			bind:this={photoInput}
			type="file"
			accept="image/*"
			class="hidden"
			onchange={readPhoto}
		/>
	</div>
</div>

<form
	bind:this={sender}
	method="POST"
	use:enhance={() =>
		async ({ result, update }) => {
			if (result.type === 'redirect') return update();
			message = 'Sampel tidak ditemukan.';
			// Waits a moment so the same QR is not sent again right away
			setTimeout(() => (busy = false), 2000);
		}}
>
	<input type="hidden" name="code" value={code} />
</form>

<style>
	.scan-line {
		top: 50%;
	}

	@media (prefers-reduced-motion: no-preference) {
		.scan-line {
			animation: sweep 2s ease-in-out infinite alternate;
		}
	}

	@keyframes sweep {
		from {
			top: 10%;
		}
		to {
			top: 90%;
		}
	}
</style>
