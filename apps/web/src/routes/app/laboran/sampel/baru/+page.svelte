<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { ArrowLeft, Check, ChevronRight, Snowflake, Thermometer } from '@lucide/svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { superForm } from 'sveltekit-superforms';
	import { zod4 } from 'sveltekit-superforms/adapters';
	import Autocomplete from '#lib/components/Autocomplete.svelte';
	import BottomBar from '#lib/components/BottomBar.svelte';
	import Button from '#lib/components/Button.svelte';
	import DateField from '#lib/components/DateField.svelte';
	import DraftNotice from '#lib/components/DraftNotice.svelte';
	import ExperienceQuestions from '#lib/components/ExperienceQuestions.svelte';
	import FieldError from '#lib/components/FieldError.svelte';
	import FieldSelect from '#lib/components/FieldSelect.svelte';
	import LeaveGuard from '#lib/components/LeaveGuard.svelte';
	import Sheet from '#lib/components/Sheet.svelte';
	import { dropDraft, readDraft, saveDraft } from '#lib/drafts.ts';
	import { ANSWERS, methodOf, PERIODS, SCREENING_QUESTIONS } from '#lib/sampleForm.ts';
	import { STEP_SCHEMAS } from '#lib/schemas/sample.ts';
	import { CATEGORIES } from '#lib/specimens.ts';
	import type { PageProps } from './$types';

	type Patient = {
		name: string;
		sex: string;
		birthDate: string;
		phone: string;
		experience: { tb_history?: string; tb_last?: string; complaint?: string } | null;
	};

	const STEPS = ['Data Pasien', 'Skrining', 'Lab Sampel'];
	const STORAGE = [
		{ value: 'room', title: 'Suhu ruang', note: '24 jam ketahanan', icon: Thermometer },
		{
			value: 'fridge',
			title: 'Refrigerator 2 sampai 8 °C',
			note: '7 hari ketahanan',
			icon: Snowflake
		}
	];
	const box =
		'h-12 w-full rounded-field border border-line bg-white px-3.5 text-sm font-medium normal-case text-ink focus:border-primary focus:outline-none';
	const locked = `${box} bg-surface! text-muted!`;
	const caption = 'text-xs font-semibold uppercase text-muted';
	const card =
		'flex cursor-pointer items-center gap-3 rounded-field border border-line p-3.5 text-sm has-checked:border-primary has-checked:bg-primary-soft';

	let { data }: PageProps = $props();

	let step = $state(0);
	let patient = $state<Patient | null>(null);
	let matches = $state<{ nik: string; name: string }[]>([]);
	let unknown = $state(false);
	let sheet = $state(false);
	let choice = $state('origin');
	let search = $state('');
	let picked = $state('');
	let facilityError = $state('');
	let request: AbortController | undefined;
	let restored = $state(false);
	let sent = false;

	const initial = untrack(() => ({ ...data.form.data }));
	const draftKey = untrack(() => `${data.user.username}:sample`);

	const { form, errors, submitting, enhance, validateForm, options } = superForm(
		untrack(() => data.form),
		{
			validators: zod4(STEP_SCHEMAS[0]),
			resetForm: false,
			// Only the last step is sent, the others are checked and then skipped
			async onSubmit({ cancel }) {
				if (step === 2) return;
				cancel();
				const result = await validateForm({ update: true });
				if (step === 0 && result.valid && !patient) {
					$errors.nik = ['NIK belum terdaftar di Programer TB.'];
					return;
				}
				if (result.valid) show(step + 1);
			},
			onResult({ result }) {
				if (result.type !== 'redirect') return;
				sent = true;
				dropDraft(draftKey);
			},
			// Goes back to the step that has the message
			onUpdated({ form: updated }) {
				if (updated.errors.nik) show(0);
			}
		}
	);

	const dirty = () =>
		Object.entries($form).some(([name, value]) => value !== initial[name as keyof typeof initial]);

	type Draft = { values: typeof $form; step: number; patient: Patient | null };

	const keep = () =>
		saveDraft<Draft>(draftKey, { values: { ...$form }, step, patient: $state.snapshot(patient) });

	onMount(() => {
		const draft = readDraft<Draft>(draftKey);
		if (!draft) return;
		$form = { ...draft.values };
		patient = draft.patient;
		show(draft.step);
		restored = true;
	});

	function clear() {
		dropDraft(draftKey);
		$form = { ...initial };
		$errors = {};
		patient = null;
		matches = [];
		unknown = false;
		search = picked = '';
		restored = false;
		show(0);
	}

	function show(next: number) {
		step = next;
		options.validators = zod4(STEP_SCHEMAS[step]);
		window.scrollTo({ top: 0 });
	}

	const suggestions = $derived(
		matches.map((item) => ({ value: item.nik, label: item.nik, detail: item.name }))
	);
	const facilityItems = $derived(
		data.facilities
			.filter((name) => name.toLowerCase().includes(search.trim().toLowerCase()))
			.map((name) => ({ value: name, label: name }))
	);
	const method = $derived(methodOf($form.period));
	const phoneRegistered = $derived(Boolean(patient?.phone));
	const birthDate = $derived(
		patient
			? new Intl.DateTimeFormat('id-ID', { dateStyle: 'long', timeZone: 'UTC' }).format(
					new Date(patient.birthDate)
				)
			: ''
	);

	// Fills everything the patient already has, the officer only verifies it
	function use(next: Patient | null) {
		patient = next;
		$form.phone = next?.phone ?? '';
		$form.tb_history = next?.experience?.tb_history ?? '';
		$form.tb_last = next?.experience?.tb_last ?? '';
		$form.complaint = next?.experience?.complaint ?? '';
		$form.complaint_other = '';
	}

	async function lookup(nik: string) {
		request?.abort();
		request = new AbortController();
		if (patient) use(null);
		unknown = false;
		if (!/^\d{1,16}$/.test(nik)) {
			matches = [];
			return;
		}
		try {
			const response = await fetch(resolve('/app/laboran/sampel/baru/pasien'), {
				method: 'POST',
				headers: { 'content-type': 'application/json' },
				body: JSON.stringify({ nik }),
				signal: request.signal
			});
			const result = (await response.json()) as {
				matches: { nik: string; name: string }[];
				patient: Patient | null;
			};
			// A complete NIK needs no list anymore
			matches = result.patient ? [] : result.matches;
			unknown = nik.length === 16 && !result.patient;
			if (result.patient) {
				use(result.patient);
				$errors.nik = undefined;
			}
		} catch {
			// Replaced by a newer keystroke, or offline: the step cannot be passed without a patient
		}
	}

	function select(item: { value: string }) {
		$form.nik = item.value;
		void lookup(item.value);
	}

	function pickFacility(item: { value: string }) {
		search = picked = item.value;
		facilityError = '';
	}

	function choose() {
		const name = choice === 'origin' ? data.originFacility : picked;
		if (!name) {
			facilityError = 'Pilih faskes dari daftar.';
			return;
		}
		$form.facility = name;
		$errors.facility = undefined;
		sheet = false;
	}
