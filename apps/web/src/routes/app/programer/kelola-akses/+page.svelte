<script lang="ts">
	import { resolve } from '$app/paths';
	import PageHeader from '#lib/components/staff/PageHeader.svelte';
	import { createQuery } from '@tanstack/svelte-query';
	import { api, type Schema } from '#lib/api.ts';
	import { allPages, readApi } from '#lib/queries/read.ts';
	import { useWrite } from '#lib/queries/mutations.ts';
	import Button from '#lib/components/Button.svelte';
	import QueryState from '#lib/components/QueryState.svelte';
	import type { PageProps } from './$types';
	let { data }: PageProps = $props();
	const query = createQuery(() => ({
		queryKey: ['users', data.user.id],
		queryFn: ({ signal }) => allPages((q) => readApi(signal, '/api/v1/users', q))
	}));
	let filter = $state('');
	let role = $state<Schema['UserCreate']['role']>('laboran');
	let patientId = $state('');
	const patients = createQuery(() => ({
		queryKey: ['patients', data.user.id, 'unlinked'],
		enabled: role === 'pasien',
		queryFn: ({ signal }) =>
			allPages((q) => readApi(signal, '/api/v1/patients', q + '&unlinked=true'))
	}));
	const patient = $derived(patients.data?.find((p) => p.id === patientId));
	let selected = $state<Schema['UserDetail']>();
	let issued = $state<Schema['PasswordResetResponse']>();
	const issue = useWrite(
		async (input: Schema['UserCreate'] | string) => {
			const res =
				typeof input === 'string'
					? await api.post<Schema['PasswordResetResponse']>(
							'/users/' + input + '/reset-password',
							{}
						)
					: await api.post<Schema['PasswordResetResponse']>('/users', input);
			return res.data;
		},
		'users',
		'patients'
	);
	function create(e: SubmitEvent & { currentTarget: HTMLFormElement }) {
		e.preventDefault();
		const target = e.currentTarget;
		const form = new FormData(target);
		const field = (name: string) => {
			const value = form.get(name);
			return typeof value === 'string' ? value.trim() : '';
		};
		const name = role === 'pasien' ? patient?.name : field('full_name');
		if (!data.user.cluster_id || !name) return;
		issue.mutate(
			{
				role,
				username: field('username'),
				full_name: name,
				cluster_id: data.user.cluster_id,
				email: field('email') || null,
				patient_id: role === 'pasien' ? patientId : null
			},
			{
				onSuccess: (result) => {
					issued = result;
					target.reset();
					patientId = '';
					role = 'laboran';
				}
			}
		);
	}
	const box = 'block w-full rounded-field border border-line bg-white p-3';
</script>

<svelte:head><title>Kelola Akses · Sigap-TB</title></svelte:head>
<div class="mx-auto max-w-xl space-y-4 pb-16">
	<PageHeader title="Kelola Akses" back={resolve('/app/programer/profil')} />
	<p class="text-sm text-muted">
		{data.user.facility_name ?? 'Fasilitas Anda'} · Akun pasien dan laboran
	</p>
	{#if issued}
		<section class="space-y-3 rounded-field border border-primary p-4">
			<h2 class="font-semibold">Kata sandi sementara</h2>
			<p>{query.data?.find((u) => u.id === issued?.user_id)?.username ?? issued.user_id}</p>
			<code class="break-all">{issued.temporary_password}</code>
			<Button
				onclick={() => {
					issued = undefined;
					issue.reset();
				}}
			>
				Tutup
			</Button>
		</section>
	{:else}
		{#if issue.isError}<p role="alert">Permintaan gagal. Periksa data akun dan izin Anda.</p>{/if}
		<details class="rounded-field border border-line p-3">
			<summary class="cursor-pointer font-semibold text-primary">Tambah akun</summary>
			<form class="mt-3 grid gap-3" onsubmit={create}>
				<label>
					Peran<select class={box} bind:value={role}>
						<option value="laboran">Laboran</option><option value="pasien">Pasien</option>
					</select>
				</label>
				{#if role === 'pasien'}
					{#if patients.isError || !patients.data}<QueryState query={patients} />
					{:else if !patients.data.length}<p>Belum ada pasien tanpa akun di fasilitas ini.</p>
					{:else}
						<label>
							Pasien<select required class={box} name="patient_id" bind:value={patientId}>
								<option value="" disabled>Pilih pasien</option>
								{#each patients.data as person (person.id)}<option value={person.id}>
										{person.name} · {person.medical_record_number ?? person.code}
									</option>{/each}
							</select>
						</label>
					{/if}
				{:else}
					<label>Nama lengkap<input class={box} name="full_name" required maxlength="150" /></label>
				{/if}
				<label>Username<input class={box} name="username" required maxlength="50" /></label>
				<label>Email<input class={box} name="email" type="email" /></label>
				<Button
					disabled={issue.isPending || !data.user.cluster_id || (role === 'pasien' && !patient)}
					type="submit"
				>
					Buat akun
				</Button>
			</form>
		</details>
		<input
			aria-label="Cari akun"
			placeholder="Cari nama atau username"
			class={box}
			bind:value={filter}
		/>
		{#if query.isError || !query.data}<QueryState {query} />{:else}
			{#each query.data.filter((u) => (u.full_name + ' ' + u.username)
					.toLowerCase()
					.includes(filter.toLowerCase())) as user (user.id)}
				<section class="space-y-2 rounded-field border border-line p-4">
					<h2 class="font-semibold">{user.full_name}</h2>
					<p class="text-sm">
						{user.username} · {user.role} · {user.is_active ? 'Aktif' : 'Nonaktif'}
					</p>
					{#if selected?.id === user.id}
						<p>Atur ulang kata sandi {user.username} dan akhiri sesi aktifnya?</p>
						<Button
							disabled={issue.isPending}
							onclick={() =>
								issue.mutate(user.id, {
									onSuccess: (r) => {
										issued = r;
										selected = undefined;
									}
								})}
						>
							Konfirmasi
						</Button>
						<Button variant="outline" onclick={() => (selected = undefined)}>Batal</Button>
					{:else}<button class="font-medium text-primary" onclick={() => (selected = user)}>
							Atur ulang kata sandi
						</button>{/if}
				</section>
			{:else}<p>Tidak ada akun yang cocok.</p>{/each}
		{/if}{/if}
</div>
