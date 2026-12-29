import type { Component } from 'svelte';
import {
	CalendarDays,
	CircleUser,
	House,
	MessageSquareText,
	Pill,
	QrCode,
	RotateCcwClock,
	TestTube,
	Users
} from '@lucide/svelte';
import type { Role } from '#lib/roles.ts';

export type NavItem = {
	slug: string;
	label: string;
	icon: Component<{ size?: number }>;
	// Rendered as a raised round button on the mobile bottom bar
	featured?: boolean;
};

export const NAVIGATION: Record<Role, NavItem[]> = {
	laboran: [
		{ slug: 'laboran', label: 'Beranda', icon: House },
		{ slug: 'laboran/sampel', label: 'Sampel', icon: TestTube },
		{ slug: 'laboran/pindai', label: 'Pindai', icon: QrCode, featured: true },
		{ slug: 'laboran/riwayat', label: 'Riwayat', icon: RotateCcwClock },
		{ slug: 'laboran/profil', label: 'Profil', icon: CircleUser }
	],
	programer: [
		{ slug: 'programer', label: 'Beranda', icon: House },
		{ slug: 'programer/jadwal', label: 'Jadwal', icon: CalendarDays },
		{ slug: 'programer/pasien', label: 'Pasien', icon: Users },
		{ slug: 'programer/keluhan', label: 'Keluhan', icon: MessageSquareText },
		{ slug: 'programer/profil', label: 'Profil', icon: CircleUser }
	],
	pasien: [
		{ slug: 'pasien', label: 'Beranda', icon: House },
		{ slug: 'pasien/jadwal', label: 'Jadwal', icon: CalendarDays },
		{ slug: 'pasien/obat', label: 'Obat', icon: Pill },
		{ slug: 'pasien/profil', label: 'Profil', icon: CircleUser }
	]
};
