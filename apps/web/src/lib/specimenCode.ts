import type { SpecimenCategory } from '#lib/specimens.ts';

// Short code printed under the QR, so it can be typed when the QR is damaged.
// It never contains anything about the patient.
const PREFIX: Record<SpecimenCategory, string> = { pagi: 'PG', sewaktu: 'SW' };

// No 0, O, 1, I or L, they look alike on a printed label
const ALPHABET = '23456789ABCDEFGHJKMNPQRSTUVWXYZ';

export const SPECIMEN_CODE = /^(PG|SW)-[A-Z0-9]{6}$/;

export function createSpecimenCode(category: SpecimenCategory) {
	const random = crypto.getRandomValues(new Uint8Array(6));
	const body = Array.from(random, (value) => ALPHABET[value % ALPHABET.length]).join('');
	return `${PREFIX[category]}-${body}`;
}