</script>

<svelte:head><title>Sampel baru · Sigap-TB</title></svelte:head>

{#snippet radios(
	name: 'sex' | (typeof SCREENING_QUESTIONS)[number][0],
	legend: string,
	choices: string[]
)}
	<fieldset>
		<legend class={caption}>{legend}</legend>
		<div class="flex flex-wrap gap-x-5">
			{#each choices as option (option)}
				<label class="flex min-h-11 items-center gap-2 text-sm">
					{#if name === 'sex'}
						<input
							type="radio"
							checked={patient?.sex === option}
							disabled
							class="size-4 accent-primary"
						/>
					{:else}
						<input
							type="radio"
							{name}
							value={option}
							bind:group={$form[name]}
							class="size-4 accent-primary"
						/>
					{/if}
					{option}
				</label>
			{/each}
		</div>
		{#if name !== 'sex'}<FieldError errors={$errors[name]} />{/if}
	</fieldset>
{/snippet}

<div class="mx-auto flex min-h-[calc(100dvh-3rem)] max-w-md flex-col md:max-w-xl lg:max-w-2xl">
	<header class="relative flex h-11 items-center justify-center">
		<a
			href={resolve('/app/laboran/sampel')}
			aria-label="Kembali"
			class="absolute left-0 flex size-11 items-center justify-center text-primary"
		>
			<ArrowLeft size={22} />
		</a>
		<h1 class="text-lg font-bold">Sampel baru</h1>
	</header>

	{#if restored}
		<DraftNotice onremove={clear} />
	{/if}

	<ol class="mt-4 grid grid-cols-3 text-center text-xs">
		{#each STEPS as label, index (label)}
			<li class="relative" aria-current={index === step ? 'step' : undefined}>
				{#if index > 0}
					<span
						class="absolute top-4 right-[calc(50%+1.25rem)] left-[calc(-50%+1.25rem)] h-px bg-line"
					>
						<span
							class={[
								'block h-full origin-left bg-primary transition-transform duration-500',
								index > step && 'scale-x-0'
							]}
						></span>
					</span>
				{/if}
				<span
					class={[
						'mx-auto mb-1 flex size-8 items-center justify-center rounded-full border transition-colors duration-300',
						index < step && 'border-primary bg-primary text-white',
						index === step && 'border-primary text-primary ring-2 ring-primary/20',
						index > step && 'border-line text-muted'
					]}
				>
					{#if index < step}<Check size={16} />{:else}0{index + 1}{/if}
				</span>
				<span class={index <= step ? 'text-primary' : 'text-muted'}>{label}</span>
			</li>
		{/each}
	</ol>

	<form method="POST" action="?/register" use:enhance class="mt-5 flex flex-1 flex-col">
		<div class="pb-6">
			<div class="rounded-field border border-line bg-surface p-1">
				<h2 class="px-2 py-2 text-sm font-bold">
					Input {['Data Pasien', 'Skrining Pasien', 'Lab Sampel'][step]}
				</h2>
				<div class="rounded-field border border-line bg-white p-3">
					<div data-step="0" hidden={step !== 0} class="step grid gap-4">
						<div>
							<Autocomplete
								id="nik"
								name="nik"
								label="ID Pasien (NIK)"
								placeholder="Ketik 16 angka NIK"
								inputmode="numeric"
								maxlength={16}
								bind:value={$form.nik}
								items={suggestions}
								error={$errors.nik}
								oninput={lookup}
								onselect={select}
							/>
							{#if unknown && !$errors.nik}
								<p role="alert" class="mt-1 text-xs text-red-700">
									NIK belum terdaftar di Programer TB.
								</p>
							{/if}
						</div>
						<label class={caption}>
							Nama Pasien
							<input
								value={patient?.name ?? ''}
								readonly
								placeholder="Terisi otomatis"
								class="{locked} mt-1.5"
							/>
						</label>
						{@render radios('sex', 'Jenis Kelamin', ['Laki-laki', 'Perempuan'])}
						<label class={caption}>
							Tanggal Lahir
							<input
								value={birthDate}
								readonly
								placeholder="Terisi otomatis"
								class="{locked} mt-1.5"
							/>
						</label>
						<label class={caption}>
							No HP
							<input
								name="phone"
								type="tel"
								placeholder={patient ? 'Contoh: 081234567890' : 'Terisi otomatis'}
								readonly={!patient || phoneRegistered}
								bind:value={$form.phone}
								class={[box, 'mt-1.5', (!patient || phoneRegistered) && 'bg-surface! text-muted!']}
							/>
							{#if patient && !phoneRegistered}
								<span class="mt-1 block text-xs font-medium text-amber-700 normal-case">
									Belum tercatat saat pendaftaran, isi manual.
								</span>
							{/if}
							<FieldError errors={$errors.phone} />
						</label>
					</div>

					<div data-step="1" hidden={step !== 1} class="step grid gap-4">
						{#each SCREENING_QUESTIONS as [name, legend] (name)}
							{@render radios(name, legend, ANSWERS)}
						{/each}
					</div>

					<div data-step="2" hidden={step !== 2} class="step grid gap-4">
						<FieldSelect
							name="period"
							label="Periode Pemeriksaan"
							placeholder="Pilih periode pemeriksaan"
							options={PERIODS}
							error={$errors.period}
							bind:value={$form.period}
						/>
						{#if $form.period === 'tambahan'}
							<label class="step {caption}">
								Evaluasi bulan ke
								<input
									name="evaluation_month"
									type="number"
									inputmode="numeric"
									placeholder="Contoh: 6"
									bind:value={
										() => $form.evaluation_month,
										(value) => ($form.evaluation_month = value == null ? '' : String(value))
									}
									class="{box} mt-1.5"
								/>
								<FieldError errors={$errors.evaluation_month} />
							</label>
						{/if}
						<label class={caption}>
							Metode Uji
							<input
								value={method}
								readonly
								placeholder="Terisi sesuai periode"
								class="{locked} mt-1.5"
							/>
						</label>
						<FieldSelect
							name="category"
							label="Kategori Sampel"
							placeholder="Pilih kategori sampel"
							options={CATEGORIES}
							error={$errors.category}
							bind:value={$form.category}
						/>
						<DateField
							label="Tanggal Pengambilan Sampel"
							name="date"
							type="date"
							max={data.today}
							placeholder="Pilih tanggal"
							error={$errors.date}
							bind:value={$form.date}
						/>
						<DateField
							label="Waktu Pengambilan Sampel"
							name="time"
							type="time"
							placeholder="Pilih waktu"
							error={$errors.time}
							bind:value={$form.time}
						/>
						<fieldset class="grid gap-2">
							<legend class="{caption} mb-1.5">Disimpan di</legend>
							{#each STORAGE as item (item.value)}
								<label class="{card} group">
									<input
										type="radio"
										name="storage"
										value={item.value}
										bind:group={$form.storage}
										class="sr-only"
									/>
									<item.icon size={22} class="text-primary" />
									<span class="flex-1">
										<span class="block font-semibold">{item.title}</span>
										<span class="text-muted">{item.note}</span>
									</span>
									<Check size={18} class="invisible text-primary group-has-checked:visible" />
								</label>
							{/each}
						</fieldset>
						<label class={caption}>
							Faskes Asal
							<input value={data.originFacility} readonly class="{locked} mt-1.5" />
						</label>
						<div>
							<p class="{caption} mb-1.5">Faskes Pemeriksa</p>
							<input type="hidden" name="facility" value={$form.facility} />
							<button
								type="button"
								onclick={() => (sheet = true)}
								class={[
									box,
									'flex items-center justify-between text-left',
									$errors.facility && 'border-red-600!'
								]}
							>
								<span class="min-w-0 truncate">{$form.facility || 'Pilih faskes pemeriksa'}</span>
								<ChevronRight size={18} class="shrink-0" />
							</button>
							<FieldError errors={$errors.facility} />
						</div>
						<label class={caption}>
							Catatan (opsional)
							<textarea
								name="notes"
								rows="3"
								maxlength="300"
								placeholder="Berikan catatan tambahan di sini"
								bind:value={$form.notes}
								class="{box} mt-1.5 h-24 py-3"></textarea>
						</label>
					</div>
				</div>
			</div>

			<div
				data-step="1"
				hidden={step !== 1}
				class="step mt-5 rounded-field border border-line bg-surface p-1"
			>
				<h2 class="px-2 py-2 text-sm font-bold">Isi Sesuai Pengalaman Anda</h2>
				<div class="grid gap-4 rounded-field border border-line bg-white p-3">
					<ExperienceQuestions
						bind:answers={$form}
						errors={$errors}
						filledByPatient={Boolean(patient?.experience)}
					/>
				</div>
			</div>
		</div>

		<BottomBar>
			<Button
				type="button"
				variant="outline"
				class="w-20! shrink-0 border-2"
				onclick={() => (step ? show(step - 1) : goto(resolve('/app/laboran/sampel')))}
			>
				<ArrowLeft size={18} /><span class="sr-only">Sebelumnya</span>
			</Button>
			<Button type="submit" disabled={$submitting}>
				{step < 2 ? 'Selanjutnya' : 'Buat QR Code'}
			</Button>
		</BottomBar>
	</form>
</div>

<LeaveGuard active={() => !sent && dirty()} onsave={keep} ondiscard={() => dropDraft(draftKey)} />

<Sheet bind:open={sheet} label="Pilih Faskes Pemeriksa">
	<h2 class="font-bold text-primary">Pilih Faskes Pemeriksa</h2>
	<div class="mt-3 grid gap-2">
		<label class={card}>
			<input type="radio" value="origin" bind:group={choice} class="size-4 accent-primary" />
			<span>
				<span class="block font-semibold">Sama dengan faskes asal</span>
				<span class="text-muted">{data.originFacility}</span>
			</span>
		</label>
		<label class="{card} font-semibold">
			<input type="radio" value="other" bind:group={choice} class="size-4 accent-primary" />
			Faskes lain
		</label>
	</div>
	{#if choice === 'other'}
		<div class="step mt-4">
			<Autocomplete
				id="facility-search"
				label="Daftar faskes"
				placeholder="Ketik nama faskes"
				bind:value={search}
				items={facilityItems}
				oninput={() => ((picked = ''), (facilityError = ''))}
				onselect={pickFacility}
			/>
			{#if search && !facilityItems.length}
				<p class="mt-1 text-xs text-muted">Faskes tidak ada di daftar.</p>
			{/if}
		</div>
	{/if}
	<FieldError errors={facilityError ? [facilityError] : undefined} />
	<Button class="mt-4" onclick={choose}>Pilih</Button>
	<button
		type="button"
		onclick={() => (sheet = false)}
		class="mt-2 h-11 w-full font-semibold text-primary"
	>
		Batal
	</button>
</Sheet>

<style>
	/* Replays every time a hidden step or list is shown again */
	.step {
		animation: step-in 0.25s ease-out;
	}

	@keyframes step-in {
		from {
			opacity: 0;
			transform: translateX(12px);
		}
	}

	@media (prefers-reduced-motion: reduce) {
		.step {
			animation: none;
		}
	}
</style>
