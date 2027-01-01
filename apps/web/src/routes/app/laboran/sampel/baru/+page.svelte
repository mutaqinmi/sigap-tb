<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { ArrowLeft, Check, Snowflake, Thermometer } from '@lucide/svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { createQuery, useQueryClient } from '@tanstack/svelte-query';
	import Sheet from '#lib/components/Sheet.svelte';
	import { labFacilities, labPatients, useRegisterSample } from '#lib/queries/lab.ts';
	import { readApi } from '#lib/queries/read.ts';
	import { screeningAnswers, screeningPayload } from '#lib/queries/screening.ts';
	import { writable } from 'svelte/store';
	import type { Schema } from '#lib/api.ts';

	import Autocomplete from '#lib/components/Autocomplete.svelte';

	import Button from '#lib/components/Button.svelte';
	import DateField from '#lib/components/DateField.svelte';
	import DraftNotice from '#lib/components/DraftNotice.svelte';
	import ExperienceQuestions from '#lib/components/ExperienceQuestions.svelte';
	import FieldError from '#lib/components/FieldError.svelte';
	import FieldSelect from '#lib/components/FieldSelect.svelte';
	import LeaveGuard from '#lib/components/LeaveGuard.svelte';

	import { dropDraft, readDraft, saveDraft } from '#lib/drafts.ts';
	import { ANSWERS, methodOf, PERIODS, SCREENING_QUESTIONS } from '#lib/sampleForm.ts';
	import { STEP_SCHEMAS, sampleSchema } from '#lib/schemas/sample.ts';
	import { CATEGORIES } from '#lib/specimens.ts';
	import type { PageProps } from './$types';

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

	const people = createQuery(() => labPatients(data.user));
	const client = useQueryClient();
	const register = useRegisterSample();
	const [today, now] = new Intl.DateTimeFormat('sv-SE', {
		dateStyle: 'short',
		timeStyle: 'short',
		timeZone: 'Asia/Jakarta'
	})
		.format(Date.now())
		.split(' ');
	const initial = {
		patientCode: '',
		name: '',
		gender: '',
		birth: '',
		phone: '',
		examiner: '',
		diabetes: '',
		hiv: '',
		smoker: '',
		passive_smoker: '',
		tb_history: '',
		tb_last: '',
		complaint: '',
		complaint_other: '',
		period: '',
		evaluation_month: '',
		category: '',
		date: today,
		time: now,
		storage: 'room',
		notes: ''
	};
	const form = writable({ ...initial });
	const errors = writable<Partial<Record<keyof typeof initial, string[]>>>({});
	const draftKey = untrack(() => data.user.id + ':lab-registration');
	let step = $state(0);
	let restored = $state(false);
	let sent = false;
	let loading = $state(false);
	let failure = $state('');
	let prefilled = $state(false);
	let previous: { payload: string; key: string } | undefined;
	const newPatient = 'Pasien baru';
	const creating = $derived($form.patientCode === newPatient);
	const patient = $derived(people.data?.find((person) => person.code === $form.patientCode));
	const suggestions = $derived(
		(people.data ?? [])
			.filter((p) =>
				[p.name, p.code, p.medical_record_number].some((v) =>
					v?.toLowerCase().includes($form.patientCode.trim().toLowerCase())
				)
			)
			.map((p) => ({ value: p.code, label: p.code, detail: p.name }))
	);
	const birthDate = $derived(
		patient?.date_of_birth
			? new Date(patient.date_of_birth).toLocaleDateString('id-ID', {
					dateStyle: 'long',
					timeZone: 'UTC'
				})
			: '—'
	);
	const method = $derived(methodOf($form.period));
	const facilities = createQuery(() => labFacilities(data.user));
	let choosing = $state(false);
	let choice = $state('');
	const compatible = $derived(
		(facilities.data ?? []).filter(
			(f) =>
				!f.supported_methods ||
				f.supported_methods.includes(method === 'TCM' ? 'tcm' : 'mikroskopis')
		)
	);
	const examiner = $derived(compatible.find((f) => f.id === $form.examiner));
	const dirty = () =>
		Object.entries($form).some(([k, v]) => v !== initial[k as keyof typeof initial]);
	function keep() {
		saveDraft(draftKey, { ...$form });
	}
	onMount(() => {
		const draft = readDraft<typeof initial>(draftKey);
		if (draft) {
			$form = draft;
			restored = true;
		}
	});
	function clear() {
		dropDraft(draftKey);
		$form = { ...initial };
		$errors = {};
		restored = false;
		show(0);
	}
	function show(n: number) {
		step = n;
		failure = '';
		window.scrollTo({ top: 0 });
	}
	function lookup(value: string) {
		$form = { ...initial, patientCode: value };
		$errors = {};
		prefilled = false;
		failure = '';
		loading = false;
	}
	async function select(item: { value: string }) {
		lookup(item.value);
		const id = people.data?.find((p) => p.code === item.value)?.id;
		if (!id) return;
		loading = true;
		try {
			const [latest] = await client.query({
				queryKey: ['screening', data.user.id, id],
				queryFn: ({ signal }) =>
					readApi(signal, '/api/v1/patients/{patient_id}/screenings', '?limit=1', {
						patient_id: id
					})
			});
			if (item.value !== $form.patientCode || !latest) return;
			const answers = screeningAnswers(latest);
			if (answers) {
				$form.tb_history = answers.history;
				$form.tb_last = answers.lastTaken;
				$form.complaint = answers.complaint;
				$form.complaint_other = answers.other;
				prefilled = latest.reported_role === 'pasien';
			}
		} catch {
			if (item.value === $form.patientCode)
				failure = 'Skrining sebelumnya tidak tersedia. Verifikasi kembali jawaban pasien.';
		} finally {
			if (item.value === $form.patientCode) loading = false;
		}
	}
	function answer(value: string): Schema['ScreeningAnswer'] {
		return value === 'Ya' ? 'ya' : value === 'Tidak' ? 'tidak' : 'tidak_diketahui';
	}
	async function submit(event: SubmitEvent) {
		event.preventDefault();
		if (loading || register.isPending) return;
		failure = '';
		$errors = {};
		if (creating) {
			if (
				!$form.name.trim() ||
				!$form.gender ||
				!$form.birth ||
				$form.birth > today ||
				($form.phone && !/^\+?[0-9]{7,15}$/.test($form.phone))
			) {
				show(0);
				failure = 'Periksa nama, jenis kelamin, tanggal lahir, dan nomor HP pasien baru.';
				return;
			}
		} else if (!patient) {
			show(0);
			$errors.patientCode = ['Pilih pasien yang terdaftar di fasilitas ini.'];
			return;
		}
		const parsed = (step === 2 ? sampleSchema : STEP_SCHEMAS[step]).safeParse($form);
		if (!parsed.success) {
			$errors = parsed.error.flatten().fieldErrors;
			return;
		}
		if (step < 2) {
			show(step + 1);
			return;
		}
		const cluster = data.user.cluster_id;
		if (!cluster) {
			failure = 'Fasilitas pemeriksa belum dikonfigurasi.';
			return;
		}
		if (!examiner) {
			failure = 'Pilih faskes pemeriksa yang mendukung metode uji.';
			return;
		}
		const v = $form;
		if (!(Date.parse(v.date + 'T' + v.time + ':00+07:00') <= Date.now())) {
			$errors.time = ['Waktu pengambilan tidak boleh di masa depan.'];
			return;
		}
		const period =
			v.period === 'awal'
				? 'initial'
				: v.period === 'bulan_2'
					? 'month_2'
					: v.period === 'bulan_5'
						? 'month_5'
						: 'additional';
		const screening = screeningPayload({
			history: v.tb_history,
			lastTaken: v.tb_last,
			complaint: v.complaint,
			other: v.complaint_other
		});
		const body: Schema['SpecimenRegistrationCreate'] = {
			patient: patient
				? { patient_id: patient.id }
				: {
						name: v.name.trim(),
						gender: v.gender === 'L' ? 'L' : 'P',
						date_of_birth: v.birth,
						phone_number: v.phone || null
					},
			screening: {
				...screening,
				diabetes_mellitus: answer(v.diabetes),
				hiv_status: answer(v.hiv),
				smoking: answer(v.smoker),
				passive_smoking: answer(v.passive_smoker)
			},
			specimens: [
				{
					examination_period: period,
					category: v.category === 'pagi' ? 'pagi' : 'sewaktu',
					collected_date: v.date,
					collected_time: v.time,
					storage_method: v.storage === 'fridge' ? 'refrigerator' : 'suhu_ruangan',
					test_method: method === 'TCM' ? 'tcm' : 'mikroskopis',
					origin_cluster_id: cluster,
					examining_cluster_id: examiner.id,
					notes:
						[
							period === 'additional' ? 'Evaluasi bulan ke-' + v.evaluation_month : '',
							v.notes.trim()
						]
							.filter(Boolean)
							.join('\n') || null
				}
			]
		};
		const payload = JSON.stringify(body);
		if (previous?.payload !== payload) previous = { payload, key: crypto.randomUUID() };
		try {
			const code = await register.mutateAsync({ body, key: previous.key });
			sent = true;
			dropDraft(draftKey);
			await goto(resolve('/app/laboran/sampel/[code]/qr', { code }));
		} catch {
			failure = 'Pendaftaran belum terkonfirmasi. Periksa daftar spesimen dan metode pemeriksaan.';
		}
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
							checked={(creating ? $form.gender : patient?.gender) ===
								(option === 'Laki-laki' ? 'L' : 'P')}
							disabled={!creating}
							name="gender"
							onchange={() => ($form.gender = option === 'Laki-laki' ? 'L' : 'P')}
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
			href={resolve('/app/laboran')}
			aria-label="Kembali"
			class="absolute left-0 flex size-11 items-center justify-center text-primary"
		>
			<ArrowLeft size={22} />
		</a>
		<h1 class="text-xl font-semibold">Sampel baru</h1>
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

	<form onsubmit={submit} class="mt-5 flex flex-1 flex-col">
		<div class="pb-6">
			<div class="rounded-field border border-line bg-surface p-1">
				<h2 class="px-2 py-2 text-sm font-bold">
					Input {['Data Pasien', 'Skrining Pasien', 'Lab Sampel'][step]}
				</h2>
				<div class="rounded-field border border-line bg-white p-3">
					<div data-step="0" hidden={step !== 0} class="step grid gap-4">
						<div>
							<Autocomplete
								id="patientCode"
								name="patientCode"
								label="ID Pasien"
								placeholder="Cari nama, kode pasien atau nomor rekam medis"
								inputmode="text"
								maxlength={100}
								bind:value={$form.patientCode}
								items={[
									...suggestions.slice(0, 3),
									{ value: newPatient, label: newPatient, detail: 'ID dibuat saat pendaftaran' }
								]}
								error={$errors.patientCode}
								oninput={lookup}
								onselect={select}
							/>
							{#if people.isError}<p role="alert">
									Daftar pasien gagal dimuat.
								</p>{:else if people.isPending || loading}<p role="status">
									Memuat data…
								</p>{:else if !creating && !suggestions.length}<p>
									Tidak ada pasien yang cocok di fasilitas ini.
								</p>{/if}
						</div>
						<label class={caption}>
							Nama Pasien
							<input
								value={creating ? $form.name : (patient?.name ?? '')}
								maxlength="150"
								oninput={(e) => ($form.name = e.currentTarget.value)}
								readonly={!creating}
								placeholder={creating ? 'Ketik nama pasien' : 'Terisi otomatis'}
								class="{creating ? box : locked} mt-1.5"
							/>
						</label>
						{@render radios('sex', 'Jenis Kelamin', ['Laki-laki', 'Perempuan'])}
						<label class={caption}>
							Tanggal Lahir
							<input
								type={creating ? 'date' : 'text'}
								value={creating ? $form.birth : birthDate}
								max={today}
								oninput={(e) => ($form.birth = e.currentTarget.value)}
								readonly={!creating}
								placeholder="Terisi otomatis"
								class="{creating ? box : locked} mt-1.5"
							/>
						</label>
						<label class={caption}>
							No HP
							<input
								type="tel"
								placeholder="+62"
								readonly={!creating}
								value={creating ? $form.phone : (patient?.phone_number ?? '—')}
								oninput={(e) => ($form.phone = e.currentTarget.value)}
								class="{creating ? box : locked} mt-1.5"
							/>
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
							max={today}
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
							Faskes asal
							<input value={data.user.facility_name ?? '—'} readonly class="{locked} mt-1.5" />
						</label>
						<div>
							<span class={caption}>Faskes pemeriksa</span>
							<button
								type="button"
								class="{box} mt-1.5 text-left"
								onclick={() => {
									choice = examiner?.id ?? '';
									choosing = true;
								}}
							>
								{examiner?.name ?? 'Pilih faskes pemeriksa'} <span class="float-right">›</span>
							</button>
							{#if facilities.isError}<button
									type="button"
									class="text-sm text-primary"
									onclick={() => facilities.refetch()}
								>
									Muat ulang faskes
								</button>{/if}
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
				<h2 class="px-2 py-2 text-sm font-bold">Isi Sesuai Pengalaman Pasien</h2>
				<div class="grid gap-4 rounded-field border border-line bg-white p-3">
					<ExperienceQuestions bind:answers={$form} errors={$errors} filledByPatient={prefilled} />
				</div>
			</div>
		</div>

		{#if failure}<p role="alert" class="pb-24 text-sm text-red-700">{failure}</p>{/if}
		<div class="mt-auto flex gap-3 pb-4">
			<Button
				type="button"
				variant="outline"
				class="w-20! shrink-0 border-2"
				onclick={() => (step ? show(step - 1) : goto(resolve('/app/laboran/sampel')))}
			>
				<ArrowLeft size={18} /><span class="sr-only">Sebelumnya</span>
			</Button>
			<Button type="submit" disabled={register.isPending || loading || people.isPending}>
				{step < 2 ? 'Selanjutnya' : 'Buat QR Code'}
			</Button>
		</div>
	</form>
</div>

<Sheet bind:open={choosing} label="Pilih Faskes Pemeriksa">
	<h2 class="text-lg font-semibold">Pilih Faskes Pemeriksa</h2>
	{#each [true, false] as local (local)}
		<h3 class="mt-4 mb-2 text-sm font-semibold">
			{local ? 'Sama dengan faskes asal' : 'Faskes lain'}
		</h3>
		{#each compatible.filter((f) => (f.id === data.user.cluster_id) === local) as f (f.id)}
			<label class="{card} mb-2">
				<input type="radio" bind:group={choice} value={f.id} />{f.name}
			</label>
		{:else}<p class="text-sm text-muted">Tidak tersedia untuk metode ini.</p>{/each}
	{/each}
	<Button
		class="mt-4"
		disabled={!compatible.some((f) => f.id === choice)}
		onclick={() => {
			$form.examiner = choice;
			choosing = false;
			failure = '';
		}}
	>
		Pilih
	</Button>
	<Button variant="outline" class="mt-3" onclick={() => (choosing = false)}>Batal</Button>
</Sheet>
<LeaveGuard active={() => !sent && dirty()} onsave={keep} ondiscard={() => dropDraft(draftKey)} />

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
