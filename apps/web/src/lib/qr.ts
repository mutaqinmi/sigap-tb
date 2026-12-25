import type { SpecimenCategory } from '#lib/specimens.ts';

// Text inside a sample QR: SIGAP-TB:<PAGI|SEWAKTU>:<patient code>
export function parseSpecimenQr(text: string) {
	const match = /^SIGAP-TB:(PAGI|SEWAKTU):([A-Za-z0-9-]+)$/.exec(text.trim());
	if (!match) return null;
	return { category: match[1].toLowerCase() as SpecimenCategory, patientCode: match[2] };
}